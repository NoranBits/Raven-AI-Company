"""Hierarchical budget accounting for one resource in one run.

Implements the snapshot of Organization/contracts/Budget-Ledger.json as a pure
event reducer. Replaying the same events gives the same balances. It holds no
durable state and grants no spending authority; storage belongs to G2.
"""
from __future__ import annotations

from statistics import median

from .records import digest, required

FLOWS = ("own_accounted_spend", "settled_child_accounted_spend", "active_child_reserved",
         "inflight_call_reserved", "protected_reserve", "available", "returned_to_parent")


class LedgerError(ValueError):
    """The event is malformed or conflicts with the ledger; nothing changed."""


def _amount(value, name):
    if type(value) is not int or value < 0:
        raise LedgerError(f"{name} must be a nonnegative integer")
    return value


class Ledger:
    def __init__(self, *, project_id, run_id, resource_key, unit, max_depth, account_scope=None):
        for name, value in (("project_id", project_id), ("run_id", run_id),
                            ("resource_key", resource_key), ("unit", unit)):
            required(value, name)
        self.identity = {"project_id": project_id, "run_id": run_id, "resource_key": resource_key,
                         "unit": unit, "account_scope": account_scope}
        self.max_depth = _amount(max_depth, "max_depth")
        self.sequence, self.root_id = 0, None
        self.accounts, self.calls, self.seen, self.log = {}, {}, {}, []

    def apply(self, event, *, expected_sequence=None):
        """Apply one event once. A repeated event ID returns its first result."""
        event_id = required(event.get("event_id"), "event_id")
        required(event.get("utc"), "utc")
        fingerprint = digest(event)
        if event_id in self.seen:
            known, result = self.seen[event_id]
            if known != fingerprint:
                raise LedgerError("Event ID was reused with different content")
            return {**result, "duplicate": True}
        if expected_sequence is not None and expected_sequence != self.sequence:
            raise LedgerError("Stale expected ledger sequence")
        handler = {"GRANT": self._grant, "RESERVE": self._reserve, "HOLD": self._hold, "USAGE": self._usage,
                   "STOP": self._stop, "SETTLE": self._settle}.get(event.get("type"))
        if handler is None:
            raise LedgerError("Unknown ledger event type")
        result = handler(event)
        # Denials are recorded too, so that a refused request stays visible.
        self.sequence += 1
        self.seen[event_id] = (fingerprint, result)
        self.log.append(event)
        self._check()
        return {**result, "duplicate": False}

    def _account(self, event, key="reservation_id"):
        account = self.accounts.get(event.get(key))
        if account is None:
            raise LedgerError(f"Unknown {key}")
        return account

    def _open(self, event, parent, depth):
        cap = _amount(event.get("cap"), "cap")
        protected = _amount(event.get("protected", 0), "protected")
        if protected > cap:
            raise LedgerError("Protected reserve exceeds the cap")
        names = ("reservation_id", "task_id", "agent_id", "attempt_id", "revision")
        ids = {n: required(event.get(n), n) for n in names}
        if ids["reservation_id"] in self.accounts:
            raise LedgerError("Reservation already exists")
        self.accounts[ids["reservation_id"]] = {
            **ids, "parent_reservation_id": parent and parent["reservation_id"],
            "parent_task_id": parent and parent["task_id"], "depth": depth, "allocated_cap": cap,
            **dict.fromkeys(FLOWS, 0), "protected_reserve": protected, "available": cap - protected,
            "overrun": 0, "incidents": [], "usage_event_ids": [], "observed": [], "state": "ACTIVE",
            "updated_utc": event["utc"]}

    def _grant(self, event):
        if self.root_id is not None:
            raise LedgerError("One root per resource and scope")
        required(event.get("approval_ref"), "approval_ref")
        self._open(event, None, 0)
        self.root_id = event["reservation_id"]
        return {"decision": "ALLOW"}

    def _reserve(self, event):
        parent, cap = self._account(event, "parent_reservation_id"), _amount(event.get("cap"), "cap")
        if parent["state"] != "ACTIVE":
            return {"decision": "DENY", "reason": f"PARENT_{parent['state']}"}
        if parent["depth"] >= self.max_depth:
            return {"decision": "STOP_DEPTH", "reason": "DEPTH_LIMIT"}
        if cap > parent["available"]:
            return {"decision": "DENY", "reason": "INSUFFICIENT_AVAILABLE"}
        self._open(event, parent, parent["depth"] + 1)
        parent["available"] -= cap
        parent["active_child_reserved"] += cap
        parent["updated_utc"] = event["utc"]
        return {"decision": "ALLOW"}

    def _hold(self, event):
        account, amount = self._account(event), _amount(event.get("amount"), "amount")
        call = required(event.get("call_id"), "call_id")
        if call in self.calls:
            raise LedgerError("Call ID already used; a retry is a new call")
        if account["state"] != "ACTIVE":
            return {"decision": "DENY", "reason": account["state"]}
        if amount > account["available"]:
            return {"decision": "DENY", "reason": "INSUFFICIENT_AVAILABLE"}
        account["available"] -= amount
        account["inflight_call_reserved"] += amount
        account["updated_utc"] = event["utc"]
        self.calls[call] = {"reservation_id": account["reservation_id"], "hold": amount, "actual": None,
                            "unknown": False}
        return {"decision": "ALLOW"}

    def _usage(self, event):
        """Book one call's actual amount once, whichever source reports it."""
        account, call_id = self._account(event), required(event.get("call_id"), "call_id")
        actual = event.get("actual")
        if actual is not None:
            _amount(actual, "actual")
        if account["state"] == "SETTLED":
            raise LedgerError("Usage arrived after settlement; reconcile with the owner")
        # Observed spend without a hold is still real, so it is booked, not refused.
        call = self.calls.setdefault(call_id, {"reservation_id": account["reservation_id"], "hold": 0,
                                               "actual": None, "unknown": False})
        if call["reservation_id"] != account["reservation_id"]:
            raise LedgerError("Call belongs to another reservation")
        account["updated_utc"] = event["utc"]
        if actual is None:
            call["unknown"] = call["actual"] is None
            return {"status": "UNKNOWN" if call["unknown"] else "ALREADY_BOOKED", "held": call["hold"]}
        account["usage_event_ids"].append(event["event_id"])
        if call["actual"] is not None:
            if call["actual"] == actual:
                return {"status": "ALREADY_BOOKED", "booked": 0}
            account["incidents"].append({"type": "CONFLICTING_USAGE", "call_id": call_id,
                                         "booked": call["actual"], "reported": actual})
            account["state"] = "BLOCKED"
            return {"status": "CONFLICT", "booked": 0}
        account["inflight_call_reserved"] -= call["hold"]
        account["available"] += call["hold"]
        self._spend(account, "own_accounted_spend", actual)
        call.update(hold=0, actual=actual, unknown=False)
        account["observed"].append(actual)
        return {"status": "BOOKED", "booked": actual}

    @staticmethod
    def _spend(account, field, amount):
        # INVARIANT: The true amount is booked even past the cap, never clamped.
        account[field] += amount
        covered = min(amount, account["available"])
        account["available"] -= covered
        if amount > covered:
            account["overrun"] += amount - covered
            account["state"] = "BLOCKED"
            account["incidents"].append({"type": "OVERRUN", "amount": amount - covered})

    def _stop(self, event):
        account, reason = self._account(event), required(event.get("reason"), "reason")
        if account["state"] == "SETTLED":
            raise LedgerError("Reservation is already settled")
        if account["state"] == "ACTIVE":
            account["state"] = "STOPPING"
        account["updated_utc"] = event["utc"]
        return {"decision": "STOPPING", "reason": reason, "released": 0}

    def _settle(self, event):
        """Close a stopped child: charge its final spend once, return the rest."""
        account = self._account(event)
        if account["parent_reservation_id"] is None:
            raise LedgerError("The root never returns to a parent")
        if account["state"] == "SETTLED":
            raise LedgerError("Reservation is already settled")
        # BOUNDARY: Without proof that work stopped, the hold must stay.
        blockers = [name for name, blocked in (
            ("STOP_NOT_VERIFIED", not event.get("stop_evidence")),
            ("NOT_STOPPING", account["state"] not in {"STOPPING", "BLOCKED"}),
            ("ACTIVE_CHILDREN", any(a["parent_reservation_id"] == account["reservation_id"]
                                    and a["state"] != "SETTLED" for a in self.accounts.values())),
            ("UNSETTLED_CALLS", any(c["actual"] is None and c["reservation_id"] == account["reservation_id"]
                                    for c in self.calls.values())),
            ("PROTECTED_RELEASE_NOT_APPROVED", account["protected_reserve"] > 0
             and not event.get("protected_release_ref")),
            ("INCIDENT_NOT_RECONCILED", bool(account["incidents"]) and not event.get("reconciliation_ref")))
            if blocked]
        if blockers:
            return {"settlement": "BLOCKED", "reasons": blockers}
        parent = self.accounts[account["parent_reservation_id"]]
        spent = account["own_accounted_spend"] + account["settled_child_accounted_spend"]
        released = account["available"] + account["protected_reserve"]
        account.update(available=0, protected_reserve=0, returned_to_parent=released, state="SETTLED",
                       updated_utc=event["utc"])
        parent["active_child_reserved"] -= account["allocated_cap"]
        parent["available"] += account["allocated_cap"]
        parent["updated_utc"] = event["utc"]
        self._spend(parent, "settled_child_accounted_spend", spent)
        return {"settlement": "SETTLED", "spent": spent, "released": released}

    def _check(self):
        for account in self.accounts.values():
            held = sum(a["allocated_cap"] for a in self.accounts.values()
                       if a["parent_reservation_id"] == account["reservation_id"] and a["state"] != "SETTLED")
            if (min(account[f] for f in FLOWS) < 0 or held != account["active_child_reserved"]
                    or sum(account[f] for f in FLOWS) != account["allocated_cap"] + account["overrun"]):
                raise AssertionError("Budget conservation was broken")

    def snapshot(self, reservation_id):
        """The contract record; an overrun is listed under `incidents()` instead."""
        account = self._account({"reservation_id": reservation_id})
        unknown = any(c["unknown"] for c in self.calls.values() if c["reservation_id"] == reservation_id)
        status = "UNKNOWN" if unknown else "MEASURED" if account["observed"] else "NOT_APPLICABLE"
        names = ("task_id", "agent_id", "attempt_id", "parent_task_id", "reservation_id", "parent_reservation_id",
                 "revision", "allocated_cap", *FLOWS, "state", "updated_utc")
        return {"schema_version": 1, **self.identity, **{n: account[n] for n in names},
                "ledger_sequence": self.sequence, "usage_status": status,
                "observed_own_usage": sum(account["observed"]) if status == "MEASURED" else None,
                "usage_event_ids": list(account["usage_event_ids"])}

    def incidents(self, reservation_id):
        account = self._account({"reservation_id": reservation_id})
        return {"overrun": account["overrun"], "incidents": [dict(i) for i in account["incidents"]]}

    def subtree(self, reservation_id):
        """Own spend of every descendant once; nested aggregates are not summed."""
        self._account({"reservation_id": reservation_id})
        inside = {reservation_id}
        # A child is always created after its parent, so one ordered pass suffices.
        for key, account in self.accounts.items():
            if account["parent_reservation_id"] in inside:
                inside.add(key)
        return {"reservations": sorted(inside),
                "own_spend_total": sum(self.accounts[k]["own_accounted_spend"] for k in inside)}

    def agent_total(self, agent_id):
        return sum(a["own_accounted_spend"] for a in self.accounts.values() if a["agent_id"] == agent_id)


def rate_guard(*, measured_delta, elapsed_seconds, limit_per_second):
    """Decide whether new spending must pause; unknown usage also pauses it."""
    if elapsed_seconds <= 0:
        raise LedgerError("Elapsed time must be positive")
    if measured_delta is None:
        return {"rate_anomaly": None, "pause_new_spend": True, "reason": "USAGE_UNKNOWN"}
    anomaly = _amount(measured_delta, "measured_delta") > limit_per_second * elapsed_seconds
    return {"rate_anomaly": anomaly, "pause_new_spend": anomaly, "reason": "RATE_LIMIT" if anomaly else None}


def estimate(samples, *, task_class, unit, minimum_samples, available):
    """Median of accepted comparable runs; an estimate is never booked as usage."""
    usable = [s["amount"] for s in samples if s.get("task_class") == task_class and s.get("unit") == unit
              and s.get("accepted") is True and type(s.get("amount")) is int]
    enough = len(usable) >= max(1, minimum_samples)
    middle = int(median(usable)) if enough else None
    return {"status": "ESTIMATED" if enough else "UNKNOWN", "samples": len(usable), "median": middle,
            "proposed_cap": min(middle, available) if enough else None, "unit": unit}

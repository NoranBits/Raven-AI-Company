"""Durable G5 ledger events stored as versioned records in the G2 memory port.

The ledger reducer remains the canonical accounting logic. Each event appends a new immutable
version to one scoped head using G2 CAS, so concurrent writers cannot lose budget events.
"""
from __future__ import annotations

from typing import Any

from raven_core.budget import Ledger, LedgerError
from raven_core.records import ReadScope, build_record, digest
from raven_memory.surreal_port import MemoryConflict, RequestReused, SurrealMemoryPort

MAX_CAS_RETRIES = 8


class BudgetGateError(RuntimeError):
    """A spend cannot be authorized from the current durable ledger state."""


class BudgetEventConflict(BudgetGateError):
    """A durable ledger event ID was reused with different content."""


class DurableLedger:
    """Append-only, CAS-protected G5 ledger using the G2 canonical record store."""

    def __init__(
        self,
        port: SurrealMemoryPort,
        scope: ReadScope,
        *,
        ledger_id: str,
        run_id: str,
        resource_key: str,
        unit: str,
        max_depth: int,
        account_scope: str | None = None,
    ):
        if not ledger_id or not run_id or not resource_key or not unit:
            raise ValueError("ledger_id, run_id, resource_key and unit are required")
        self.port, self.scope, self.ledger_id = port, scope, ledger_id
        self.identity = {
            "project_id": scope.project,
            "run_id": run_id,
            "resource_key": resource_key,
            "unit": unit,
            "account_scope": account_scope,
            "max_depth": max_depth,
        }
        self.anchor = f"budget-ledger:{ledger_id}"

    def _head(self) -> tuple[dict[str, Any] | None, Ledger]:
        hits = self.port.search_exact(self.scope, self.anchor)
        if len(hits) > 1:
            raise BudgetGateError("Budget ledger has multiple current heads")
        packet = hits[0] if hits else None
        ledger = Ledger(**{k: self.identity[k] for k in (
            "project_id", "run_id", "resource_key", "unit", "max_depth", "account_scope")})
        if packet is None:
            return None, ledger
        state = packet["payload"]
        if state.get("ledger_id") != self.ledger_id or state.get("identity") != self.identity:
            raise BudgetGateError("Stored budget ledger identity does not match the requested scope")
        for entry in state.get("events", ()):
            if digest(entry["event"]) != entry["fingerprint"]:
                raise BudgetGateError("Stored budget ledger event fingerprint is invalid")
            replayed = ledger.apply(entry["event"], expected_sequence=ledger.sequence)
            if replayed != entry["result"]:
                raise BudgetGateError("Stored budget ledger reduction does not reproduce")
        return packet, ledger

    @property
    def sequence(self) -> int:
        return self._head()[1].sequence

    def snapshot(self, reservation_id: str) -> dict[str, Any]:
        return self._head()[1].snapshot(reservation_id)

    def apply(self, event: dict[str, Any], *, expected_sequence: int | None = None) -> dict[str, Any]:
        """Persist one reducer event; explicit event IDs provide replay and conflicting-reuse checks."""
        if not isinstance(event, dict) or not event.get("event_id"):
            raise LedgerError("event_id is required")
        fingerprint = digest(event)
        for _ in range(MAX_CAS_RETRIES):
            packet, ledger = self._head()
            old_events = packet["payload"]["events"] if packet else []
            previous = next((e for e in old_events if e["event"]["event_id"] == event["event_id"]), None)
            if previous is not None:
                if previous["fingerprint"] != fingerprint:
                    raise BudgetEventConflict("Event ID was reused with different content")
                return {**previous["result"], "duplicate": True}
            if expected_sequence is not None and expected_sequence != ledger.sequence:
                raise LedgerError("Stale expected ledger sequence")
            if packet is None and event.get("type") != "GRANT":
                raise BudgetGateError("Budget UNKNOWN: an approved root GRANT is required before spend")
            result = ledger.apply(event, expected_sequence=ledger.sequence)
            next_events = [*old_events, {"event": event, "fingerprint": fingerprint, "result": result}]
            record = build_record(
                project=self.scope.project,
                workspace=self.scope.workspace,
                kind="EVENT",
                anchor=self.anchor,
                revision=self.scope.revision,
                adapter="g5-durable-ledger",
                extractor_version="1",
                payload={"ledger_id": self.ledger_id, "identity": self.identity, "events": next_events},
                status="OBSERVED",
            ).to_json()
            scope_id = digest({
                "project": self.scope.project,
                "workspace": self.scope.workspace,
                "revision": self.scope.revision,
            })[:24]
            request_id = f"budget:{scope_id}:{self.ledger_id}:{event['event_id']}"
            try:
                receipt = self.port.commit(
                    record,
                    expected_version=packet["version_id"] if packet else None,
                    request_id=request_id,
                    scope=self.scope,
                )
                return {**result, "duplicate": receipt.get("replayed", False), "sequence": ledger.sequence,
                        "ledger_version_id": receipt["version_id"]}
            except RequestReused as exc:
                raise BudgetEventConflict("Budget request ID was reused with different content") from exc
            except MemoryConflict:
                # A concurrent identical request may have already won; reload and resolve by event ID.
                packet, _ = self._head()
                stored = next((e for e in (packet or {}).get("payload", {}).get("events", ())
                               if e["event"]["event_id"] == event["event_id"]), None)
                if stored:
                    if stored["fingerprint"] != fingerprint:
                        raise BudgetEventConflict("Concurrent event ID reuse with different content")
                    return {**stored["result"], "duplicate": True}
                continue
        raise BudgetGateError("Budget ledger remained contended; dispatch is denied")

    def grant_root(
        self, *, event_id: str, utc: str, reservation_id: str, task_id: str,
        agent_id: str, attempt_id: str, revision: str, cap: int,
        approval_ref: str, protected: int = 0,
    ) -> dict[str, Any]:
        """Create a root only from an explicit owner authorization and numeric cap."""
        if not approval_ref or type(cap) is not int or cap < 0:
            raise BudgetGateError("An explicit approval reference and nonnegative cap are required")
        return self.apply({
            "event_id": event_id, "utc": utc, "type": "GRANT", "approval_ref": approval_ref,
            "reservation_id": reservation_id, "task_id": task_id, "agent_id": agent_id,
            "attempt_id": attempt_id, "revision": revision, "cap": cap, "protected": protected,
        })

    def reserve_child(self, *, event_id: str, utc: str, parent_reservation_id: str,
                      reservation_id: str, task_id: str, agent_id: str, attempt_id: str,
                      revision: str, cap: int) -> dict[str, Any]:
        result = self.apply({
            "event_id": event_id, "utc": utc, "type": "RESERVE",
            "parent_reservation_id": parent_reservation_id, "reservation_id": reservation_id,
            "task_id": task_id, "agent_id": agent_id, "attempt_id": attempt_id,
            "revision": revision, "cap": cap,
        })
        if result.get("duplicate"):
            raise BudgetGateError("Reservation event already committed; do not launch a second child")
        if result.get("decision") != "ALLOW":
            raise BudgetGateError(f"Reservation denied: {result.get('reason', 'UNKNOWN')}")
        return result

    def authorize_dispatch(self, *, event_id: str, utc: str, reservation_id: str,
                           call_id: str, amount: int) -> dict[str, Any]:
        """Durably hold budget before dispatch; any missing/denied/unknown state raises."""
        result = self.apply({
            "event_id": event_id, "utc": utc, "type": "HOLD", "reservation_id": reservation_id,
            "call_id": call_id, "amount": amount,
        })
        if result.get("duplicate"):
            raise BudgetGateError("Call ID already has a durable hold; do not dispatch it again")
        if result.get("decision") != "ALLOW":
            raise BudgetGateError(f"Dispatch denied: {result.get('reason', 'UNKNOWN')}")
        return result

    def book_usage(self, *, event_id: str, utc: str, reservation_id: str,
                   call_id: str, actual: int | None) -> dict[str, Any]:
        return self.apply({
            "event_id": event_id, "utc": utc, "type": "USAGE", "reservation_id": reservation_id,
            "call_id": call_id, "actual": actual,
        })

    def stop(self, *, event_id: str, utc: str, reservation_id: str, reason: str) -> dict[str, Any]:
        return self.apply({
            "event_id": event_id, "utc": utc, "type": "STOP", "reservation_id": reservation_id,
            "reason": reason,
        })

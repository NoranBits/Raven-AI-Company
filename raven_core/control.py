"""Pure G5 runtime decisions; no device dispatch, timer or durable outbox."""
from __future__ import annotations

from .records import required


class ControlError(ValueError):
    """A control event or policy cannot be safely evaluated."""


def repeat_signature_decision(*, signature, previous_signature, no_progress):
    """Defer an identical stalled attempt instead of launching another loop."""
    required(signature, "signature")
    required(previous_signature, "previous_signature")
    if type(no_progress) is not bool:
        raise ControlError("no_progress must be boolean")
    if no_progress and signature == previous_signature:
        return {"status": "DEFERRED_NO_PROGRESS", "new_loop": False}
    return {"status": "ELIGIBLE", "new_loop": True}


def progress_guard(*, heartbeat_fresh, meaningful_progress_age_seconds,
                   allowed_no_progress_seconds, same_candidate_fingerprint,
                   stop_confirmed=False, elapsed_seconds=None, max_elapsed_seconds=None):
    """Return a stop/continue decision; never releases a lease or reservation."""
    for name, value in (("heartbeat_fresh", heartbeat_fresh),
                        ("same_candidate_fingerprint", same_candidate_fingerprint),
                        ("stop_confirmed", stop_confirmed)):
        if type(value) is not bool:
            raise ControlError(f"{name} must be boolean")
    for name, value in (("meaningful_progress_age_seconds", meaningful_progress_age_seconds),
                        ("allowed_no_progress_seconds", allowed_no_progress_seconds)):
        if type(value) is not int or value < 0:
            raise ControlError(f"{name} must be a nonnegative integer")
    if max_elapsed_seconds is not None:
        if type(max_elapsed_seconds) is not int or max_elapsed_seconds < 0:
            raise ControlError("max_elapsed_seconds must be a nonnegative integer")
        if type(elapsed_seconds) is not int or elapsed_seconds < 0:
            raise ControlError("elapsed_seconds is required with max_elapsed_seconds")

    reason = None
    if stop_confirmed:
        state, reason = "STOPPED", "STOP_VERIFIED"
    elif not heartbeat_fresh:
        state, reason = "STOPPING", "HEARTBEAT_LOST"
    elif max_elapsed_seconds is not None and elapsed_seconds >= max_elapsed_seconds:
        state, reason = "STOPPING", "MAX_ELAPSED"
    elif (same_candidate_fingerprint
          and meaningful_progress_age_seconds > allowed_no_progress_seconds):
        state, reason = "STOPPING", "NO_PROGRESS"
    else:
        state = "RUNNING"
    stopping = state != "RUNNING"
    return {"state": state, "reason": reason, "new_dispatches": 0,
            "dispatch_allowed": not stopping, "stop_request_required": state == "STOPPING",
            "stop_confirmed": stop_confirmed, "lease_retained": True,
            "reservation_retained": True}


def device_decision(required_tool, devices):
    """Select the first eligible online device, or block without dispatch."""
    required(required_tool, "required_tool")
    if not isinstance(devices, (list, tuple)):
        raise ControlError("devices must be a sequence")
    online = []
    offline_match = False
    for device in devices:
        if not isinstance(device, dict) or not isinstance(device.get("id"), str):
            raise ControlError("each device needs an ID")
        tools = device.get("tools", ())
        if not isinstance(tools, (list, tuple)) or any(not isinstance(tool, str) for tool in tools):
            raise ControlError("device tools must be strings")
        if required_tool not in tools:
            continue
        if device.get("online") is True:
            online.append(device["id"])
        elif device.get("online") is False:
            offline_match = True
        else:
            raise ControlError("device online status must be known")
    if online:
        return {"status": "READY", "selected": sorted(online)[0], "dispatches": 0}
    return {"status": "BLOCKED_OFFLINE" if offline_match else "BLOCKED_CAPABILITY",
            "selected": None, "dispatches": 0}


def lease_decision(*, resource, current_writer, requested_writer, lease_active):
    """A live writer lease is never transferred by this read-only decision."""
    required(resource, "resource")
    required(requested_writer, "requested_writer")
    if type(lease_active) is not bool:
        raise ControlError("lease_active must be boolean")
    if lease_active and current_writer != requested_writer:
        return {"status": "WAIT_OR_CONFLICT", "new_writer": False}
    return {"status": "ALLOW", "new_writer": True}


def replay_outbox(events, *, consumer_checkpoint, connected, accepted_ids=()):
    """Replay committed incident IDs across reconnect without polling or release."""
    if type(consumer_checkpoint) is not int or consumer_checkpoint < 0:
        raise ControlError("consumer_checkpoint must be a nonnegative integer")
    if type(connected) is not bool:
        raise ControlError("connected must be boolean")
    accepted = set(accepted_ids)
    if any(not isinstance(value, str) or not value for value in accepted):
        raise ControlError("accepted incident IDs must be nonempty strings")
    by_sequence = {}
    for event in events:
        if not isinstance(event, dict):
            raise ControlError("outbox entries must be objects")
        sequence = event.get("sequence")
        if type(sequence) is not int or sequence < 1:
            raise ControlError("outbox sequence must be a positive integer")
        prior = by_sequence.get(sequence)
        if prior is not None and prior != event:
            raise ControlError("Conflicting outbox entries share a sequence")
        by_sequence[sequence] = event

    ordered = [by_sequence[k] for k in sorted(by_sequence) if k > consumer_checkpoint]
    recoverable = any(e.get("committed") is True and e.get("incident_id") for e in ordered)
    cursor, delivered = consumer_checkpoint, 0
    if connected:
        expected = consumer_checkpoint + 1
        for event in ordered:
            sequence = event["sequence"]
            if sequence > expected or event.get("committed") is not True:
                break
            incident = event.get("incident_id")
            if incident is not None:
                required(incident, "incident_id")
                if incident not in accepted:
                    accepted.add(incident)
                    delivered += 1
            cursor = sequence
            expected = sequence + 1
    return {"recover_incident_from_outbox": recoverable,
            "accepted_alerts_after_reconnect": delivered,
            "accepted_incident_ids": sorted(accepted),
            "consumer_checkpoint": cursor,
            "new_ai_calls_for_polling": 0,
            "unverified_stop_releases": 0}

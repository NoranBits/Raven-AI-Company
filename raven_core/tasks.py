"""Task graph checks, state changes and evidence status, without dispatching.

Follows Organization/contracts/Task-and-Memory.md. Nothing here starts an agent
or persists state.
"""
from __future__ import annotations

from .records import required

MOVES = {
    "PLANNED": {"READY", "BLOCKED", "CANCELLED"},
    "READY": {"RUNNING", "PAUSED", "BLOCKED", "CANCELLED"},
    "RUNNING": {"VERIFYING", "PAUSED", "FAIL", "BLOCKED", "CANCELLED"},
    "VERIFYING": {"PASS", "FAIL", "BLOCKED", "UNTESTED", "CANCELLED"},
    "PAUSED": {"READY", "BLOCKED", "CANCELLED"},
    "BLOCKED": {"READY", "CANCELLED"},
    # A failed task is corrected by a new attempt, not by reopening this one.
    "PASS": set(), "FAIL": set(), "UNTESTED": set(), "CANCELLED": set(),
}
RECONFIRM = ("authority", "device", "budget", "revision")


class TaskError(ValueError):
    """The task graph or the requested state change is not valid."""


def compile_tasks(tasks, *, max_depth):
    """Return a stable dependency order, or refuse the whole graph."""
    known = {}
    for task in tasks:
        if required(task.get("id"), "id") in known:
            raise TaskError("DUPLICATE_TASK")
        known[task["id"]] = task
    links = {i: list(dict.fromkeys(t.get("depends_on", ()))) for i, t in known.items()}
    parents = {i: t.get("parent_id") for i, t in known.items()}
    if any(d not in known for needs in links.values() for d in needs) or any(
            p and p not in known for p in parents.values()):
        raise TaskError("UNKNOWN_REFERENCE")
    for task in known:
        depth, seen, current = 0, {task}, parents[task]
        while current:
            if current in seen:
                raise TaskError("INVALID_DAG")
            seen.add(current)
            depth, current = depth + 1, parents[current]
        if depth > max_depth:
            raise TaskError("STOP_DEPTH")
    order, waiting = [], dict(links)
    while waiting:
        free = [i for i, needs in waiting.items() if all(n in order for n in needs)]
        if not free:
            raise TaskError("INVALID_DAG")
        order += free
        for i in free:
            del waiting[i]
    return order


def ready(tasks, states):
    """Planned tasks whose dependencies all passed."""
    return [t["id"] for t in tasks if states.get(t["id"], "PLANNED") == "PLANNED"
            and all(states.get(d) == "PASS" for d in t.get("depends_on", ()))]


def move(state, target, *, verification=None, reconfirmed=()):
    """Validate one state change; PASS needs independently verified evidence."""
    if target not in MOVES.get(state, ()):
        raise TaskError(f"{state} cannot become {target}")
    if target == "PASS" and (verification or {}).get("status") != "VERIFIED":
        raise TaskError("PASS requires verified evidence")
    if state == "PAUSED" and target == "READY" and set(RECONFIRM) - set(reconfirmed):
        raise TaskError("Resuming requires reconfirmed authority, device, budget and revision")
    return target


def verification(*, revision, dependencies, expected_tests, evidence):
    """Derive a status from test evidence, separate from whether it is running."""
    current = [e for e in evidence if e["revision"] == revision and e["dependencies"] == dependencies]
    outcomes = {}
    for item in current:
        required(item.get("ref"), "evidence ref")
        # One failure outweighs any number of passes for the same test.
        outcomes[item["test_id"]] = outcomes.get(item["test_id"], True) and item["passed"] is True
    passed = sorted(t for t in set(expected_tests) if outcomes.get(t))
    if any(not ok for ok in outcomes.values()):
        status = "FAILED"
    elif expected_tests and len(passed) == len(set(expected_tests)):
        status = "VERIFIED"
    elif passed:
        status = "PARTIAL"
    else:
        status = "STALE" if evidence and not current else "UNTESTED"
    return {"status": status, "verified_test_ids": passed, "evidence_refs": sorted({e["ref"] for e in current})}

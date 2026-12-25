"""Preflight for a new system: consult earlier answers first, then prove afresh.

Implements the RAVEN-Q10 rule from Knowledge-Builder/Question-Trees.md. Earlier
answers narrow the checklist; only evidence observed now, for the current
revision, can make a check pass.
"""
from __future__ import annotations

from importlib.util import find_spec
from pathlib import Path
import re
import shutil
import subprocess

from raven_core.records import required

ROOT = Path(__file__).resolve().parents[1]
QUESTIONS = ROOT / "Knowledge-Builder" / "Question-Trees.md"
FIELDS = ("question_id", "parent_question_id", "revision", "question", "status", "answer",
          "evidence", "next_step")
ROW = re.compile(r"^\| (?:RAVEN-Q|G\d-Q)\d+ \|")


def prior_answers(text):
    """Parse the canonical question tables; a malformed row is an error."""
    rows = []
    for number, line in enumerate(text.splitlines(), 1):
        if ROW.match(line):
            cells = [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", line)[1:-1]]
            if len(cells) != len(FIELDS):
                raise ValueError(f"Question row at line {number} has {len(cells)} cells")
            rows.append({**dict(zip(FIELDS, cells)), "revision": cells[2].strip("`"), "line": number})
    return rows


def preflight(system, *, revision, topics, checks, questions):
    """Return READY only when every check has fresh evidence for `revision`.

    `checks` maps a name to a callable that receives the consulted answers and
    returns {"outcome", "revision", "evidence"}.
    """
    required(system, "system")
    required(revision, "revision")
    if not checks:
        raise ValueError("A preflight without checks cannot prove anything")
    words = [t.lower() for t in topics]
    consulted = [{"question_id": q["question_id"], "status": q["status"], "line": q["line"],
                  "answer_revision": q["revision"], "stale": q["revision"] != revision, "role": "GUIDANCE_ONLY"}
                 for q in questions
                 if any(w in f"{q['question']} {q['answer']}".lower() for w in words)]
    results = []
    for name, check in checks.items():
        try:
            seen = check(consulted)
        except Exception as exc:  # A failing probe is a finding, not a crash.
            seen = {"outcome": "BLOCKED", "revision": revision, "evidence": None,
                    "detail": f"PROBE_ERROR_{type(exc).__name__}"}
        outcome, evidence = seen.get("outcome"), seen.get("evidence")
        cites_prior = any(q["question_id"] in str(evidence) for q in consulted) or "Question-Trees" in str(evidence)
        if outcome == "PASS" and seen.get("revision") != revision:
            outcome, detail = "BLOCKED", "STALE_EVIDENCE"
        elif outcome == "PASS" and (not evidence or cites_prior):
            outcome, detail = "BLOCKED", "NO_INDEPENDENT_EVIDENCE"
        else:
            detail = seen.get("detail")
            outcome = outcome if outcome in {"PASS", "FAIL", "BLOCKED"} else "BLOCKED"
        results.append({"check": name, "outcome": outcome, "evidence": evidence, "detail": detail})
    ready = all(r["outcome"] == "PASS" for r in results)
    return {"system": system, "revision": revision, "consulted_first": consulted,
            "checks": results, "status": "READY" if ready else "BLOCKED"}


def _git(*args, cwd=ROOT):
    done = subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True, timeout=60, check=False)
    return done.returncode, done.stdout.strip()


def pinned_revision(path):
    code, out = _git("ls-tree", "HEAD", path)
    return out.split()[2] if code == 0 and out.startswith("160000 commit ") else None


def atlas_preflight(questions, atlas):
    """Fresh proof for the converter: exact pin, unmodified source, working probe."""
    folder = "References/Pseudo-Atlas"
    pin = pinned_revision(folder)

    def pinned(_):
        code, head = _git("rev-parse", "HEAD", cwd=ROOT / folder)
        good = code == 0 and pin is not None and head == pin
        return {"outcome": "PASS" if good else "FAIL", "revision": pin, "evidence": f"gitlink={pin} checkout={head}"}

    def unmodified(_):
        code, _out = _git("diff", "--quiet", "HEAD", "--", "pseudo_atlas", cwd=ROOT / folder)
        return {"outcome": "PASS" if code == 0 else "FAIL", "revision": pin, "evidence": f"git diff exit code {code}"}

    def converts(_):
        if atlas is None:
            return {"outcome": "BLOCKED", "revision": pin, "evidence": None, "detail": "NOT_CHECKED_OUT"}
        source = "def probe(a):\n    if a:\n        return 1\n    return 2\n"
        packet = atlas[0](source, "probe.py", "preflight", pin)
        function = atlas[1](packet, source)["instructions"][0]["branches"][0]["instructions"][0]
        found = [i["op"] for i in function["branches"][0]["instructions"]]
        return {"outcome": "PASS" if found == ["IF", "RETURN"] else "FAIL", "revision": pin,
                "evidence": f"probe conversion produced {found}"}

    return preflight("pseudo-atlas", revision=pin or "UNKNOWN", topics=("atlas", "new system"), questions=questions,
                     checks={"pin": pinned, "unmodified": unmodified, "conversion_probe": converts})


def memory_preflight(questions):
    """Look for the G2 prerequisites without starting or importing anything."""
    pin = pinned_revision("References/SurrealDB")

    def engine(_):
        found = shutil.which("surreal")
        # Even a found binary is not evidence that it is the required fork.
        return {"outcome": "BLOCKED", "revision": pin, "evidence": f"surreal on PATH: {bool(found)}",
                "detail": "FORK_IDENTITY_UNVERIFIED" if found else "ENGINE_NOT_AVAILABLE"}

    def sdk(_):
        found = find_spec("surrealdb") is not None
        return {"outcome": "BLOCKED", "revision": pin, "evidence": f"surrealdb package present: {found}",
                "detail": "COMPATIBILITY_UNTESTED" if found else "SDK_NOT_INSTALLED"}

    return preflight("surrealdb-memory", revision=pin or "UNKNOWN", topics=("surrealdb", "engine", "sdk", "new system"),
                     questions=questions, checks={"engine": engine, "sdk": sdk})

"""Synthetic, non-sensitive G2 fixtures. Identical inputs always produce identical identities."""
from raven_core.records import Source, build_record

PROJECT = "g2-synthetic"
WORKSPACE = "ws-a"
REVISION = "r1"
SRC_HASH = "a" * 64


def symbol(payload=None, workspace=WORKSPACE, revision=REVISION):
    return build_record(
        project=PROJECT, workspace=workspace, kind="SYMBOL", anchor="check",
        revision=revision, adapter="synthetic", extractor_version="1",
        payload=payload or {"returns": True}, status="OBSERVED",
        source=Source("source/logic.py", SRC_HASH, "check", 3, 5)).to_json()


def procedure(source_sha: str = "b" * 64):
    """Pinned maintenance procedure: an exact source reference plus verified evidence."""
    return build_record(
        project=PROJECT, workspace=WORKSPACE, kind="PROCEDURE", anchor="maintain-g2",
        revision=REVISION, adapter="synthetic", extractor_version="1",
        payload={"steps": ["replay bootstrap", "drain queue"]}, status="VERIFIED",
        evidence=["procedure-evidence-1"],
        source=Source("Architecture/Implementation-Runbook.md", source_sha)).to_json()


def anchored(anchor: str, payload=None, workspace=WORKSPACE, revision=REVISION):
    """Distinct logical identity per anchor, for batch fixtures."""
    return build_record(
        project=PROJECT, workspace=workspace, kind="SYMBOL", anchor=anchor,
        revision=revision, adapter="synthetic", extractor_version="1",
        payload=payload or {"name": anchor}, status="OBSERVED",
        source=Source(f"source/{anchor}.py", SRC_HASH, anchor, 1, 2)).to_json()


def lesson(evidence=("probe-evidence-1",), workspace=WORKSPACE, revision=REVISION, relations=()):
    return build_record(
        project=PROJECT, workspace=workspace, kind="LESSON", anchor="lesson-1",
        revision=revision, adapter="synthetic", extractor_version="1",
        payload={"text": "synthetic lesson"}, status="VERIFIED", evidence=list(evidence),
        relations=list(relations)).to_json()

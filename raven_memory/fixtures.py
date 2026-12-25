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


def lesson(evidence=("probe-evidence-1",), workspace=WORKSPACE, revision=REVISION, relations=()):
    return build_record(
        project=PROJECT, workspace=workspace, kind="LESSON", anchor="lesson-1",
        revision=revision, adapter="synthetic", extractor_version="1",
        payload={"text": "synthetic lesson"}, status="VERIFIED", evidence=list(evidence),
        relations=list(relations)).to_json()

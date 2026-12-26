"""Frozen, non-sensitive G3 fixture records derived from tests/fixtures/g3-retrieval."""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path

from raven_core.records import Source, build_record, logical_id_for

ROOT = Path(__file__).resolve().parent / "fixtures" / "g3-retrieval"
MANIFEST = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
PROJECT = MANIFEST["project_id"]
WORKSPACE = MANIFEST["workspace"]
REVISION = MANIFEST["revision"]


def read_source(path: str) -> tuple[bytes, str]:
    raw = (ROOT / Path(*path.split("/"))).read_bytes()
    expected = MANIFEST["files"][path]
    actual = sha256(raw).hexdigest()
    if actual != expected:
        raise ValueError(f"G3 fixture changed: {path}")
    return raw, actual


def build_packets(*, workspace: str = WORKSPACE) -> tuple[list[dict], dict[str, str]]:
    records: list[dict] = []
    ids: dict[str, str] = {}

    def add(name: str, kind: str, anchor: str, path: str | None, payload: dict,
            parent_id: str | None = None, source: Source | None = None, relations=()):
        packet = build_record(
            project=PROJECT, workspace=workspace, kind=kind, anchor=anchor, revision=REVISION,
            adapter="g3-frozen-synthetic-fixture", extractor_version="1", payload=payload,
            status="OBSERVED", source=source, parent_id=parent_id, relations=relations,
        ).to_json()
        records.append(packet)
        ids[name] = packet["logical_id"]
        return packet

    src_folder = add("src_folder", "FOLDER", "src", None, {"text": "Synthetic source folder"})
    docs_folder = add("docs_folder", "FOLDER", "docs", None, {"text": "Synthetic documentation folder"})
    data_folder = add("data_folder", "FOLDER", "config", None, {"text": "Synthetic data folder"})

    py_bytes, py_hash = read_source("src/pricing.py")
    py_text = py_bytes.decode("utf-8")
    pricing_file = add(
        "pricing_file", "FILE", "src/pricing.py", "src/pricing.py",
        {"text": py_text, "summary": "Synthetic pricing and tax function"},
        src_folder["logical_id"], Source("src/pricing.py", py_hash, start_line=1, end_line=9),
    )

    md_bytes, md_hash = read_source("docs/billing.md")
    md_text = md_bytes.decode("utf-8")
    guide_file = add(
        "guide_file", "FILE", "docs/billing.md", "docs/billing.md",
        {"text": md_text, "summary": "Synthetic billing guide"},
        docs_folder["logical_id"], Source("docs/billing.md", md_hash, start_line=1, end_line=4),
    )
    guide = build_record(
        project=PROJECT, workspace=workspace, kind="DOCUMENTATION", anchor="billing-guide",
        revision=REVISION, adapter="g3-frozen-synthetic-fixture", extractor_version="1",
        payload={"text": md_text, "paraphrase": "Discounts precede tax."}, status="OBSERVED",
        source=Source("docs/billing.md", md_hash, start_line=1, end_line=4),
        parent_id=guide_file["logical_id"],
    ).to_json()
    records.append(guide)
    ids["guide"] = guide["logical_id"]

    procedure = build_record(
        project=PROJECT, workspace=workspace, kind="PROCEDURE", anchor="tax-audit",
        revision=REVISION, adapter="g3-frozen-synthetic-fixture", extractor_version="1",
        payload={"text": "Reconcile the approved rate before each run."}, status="OBSERVED",
        source=Source("docs/billing.md", md_hash, start_line=3, end_line=3),
        parent_id=guide_file["logical_id"],
    ).to_json()
    records.append(procedure)
    ids["procedure"] = procedure["logical_id"]
    ids["procedure_version"] = procedure["version_id"]

    settings_bytes, settings_hash = read_source("settings.json")
    settings_text = settings_bytes.decode("utf-8")
    settings_file = add(
        "settings_file", "FILE", "settings.json", "settings.json",
        {"text": settings_text, "summary": "Synthetic pricing configuration"},
        data_folder["logical_id"], Source("settings.json", settings_hash, start_line=1, end_line=4),
    )
    settings = add(
        "settings_data", "DATA", "tax_rate", "settings.json",
        {"text": "tax_rate 0.10; default_discount 0.05", "keys": ["tax_rate", "default_discount"]},
        settings_file["logical_id"], Source("settings.json", settings_hash, "tax_rate", 2, 3),
    )

    code = add(
        "discount_symbol", "SYMBOL", "calculate_discount", "src/pricing.py",
        {"text": "Apply discount before tax. Mauve coupon threshold is synthetic test content.",
         "purpose": "Compute discounted subtotal then tax.",
         "pseudocode": [["op", "Apply discount before tax"]]},
        pricing_file["logical_id"],
        Source("src/pricing.py", py_hash, "calculate_discount", 7, 9),
        [{"type": "DOCUMENTS", "target_logical_id": procedure["logical_id"], "status": "OBSERVED"}],
    )
    ids["discount_version"] = code["version_id"]
    ids["guide_version"] = guide["version_id"]
    ids["settings_version"] = settings["version_id"]
    return records, ids


def fixture_revision() -> str:
    """Manifest revision is frozen and all material hashes are verified before packet generation."""
    for path in MANIFEST["files"]:
        read_source(path)
    return REVISION

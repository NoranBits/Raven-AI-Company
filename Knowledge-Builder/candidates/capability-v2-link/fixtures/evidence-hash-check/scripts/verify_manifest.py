"""Read-only SHA-256 checker for a small JSON evidence manifest."""
import hashlib
import json
from pathlib import Path
import sys


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify(manifest_path):
    manifest_path = Path(manifest_path).resolve()
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    root = manifest_path.parent.resolve()
    results = []
    for row in data.get("pairs", []):
        result = {"source": row.get("source"), "copy": row.get("copy"), "ok": False}
        paths = []
        for key in ("source", "copy"):
            path = (root / row.get(key, "")).resolve()
            if root not in path.parents or not path.is_file():
                result["error"] = "missing_or_out_of_scope"
                break
            paths.append(path)
        if len(paths) == 2:
            a, b = map(sha256, paths)
            result.update(source_sha256=a, copy_sha256=b,
                          ok=a == b == row.get("sha256"))
            if not result["ok"]:
                result["error"] = "hash_mismatch"
        results.append(result)
    return {"valid": bool(results) and all(row["ok"] for row in results), "pairs": results}


if __name__ == "__main__":
    print(json.dumps(verify(sys.argv[1]), sort_keys=True))

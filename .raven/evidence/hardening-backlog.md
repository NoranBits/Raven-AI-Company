# Chronological hardening backlog

## 2026-12-27 — G4 bounded C++ semantic export

- **Verified:** two frozen reconstruction fixtures matched exact raw stdout bytes and exit status; exporter binds the supplied bytes by SHA256 and rejects missing/mismatched hashes or invalid/unavailable spans.
- **Open:** an in-range but wrong/swapped source-map span, or malformed Atlas structure with matching source bytes, can still evade the current guard. General C++ semantic fidelity is not established.
- **Next:** independently validate node-to-span correspondence and malformed Atlas structures without broadening the supported language subset.

## 2026-12-27 — G5 accepted usage projection

- **Verified locally:** accepted-ID overlap filtering, duplicate/scope rejection, separate account/unit totals, bounded Copilot rate selection, and fail-closed cross-model pooled-cost provenance.
- **Open:** the two live persistence/reopen tests were skipped in the bounded offline suites. No new isolated DB run was performed for these G5 changes. Provider billing and actual host budget enforcement remain unverified; estimates are advisory.
- **Next:** owner-approved isolated persistence/reopen acceptance, then separately verified billing reconciliation and host-side enforcement.

## 2026-12-27 — G6 local integrated acceptance

- **Verified locally:** one deterministic fixture flow joins project scope/discovery, pinned Atlas ingestion, verified local artifacts, bootstrap import through a test-only in-memory G2 port, G3 `DurableRetriever` citations checked against local bytes, the G5 estimate projection, and a synthetic outcome/continuation record. A missing-evidence query is blocked and recorded as `UNKNOWN`.
- **Open:** the G2 port is an in-memory test double; the outcome is synthetic; cost input is unreported synthetic usage. This does not establish durable write/reopen, real source-to-durable-memory integration in this G6 run, authenticated authority, dispatch, actual costs, restart/resume, or incremental invalidation. Existing G2/G3 live evidence remains historical and was not rerun.
- **Next:** a separately approved isolated durable G2/G3 acceptance with live source bytes and restart/readback, then owner-authorized host permission/enforcement. Keep G7 and external host attachment separate.

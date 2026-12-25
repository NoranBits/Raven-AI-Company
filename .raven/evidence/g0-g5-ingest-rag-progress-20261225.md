# Raven G0/G1/G3/G4/G5 progress and evidence

## Scope and revision

- Experimental branch: `noranbits-exp/telemetry-bootstrap`
- Tested implementation revision: `82506f745cae78c3634796c183853a0bb4722b7d`
- Prior implementation checkpoint: `fcf0167ea12d29a1cf7ee79392475acf0468487d`
- No new download, install, build, service, credential, agent, or third-party
  execution occurred in this checkpoint.
- One bounded real G0 usage run was closed. Later work is not included in that
  run's measured amounts.

## G0 — local usage event-log collection

`raven_telemetry.lifecycle` read only the current session's supplied local
Copilot `events.jsonl` and stored normalized metadata in
`runs/g0-real-1/bootstrap.jsonl`.

- Baseline: 168 usage records; start snapshot plus checkpoint reconciliation.
- Finish: 39 new `session.usage_record` calls, three separate compaction usage
  records, 52 deduplicated journal events, zero duplicate, malformed, or
  other-session records.
- Model: `claude-opus-5.6` for the newly observed call and compaction groups.
- Calls: 5,587,122 input, 100,699 output, 5,292,320 cache-read,
  294,718 cache-write tokens; 454,637,000,000 provider-reported nano-AIU.
- Compactions: three records, 58,486,340,000 nano-AIU, kept separate from call
  usage and the call-vs-session-delta comparison.
- Sum of calls equals the session-cost baseline delta exactly:
  454,637,000,000 nano-AIU (`MATCH`). The two distinct measured categories total
  513,123,340,000 nano-AIU for this bounded run; snapshots are not added again.
- Earlier checkpoint comparisons were `MATCH_NO_COMPACTION_YET`; finish had
  no newer checkpoint, so final checkpoint reconciliation is
  `UNKNOWN_NO_NEW_CHECKPOINT`.
- Attribution is session-only (`without-skydive`), not per child task or
  `FIX`/`DEVELOP` work class. No X-token ceiling was provided; there is no
  under-X claim, and post-finish activity is not in this run.
- `ccusage` is not installed and no real export was available. Its importer
  remains synthetic-fixture-only. Computer Use could not bind the Copilot app
  because the native safety policy blocked that app; no UI usage value was
  copied or inferred.
- The script-free static report at `runs/pmb-1/report.html` opened in the
  in-app browser; displayed usage, checkpoint, coverage and retrieval values
  matched their JSON sources.

This proves one bounded local event-log collection/reconciliation, not an
always-on host subscription, complete account billing meter, or per-task
budget service. `.raven/bootstrap.json` records that distinction and leaves
adaptive learning NOT_STARTED.

## G1 — canonical source records

The local ingest emits scoped canonical records with source content hashes,
line spans, parent/file hierarchy and explicit import-link certainty. The
record identity/evidence tests remain isolated; host permission enforcement
and durable idempotency are not proven by this work.

## G3/G4 — actual source acquisition and retrieval (local rebuildable artifacts)

The pinned PMB snapshot (`0254fa12b6c0918649743cebd7d1e629bcdf86f9`) was
inventoried and ingested under `runs/pmb-1`; a second ingest was deterministic.
The evaluation questions and expected paths were fixed before the first
ingest. Root totals: 532 inventory entries (531 tracked files plus `.git`);
472 converted, 49 partial, eight metadata-only, three excluded; 5,156 records
and 42,838 pseudocode instructions. Coverage and direct omitted/partial reasons
are recorded for each folder in `coverage.json`.

The fused retrieval result over 12 answerable questions was hit@8 10/12,
hit@1 5/12, MRR 0.5174. All six unanswerable questions returned UNKNOWN. One
answerable circuit-breaker question returned UNKNOWN even though the expected
file was rank 6. The redaction source was withheld due to suspected secret
content; the backup guide did not reach fused top 8. `EVIDENCE_FOUND` does not
mean an answer was correct. Hash-TF-IDF vectors are `NON_SEMANTIC`, not semantic
embeddings. Local artifacts remain
`LOCAL_REBUILDABLE_ARTIFACT_NOT_DURABLE_MEMORY`; loading them is not G2 proof.

Raven itself was previously ingested (`runs/raven-1`): 135 converted, 26
partial, seven metadata-only, two files and ten folders excluded; 11,797 files
beneath excluded folders counted. Its sampled gate and symbol queries returned
source-linked results. These are isolated content/retrieval observations, not
an integrated runtime pass or a new external project activation.

## G2 — durable memory is BLOCKED

`tests/test_records.py` now has a reusable port contract suite. Its in-memory
double tests expected-version head advancement, stale and concurrent write
conflicts, same-content replay, request-ID/content conflicts, readback and
injected outbox failure. It is explicitly not a database and cannot pass G2.
All selected-engine tests remain skipped/BLOCKED.

The required engine remains NoranBits/surrealdb commit
`1b73f91bc12f462ba6eb9cd792d3e8f3336fb619`; the `surreal` binary, Python
`surrealdb` package, `rustc`, Cargo, MSVC `cl`, and `vcpkg` were unavailable in
the current tool path. No fork build, package acquisition, service, database
creation, write/reopen, real CAS, rollback, or concurrency proof occurred.
Pinned-fork/SDK compatibility and BSL applicability remain UNKNOWN/review
required. See the existing `.raven/evidence/g2-prerequisite-plan-fb5f2712-20261225.md`.

## G5 — deterministic helpers, not a live control plane

`raven_core/budget.py` is a pure event reducer for hierarchical caps, holds,
actual usage, idempotency, sequence conflicts, unknown holds, overrun incidents,
nested settlement, read totals, rate guard and comparable-sample estimator.
`raven_core/tasks.py` checks dependency DAGs, depth, task transitions, paused
resume requirements and revision/dependency-matched verification evidence.
Fixtures are loaded from `Architecture/Regression-Fixtures.json`; edge cases
cover overrun, rollback and identity conflicts.

These helpers do not persist, authorize, dispatch or control a real host.
Sample medians are synthetic contract tests, not learned policy. By owner
direction, both adaptive learning and operational counting/calibration remain
NOT_STARTED until G0 usage integration and G2 durable memory/reopen are
verified.

## Success matrix and measurement boundary

Use the existing provider-neutral check matrices in
`Architecture/Quality-Guide.md` and the matching fixture catalog, with
PASS/FAIL/BLOCKED/UNKNOWN and revision-bound evidence per check. Keep task
success separate from usage/cost; do not introduce a universal blended score
or vendor/model-specific success rule. After G0/G2 pass, record actual model,
task, exact resource/unit and a goal-derived work class (including the requested
FIX/DEVELOP distinction, not a closed enum). Require an owner-set X-token
limit before enforcing or claiming an under-X result; missing correlation or
credit data stays UNKNOWN.

Full test suite at the implementation revision: 89 tests passed, seven skipped.
The skips include actual-engine behavior that cannot run before G2 approval.

## Remaining gates and resumption

- G0 usage: one real session-log path verified; live subscription, post-finish
  collection, UI comparison and per-task/work-class attribution remain
  UNVERIFIED.
- G2: BLOCKED on explicit dependency/toolchain access and license review.
- G3: local source-backed retrieval is measured; database retrieval waits on G2.
- G4: Python/Markdown/data/text paths have coverage; unsupported formats,
  structural fidelity gaps and documentation acquisition remain PARTIAL or
  unverified.
- G5: pure reducer/task checks tested; authority, persistent ledger, leases and
  dispatch remain unimplemented/unverified.
- G6: BLOCKED until G2 and remaining integration prerequisites pass.
- G7: no target project/root scope has been approved.

Independent local work can continue on deterministic format coverage and the
existing acceptance matrices without installing software. Durable reopen,
database retrieval, measured under-X dispatch, adaptive learning and full G6
cannot resume until their prerequisites are approved and demonstrated.

# G5 accepted usage cost projection

## Scope and evidence

This checkpoint copies the five parked G5 files into the isolated PR #6 worktree and adds a focused correction/test for usage packet scope validation and provider-account/unit aggregation. It does not alter the original checkout.

The accepted-usage projection now excludes unaccepted records before overlap analysis, so an unaccepted same-turn row cannot suppress an accepted estimate. Copilot tier selection uses the supplied rate snapshot token bounds. A unique matching tier is estimated; missing or ambiguous bounds return `UNKNOWN`. Existing aggregate keys remain, while `cost_by_account_unit` keeps provider accounts and cost units separate. The legacy `cost_nano_aiu` aggregate is available only for one known provider account and one `nano_aiu` unit; mixed or unknown dimensions remain unknown.

Packet creation preserves exact duplicate replay idempotency, rejects conflicting duplicate record IDs, and refuses project/run/revision scope mismatches. Budget estimates remain local projections and do not represent provider billing, host enforcement, or a reservation/ledger.

## Test result

Command, using the existing Python 3.11.18 environment:

```text
python -m unittest tests.test_usage_memory tests.test_usage tests.test_budget_estimate_projection tests.test_rate_estimator -v
```

Result: **49 tests run, 47 passed, 2 skipped**. Both skips are the existing live persistence/reopen cases; they require a loopback SurrealDB server and SDK environment and were not activated. Therefore live persisted/reopen compatibility is not verified by this checkpoint.

The focused checks cover exact duplicate replay, conflicting duplicate rejection, invalid project/run/revision scope, account/unit separation, accepted-only overlap math, supplied tier bounds including a boundary, and missing/overlapping tier snapshots returning `UNKNOWN`.

## Cross-model accepted-cost pooling follow-up

`cost_per_accepted` now pools model/provider groups only when their combined provenance contains exactly one known provider account and exactly the `nano_aiu` unit. Cross-account, missing-account, and mixed-unit inputs return `UNKNOWN`; rows from different models under the same known account and unit still combine.

Focused command: `python -m unittest tests.test_usage_memory -v` using the same existing environment. Result: **18 run, 16 passed, 2 skipped**. The two skips are the same live persistence/reopen cases above; no database was started.

## Provider and numeric integrity follow-up

The aggregate now carries provider identity with each provider/model result. `cost_per_accepted` requires exactly one known provider, known account reference, and `nano_aiu` unit across all contributing groups, so equal account-ref strings from different providers cannot pool. Same-provider/account rows across models still pool. Missing or invalid provider/account dimensions and mixed accounts/units return `UNKNOWN`.

Cost aggregation accepts only nonnegative finite integers or floats, excluding booleans. Invalid, missing, negative, nonfinite, and nonnumeric values contribute to `unknown_count`; they are not coerced or discarded. Valid known sums remain visible alongside unknown counts, and aggregation does not mutate the source records. Token arithmetic is unchanged. Zero remains a known cost. Budget and rate projections continue to keep measured actuals separate from estimates.

One bounded command using the existing Python 3.11.18 environment:

```text
python -m unittest tests.test_usage_memory tests.test_budget_estimate_projection tests.test_rate_estimator -v
```

Result: **39 run, 37 passed, 2 skipped**. The two skips are the existing live persistence/reopen tests requiring a loopback SurrealDB environment. The run covered provider-ref collisions, same-provider/account cross-model pooling, missing/invalid provider and account scope, mixed account/unit refusal, valid zero, invalid numeric cost values (`bool`, negative, NaN, infinity and string), preservation of raw records, plus the existing accepted-only overlap and rate-boundary projections. No live database, provider, billing or host enforcement was exercised; usage and actual billing remain `UNKNOWN` where no provider-reported native value is present.

## Parked-file fingerprints

The original checkout's five uncommitted G5 file blobs were recorded before copying and are unchanged by this work:

| File | Parked blob |
| --- | --- |
| `raven_memory/usage.py` | `5aea682cb4786c12348b05d7f2fa6fe52d9a0ed8` |
| `raven_telemetry/budget_estimate.py` | `56e6f6b55e2fc29d86ecdaad558ffc767ba46e99` |
| `raven_telemetry/rates.py` | `6cd8e47a99121ab5df1d7a79f83f4a581ec47590` |
| `tests/test_budget_estimate_projection.py` | `e872e893d73e35339d47549b77fda5d640e188ae` |
| `tests/test_rate_estimator.py` | `62a389ebc0cebbf88833b8b6f89230ef7d8b1214` |

## Limits

No live database, provider, dispatch, or spending was used. Exact live persistence/reopen behavior, actual provider billing, and host-side budget enforcement remain open. G4 remains partial; see `g4-cpp-semantic-blind-check.md` for its deferred in-range wrong/swapped source-map and malformed-Atlas structural integrity case.

# G5-U4 context-window observability

Status: `DONE_LOCAL_FOCUSED` — deterministic local summary function and fixture tests only. No live provider/service, network, download, host activation, push or merge.

## Contract and behavior

`raven_telemetry.context.summarize_context_observations` accepts same-scope, stable-record-ID per-request usage observations carrying `host_event.context_observation.input` and `.limit`. Each has a nonnegative integer value, explicit unit and semantic metric. Input and limit metrics/units must match; limits must be positive. The observed attributes must include provider, exact model, speed/mode and reasoning effort. The function refuses cumulative session snapshots and never derives request samples from aggregate totals.

Exact duplicate record replay is counted once; conflicting data under the same record ID returns `UNKNOWN`. Missing or mixed scope, context input/limit, incompatible metrics or missing model/mode attributes also returns `UNKNOWN`. The result includes deterministic identity, peak input, maximum per-request input/limit fraction, observed model/speed/effort combinations, and explicitly observed Copilot GPT-6 Luna pricing tiers. It reuses the rate module's 272,000-token boundary: exactly 272,000 is Standard and strictly greater is Long. Rate-tier input is computed only from each request's explicit typed token basis; it is separate from the context-limit utilization metric.

Only explicit `context_boundary` events marked `compaction` or `reset` are reported as such. A decrease between two request input values does not imply either event. No estimator is added for client limits, and no context size is inferred from an API model-capacity page.

## Read-only historical observations

Dot separately observed a Codex GPT-6 Luna window with input 6,230,407 inclusive of 6,057,764 cached (172,643 uncached), output 44,365 including a 26,492 reasoning subset. The reported effective native window was 258,400, with peak 226,202/258,400 = 87.539%; Standard-rate estimate 2.500611 OpenAI credits; actual withdrawal `UNKNOWN`.

Copilot's `maxPromptTokens=872,000` and peak input 516,285 were also read-only observations, but those two fields have different metric bases. This work preserves them separately and does not infer a 59% utilization fraction. Neither historical window was converted into synthetic per-request input rows or passed through the function.

## Verification

Command (existing CPython 3.11.18):

```text
python -m unittest tests.test_context_observability tests.test_rate_estimator tests.test_usage tests.test_usage_memory tests.test_usage_budget -v
```

Final result: **45 run, 43 passed, 2 skipped** in 0.163 seconds. The skips are existing G2 live-persistence tests requiring a loopback service; no service was started. Tests cover strict threshold boundary, replay deduplication and conflict, metric/scope/limit/attribute failure, explicit compaction/reset, ordinary input decrease, and Codex context reporting without Copilot rate tiers. Existing rate, normalization, U2 overlap and budget regressions also passed. `git diff --check` passed.

The first checks exposed only two test-fixture expectation errors (fraction arithmetic and input-order tier IDs); corrected expectations passed on the final run. No production defect was demonstrated. Provider/model usage and allowance delta for this deterministic task: `UNKNOWN`.

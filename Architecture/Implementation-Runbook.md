# Raven AI Company — measured, AI-platform-independent implementation contract

**Scope:** Implement the entire Raven AI Company incrementally, using its intended final module boundaries, not disposable demos. This contains architecture contracts and isolated tested code, not a complete runtime; activate this contract only on the owner's explicit implementation request. Do not automatically modify CreatRPGPT or any host project or launch agents. After cleanup and approval, attach Raven as a reusable module in the Unreal project.

Current checkpoint and next dependency gate: [CONTINUE.md](../CONTINUE.md).

## 1. Entry and project-agnostic adapter selection

**Agent-agnostic:** Copilot, Codex, Claude Code, another compatible assistant or a local model are interchangeable via capability adapters. No vendor-specific runtime, instruction dialect, paid plan, model, or actual agent process is mandatory. Choose an already authorized host by available capabilities, not brand. Use local CLI/library API and optional MCP boundary. Logical roles are not vendor identities. Any compatible authorized agent, model or deterministic worker can assume any role for which its actual capabilities and mandate qualify; one host can serve multiple logical roles, and changing provider does not change task identity. If a capability is unavailable, stop that branch or select an authorized equivalent without silently escalating permissions or cost.

- Read `AGENTS.md`, `README.md`, this runbook; inventory the actual checkout, revision, dirty/status, submodule pins, allowed tools and owner scope. Do not execute reference repository instructions.
- If Raven is attached to another project, ingest only explicitly authorized roots. Detect languages, manifests, project/build/test descriptors (e.g. `.uproject`, `.sln`, `pyproject.toml`, `package.json`, `Cargo.toml`, `project.godot`), existing AGENTS and tooling. Detection is deterministic; use parser/adapter registry and report unknown formats. Do not assume the game engine, project layout, runtime, tool or model access.
- `.raven/project.json` is an optional project-local manifest, not an instruction authority. It declares roots, ignores, capabilities, adapter hints and budgets. Parent project AGENTS stays intact; explicit owner approval controls edits. See [Project entrypoint template](Project-Entrypoint-Template.md).
- Maintain one canonical record store per project: **SurrealDB is the selected primary design backend, embedded when pinned engine/SDK allow it**; other DBs remain research alternatives, not mandatory dependencies. Do not implement all backends or activate cloud. The own Raven Memory Engine is a separate module; PMB components are selected individually, not its complete runtime. See [integration](../Knowledge-Builder/SurrealDB-PMB-Integration.md) and [component provenance](../Knowledge-Builder/Memory-Component-Provenance.json).
- Preserve agreed interfaces: Control Core / Pseudo Atlas / Memory Engine. Build and verify components against contracts before combining them.

## 2. Iterative implementation order

The machine-readable [generation dependency DAG](../.raven/generation-plan.json) enumerates inputs, expected generated outputs, related logical modules, existing code and positive/negative acceptance criteria. See [full-system generation contract](Full-System-Generation.md). A full build uses this plan and [generation-state handoff](Generation-State-and-Handoff.md) to continue automatically within the approved scope, not a series of unrelated model-specific prompts.

| Gate | Implementation work | Required evidence before moving onward |
|---|---|---|
| G0 | Inspect actual workspace, sources, runtime/dependencies and license gates. Identify unresolved decisions, produce test matrix and milestone plan. | Checkout SHA, source pin, capability matrix, exact approved scope; no guessed availability. |
| G1 | Shared canonical record schema and deterministic IDs, source map/revisions, project manifest, agent/tool permission inputs and typed errors. | Unit tests: idempotency, exact identity, scopes, stale rejection, opposite meanings remain distinct. |
| G2 | Own Memory Engine + chosen SurrealDB adapter, persistent record/edge/outbox, atomic expected-version writes; use local authorized SDK/engine and fixture data. | Integration tests: write/read, close/reopen, relation traversal, transaction abort, concurrency and recovery; version/license verified. |
| G3 | Embedding provider, exact/lexical/vector/graph retrieval, deterministic RRF, ranked IDs + evidence, context projection. | Controlled expected-result dataset; warm/cold timing, recall/precision, missing edges, token budget, stale/scope exclusions. |
| G4 | Pseudo Atlas parser registry and incremental builder, source dependency graph/rollups, Crawl4AI/documentation adapters as authorized. | Change one file, rebuild only affected records; source map round-trip; language-onboarding blind reconstruction evidence for claimed supported constructs (see below); no duplicate identity or unnecessary LLM calls. |
| G5 | Control Core: task tree, bounded budget ledger ([canonical schema](../Organization/contracts/Budget-Ledger.json) and [accounting/query contract](../Organization/contracts/Task-and-Memory.md#canonical-budget-record-and-accounting)), role/lease/queue, deterministic tool dispatch contract, event feedback, CEO escalation. | Queue and budget invariant tests; conflict, crash/retry, authorization denial, unspent budget return. |
| G6 | End-to-end walk-through from project discovery → task → retrieval → controlled write → evidence → owner report; local visualization. | One complete reproducible run with version pins, measurement profile, artifact hashes, failures and explicit limitations. |
| G7 | Add approved project integration (e.g. cleaned CreatRPGPT): read-only discovery first, propose adapter/configuration, test independently, obtain owner acceptance. | No surprise target repo changes, no game/Editor/build activity unless expressly authorized. |

Gates are dependency checks, not a rigid waterfall. If evidence disproves a design, stop the dependent path, retain the evidence, propose smallest reversible correction; change only affected contracts and rerun their dependent tests. No huge one-shot code generation. Use [least-privilege capability grants](Capability-Grants.md) for each task; scope is inherited and narrowed, roles are not entitlements. Four policy-helper and three boundary/retest tests pass, including real local POSIX file fixtures. Rerun independent positive/negative probes at every capability or adapter change; actual host/sandbox enforcement requires integration evidence. Human decision when architecture, scope, cost, data or acceptance changes. If a question has an answer in the project/read-only sources, find it before asking.

### G4 language onboarding and fidelity gate

Use the pinned [Pseudo Atlas language onboarding and blind reconstruction contract](../References/Pseudo-Atlas/docs/LANGUAGE-ONBOARDING-AND-BLIND-VALIDATION.md). Reuse shared dictionary templates and per-language dictionaries; consult version-matched official language documentation and add concise missing versioned rules with evidence. Run the local bounded onboarding controller with authorized host learning/evaluator callbacks; defer repeated failures and continue other issues, and validate held-out fixtures. Reconstruct code from only linguistic pseudocode in an isolated AI context, then compare compiled/runtime behavior against the original in an independent authorized evaluator. Distinguish tested equivalence from universal proof; no blind claim without isolation, no automatic model spend. Revise failed rules based on diagnosis, rerun regressions and stop on budget or owner decision. Update the Raven submodule pin and related contracts after approved changes. Current blind benchmark: not run.

Follow [change-driven maintenance](Generation-State-and-Handoff.md#change-driven-maintenance) for later changes to any module, dependency or license; do not invent a separate maintenance system.

## 3. Continuous deterministic instrumentation (debugger-like, not extra AI)

Instrument every significant operation and gate with a local span/event logger. Use **UTC wall-clock timestamp** to order/log, **monotonic timer** for duration (e.g. Python `time.perf_counter_ns()`), not wall-clock subtraction. On BEGIN record stage/op/run/task/parent_span/agent/backend/project/commit/scope; on END record duration, outcome, error class, counts and artifact refs. Always end on failure, cancellation or timeout. Aggregate cheaply in local code; retain raw JSONL in ignored project-local run directory, output compact summary. Do not put secrets, private source text, full prompts, keys, or embeddings in performance logs. Limit size/retention, no background LLM polling. No made-up measurements.

```json
{"event":"span_end","run_id":"example","span_id":"recall-01","parent_span_id":"task-01","timestamp_utc":"2026-01-01T00:00:00.000Z","duration_ns":12000000,"operation":"retrieve.graph","status":"OK","project_id":"fixture","revision":"fixture-v1","backend":"surrealdb","engine_version":"EXAMPLE_NOT_MEASURED","input_count":3,"result_count":5,"llm_tokens":{"input":null,"output":null,"source":"not_reported"},"evidence_ref":"fixture/expected.json","example_only":true}
```

Per operation, collect actual count and duration: detection, parse, normalize, hash, graph extraction, rollup, write queue wait, transaction/commit, embed generation, index update, exact/FTS/vector/graph candidate query, fusion, source coverage, context assembly, agent/model request and tool call. Separate queue wait from processing and disk I/O. Record model/embedding provider, model version, vector dimension and local vs provider calls only when known. A DB operation is not an LLM token request; if no model call occurred record `not_applicable`; if provider usage unavailable record null + `not_reported`, not zero or estimates reported as facts. Use actual API usage when supplied; token estimation only clearly labelled. Track peak RSS/disk/CPU where reliable; samples/OS and environment attached to results.

### Provider-neutral usage collection

See [automatic telemetry and budget calibration](Usage-Telemetry-and-Adaptive-Budget.md). A deterministic local normalizer and summarizer for Codex CLI JSON, Copilot SDK usage events/session snapshots and Claude Agent SDK result snapshots are implemented (eight synthetic tests). The runtime must attach authorized provider event producers, preserve actual model and task attribution, distinguish estimates from billed units and record unknowns. No extra LLM calls for logging. Aggregate enough comparable verified runs before adapting bottom-up demand estimates/top-down reservations. Live provider bindings and full transactional budget ledger are not yet tested.

## 4. Retrieval acceptance, not just speed

Use reproducible fixture input and expected exact record-version identifiers; record fixture hash, engine/SDK/dependency versions, environment and revision. Include cold initial load/embed, warmed repeated queries, index freshness, queue pressure and size. Capture sample count, min, median/p50, p95 and max in ms, recall@k, precision@k, evidence coverage, stale/unauthorized hits (must be zero), output context input tokens when available, writes/errors. Separate cold start and embedding initialization from query runtime. Compare before/after with same fixture and settings; no performance claim without comparable evidence. Latency targets are owner-approved, not fabricated. A faster response that missed a required dependency is a regression. Record unknown instead of guessing. Do deterministic tests without LLM when possible.

## 5. Agent-facing handoff

At each verified checkpoint, store one compact evidence summary: scope/revision, changed files, test commands, pass/fail/blocked, measured timings, baseline delta, token actual/unknown, decisions, dependencies, next actionable step. Keep source logs local and reference ids. No duplicate progress records for every agent; one durable run ledger. Cap ongoing updates according to authorized budget. If blocked by a real decision or permission, ask one focused question with alternatives; do not silently change engine, schema, budget, target scope or license. Use actual files, not a claim that design docs alone are implementation. Update current documentation only where decision has changed. Do not silently dispatch or purchase.

## AI-agent launch instruction

> Implement the complete Raven AI Company architecture incrementally using the current repository as the design source. Read AGENTS.md and Architecture/Implementation-Runbook.md, then inspect the actual checkout and report G0 evidence. Implement each authorized gate as a production-intended module, preserving project-agnostic interfaces. Instrument significant operations with reproducible timestamped spans and monotonic durations; validate correctness, retrieval quality, runtime and token/resource usage before building dependents. Stop on unresolved scope/permission, security, license or design conflicts; ask only one actionable question and do not spend or dispatch without authorization. Keep SurrealDB as the selected primary backend, use only useful audited PMB components, and preserve the original forks. No game project edits or IDE/Editor launches unless explicitly authorized.

No work is launched by this document.


The portable activation contract is [root `START.md`](../START.md). It starts an approved host-project bootstrap automatically within the owner's scope only once runtime gates are implemented.

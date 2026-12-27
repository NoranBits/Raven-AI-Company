# Atlas deterministic UNKNOWN registry checkpoint

- Baseline: `5660e1f32451b8f5fc0fcf08d02a2109d7f91ebe`, branch `codex/g4-cpp-helloworld-blind`, existing draft PR #6.
- Pseudo Atlas pin: `7f4dd29730a9a06b094765748c401f114e9e806a`.
- Scope: local Python and C++ source exporters only. The collector reads exact selected bytes through `ProjectReader`, invokes the pinned parser and matching exporter, independently checks scope/hash/record/source-map binding, and emits only registered reason codes. It does not execute source, retain comments/source text, or call external services.
- Default registry: `<project-root>/.raven/atlas/unknowns.jsonl`; it is ignored by Git. Invocation and schema behavior: [Unknown-Registry.md](../../Architecture/Unknown-Registry.md).
- Verified locations require parser-record node identity and syntax to match and the exact UTF-8 byte span to be in range. Otherwise the occurrence has no verified location. Legacy C++ parser/version claims without source-map binding are discarded; PARTIAL C++ output actions never count as READY.
- Registry grouping is deterministic by reason/language/parser/ruleset. Exact occurrences deduplicate on replay, distinct scoped revisions remain in revision history, prior same-project/workspace revisions become `STALE`, and other scopes become `OUT_OF_SCOPE`. Output replacement is atomic.
- Focused command: `python -m unittest tests.test_unknown_registry -v` using the existing Python 3.11.18 environment and pinned local Pseudo Atlas checkout. Result: 7 tests passed, 0 failures, 0 skips, 0.227 s. Coverage includes real Python/C++ READY exclusion and PARTIAL capture, bound distinct spans, forged/legacy evidence rejection, malformed registry and scope rejection, deterministic replay, and revision staleness.
- No service, provider, external call, dependency installation, host activation, DB or live integration was used. This registry is local evidence, not signed or tamper-proof storage. It captures only current Python/C++ exporters; other languages/frameworks and durable memory integration are out of scope.
- Actual usage/cost: UNKNOWN (no provider call or charge observation).

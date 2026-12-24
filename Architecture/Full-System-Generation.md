# Raven generation contract — full system, agent neutral

The current deliverable is generation readiness, not a running deployment. The owner may hand the pinned repository to any compatible, authorized AI agent with code/terminal/test capabilities. The owner requests the whole Raven implementation once, and the agent follows the machine-readable [generation DAG](../.raven/generation-plan.json) with the existing [implementation runbook](Implementation-Runbook.md) and [current checkpoint](../CONTINUE.md). No specific AI platform or model is required. This document does not itself invoke an AI, install, execute or grant external access.

## How the generation run works

1. **Choose explicit mode:** `BUILD_RAVEN` generates the whole reusable Raven package in its own checkout; `ACTIVATE_HOST` later uses the pinned package in a separately approved host project to discover technologies and generate project-specific state and adapters. No automatic attachment of any real host project during design.
2. Read the generation DAG, verify the current checkout, pinned references, permissions, budget, capabilities and relevant official documentation. Each gate defines module ownership, dependencies, inputs, source contracts, expected generated outputs and positive/negative acceptance tests. Existing working code is reused and regression-tested rather than regenerated blindly.
3. Follow the [generation-state handoff](Generation-State-and-Handoff.md): provisional ignored local evidence before G2, idempotent verified cutover into the one canonical Memory Engine, then scoped memory-backed continuation. Select unverified ready gates in dependency order, generate runnable production-intended implementation and tests, run within approved scope, record exact results and timing. A model may implement code and generate missing adapter rules, while deterministic validation, logging, indexing and scheduling use ordinary scripts where possible. No repeated approval for routine authorized implementation steps. Real unresolved owner decisions, scope, license or spending changes are escalated. A blocked gate does not prevent independent ready work.
4. Backtest each changed capability with fixed valid/invalid fixtures and comparable measurements. For source fidelity use independent blind reconstruction; for grants actual host-boundary allow/deny probes; for memory persistence/atomicity, hybrid retrieval recall and stale/scope exclusions; for budgets conservation, retries, cancellation and actual usage telemetry. No claim of complete support based on missing tools, synthetic outcomes alone or unrun tests.
5. If a gate fails, classify and correct only the relevant implementation, rerun its regression tests, and defer after bounded no-progress retries. Resume from durable checkpoint and verify the exact revision. Do not continue indefinitely or silently spend beyond the agreed budget.
6. Finish with tested runtime entrypoint, dependency pins/licenses, capability registry, code, regression tests, local project-state initialization/verification, one end-to-end fixture, and compact real evidence. Update Raven contracts and submodule pins where approved. A failed or unverified gate remains explicit. The actual host project is not installed until that separate phase is authorized.

## One neutral activation request for later

```text
Build the complete Raven AI Company from this pinned repository. Read START.md, .raven/generation-plan.json and CONTINUE.md. MODE=BUILD_RAVEN. Verify the current checkout, scope, capabilities and my provided budget, then generate and test every ready dependency gate, reusing tested modules. Proceed automatically within the approved implementation and test scope; only ask me for a real decision or missing permission. Measure actual usage, verify each gate, correct failures within bounded retries, preserve evidence, and continue independent paths. Keep all agent/model roles capability-based and provider-neutral. Report precisely what is running, tested, blocked or incomplete. Do not attach or modify an external project unless I separately authorize ACTIVATE_HOST.
```

## Examples and positive feedback

Use [example regression fixtures](Regression-Fixtures.md) and their [JSON catalogue](Regression-Fixtures.json) to generate runnable tests per module. Positive feedback means independent expected behavior matches observed behavior with evidence, including expected denial. Examples are not proof of execution.

The [quality reference](Quality-Guide.md) is a derived view of the existing gate acceptance and fixture catalog. Check the selected gate and affected dependencies; it is not a second gate system.

## Coverage check

The generation plan has eight dependency gates covering all 17 architecture modules. At creation, all 43 unique referenced repository paths were verified to exist and the dependency graph was acyclic. This is a static completeness check of the generation inventory, not proof that the generated code or live integration works. The existing isolated implementation is the baseline; do not replace current evidence with design claims.

[Current checkpoint](../CONTINUE.md) · [Gated implementation runbook](Implementation-Runbook.md) · [machine-readable plan](../.raven/generation-plan.json).

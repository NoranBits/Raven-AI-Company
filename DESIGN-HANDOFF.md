# Current design handoff

Public development alpha, not a deployed system. The private development history remains outside this snapshot. Canonical decisions live in the linked contracts; this handoff is an index, not another policy layer.

- **Entrypoint and generation:** [START](START.md), [CONTINUE](CONTINUE.md), [generation plan](.raven/generation-plan.json), [implementation runbook](Architecture/Implementation-Runbook.md). Build the reusable package; activate a host only under separate authority.
- **Organization:** [Owner Agent and strategic board](Organization/Owner-Agent-and-Strategic-Board.md), [recursive company and budget](Organization/Recursive-Company-and-Budget.md), [control plane](Organization/contracts/Control-Plane.md). Roles are provider-neutral, authority narrows and budget is conserved.
- **Knowledge:** [Raven Memory Engine](Knowledge-Builder/SurrealDB-PMB-Integration.md) selects local SurrealDB; [record contract](Knowledge-Builder/Record-Contract.md) and [retrieval](Knowledge-Builder/Acquisition-and-RAG.md) define canonical memory, evidence and scoped context. PMB and Crawl4AI are independently licensed reference sources.
- **Code comprehension:** [Pseudo Atlas](References/README.md) is a separately versioned tool, not a complete semantic or blind reconstruction engine. Use official version-matched documentation and explicit partial/unknown results; future agents extend only missing rules with bounded tests.
- **Evidence:** [quality guide](Architecture/Quality-Guide.md), [progress matrix](Architecture/Progress-Matrix.md), [regression specifications](Architecture/Regression-Fixtures.md), [current checkpoint](CONTINUE.md). Specifications and isolated tests are not integrated runtime proof.
- **License and release:** [license](LICENSE), [third-party notices](THIRD_PARTY_NOTICES), and [license gate](Architecture/License-Tier-and-Gate.md). The design alpha is source-available, not yet Apache-2.0.

Next dependency: verify G0/G1 and then the actual local G2 Memory Engine before claiming integrated behavior. Bound retries, do not use additional model calls for deterministic work, stop at budget or missing authority.

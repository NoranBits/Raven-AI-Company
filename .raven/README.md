# .raven — portable host-project package

The owner wants Raven to be embeddable in any project like a project-local package, not tied to CreatRPGPT. The package is a **design/bootstrap contract** today, not an installed runtime. Keep host data and database local, separate from the shared Raven source.

- [START.md](START.md) — the one activation prompt an AI reads when the owner launches Raven.
- [bootstrap.json](bootstrap.json) — stage dependency graph, local state paths, termination rules and measurement requirements, machine-readable.
- [Project entrypoint template](../Architecture/Project-Entrypoint-Template.md) — the host integration pointer and project configuration.
- [Implementation runbook](../Architecture/Implementation-Runbook.md) — how any authorized compatible coding agent builds and verifies the actual components before deployment.

When implemented, attach the pinned Raven package in a host project's .raven/ (or reference the pinned source from that directory); keep host AGENTS.md intact except an approved pointer. Do not automatically start when a project is merely opened. Once a user activates Raven with explicit scope, all authorized deterministic bootstrap/recursive task-planning stages advance automatically. The live project database and raw logs are excluded from Git. No target project modified today.

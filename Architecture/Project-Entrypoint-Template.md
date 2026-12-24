# Project entrypoint template — Raven attachment

**Template, not installed.** When Raven is ready and the owner has approved adding it to a target project, install the reference/module and append only a short scoped pointer to the target project's existing `AGENTS.md` (do not overwrite existing rules).

```md
## Raven AI Company
When the owner explicitly requests Raven-assisted work, read the attached Raven AI Company AGENTS.md and Architecture/Implementation-Runbook.md. Discover this project's actual technology, permissions and revision using its approved repository roots. Use project-specific adapters; do not assume Unreal or any other framework. Follow the project’s own rules; Raven cannot grant extra tool, filesystem, network, agent or budget permissions. Record checkpoint evidence and timings. Do not auto-launch.
```

Optional `.raven/project.json` (example values; validate locally and confirm scope before enabling):

```json
{
  "schema_version": 1,
  "project_id": "example-project",
  "raven_module_path": ".raven/package",
  "source_roots": [],
  "ignore": [".git", "node_modules", ".raven/runs", "build", "dist"],
  "technology": "auto",
  "adapter_hints": [],
  "memory_backend": "surrealdb",
  "capabilities": [],
  "budget": {"llm_tokens": null, "model_calls": null},
  "activation": "OWNER_REQUEST_ONLY"
}
```

Empty roots/capabilities and unknown budgets mean discovery or explicit scope required, not unlimited access. Do not ingest project secrets, third-party vendor working trees or build outputs by default. Local run telemetry lives under ignored `.raven/runs`; canonical records in `.raven/state/memory` using the selected project-local database. Bootstrap begins from [.raven/START.md](../.raven/START.md) after explicit activation. Source discovery recognizes file types, manifests and language grammars; Pseudo Atlas converters and documentation adapters are selected from versioned capability registry, with unsupported formats explicitly reported. This template is not yet attached to CreatRPGPT or any other repository.

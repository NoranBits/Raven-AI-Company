# Project entrypoint template — Raven attachment

**Template, not installed.** When Raven is ready and the owner has approved adding it to a target project, install the reference/module and append only a short scoped pointer to the target project's existing `AGENTS.md` (do not overwrite existing rules).

```md
## Raven AI Company
When the owner explicitly requests Raven-assisted work, read the attached `.raven/START.md` and the referenced Raven contracts. Discover this project's actual technology, permissions and revision using its approved repository roots. Use project-specific adapters; do not assume Unreal or any other framework. Follow the project’s own rules; Raven cannot grant extra tool, filesystem, network, agent or budget permissions. Record checkpoint evidence and timings. Do not auto-launch.
```

Optional `.raven/project.json` (example values; validate locally and confirm scope before enabling):

```json
{
  "schema_version": 1,
  "project_id": "example-project",
  "raven_module_path": ".raven",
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

Empty roots/capabilities and unknown budgets mean discovery or explicit scope required, not unlimited access. Do not ingest project secrets, third-party vendor working trees or build outputs by default. Local run telemetry lives under ignored `.raven/runs`; canonical records in `.raven/state/memory` using the selected project-local database. Bootstrap begins from [START.md](../START.md) after explicit activation. Source discovery recognizes file types, manifests and language grammars; Pseudo Atlas converters and documentation adapters are selected from versioned capability registry, with unsupported formats explicitly reported. This template is not yet attached to the host project or any other repository.


## Install the complete package from Git (host repository root)

Only proceed when the owner explicitly requests package installation. The entire Raven AI Company repository is a single pinned submodule at `.raven/`, including nested references. This is a local, project-independent package, not a hosted service. Example commands (verify access to the exact release and nested pins):

```sh
git submodule add https://github.com/NoranBits/Raven-AI-Company.git .raven
git submodule update --init --recursive .raven
git -C .raven rev-parse HEAD
git -C .raven submodule status --recursive
```

Review and commit the host's `.gitmodules` and `.raven` gitlink after verifying the selected revision. For subsequent clones use `git clone --recurse-submodules <host-url>`; for an existing checkout run `git submodule update --init --recursive`. Reject unexpected or unapproved missing pins; never follow floating latest silently. No network is needed for use after source and approved dependencies are present locally. The package's root START.md directly resolves as HOST/.raven/START.md. The host can add its own one-line AGENTS pointer, without replacing existing instructions. Actual setup of runtime dependencies and memory remains a measured implementation gate, not caused by cloning or reading the prompt. Local memory, logs and project-local secrets/config are ignored inside the package and never published.

# Raven AI Company: development and attachment flows

Design and implement Raven itself first using any authorized capable coding agent. A host project later receives the complete pinned package under `.raven/` and supplies its own technology, goal, memory and local state.

## Phase A — Build Raven itself

```mermaid
flowchart TD
 A[Open Raven repository] --> B[Read AGENTS, START, architecture, pinned references]
 B --> C[Review architecture; identify contradictions and unknowns]
 C --> D{Real owner decision required?}
 D -->|yes| E[Ask one focused question and record answer]
 E --> C
 D -->|no| F[Design smallest production module and interface]
 F --> G[Implement in scoped workspace]
 G --> H[Run deterministic tests and timed measurements]
 H --> I{Correct, efficient, within budget?}
 I -->|no| J[Trace bottleneck or defect; revise affected design]
 J --> F
 I -->|yes| K[Evidence checkpoint and regression check]
 K --> L{More modules?}
 L -->|yes| F
 L -->|no| M[Release reusable pinned Raven package]
```

## Phase B — Attach to an actual project

```mermaid
flowchart TD
 A[Owner approves Git attachment] --> B[Clone Raven under host .raven; initialize nested pins]
 B --> C[Activate .raven/START with goal and budget]
 C --> D[Discover host language, tools and roots]
 D --> E{Verified adapter available?}
 E -->|no| F[Research or build authorized adapter, test, register]
 F --> E
 E -->|yes| G[Initialize or reopen local SurrealDB memory]
 G --> H[Run Pseudo Atlas and knowledge builders; scoped index]
 H --> I[Compile task DAG, logical CEOs and workers]
 I --> J[Execute ready authorized tasks with queue and timestamps]
 J --> K{Verified goal, stop or blocker?}
 K -->|continue| I
 K -->|stop| L[Evidence, checkpoint, owner handoff]
```

## Versioned Git delivery after the first design alpha

Keep one canonical `main` branch as the accepted, reproducible project state. The development process uses production discipline; this does not imply the experimental product is a finished runtime.

- Create a scoped issue/task and a short-lived `feature/`, `fix/`, `docs/` or `exp/` working branch from the verified main revision. An optional `experimental` integration branch may host explicitly authorized, isolated experiments; it is not a second release source. Use distinct worktrees or one writer per affected path for concurrent agents.
- Each agent reads the same versioned entrypoint and records its task, base commit, scope, changed files, commands, actual/unknown usage, positive and negative test results, and blockers. Keep credentials, live databases, personal data and raw run logs outside Git.
- Submit a small PR with evidence and linked issue; regenerate derived views on the working branch. Validate affected dependencies and deterministic checks; require review appropriate to scope before merge. A failed or undocumented experiment stays outside main. Do not force-push main or auto-merge unverified changes.
- Use GitHub rulesets/branch protection and required PR status checks once those checks are verified. No routine bot direct pushes to main; documentation CI validates without writing. Review exceptions and consequential scope with the actual owner.
- Tag explicitly approved releases from the tested source; use the [immutable release and license convention](../LICENSES/README.md#raven-git-version-and-tag-convention). Keep submodules pinned; new dependency releases are reviewed before updating their pins. Never rewrite issued tags. No paid AI or new cloud requirement is introduced by this workflow.

## Copy-ready AI prompt for Phase A

> We are building Raven AI Company itself, not yet integrating it into the host project or any other host. Read AGENTS.md, START.md, Architecture/Implementation-Runbook.md, Architecture/Module-Boundary-Review.md, Knowledge-Builder/SurrealDB-PMB-Integration.md, References/README.md and relevant pinned sources. Review the whole architecture critically, identify contradictions, and produce a clear dependency flowchart and implementation sequence. Ask me focused questions only where a real design decision, capability, permission or cost constraint cannot be resolved from evidence. Within explicitly authorized scope, build production-intended modules incrementally; use reusable interfaces, not a throwaway prototype. Run small deterministic unit and integration tests on Raven itself; measure actual elapsed time, database write/read/retrieval accuracy and latency, index freshness, context size and actual model usage when reported. Use UTC timestamps and monotonic timing, record evidence IDs and checkpoints. If results are inefficient or incorrect, find the cause, propose or implement the smallest authorized improvement, rerun dependent tests and update the flowchart. No parallel authoritative databases: SurrealDB is the selected primary design backend; reuse useful verified PMB components, not its entire runtime. Keep it agent/model/project-independent. The final output is a portable pinned Git package under .raven/ with one clear START entrypoint. Do not change any real host project, install dependencies, spawn agents, or spend beyond explicit authorization. Start by producing the flowchart and first implementation/test gate.

See [implementation runbook](Implementation-Runbook.md), [portable host entrypoint](Project-Entrypoint-Template.md), [root START](../START.md).

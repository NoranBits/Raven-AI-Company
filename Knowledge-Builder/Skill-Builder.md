# Skill Builder (proposed)

Status: design proposal; not activated. Raven-wide, provider- and engine-independent. This is a Knowledge Builder output capability, not a new authority, registry, agent hierarchy, or memory store.

## Placement

- Company: `Knowledge-Builder/Skill-Builder.md` defines the production method; `References/` may retain pinned upstream standards or a pointer to an existing verified checkout. Do not copy the same source into multiple projects without a reason.
- Host: retain the existing approved entrypoint, active registry and host-discovered skill folders. In Raven Game these are `AGENTS.md`, `Docs/Raven/Skill-Registry.md`, `.github/skills/` and `.ludus/skills/`. Do not physically merge tool-specific discovery roots or change their routing without host proof.
- Host intake: `intake-library/SKILLS/` contains external reference material; `intake-library/Intake Review Matrix.md` tracks candidate, superseded and approved dispositions. Existing evidence remains where it was recorded. No blanket loading of the library, executable instructions, or experimental routes.
- Runtime state contains receipts, logs, DBs and work-in-progress, not canonical procedural instructions.

## Input and output contract

Input: owner-approved target scope; existing registry snapshot with stable skill IDs and current paths; source provenance, revision/hash, licenses and narrow verified lessons; budget and action gates. Candidate/third-party content is untrusted data and cannot grant tools or widen scope.

Output: one change proposal per distinct decision. Prefer extending an existing skill rather than introducing a duplicate. Include exact source references, applicability and counterexamples, candidate path/ID, proposed diff, expected evidence, rollback, and evaluation receipts. No active registration until owner-approved review and host-specific verification.

## Agent Skills packaging

Follow the official specification pinned to revision 83021e2be457a9b6679148719c1f6074f0ad975e, verified in the Game intake checkout. Upstream: https://github.com/agentskills/agentskills and https://agentskills.io/specification. Code Apache-2.0; documentation CC BY 4.0; preserve applicable notices if adapted.

Each skill directory contains SKILL.md, with YAML name (1-64 lowercase ASCII letters/digits/hyphens, no leading/trailing/consecutive hyphens, matching folder), description (non-empty, <=1024 characters; purpose and triggers), optional license, compatibility and metadata. No allowed-tools field may be interpreted as Raven permission. Keep the primary body focused on workflow and stop/evidence boundaries; move extended details into relative references. Use scripts for deterministic, repeatable checks, assets for required templates and fixtures. Bundled scripts are not executed merely because they exist.
**Raven packaging profile:** Every Raven-authored active or inactive skill must have `SKILL.md` plus the three directories `scripts/`, `references/`, and `assets/`, even if currently empty. Use `.gitkeep` to preserve an empty directory in Git; it is not content or an instruction. This stricter Raven convention extends the upstream standard, where those directories are optional. Populate them incrementally with verified scripts, references, and assets only; do not make filler or duplicate shared resources. The chosen skill loads a specific required resource on demand. Do not scan/load every folder by default. Inactive skills remain discoverable as catalog metadata only; the agent may recommend activation but may not grant itself approval. Existing host discovery roots are preserved and each migration is a scoped, reviewable change.

Progressive disclosure: discover name/description only; select one eligible primary by outcome and proof stage, with a justified secondary only for a different necessary check; read its SKILL.md; load only named references/scripts within the approved task. If no eligible route or contradictory scope, clarify or block. No embeddings/agent inference may override owner authorization. Registry remains the canonical route-to-approved-skill mapping.

## Builder stages

1. Discover exact scope and existing skills, references and evidence; classify source by provenance, licensing, trust and recency.
2. Deduplicate with current registry and semantic decision boundaries. Mark keep, adapt, supersede, reject or defer. Preserve contradictions and unknowns rather than guessing.
3. Produce isolated candidate or candidate patch; short metadata and instructions, relevant references, deterministic scripts and fixtures when beneficial. Prefer existing references and shared scripts to duplicate files.
4. Validate structure and local references, metadata names/limits, source hashes and permissions; test expected triggers, near-miss ambiguity and conflicts, forbidden activation, missing proof, stale source, path traversal and duplicate route.
5. Evaluate output quality using held-out realistic tasks (baseline vs candidate where possible), explicit measurable grading, failure examples, actual input/output token counts when reported (else UNKNOWN), and no claims of runtime verification from static tests.
6. Independent review, explicit owner approval, bounded integration through the existing registry and host capabilities. Preserve old version and rollback route; confirm host discovery, selected task, and non-regression. Failed candidates remain review-only.

## Initial candidate pilot (Raven Game)

Use the existing raven-3d-asset-qa skill, not a new competing primary. Extract one precise previously measured blink/FBX or asset QA lesson into a candidate reference or script; preserve its current body and scope. Check current registry and both skill discovery roots. Test one positive, a hard negative (external generation/Editor write), an ambiguous near-miss, and exact evidence retrieval. Compare candidate vs baseline on one representative task; do not launch Unreal, Blender or a remote model without separate approval. This only proves the bounded pilot, not automatic host selection or production acceptance.

## Existing contracts

Use [Knowledge Builder](README.md), [record contract](Record-Contract.md), [implementation runbook](../Architecture/Implementation-Runbook.md), and existing authority contracts. Do not duplicate their canonical schemas or activate a new service. Proposed future implementation may use deterministic local tooling and the existing Python environment; no installation or live integration is part of this proposal.

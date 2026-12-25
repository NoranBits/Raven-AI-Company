# Question trees — hierarchical discovery and targeted investigation

Question trees are structured, finite inquiry plans with evidence and stop conditions. They are not unlimited conversational prompts or hidden model reasoning. There are two complementary trees.

## Launch clarification (shared owner questions)

Use this compact entry check before either launch mode. Read the actual repository identity, roots, branch/revision, dirty state, existing manifest, accepted owner decisions and host capabilities first. Reuse verified answers; ask the actual owner only for unresolved facts or authority.

1. **Mode and target:** BUILD_RAVEN (this Raven checkout only), ACTIVATE_HOST (a separately approved target project), or discovery-only if identity, scope or permission is missing. Confirm the specific repository/root if ambiguous; never infer permission from its presence or a fork/submodule relationship.
2. **Goal and acceptance:** What result is wanted, and what observable evidence will count as done?
3. **Scope and authority:** Which roots, read/write/tool/network operations and consequential decisions are approved? External project activation or installation is a separate approval; unknown permission blocks affected actions.
4. **Budget and stop conditions:** What spending, model-call/time, recursion and retry limits apply? Missing limits block paid/recursive dispatch; retain an approved read-only path where available.

When a material decision remains, offer concise selectable alternatives (normally two to four, including a recommendation, impact, and cost if relevant), plus free text. Record the confirmed answer with scope, revision, provenance and approval reference in the existing question/decision record; do not ask again unless evidence or authority changes. Resolve safe technical evidence questions independently. This is a shared entry check, not a new mode, agent, or separate database.

## A. Builder understanding tree (bottom-up coverage)

Start with the project purpose; recursively inspect only eligible children.
- Root: What does the project do? What is the actual snapshot? What are the main entry points, responsibilities and externally connected systems?
- Folder: What belongs here? Which responsibilities are distinct? What enters/leaves this folder? Which siblings or packages does it depend on?
- File: Which symbols/data/config does it define? What imports or references are present? What does it expose? Which tests/evidence cover it?
- Symbol: What are the input, output, precondition, state transitions, side effects, calls, error states and dependency edges?
- Block: What happens first/next? What condition decides a branch? What are all alternatives? What repeats, what changes, when does it stop? What exceptions and early exits exist?
- Documentation check: Which versioned language/library/engine documentation specifies this construct or capability? Does the implementation follow it or override it? What is still unknown?
- Synthesize: Which child records support the parent summary? Which evidence links remain unresolved?

Every question has a record ID, parent question/node ID, status, scope, source or documentation pointer, short answer, evidence classification, remaining budget and stop condition. Check against actual source; mark unsupported answers UNKNOWN, don't fill the tree with speculation. Parent summaries aggregate only supported findings and clearly marked unresolved items.

## B. Goal investigation tree (task-driven search)
A user goal creates one root question, e.g. "Why does a specific behavior change?"
1. Query the canonical hierarchy and hybrid indexes. Has a current, directly relevant answer already been validated?
2. YES: retrieve the exact small answer, source link and version. Check current source if necessary; stop when the acceptance criteria are met.
3. NO: choose the smallest discriminating next question. Examples: Where is input consumed? Which state owns the decision? Does the next component receive that value? Is the active instance actually bound? Is this documented for the actual version?
4. Each unresolved question may fan out only into distinct, evidence-producing child questions. Traverse only the relevant graph neighborhood. Reserve child budget, avoid repeating a visited question on the same revision, do not send whole context to each branch. Independent approved research can continue if one branch blocks; dependencies wait.
5. On answer, record result and evidence tier; merge upward. If evidence conflicts, add ONE targeted check or mark conflict; never endlessly retry. Stop on no new evidence, budget limit, missing permission, or sufficient verified answer. Ask the human only for an unresolved design decision, access or approval.

### Context-driven branch expansion

The same inquiry pattern applies to an existing or proposed agent, board, workshop, component, adapter, or builder improvement; roles and model vendors are not fixed specializations. New evidence selects the next applicable question:

- What is the desired responsibility, expected output and acceptance evidence? Does an existing capability cover it without duplication?
- What inputs, tools, data and host capabilities are actually available and verified? What is missing or uncertain?
- Is creating or changing this logical unit within the accepted mandate, capability grant, budget and stop conditions? Is actual agent dispatch separately authorized and supported?
- If allowed, what is the smallest reversible implementation or configuration, and how can a positive and negative fixture verify it? If not, reuse an authorized alternative, defer, or request the missing decision.
- Record verified results, failures, avoided approaches and remaining gaps. A builder or prompt improvement is a versioned candidate, tested against independent acceptance criteria before approved promotion; it cannot change authority or permission rules by itself.

Reuse prior confirmed answers only where their context and revision still apply. Generate child questions only for new evidence gaps; stop repeated, unsupported or unauthorized branches. This applies the existing record and budget contracts, not an additional question system.

### New-system reuse and fresh prerequisite gate

| Question_ID | Parent_Question_ID | Revision | Question_Text | Status | Answer_Summary | Evidence_Refs | Next_Question_or_Stop |
|---|---|---|---|---|---|---|---|
| RAVEN-Q10 | Launch clarification | `fb5f2712d71097e6a49a3cf9ff86c6a833636445` | For each new system, are accumulated questions and answers consulted early, then independently revalidated against that system's current revision, scope, capability and prerequisite evidence? | PARTIAL | The contracts require revision-aware reuse and stale invalidation, and START requires discovery/capability checks. No runtime consumer enforces early question lookup, and no implemented test proves fresh prerequisite validation before a new module or dependency is adopted. Existing answers are guidance only, never proof for the new system. | `START.md:10`; `START.md:32-34`; `Architecture/Generation-State-and-Handoff.md:11-15`; `Knowledge-Builder/Record-Contract.md:24-31`; `raven_core/records.py:14-15`; `tests/test_records.py:12-60` | Keep PARTIAL until a deterministic preflight consumer and positive/negative tests enforce lookup, revalidation, stale rejection and independent evidence. |

This is an evidence requirement inside the existing goal tree, not a new subsystem. Early retrieval must narrow the checklist and expose prior failures; it does not satisfy the new system's acceptance, compatibility, license, permission or runtime gates.

## Record fields
Question_ID | Parent_Question_ID | Linked_Record_ID | Revision | Question_Text | Purpose | Needed_Evidence | Search_Scope | Status (OPEN/ANSWERED/UNKNOWN/CONFLICT/BLOCKED/STALE) | Answer_Summary | Evidence_Refs | Result_Kind | Reserved_Budget | Next_Question_or_Stop.

Coverage questions remain reusable templates. Task investigation trees are dynamically formed and versioned. Neither constitutes an authority to execute a tool or change code. Use a visited key (question intent + record + revision) to collapse repeated inquiries; keep contradictory answers separately with provenance until reconciled.

## G2 compatibility questions — SurrealDB memory prerequisite

These entries extend the existing goal-investigation record format. They do not grant installation or database activation.

| Question_ID | Parent_Question_ID | Revision | Question_Text | Status | Answer_Summary | Evidence_Refs | Next_Question_or_Stop |
|---|---|---|---|---|---|---|---|
| G2-Q1 | G0/G2 launch | `fb5f2712d71097e6a49a3cf9ff86c6a833636445` | Which engine is required for the final G2 implementation? | ANSWERED | Final engine remains the NoranBits/surrealdb required fork; upstream v3.0.0 is a diagnostic candidate only, not a replacement. | `References/README.md:1-30`; `Knowledge-Builder/SurrealDB-PMB-Integration.md:95-111`; [pinned fork commit](https://github.com/NoranBits/surrealdb/commit/1b73f91bc12f462ba6eb9cd792d3e8f3336fb619) | Stop at requirement review; test only after owner approval. |
| G2-Q2 | G2-Q1 | `fb5f2712d71097e6a49a3cf9ff86c6a833636445` | What engine version is in the pinned fork? | ANSWERED | Public pinned source declares workspace/crate `4.1.0-nightly` and Rust `1.95`; this conflicts with Raven's earlier 3.0/4.0 wording. | [pinned Cargo.toml](https://raw.githubusercontent.com/NoranBits/surrealdb/1b73f91bc12f462ba6eb9cd792d3e8f3336fb619/Cargo.toml); [pinned rust-toolchain.toml](https://raw.githubusercontent.com/NoranBits/surrealdb/1b73f91bc12f462ba6eb9cd792d3e8f3336fb619/rust-toolchain.toml) | Reconcile source/runtime version before implementation. |
| G2-Q3 | G2-Q1 | `fb5f2712d71097e6a49a3cf9ff86c6a833636445` | What is the candidate SDK package and source compatibility? | ANSWERED | Candidate SDK is `surrealdb==3.0.0`, tag/commit `v3.0.0` / `85cbd64abbd419d017426f6e46773805afa8f969`, Python `>=3.10`, Apache-2.0, embedded extra exactly `surrealdb-embedded==3.0.0`. | [SDK tag](https://github.com/surrealdb/surrealdb.py/releases/tag/v3.0.0); [SDK pyproject](https://raw.githubusercontent.com/surrealdb/surrealdb.py/v3.0.0/pyproject.toml); [SDK LICENSE](https://raw.githubusercontent.com/surrealdb/surrealdb.py/v3.0.0/LICENSE) | No compatibility test has been run. |
| G2-Q4 | G2-Q3 | `fb5f2712d71097e6a49a3cf9ff86c6a833636445` | Is SDK 3.0.0 compatible with the pinned 4.1 nightly? | UNKNOWN | SDK v3.0.0 documents 2.x/3.x/4.x remote support and accepts servers before 5.0, while its embedded engine is 4.0 and cannot open 3.x disk formats directly. Pinned 1b73 4.1 compatibility is not tested. | [SDK v3 release](https://github.com/surrealdb/surrealdb.py/releases/tag/v3.0.0); [SDK changelog](https://raw.githubusercontent.com/surrealdb/surrealdb.py/v3.0.0/CHANGELOG.md) | Run a bounded real version probe before final adapter selection. |
| G2-Q5 | G2-Q1 | `fb5f2712d71097e6a49a3cf9ff86c6a833636445` | Which protocol/API/SQL features are needed? | PARTIAL | G2 needs a local persistent engine, batch or transaction, one database/namespace scope, atomic record/head/edge/outbox writes, replay and server-verifiable rollback. SDK v3.0.0 provides batches across transports and transactions for supported sessions; HTTP/embedded sessions and transactions are unsupported, and cancellation is not proven rollback. | [SDK v3 README](https://raw.githubusercontent.com/surrealdb/surrealdb.py/v3.0.0/README.md); [SDK v3 changelog](https://raw.githubusercontent.com/surrealdb/surrealdb.py/v3.0.0/CHANGELOG.md); `Knowledge-Builder/SurrealDB-PMB-Integration.md:76-107` | Validate exact SurrealQL and transaction behavior against the selected engine. |
| G2-Q6 | G2-Q5 | `fb5f2712d71097e6a49a3cf9ff86c6a833636445` | Does the SDK provide native Raven compare-and-set? | UNKNOWN | No native SDK CAS primitive is verified. Expected-version concurrency should use a versioned head plus a version-matched transaction or conditional SurrealQL, but exact syntax remains unknown. | `raven_core/records.py:65-145`; `Knowledge-Builder/SurrealDB-PMB-Integration.md:76-107` | Test exact conditional transaction syntax on the selected engine. |
| G2-Q7 | G2-Q1 | `fb5f2712d71097e6a49a3cf9ff86c6a833636445` | Is there an exact Windows artifact for the pinned fork? | UNKNOWN | No published pinned-fork Windows artifact was verified. The pinned source has a Windows MSVC build action, but no exact binary or hash was established. | [pinned Windows build action](https://raw.githubusercontent.com/NoranBits/surrealdb/1b73f91bc12f462ba6eb9cd792d3e8f3336fb619/.github/actions/build-windows/action.yml); [pinned `.cargo/config.toml`](https://raw.githubusercontent.com/NoranBits/surrealdb/1b73f91bc12f462ba6eb9cd792d3e8f3336fb619/.cargo/config.toml) | Find or build and hash an approved pinned artifact. |
| G2-Q8 | G2-Q7 | `fb5f2712d71097e6a49a3cf9ff86c6a833636445` | What Windows candidate artifact and hash exist for the diagnostic upstream 3.0.0? | ANSWERED | Asset `surreal-v3.0.0.windows-amd64.exe`; SHA256 `c88b107dceefab47b95bb3a3bc837f428242605b71c3bf55d930ae6e1c4dc7d4`. This is diagnostic only and not the required pinned fork. | [v3.0.0 release](https://api.github.com/repos/surrealdb/surrealdb/releases/tags/v3.0.0); [Windows asset](https://github.com/surrealdb/surrealdb/releases/download/v3.0.0/surreal-v3.0.0.windows-amd64.exe) | Do not promote without owner approval and compatibility verification. |
| G2-Q9 | G2-Q1 | `fb5f2712d71097e6a49a3cf9ff86c6a833636445` | Which license applies to engine and SDK? | CONFLICT | Engine pin: SurrealDB BSL-1.1 for SurrealDB 3.0, Additional Use Grant, Change Date 2030-01-01. SDK v3.0.0: Apache-2.0. Applicability of the engine BSL to local/distributed use and the pinned 4.1 source remains review-required. | [pinned LICENSE](https://raw.githubusercontent.com/NoranBits/surrealdb/1b73f91bc12f462ba6eb9cd792d3e8f3336fb619/LICENSE); [SDK pyproject](https://raw.githubusercontent.com/surrealdb/surrealdb.py/v3.0.0/pyproject.toml); [SDK LICENSE](https://raw.githubusercontent.com/surrealdb/surrealdb.py/v3.0.0/LICENSE) | Human/license review before implementation or distribution. |

## Search integration
Known answers are searchable as small question/answer records attached to their canonical nodes. Exact symbol search, lexical and vector search, bounded graph traversal and folder hierarchy all resolve to the same IDs. Version-matched source and documentation are stronger than a remembered answer. When a linked source or document changes, mark its answered questions stale, refresh only affected questions and ancestors, then rebuild derived indexes as needed. This is a reusable knowledge layer: it records what was established, not the model's private chain of thought.

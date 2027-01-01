# Host preflight: generic memory and exact-anchor lessons (2026-12-28)

## Scope and evidence tiers

Base `c1d5e5729f64a261255c7a81554e4d6de040b92a` (`experimental`). Local test checkout at `87f2083062962fbce6ef0d0513f398757ebfa8a4` had zero changed files against the merge commit. Only generic observations and synthetic regressions are published here; no host project data or raw local logs are included.

- G0/G1: `tests.test_usage` + `tests.test_records` ran 43 tests, 37 PASS / 6 SKIP. This does not establish a real project's verified provider allowance.
- G2: existing `tests.test_memory_live`, `tests.test_operations_live`, `tests.test_usage_memory` ran 73 tests, 72 PASS / 1 SKIP (no real G0 journal), against a new disposable local loopback instance with synthetic records. The suites mix offline policy/fault tests and actual database operations; not all 72 were live. Engine source pin `1b73f91bc12f462ba6eb9cd792d3e8f3336fb619`; binary SHA-256 `b3b6ad7fbd58ef8d8e94ab0f7f50dd7005c53e111e7fbb57fa38d6c39b8cf7ff`; reports `4.1.0-nightly`, SDK `surrealdb==3.0.0`. No install or existing store reset. Server bound to loopback only; outbound network and scripting functions denied. Process stopped.
- A separate two-record synthetic store survived actual server process termination and restart: exact records, head, replay and verified snapshot manifest matched. The frozen G3 suite ran 9/9 PASS (7 live + 2 offline); no real host activation claim.

## G3: opaque canonical anchors

A private, owner-mediated source inventory exposed that a canonical anchor with punctuation is not a tokenized file/symbol name. Existing durable exact lookup by anchor worked, and source-path retrieval retained citation verification. The higher-level exact route did not always resolve the whole anchor. A generic synthetic fixture reproduced the problem without private source or identifiers.

`tests.test_exact_anchor`: prior implementation 2 FAIL / 1 PASS, including a failed duplicate-anchor lookup. Corrected exact route indexes the full case-sensitive canonical anchor as well as existing name routes. Same-anchor records with different logical/source identities remain distinct. Scope filtering, current-head checks, source hashes and citation validation remain independent. Case-insensitive file/symbol search retains the original behavior; do not infer that a record resolves a semantic question merely because an opaque identifier matches.

Focused deterministic regression on the changed worktree: `tests.test_exact_anchor`, `tests.test_g3_retrieval_live`, `tests.test_knowledge`, `tests.test_n6_revision_reuse`: 49 tests, 42 PASS / 7 environment-gated SKIP. Additional isolated live G3 run on the pinned engine/SDK: `tests.test_exact_anchor` + `tests.test_g3_retrieval_live`: 12/12 PASS (7 actual database + 5 offline). Processes stopped. No external model usage, cost not measured.

## Host authority: not ready

A synthetic authority matrix matched 24/24 offline decisions; labels and counters are mock proof only. The existing descriptor-relative no-follow file boundary did not initialize on Windows (all five operation probes BLOCKED, three policy checks matched). A separate disposable suite using ordinary Windows workspace access observed an allowed read, but also opened a write handle and read a sibling fixture where the intended Raven policy would deny them. No bytes changed, the fixture was removed, and no Raven grant-aware mediator was available for identity/revocation/audit tests. This is a distinction between existing workspace access and proposed Raven mediation, not a claim that the OS sandbox is broken.

A scratch-only immutable Git snapshot adapter experiment supports a narrower **manual source interpretation** step. Accept only trusted repository identity, full immutable revision, exact allowlisted tree entries of regular blob mode, bounded raw bytes and matching object/content identity; never read changed working-copy content. Reject unsupported paths/links and treat missing permissions as BLOCKED. A synthetic positive read and negative cases passed after correcting the initial import failure, rejecting tree links explicitly, and correcting a fixture expectation for an intentionally absent working-copy link. The adapter is not shipped or promoted by this change; no native host or provider-wide tool authority is verified.

A project-specific structural map or source observation must remain scope-bound; unsupported languages/configurations, framework macros, partial syntax or unverified runtime behavior stay distinct from verified identities. Store only source-bound observations in private project memory; export only generic procedures and independently validated patterns. Actual authenticated dispatch, Windows-native broker enforcement, revocation, fencing, budget enforcement, attach/install and live project execution remain open. No G7 GO.

Visual Guide regeneration/check, 11 visual Python tests and Node status checks passed. Only generated snapshot/branch metadata differed; those disposable outputs are not committed in this patch.

Independent review found a valid opaque anchor with surrounding whitespace could be confused with its trimmed counterpart. Synthetic regression reproduced 1 FAIL / 3 PASS before correction. Literal anchor matching now preserves the distinct accepted identifiers; ordinary tokenized symbol/path search still functions. SDK-absent regression is explicitly skipped. Combined focused suites: 92 tests, 83 PASS / 9 environment-gated SKIP. Separate pinned-loopback G3 + new anchor suite: 13/13 PASS; process stopped.

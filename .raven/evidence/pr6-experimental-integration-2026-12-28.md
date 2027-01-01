# PR6 experimental integration evidence - 2026-12-28

**Status: PASS for bounded local deterministic combined regression; G4/G5 remain PARTIAL. No host or live deployment acceptance.**

- Original PR6 head: `26fd7b5ae970a2ce7fcddfd06dfab821a7836569`.
- Original experimental base: `6852cf0f0d983d10ebf0c758515f630ed2843295`; initial isolated merge tree `9771a665a0d31e3b9132430fd4895f9f1af7ec1f`.
- Current experimental base including accepted MAP evidence and Visual Guide icons: `0f8892c43c2f9bcae15c2adcc3dfc0c2299fee42`.
- Tested combined source commit `7f36fbd2a3d594daca6d1d1dc6cf9c651e87a1bb`, tree `a338849497364d5bd04c191c67b23338c94326f6`. Pseudo Atlas exact gitlink and checkout `7f4dd29730a9a06b094765748c401f114e9e806a`. Existing CPython 3.11.18 and pinned parser packages; nothing installed.

## Failures and corrections (retained; no frozen oracle changes)

1. Initial conflict-free merge trial: 69 focused G4 tests passed. A wider trial of 131 tests had 4 failures, 2 errors and 2 skips; the isolated checkout lacked the nested Atlas path and harness overrides obscured the diagnosis. A genuine local checkout of the exact Atlas pin eliminated that ambiguity. A clean examination found 122/125 passing, three batch tests blocked by raw byte/Git metadata identity.
2. The historical v3 manifest expects exact CRLF bytes for `raven_knowledge/adapters.py` and exact LF for the other five identity modules; three original G3 retrieval fixture source hashes also require CRLF. On an LF checkout, the frozen hashes properly rejected the mismatched bytes. Narrow `.gitattributes` rules reproduce the original exact checkout bytes consistently; no original Git blobs, historical manifests, source packet or expected events were altered. Process-local safe-directory configuration for only the verified clone and its pinned Atlas allowed the Git identity checks; no global setting was changed. Batch revalidation: 20/20 PASS, all typed expectations unchanged; 66 focused tests, 60 PASS and 6 environment-gated skips.
3. The next 257-test run exposed two remaining real regressions: the same-revision incremental index branch no longer recorded `vector_build_ns`, and an older synthetic retriever test double lacked the `head_version` method now required to fail closed on stale records. The production index now restores elapsed timing on that branch. The fake port now returns a unique current version only if logical ID, revision, and workspace match; the real retrieval freshness/citation guard is unchanged. Both targeted cases passed independently. No production authorization or source-validation check was relaxed.

## Combined current-base acceptance

The existing offline suites (test_knowledge, semantic_index, usage_memory, usage, usage_budget, budget_estimate_projection, rate_estimator, session_budget, control, control_runtime, capabilities, records, G4 C++/Python semantics and dispatch, i32 add/binding/condition/loop, reference interpreter, semantic batch/composition, unknown registry, N6 revision reuse, Visual Guide, MAP-01/MAP-02 tests) ran **270 tests: 262 PASS, 0 FAIL, 0 errors, 8 skipped**. The pre-existing external CLI/model-missing probe was intentionally not run; no live services were invoked. Node status tests passed. Generator regenerated the current Guide and --check passed; actual published Guide is rebuilt by the existing workflow on its pinned checkout. MAP-02 audit passed with exact clean-map equality across seven stages, parse calls 10/4/0/0/4/10/10 vs ten each clean rebuild, zero observed Python audit violations. This establishes synthetic reuse, not runtime speed. The two existing historical evidence ZIPs were inspected inertly: compile/run text logs only, no executables; no opening/executing outputs as source. Historical evidence remains separately scoped; v8.4 remains parked.

## Limits

No live G2/G3, billing, provider, physical flush, unrestricted semantics, host/project attachment, native syscall isolation, or G7 claim. G6 PR7 remains a separate integration gate. Usage/cost UNKNOWN. All publication scope is the reviewed experimental branch; main is untouched.

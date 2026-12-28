# MAP-03 synthetic import/include relation refresh

**Status: PASS_SYNTHETIC_RELATION_REFRESH_ONLY.** Exact integrated experimental base f205f0a93bfd69ba9ac5b27a09692ffc75108bf7; Pseudo Atlas pin 7f4dd29730a9a06b094765748c401f114e9e806a. Test source SHA-256: 3577ece98bdf3ca99813fd0696488d731579a306f2e69e86c2ed0d1c2abe0b9f (LF, as pinned by the MAP prototype attributes). Existing CPython 3.11.18, pinned local parsers, no installs or model/provider calls. This stays in the test-only prototype.

Adaptive Agent 3 identified N6 as overlapping: existing C++/TypeScript moved targets, unchanged TSX importer losing stale relation, clean target index parity. Its isolated rerun was blocked by the absent interpreter path; Dot reran N6 at the known exact interpreter and 1/1 passed. N6 continues to convert all READY files and validates vector reuse, not affected-only source conversion. A missing case was unchanged Python and C++ importers together while their targets move and are restored with changed bytes.

| Stage | Source conversions | Canonical packets | Reused vectors | Relation result |
| --- | ---: | ---: | ---: | --- |
| initial | 4 | 10 | 0 | both in-scope targets resolved |
| moved/deleted old paths | 4 | 12 | 4 | unchanged importers lose stale relation; unresolved .helper and rates.hpp; outside-root helper excluded |
| restored with changed bytes | 4 | 12 | 4 | exact current target relations and hashes restored |

Across all three stages the Python and C++ importer source hashes remain identical; target hashes are checked, old paths are absent when moved, and refreshed packet/vector/order equals clean target rebuild. Prior index remains unchanged. Test invocation: python -m unittest tests.map_snapshot_prototype.test_dependency_relations tests.test_n6_revision_reuse -v — **2/2 PASS, 0 FAIL, 0 SKIP**. The first attempted N6 rerun in the read-only sandbox had no writable temp directory; bounded writable synthetic fixture execution passed without changing real project data.

All READY files in MAP-03 were converted again; this is relation invalidation on a rebuilt structural index with derived vector reuse, not parser dependency cache invalidation, compiler/build semantics, cross-language translation, real host execution, syscall enforcement, or a wall-clock performance result. Actual usage/cost UNKNOWN. Next: verify safe dependency-aware cache invalidation before claiming affected-only conversion.

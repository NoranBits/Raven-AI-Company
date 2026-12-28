# G4 local-binding blind candidate runtime check

- Tested repository baseline: `1a80873ddaa9b983753b4cfaadec05021437510c` on `codex/g4-cpp-helloworld-blind`; Pseudo Atlas pin remains `7f4dd29730a9a06b094765748c401f114e9e806a`.
- Receiver: fresh projectless GPT-6 Luna Medium Standard thread `01a2b812-149c-71d1-ac01-96ae725f0e54`; the receiver saw only the frozen packet and used no tools.
- Candidate source is saved unchanged at `g4-i32-local-binding-blind-roundtrip/candidate.cpp`, SHA-256 `5a7fb8d370c043bf2e7465e1fd4c9f01f595a6661ade1600cd6a550417d79d57`. It compiled once with the already-installed Visual Studio 2026 Developer Command Prompt v18.13.2, MSVC x64 `/std:c++20 /EHsc /W4`, then ran once.
- Candidate exited 0; stdout was 5 raw bytes, SHA-256 `a784825176e865bc0601ddb5dcf4e9c7ea84e09dbbd007d46d3a916cd297e9ce`; stderr was empty. Raw stdout matched both separately saved original Python and C++ outputs byte-for-byte; both original exits were 0, their stdout hashes matched, and their stderr files were empty. Raw candidate files and machine-readable counts/hashes are in this directory's `candidate.stdout`, `candidate.stderr`, and `evaluation.json`.

## Interpretation boundary

This is an externally visible output/exit match for one fixture under the observed MSVC x64 environment. The frozen packet specifies `scope: module`; the candidate uses `entry-block`, so scope fidelity is a MISMATCH. The candidate also introduces a second `std::int32_t result` binding/read before output, beyond the packet's one binding/read. Therefore this is not full semantic preservation. The candidate explicitly uses `std::int32_t`; no claim is made beyond this target/environment. Flush timing was not instrumented, even though the candidate calls `std::flush`. No retries, source edits, or additional tests were performed. G4 remains PARTIAL. Provider usage and actual cost are UNKNOWN.

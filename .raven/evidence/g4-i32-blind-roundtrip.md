# G4 i32-add blind receiver evaluation

- Tested repository commit: `efb598b9fb9d66d8673866b332733e808012529a`, branch `codex/g4-cpp-helloworld-blind`.
- Receiver: fresh projectless GPT-6 Luna Medium Standard thread `01a2b7f6-5e0e-70b1-8f4a-0037e26f9322`; the receiver saw only the frozen 616-byte semantic packet, used no tools, and had no source or expected result.
- Frozen packet SHA-256 remained `6a71e5af19e7f8121814af6e59b946d78208f229bde42217ac4dac3a0a8f8144`.
- Candidate source is saved unchanged at `candidate.cpp`; SHA-256 `bf5d32794d7f55eda42a44955c92043e4571512025dfea0e2b947019d5912847`.
- The candidate was compiled once using existing MSVC 19.52.37032 x64 with `/std:c++20 /EHsc /W4`, then executed once. Exit status: 0. Stdout: 4 raw bytes, SHA-256 `24802d14cbd923f3fad2cd3d190720224ecfd7bb14df4041843b987761e8a977`; stderr: 0 bytes.
- Candidate stdout matched exactly both saved original outputs, `.raven/evidence/g4-i32-runtime-matrix/blind.py.stdout` and `blind.cpp.stdout`. Both original stderr files were empty and both original exits were 0. Candidate raw outputs are saved alongside the source as `candidate.stdout` and `candidate.stderr`.

## Interpretation boundary

Observed externally visible behavior matches the original fixture under this MSVC x64 environment. The candidate uses plain `int`; `sizeof(int)` was not measured in this one-compile/one-run scope. The result therefore does not establish portable fixed-width type preservation, and output equality does not prove equivalence for other inputs or environments. Flush behavior was not independently observed. No additional tests or execution runs were performed here. G4 remains PARTIAL; usage and cost are UNKNOWN.

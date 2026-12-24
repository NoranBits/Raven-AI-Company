# Raven progress matrix

Generated from the architecture graph, generation plan and regression fixture catalogue. The denominator is the versioned **example fixture catalogue**, not all possible behavior. No implementation or integration is inferred from design.

The three bars represent specified fixtures, independently attested implementation tests, and independently attested integration/host evidence. Zero accepted evidence means **not demonstrated**, not zero correctness. Current record source: `NOT_RUN`. The report reconciles existing module-status attestations; it does not execute tests, certify evidence, or initiate an AI.

![Three-stage progression](../Documentation/Visual/Raven-Progress.svg)

## Modules

| Module / gate | Specified | Verified implementation | Integrated evidence |
|---|---:|---:|---:|
| Ultimate authority | 5/5 (100.0%) | 0/5 (0.0%) | 0/5 (0.0%) |
| Strategic and technical boards | 2/2 (100.0%) | 0/2 (0.0%) | 0/2 (0.0%) |
| CEO / local coordinator | 2/2 (100.0%) | 0/2 (0.0%) | 0/2 (0.0%) |
| Workshop / shared backbone | 2/2 (100.0%) | 0/2 (0.0%) | 0/2 (0.0%) |
| Agent / worker unit | 2/2 (100.0%) | 0/2 (0.0%) | 0/2 (0.0%) |
| Decision cycle / CoALA | 6/6 (100.0%) | 0/6 (0.0%) | 0/6 (0.0%) |
| Budget and tool authority | 9/9 (100.0%) | 0/9 (0.0%) | 0/9 (0.0%) |
| Execution devices and platforms | 2/2 (100.0%) | 0/2 (0.0%) | 0/2 (0.0%) |
| Organization builder | 2/2 (100.0%) | 0/2 (0.0%) | 0/2 (0.0%) |
| Pseudo Atlas / code interpretation | 4/4 (100.0%) | 0/4 (0.0%) | 0/4 (0.0%) |
| File, folder and project builder | 2/2 (100.0%) | 0/2 (0.0%) | 0/2 (0.0%) |
| Documentation builder / crawler | 2/2 (100.0%) | 0/2 (0.0%) | 0/2 (0.0%) |
| Raven Memory Engine | 6/6 (100.0%) | 0/6 (0.0%) | 0/6 (0.0%) |
| Hybrid RAG / graph / search | 2/2 (100.0%) | 0/2 (0.0%) | 0/2 (0.0%) |
| Evidence, QA and pilot | 7/7 (100.0%) | 0/7 (0.0%) | 0/7 (0.0%) |
| Adapter builder / integration | 3/3 (100.0%) | 0/3 (0.0%) | 0/3 (0.0%) |
| Vector index / alternative database | 2/2 (100.0%) | 0/2 (0.0%) | 0/2 (0.0%) |
| Unique fixture catalogue | 60/60 (100.0%) | 0/60 (0.0%) | 0/60 (0.0%) |

## Generation gates

| Module / gate | Specified | Verified implementation | Integrated evidence |
|---|---:|---:|---:|
| Discovery & scope | 7/7 (100.0%) | 0/7 (0.0%) | 0/7 (0.0%) |
| Canonical records | 8/8 (100.0%) | 0/8 (0.0%) | 0/8 (0.0%) |
| Memory Engine | 7/7 (100.0%) | 0/7 (0.0%) | 0/7 (0.0%) |
| Hybrid retrieval | 4/4 (100.0%) | 0/4 (0.0%) | 0/4 (0.0%) |
| Pseudo Atlas & knowledge | 9/9 (100.0%) | 0/9 (0.0%) | 0/9 (0.0%) |
| Control Core & budgets | 35/35 (100.0%) | 0/35 (0.0%) | 0/35 (0.0%) |
| Integrated Raven | 13/13 (100.0%) | 0/13 (0.0%) | 0/13 (0.0%) |
| Host attachment | 5/5 (100.0%) | 0/5 (0.0%) | 0/5 (0.0%) |

Gates may share fixtures, so never add their denominators. A passing isolated unit suite is separate evidence until mapped to the relevant fixture IDs and exact source/dependency revision. See [current checkpoint](../CONTINUE.md), [quality guide](Quality-Guide.md), and [module-status schema](../Organization/contracts/Module-Status.json).

Refresh: `python Documentation/scripts/generate_progress_matrix.py`; `--check` verifies generated views; `--json` emits the structured view. An authorized host can supply validated module status records via `--evidence <file> --revision <commit> --dependency-fingerprint <verified fingerprint>`; the renderer never writes or promotes evidence.

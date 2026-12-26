# G3 semantic SDK compatibility checkpoint

**Observed:** 2026-12-26 04:04 UTC
**Scope:** Install the already pinned SurrealDB Python SDK into the existing CPython 3.11.18 semantic environment so the frozen semantic regression can later be prepared. This is environment setup only, not G3 semantic acceptance.

## Pre-install state

- Target: `.raven/cache/g3-semantic-venv/Scripts/python.exe` (CPython 3.11.18, Windows x86-64).
- Existing model stack: `sentence-transformers==5.6.1`, `torch==2.16.0+cpu`, `pydantic-core==2.50.5`.
- `pydantic_core._pydantic_core` imported from the existing `cp311-win_amd64` extension.
- Missing: `surrealdb`, `aiohttp`, `requests`, `websockets` and their uncached installed dependency closure.
- Existing wheelhouse: `.raven/cache/g2-dependency/wheelhouse`. Its native dependency wheels were CPython 3.10 builds and were not used in the CPython 3.11 environment.
- `pip freeze` snapshot: `.raven/cache/g3-semantic-venv/.g3-sdk-install-before-freeze.txt` (47 distributions).
- Free disk space observed before download: 49,592,684,544 bytes.

## Downloaded wheels

All artifacts were selected from the exact PyPI project/version JSON metadata, downloaded from `files.pythonhosted.org`, and verified against both the metadata SHA-256 and published size before being moved into the existing wheelhouse. No source distributions or alternative versions were used.

| Wheel | Bytes | SHA-256 | PyPI license |
| --- | ---: | --- | --- |
| `aiohttp-3.14.5-py3-none-any.whl` | 279,517 | `efc21a454892828368b11c2c780de0ff8bc991f73f6b99c6b66e56205470929b` | Apache-2.0 AND MIT |
| `charset_normalizer-3.5.3-cp311-cp311-win_amd64.whl` | 212,879 | `cd5422fd4f8a7859846c9289e310dd95c0d1890c31819667942753e510f88f69` | MIT |
| `frozenlist-1.8.0-cp311-cp311-win_amd64.whl` | 44,064 | `ac913f8403b36a2c8610bbfd25b8013488533e71e62b4b4adce9c86c8cea905b` | Apache-2.0 |
| `multidict-7.1.0-cp311-cp311-win_amd64.whl` | 93,586 | `396ba9917fe489ec3a5942ae3e29e91324c8b9956f371f7e124c971c71379e7a` | Apache-2.0 |
| `propcache-0.5.4-cp311-cp311-win_amd64.whl` | 46,268 | `e904d4d01f36bd6e197590be1533c44e06058771e0746dd073a8ebb3ef880858` | Apache-2.0 |
| `websockets-16.1.1-cp311-cp311-win_amd64.whl` | 180,239 | `7421fad442de870a8cbf2287d1cad7e706ece0dbfeba5e911df132cbdc1cb56a` | BSD-3-Clause |
| `yarl-1.25.1-cp311-cp311-win_amd64.whl` | 102,894 | `d7306dee25b8a0e737363f347362b875094b4dc4e367311470656ae420fdbf8e` | Apache-2.0 |

**Download total:** 959,447 bytes. Disk free space observed afterward: 50,627,133,440 bytes; the separate system readings are not attributed to this install.

Official release metadata: [aiohttp](https://pypi.org/project/aiohttp/3.14.5/), [charset-normalizer](https://pypi.org/project/charset-normalizer/3.5.3/), [frozenlist](https://pypi.org/project/frozenlist/1.8.0/), [multidict](https://pypi.org/project/multidict/7.1.0/), [propcache](https://pypi.org/project/propcache/0.5.4/), [websockets](https://pypi.org/project/websockets/16.1.1/), [yarl](https://pypi.org/project/yarl/1.25.1/).

## Offline plan and execution

The first pre-download dry run failed closed at `aiohttp>=3.14.0`; it changed no packages. After the seven verified wheels were added, this plan resolved successfully using the exact cached `surrealdb-3.0.0` wheel and existing dependency wheels:

```powershell
.raven/cache/g3-semantic-venv/Scripts/python.exe -m pip install --dry-run --no-index --no-cache-dir --only-binary=:all: --find-links=.raven/cache/g2-dependency/wheelhouse surrealdb==3.0.0
```

The plan selected the pinned SDK and only packages absent from the pre-install freeze. Existing `pydantic-core==2.50.5`, `typing-extensions==4.16.0`, and `idna==3.22` remained satisfied; no existing package was replaced or upgraded.

Executed the same command without `--dry-run`:

```powershell
.raven/cache/g3-semantic-venv/Scripts/python.exe -m pip install --no-index --no-cache-dir --only-binary=:all: --find-links=.raven/cache/g2-dependency/wheelhouse surrealdb==3.0.0
```

**Installed delta (14 previously absent distributions):** `aiohappyeyeballs==2.7.1`, `aiohttp==3.14.5`, `aiosignal==1.4.0`, `attrs==26.1.0`, `certifi==2026.11.20`, `charset-normalizer==3.5.3`, `frozenlist==1.8.0`, `multidict==7.1.0`, `propcache==0.5.4`, `requests==2.34.2`, `surrealdb==3.0.0`, `urllib3==2.8.1`, `websockets==16.1.1`, and `yarl==1.25.1`. The post-install freeze contains 61 distributions; all 47 pre-install freeze lines remain unchanged. Snapshot: `.raven/cache/g3-semantic-venv/.g3-sdk-install-after-freeze.txt`.

`pip check` result: **No broken requirements found.** With `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`, and `HF_DATASETS_OFFLINE=1`, isolated imports succeeded for `surrealdb==3.0.0`, `sentence-transformers==5.6.1`, `torch==2.16.0+cpu`, and `pydantic-core==2.50.5`. No model weights were loaded and no network was used by these imports.

## Boundaries and next step

- Provider usage and reliable CPU/RAM deltas: **UNKNOWN**.
- No SurrealDB engine rebuild, G2 service start, database access, frozen semantic query, host activation, push, or merge occurred.
- The pre-install freeze supports rollback by uninstalling only the 14 listed distributions; retain the shared wheelhouse artifacts. No pre-existing distribution needs restoration.
- Semantic inference and the frozen regression remain unverified. A separate exact service-operation approval is required before starting the existing G2 service and running that test once. G3 remains **MOSTLY COMPLETE**, not PASS.

## Bounded G2 attempt after SDK setup

**Observed:** 2026-12-26 (after SDK install; exact wall-clock stamp not captured). Dot approved one start/test/stop attempt against this exact existing store and the frozen six-test command. The pinned binary hash matched, the existing `data2` directory was present, port 8011 had no prior listener, and the service bound to `loopback port 8011`. The model revision was loaded locally in CPU mode (384 dimensions, offline flags); no provider call or model download occurred.

The focused command ran four `test_semantic_index` mechanics tests: all four passed. The two live semantic tests did not start because `SurrealMemoryPort.signin` returned `NotAllowedError: There was a problem with authentication` during `LiveSemanticRetrievalTests.setUpClass`. The test process therefore made no live retrieval query and did not verify semantic acceptance. The initial account binding was not accepted. The service process was stopped in `finally`, and verification showed port 8011 closed. No retry, credential change, database replacement or code change was made. Local provider usage: not applicable; current provider credit delta: **UNKNOWN**. A separate historical probe used a different local database; that evidence did not establish the binding for the target database.

**First-attempt outcome:** The frozen regression remained **BLOCKED / NOT RUN** because the initially attempted account was rejected. Dot later verified the historical account binding and approved the corrective operation below. Preserve the frozen query and 0.4 threshold.

## Corrective account-bound regression attempt

Dot verified from historical successful run records that the established local account and credential bind to the existing target database. A second exact start/test/stop operation was approved. Preflight again verified the pinned binary hash, existing store path, no competing process/listener, 7,114,530,816 bytes free RAM and 50,692,837,376 bytes free disk. The server process owned only the loopback test port; the CPython 3.11.18 semantic venv, cached model snapshot `e8f8c211226b894fcb81acc59f3b34ba3efd5f42`, and offline flags were used. No dependency or model download occurred.

The original six-test suite (`test_semantic_index` plus `test_g3_semantic_live`) ran once. Result: **5 passed, 1 failed**. The four semantic-index mechanics tests passed. `test_semantic_relevance_scope_citations_and_incremental_refresh` passed. The frozen real-source query test failed again at `semantic["accepted"]`: expected FILE version `187d66d0a8928f966d68bbc7f1d6f7201396666b573147829b2af553cf33a113` for `raven_core/budget.py` was absent, with precision@8 0.0, recall@8 0.0, 22 records and 38 chunks. The frozen query and 0.4 threshold were unchanged. Raw target/candidate similarities were not emitted by this failure path and remain **UNKNOWN**; no threshold-only explanation is established. Its recorded route time was 1,431,453,500 ns, vector build 1,387,350,500 ns. The passing positive fixture remained at similarity 0.496341; unauthorized and stale hit counts were 0; unrelated query returned UNKNOWN; hybrid accepted. Full test output: `.raven/runs/g3-retrieval-1/semantic-codex-corrective-measurement.log`.

The test runner made zero provider model calls (`provider_cost: NOT_APPLICABLE`); local CPU inference used the cached model. Actual provider credit delta: **UNKNOWN**. The service started for this test was stopped in `finally`; loopback port 8011 was verified closed. No code change, credential change, extra test, retry, engine rebuild, push or merge. G3 semantic acceptance remains **FAIL / unresolved**, not PASS. Preserve the failing result for Dot's next scoped decision.

## Post-tokenizer-fix frozen regression

The preceding failure was superseded by the Dot-approved `untruncated-v2` fix and one post-fix live run documented in [the tokenizer diagnostic](g3-semantic-tokenizer-diagnostic.md). The exact six-test suite passed 6/6; the frozen real-source query found the expected `raven_core/budget.py` FILE at rank 1 with similarity 0.430564, precision@8 0.333333 and recall@8 1.0 at the unchanged 0.4 threshold. The owned service PID was stopped and port 8011 closed. This closes the frozen semantic regression gate; G3 as a whole remains MOSTLY COMPLETE because authenticated host dispatch/delivery is still unavailable and unverified.

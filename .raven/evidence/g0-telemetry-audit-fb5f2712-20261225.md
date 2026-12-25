# Raven G0 Telemetry Audit

## Identity

- Source revision: `fb5f2712d71097e6a49a3cf9ff86c6a833636445`
- Evidence parent: `2a81de1d1a26b32aaaa63a314881231c5c4a66f5`
- Experimental branch: `noranbits-exp/telemetry-bootstrap`
- Scope: read-only audit plus the following isolated offline telemetry bootstrap.

## Baseline verification

- Active branch was `noranbits-exp/builder` at the clean `2a81de1d1a26b32aaaa63a314881231c5c4a66f5` checkpoint.
- Index and working tree were clean.
- Telemetry files matched their `fb5f2712` blobs:
  - `Architecture/Usage-Telemetry-and-Adaptive-Budget.md`
  - `raven_telemetry/usage.py`
  - `raven_telemetry/summary.py`
  - `tests/test_usage.py`
  - `Organization/Recursive-Company-and-Budget.md`
  - `Organization/contracts/Task-and-Memory.md`

## Findings

- G0 starts telemetry at inventory and capability discovery. G2 later reconciles bootstrap evidence. G5 is the intended durable ledger gate.
- `raven_telemetry/usage.py` normalizes supplied Codex, Copilot and Claude JSONL. No model call or private prompt inspection occurs.
- `raven_telemetry/summary.py` deduplicates stable records and preserves latest cumulative session snapshots.
- Eight synthetic usage tests pass; live provider binding, host capture and transactional ledger remain NOT RUN.
- No G0 measurement exists in Raven. The UI's 9.27-session-credit and 10.0M input/9.3M cached values are aggregate session totals, not per-gate evidence.
- Per-run UTC/monotonic timings, historical cache percentages and per-gate credits remain UNKNOWN.

Sources:
- `Architecture/Usage-Telemetry-and-Adaptive-Budget.md:1-70`
- `raven_telemetry/usage.py:1-145`
- `raven_telemetry/summary.py:1-75`
- `tests/test_usage.py:1-55`
- `Architecture/Generation-State-and-Handoff.md:4-18`
- `Organization/contracts/Task-and-Memory.md:21-37`

## Version discrepancy

The pinned SurrealDB commit declares `4.1.0-nightly`, while Raven's integration note describes Python SDK 3.0.0 with engine 4.0 and a LICENSE identifying SurrealDB 3.0. Exact engine/SDK compatibility remains UNKNOWN.

## Preserved original failures

- G2 accidental malformed hash: command exit 1, retained as an accidental fixture failure.
- G4 printed `missing_evidence_verifies=False`: not a test; excluded.
- G5 one-line Python syntax error: command exit 1.
- G5 PowerShell here-string syntax error: command exit 1.
- Unquoted `HEAD^{}`: reproduced exit 128; original exit UNKNOWN.

## Session totals

- 9.27 session credits
- 10.0M rounded input
- 9.3M rounded cached
- Historical per-run usage: UNKNOWN
- This is not a RAG benchmark or savings measurement.

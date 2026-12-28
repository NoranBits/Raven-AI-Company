# G5 Standard credit rate extension (2026-12-28)

Official source: [OpenAI Help Center, ChatGPT rate card](https://help.openai.com/en/articles/12642688-chatgpt-rate-card-for-plus-pro-and-business), retrieved 2026-12-28. Rates are credit estimates per million tokens, not API dollars, actual charges, or percentage of the included usage allowance. Standard speed only; Fast and other unsupported speed/plan scopes remain UNKNOWN. Keep previous Luna and Copilot snapshots immutable.

| Exact model | Uncached input | Cached input | Output | Cache write |
| --- | ---: | ---: | ---: | ---: |
| GPT-6 Luna | 2.5 | 0.25 | 12.5 | 0 |
| GPT-6.3 Astra | 200 | 10 | 1000 | 0 |

Astra/Luna Standard ratios: 80x for uncached input and output, 40x for cached input. The estimator selects only an exact provider/model with a supplied snapshot and explicit supported speed. It partitions input once and does not add reasoning output twice. Example synthetic 10,000 inclusive input tokens (5,000 cached), 1,000 output: Astra 2.05 credits; Luna 0.02625 credits. Actual debit is UNKNOWN without compatible provider-reported cost. No private account/session data is published here.

Initial test of the new rate row was rejected by the existing Luna-only model guard (`unsupported_or_missing_exact_model`). Replaced that literal model check with exact provider/model matching against supplied snapshots; unlisted Copilot Astra and unsupported Fast speed remain UNKNOWN. `tests.test_rate_estimator`, `tests.test_usage_budget`, `tests.test_session_budget`, `tests.test_usage_memory`: 42 tests, 40 PASS / 2 environment-gated SKIP. Evidence does not establish a provider's actual usage allowance, live host budget enforcement or any paid purchase.

Operating lesson: reserve expensive review models for compact evidence-based decisions, reuse deterministic local tests, avoid repeated full-context inspection, and retain separate measured token deltas and rate-card estimates. Do not equate estimate with invoice or remaining usage. Actual host/agent roles remain separate from model names and rate entries.

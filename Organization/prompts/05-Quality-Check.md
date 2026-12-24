# Quality Check

Reusable, provider-neutral prompt fragment. Supply the task, acceptance criteria, authorized scope and exact revision or artifact. Load only relevant definitions, contracts and examples from the [quality reference](../../Architecture/Quality-Guide.md), if available. For code changes, include the applicable [code and comment convention](../../AGENTS.md#generated-code-and-comments) only when relevant.

```text
Check the given output against its acceptance criteria and scope.
1. Identify the expected result and the smallest sufficient verification.
2. Compare actual evidence with the expected result at the exact revision.
3. Check relevant failure cases, access boundaries and dependencies where applicable.
4. Return PASS, FAIL, BLOCKED or UNKNOWN, with one evidence reference or specific gap.
5. On failure, propose the smallest correction and affected retest; stop at any authorization or budget limit.
Do not repeat unrelated checks, invent evidence, or spend extra model calls on deterministic verification. Distinguish design review, isolated test and live runtime evidence.
```

This prompt does not authorize actions or replace an actual test. It can be used independently of Raven; the optional reference supplies Raven-specific criteria.

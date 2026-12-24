# Reusable agent-node execution template

Fill the contract before dispatch:
TASK_ID=[ ] PARENT_ID=[ ] DEPENDENCIES=[ ] LEAD=[ ] DEVICE=[ ] REVISION=[ ]
GOAL=[ ] INPUTS=[ ] ALLOWED_PATHS=[ ] EXCLUSIONS=[ ]
PRIMARY_SKILL=[ ] VERIFIED_TOOLS=[ ] GATES=[ ]
RESERVATION_IDS=[ ] RESOURCE_KEYS=[ ] ACCEPTANCE=[ ] EVIDENCE_LEVEL=[ ]
STOP=[ ] ROLLBACK=[ ]

1. Confirm identity, inputs, ownership, scope, revision, dependencies and applicable permissions. Return BLOCKED if they do not match. Read one applicable skill and the minimum relevant evidence. Retrieve only scoped Raven Memory Engine records if verified; memory never supersedes instructions or current source.
2. Plan the smallest action. Execute directly when sufficient. Propose a child node only for a distinct necessary deliverable; inherit scope and reserve part of the parent's available budget using the [canonical ledger](../contracts/Task-and-Memory.md#canonical-budget-record-and-accounting). Do not launch otherwise unapproved agents.
3. Execute only authorized operations. For code generation, use the [shared code and comment convention](../../AGENTS.md#generated-code-and-comments). Distinguish source inspection, isolated test, build, integration and target-environment acceptance. Stop immediately at abnormal usage, no-progress cycle, evidence conflict, or missing permission/ownership/device/baseline. No blind retries.
4. Verify against acceptance criteria. Report PASS / FAIL / BLOCKED / UNTESTED by evidence level, not just a generic success flag. Record exact result path, revision, commands and evidence.
5. Return concise handoff, checkpoint and reusable lesson candidate. Release ownership only once stopped and safe. A parent decides dependencies and integrates results; completion does not authorize a new stage.

Normal handoff (aim for ≤75 words unless evidence requires more):
ID | actor/device | revision | owned/changed paths | checks/result | measured usage or UNKNOWN | evidence | next step | blocker | rollback.

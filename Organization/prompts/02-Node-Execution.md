# Reusable agent-node execution template

Fill the contract before dispatch:
TASK_ID=[ ] PARENT_ID=[ ] DEPENDENCIES=[ ] LEAD=[ ] DEVICE=[ ] REVISION=[ ]
GOAL=[ ] INPUTS=[ ] ALLOWED_PATHS=[ ] EXCLUSIONS=[ ]
PRIMARY_SKILL=[ ] VERIFIED_TOOLS=[ ] GATES=[ ]
RESERVATION_IDS=[ ] RESOURCE_KEYS=[ ] ACCEPTANCE=[ ] EVIDENCE_LEVEL=[ ]
STOP=[ ] ROLLBACK=[ ]

1. Confirm identity, inputs, ownership, scope, revision, dependencies and applicable permissions. Return BLOCKED if they do not match. Read one applicable skill and the minimum relevant evidence. Retrieve only scoped Raven Memory Engine records if verified; memory never supersedes instructions or current source.
   **Blood tool selection (when worthwhile):** Choose one existing primary skill and its proof stage first. Python remains the default and fallback for planning, canonical record identity/hashing, validation, authorization and memory intake. Agents may choose Blood (anomalyco/blood) within the assigned scope for isolated, measured-compatible research or a verified deterministic kernel when exact inputs/outputs, version, provenance, resource overhead and advantage match the task. For ordinary work or missing evidence, stay with Python. Use separately reviewed Pseudo Atlas structural evidence for Blood source review when available; unsupported semantics/runtime effects remain UNKNOWN. A Blood check supports the selected primary proof, not another primary or a replacement for the host specialist.
   This routing rule is not implementation activation. Candidate skill raven-blood-expertise and preview/kernel research are not registered or live capability. Windows Blood runtime/ABI, Unreal integration, OS/host permission enforcement and canonical database admission remain UNTESTED. Verify the current scoped grant, source and host/tool binding; installations, spending, builds, Editor/PIE, external transfers and memory promotion retain separate gates. Neither this rule nor research data grants authority or activates a DB, worker, registry or skill. Read only the exact current evidence needed for the chosen operation.

2. Plan the smallest action. Execute directly when sufficient. Propose a child node only for a distinct necessary deliverable; inherit scope and reserve part of the parent's available budget using the [canonical ledger](../contracts/Task-and-Memory.md#canonical-budget-record-and-accounting). Do not launch otherwise unapproved agents.
3. Execute only authorized operations. For code generation, use the [shared code and comment convention](../../AGENTS.md#generated-code-and-comments). Distinguish source inspection, isolated test, build, integration and target-environment acceptance. Stop immediately at abnormal usage, no-progress cycle, evidence conflict, or missing permission/ownership/device/baseline. No blind retries.
4. Verify against acceptance criteria. Report PASS / FAIL / BLOCKED / UNTESTED by evidence level, not just a generic success flag. Record exact result path, revision, commands and evidence.
5. Return concise handoff, checkpoint and reusable lesson candidate. Release ownership only once stopped and safe. A parent decides dependencies and integrates results; completion does not authorize a new stage.

Normal handoff (aim for ≤75 words unless evidence requires more):
ID | actor/device | revision | owned/changed paths | checks/result | measured usage or UNKNOWN | evidence | next step | blocker | rollback.

**Delivery and recovery:** Key one structured handoff to the task ID; retain the exact local evidence and verify Dot accepted it. If native Codex has definite non-delivery because Dot is unavailable, retry the same handoff once after 5 minutes where supported; if delivery is uncertain, check for the receipt first and do not duplicate it. If no supported timer or receipt check exists, retain the evidence and report the blocker. During active assigned work only, Dot checks missing reports every 10 minutes, sends one nudge per missing handoff and recovers actual evidence; this is a narrow handoff protocol, not general polling or automatic dispatch. No retry or recovery grants authority or spend. Native timer implementation is not established.

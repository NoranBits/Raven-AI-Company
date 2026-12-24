# Question trees — hierarchical discovery and targeted investigation

Question trees are structured, finite inquiry plans with evidence and stop conditions. They are not unlimited conversational prompts or hidden model reasoning. There are two complementary trees.

## Launch clarification (shared owner questions)

Use this compact entry check before either launch mode. Read the actual repository identity, roots, branch/revision, dirty state, existing manifest, accepted owner decisions and host capabilities first. Reuse verified answers; ask the actual owner only for unresolved facts or authority.

1. **Mode and target:** BUILD_RAVEN (this Raven checkout only), ACTIVATE_HOST (a separately approved target project), or discovery-only if identity, scope or permission is missing. Confirm the specific repository/root if ambiguous; never infer permission from its presence or a fork/submodule relationship.
2. **Goal and acceptance:** What result is wanted, and what observable evidence will count as done?
3. **Scope and authority:** Which roots, read/write/tool/network operations and consequential decisions are approved? External project activation or installation is a separate approval; unknown permission blocks affected actions.
4. **Budget and stop conditions:** What spending, model-call/time, recursion and retry limits apply? Missing limits block paid/recursive dispatch; retain an approved read-only path where available.

When a material decision remains, offer concise selectable alternatives (normally two to four, including a recommendation, impact, and cost if relevant), plus free text. Record the confirmed answer with scope, revision, provenance and approval reference in the existing question/decision record; do not ask again unless evidence or authority changes. Resolve safe technical evidence questions independently. This is a shared entry check, not a new mode, agent, or separate database.

## A. Builder understanding tree (bottom-up coverage)

Start with the project purpose; recursively inspect only eligible children.
- Root: What does the project do? What is the actual snapshot? What are the main entry points, responsibilities and externally connected systems?
- Folder: What belongs here? Which responsibilities are distinct? What enters/leaves this folder? Which siblings or packages does it depend on?
- File: Which symbols/data/config does it define? What imports or references are present? What does it expose? Which tests/evidence cover it?
- Symbol: What are the input, output, precondition, state transitions, side effects, calls, error states and dependency edges?
- Block: What happens first/next? What condition decides a branch? What are all alternatives? What repeats, what changes, when does it stop? What exceptions and early exits exist?
- Documentation check: Which versioned language/library/engine documentation specifies this construct or capability? Does the implementation follow it or override it? What is still unknown?
- Synthesize: Which child records support the parent summary? Which evidence links remain unresolved?

Every question has a record ID, parent question/node ID, status, scope, source or documentation pointer, short answer, evidence classification, remaining budget and stop condition. Check against actual source; mark unsupported answers UNKNOWN, don't fill the tree with speculation. Parent summaries aggregate only supported findings and clearly marked unresolved items.

## B. Goal investigation tree (task-driven search)
A user goal creates one root question, e.g. "Why does a specific behavior change?"
1. Query the canonical hierarchy and hybrid indexes. Has a current, directly relevant answer already been validated?
2. YES: retrieve the exact small answer, source link and version. Check current source if necessary; stop when the acceptance criteria are met.
3. NO: choose the smallest discriminating next question. Examples: Where is input consumed? Which state owns the decision? Does the next component receive that value? Is the active instance actually bound? Is this documented for the actual version?
4. Each unresolved question may fan out only into distinct, evidence-producing child questions. Traverse only the relevant graph neighborhood. Reserve child budget, avoid repeating a visited question on the same revision, do not send whole context to each branch. Independent approved research can continue if one branch blocks; dependencies wait.
5. On answer, record result and evidence tier; merge upward. If evidence conflicts, add ONE targeted check or mark conflict; never endlessly retry. Stop on no new evidence, budget limit, missing permission, or sufficient verified answer. Ask the human only for an unresolved design decision, access or approval.

### Context-driven branch expansion

The same inquiry pattern applies to an existing or proposed agent, board, workshop, component, adapter, or builder improvement; roles and model vendors are not fixed specializations. New evidence selects the next applicable question:

- What is the desired responsibility, expected output and acceptance evidence? Does an existing capability cover it without duplication?
- What inputs, tools, data and host capabilities are actually available and verified? What is missing or uncertain?
- Is creating or changing this logical unit within the accepted mandate, capability grant, budget and stop conditions? Is actual agent dispatch separately authorized and supported?
- If allowed, what is the smallest reversible implementation or configuration, and how can a positive and negative fixture verify it? If not, reuse an authorized alternative, defer, or request the missing decision.
- Record verified results, failures, avoided approaches and remaining gaps. A builder or prompt improvement is a versioned candidate, tested against independent acceptance criteria before approved promotion; it cannot change authority or permission rules by itself.

Reuse prior confirmed answers only where their context and revision still apply. Generate child questions only for new evidence gaps; stop repeated, unsupported or unauthorized branches. This applies the existing record and budget contracts, not an additional question system.

## Record fields
Question_ID | Parent_Question_ID | Linked_Record_ID | Revision | Question_Text | Purpose | Needed_Evidence | Search_Scope | Status (OPEN/ANSWERED/UNKNOWN/CONFLICT/BLOCKED/STALE) | Answer_Summary | Evidence_Refs | Result_Kind | Reserved_Budget | Next_Question_or_Stop.

Coverage questions remain reusable templates. Task investigation trees are dynamically formed and versioned. Neither constitutes an authority to execute a tool or change code. Use a visited key (question intent + record + revision) to collapse repeated inquiries; keep contradictory answers separately with provenance until reconciled.

## Search integration
Known answers are searchable as small question/answer records attached to their canonical nodes. Exact symbol search, lexical and vector search, bounded graph traversal and folder hierarchy all resolve to the same IDs. Version-matched source and documentation are stronger than a remembered answer. When a linked source or document changes, mark its answered questions stale, refresh only affected questions and ancestors, then rebuild derived indexes as needed. This is a reusable knowledge layer: it records what was established, not the model's private chain of thought.

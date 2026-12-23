# Owner Agent as a strategic board member
Design update, 2026-12-23. This supersedes any implication that one AI must sit alone at the top. It does not replace the human owner or grant new authority.

## Confirmed by the owner
The Owner Agent itself participates in a strategic board. It carries the actual owner's expressed goals and decisions, and participates in the same recursive AI organization as other agents. The owner further clarified that owner, strategic/professional boards, CEO, workshop and agent units are recursively composable; owner roles can sit above boards and be members of their local strategic boards. The human is ultimate authority. Exact portfolio topology remains configurable. See [Recursive company and budget](Recursive-Company-and-Budget.md).

## Proposed decision design
- Human owner remains actual authority, ultimate goals, approved budgets and consequential permission gates. Owner Agent is an accountable representative, not autonomous legal/financial owner or permission source.
- Owner Agent reads accepted goal, priority, decision and constraint records; proposes strategic direction to board, marks uncertain or inconsistent intent, requests the human only for material unresolved decisions/approval. It cannot grant consent on the human's behalf.
- Board is a logical coordination group with owner, technical, resource, and quality perspectives as candidate members. Distinct seats may share a model or use deterministic criteria, no default paid multi-agent council.
- Board receives small verified packets from domain boards/CEOs via Workshop, resolves cross-domain priorities and boundaries, and emits decision record (scope, rationale/evidence, owner constraint, resulting goal, allocated budget, acceptance and escalation). Ordinary technical decisions remain lower down. Direct tools for file edits/search/calculation stay in workers; board has only required coordination/decision/memory interfaces.
- No new execution paths, authorization, budget or permissions by hierarchy; escalate high-impact changes and unresolved disagreement. Stop if authority scope is unclear.
- Strategic board can itself be part of a larger organization in principle. Its exact superior topology and portfolio composition remain configurable; the recursive owner–board–CEO–workshop–agent organization is confirmed.

## Flow
Human owner → confirmed intent record → Owner Agent (member of strategic board) ↔ other board perspectives → budgeted goal to domain board/CEO → workshop → workers/tools → verified evidence back to boards. Store decision history with source/owner provenance separately from hypotheses and AI suggestions.

See [Board and Workshop](Board-and-Workshop.md) and [consolidated session handoff](../DESIGN-HANDOFF.md).

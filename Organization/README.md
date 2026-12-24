# Raven AI Company — design package v0.2
2026-12-23 | **Proposal, not an installed system.**

## Getting started
1. Open **Raven-AI-Company-Visual-Guide.pdf**. This historical visual guide describes the human goal, CEO, recursive units, task network, knowledge graph, local memory, devices and stops.
2. Select an available, authorized AI agent, verify the actual checkout, and activate [the Raven bootstrap](../.raven/START.md) for a scoped goal. The historical CEO prompt **prompts/01-CEO-Bootstrap.md** starts with read-only discovery and a plan for approval.
3. Do not start every AI at once. The CEO prepares the first task and an appropriate device/tool prompt.
4. Run subsequent phases only within owner-approved scope. This package has no executable deployer and installs nothing.

## Package map
- prompts/01-CEO-Bootstrap.md — bootstrap instruction for the shared system designer (EN)
- prompts/02-Node-Execution.md — agent prompt usable at every level (EN)
- prompts/03-Knowledge-Mapper.md — build a behavioral graph from source (EN)
- prompts/04-Owner-Input.md — convert natural-language request into actionable task (EN)
- contracts/Task-and-Memory.md — task, event, knowledge and resource contract
- contracts/Control-Plane.md — local controller, dashboard, multiple devices and integration boundaries
- examples/Movement-Dry-Run.json — illustrative proposed Raven task graph, not observed runtime
- Sources.md — existing Raven references, PMB documentation and uncertainties

## Agreed starting point
The owner states the goal. The historical default coordinator was Copilot, with Codex able to take over by owner assignment and Ludus specialized in authorized Editor work. The current Raven design is agent/platform-independent. A device is not an agent: actions require verified capability and authority. Each node runs the same small workflow, branching only as needed. The initial system can operate through one local or manual coordination interface without continuous background AI. PMB-inspired memory integration, cross-device automation and exact cost retrieval remain unverified.

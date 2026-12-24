# Runtime reference principles — agentloop and elizaOS
2026-12-24 local. User wants principles only, not additional platforms or copied systems. Read-only review of the user's forks. No deployment, dependency, execution, installation, or benchmark.

## agentloop: control of the execution cycle
Source [NoranBits/agentloop](https://github.com/NoranBits/agentloop), [loop.py](https://github.com/NoranBits/agentloop/blob/main/agentloop/loop.py), tree 647ed2c9b8da56db646274417174c192d461b2f4.
- Small Python thread-based runner: functions receive predecessor result and optional shared loop state; independent lifecycle controls start, pause, unpause, step, stop. A good conceptual separation of orchestration and work.
- Static review caveat: pause is checked after executing a step, so an initially paused loop can run first; step signal is checked after pause wait, not to release a paused loop; stop is cooperative, join times out after 10s; no guaranteed immediate termination between all steps or inside an active action. No durable checkpoint, budget or cancellation proof established. Do not copy implementation as safety mechanism.
- Raven principle: deterministic lifecycle state machine, one allowed step after validated step token, checkpoint each completed step, pause before next operation, STOPPING until actual stop verified, no lease released early. Pre-check scope/permission, remaining budget and stop condition at each action boundary. On restart resume from last verified result with idempotent task IDs. Each action result is the next scoped input. No continuous polling or model calls on unchanged state.

## elizaOS: modular runtime (TypeScript / JS)
Source [NoranBits/eliza](https://github.com/NoranBits/eliza), tree dbc1e7bb0f647d957c346d9782bc7d2127223dc8. README advertises a Bun/Node TypeScript platform; inspected selected runtime/type files, not complete repository/runtime test. The AgentRuntime is the orchestrator of one running agent, with roles/config, pluggable model handlers and database adapter, not an actual LLM itself.

| Component | Purpose, from inspected source | Raven principle |
|---|---|---|
| Character blueprint | [agent.ts](https://github.com/NoranBits/eliza/blob/main/packages/core/src/types/agent.ts#L36-L107) identity, system/templates, bio, examples, topics/knowledge, plugins, settings | Typed agent profile/role and scoped instructions; no secrets in memory or public config |
| Runtime | [runtime.ts](https://github.com/NoranBits/eliza/blob/main/packages/core/src/runtime.ts#L260-L320) plugin registration, initialization and capability registration | Common reusable node runner with capability registry, scope and lifecycle |
| Plugin | [plugin.ts](https://github.com/NoranBits/eliza/blob/main/packages/core/src/types/plugin.ts#L60-L102) groups optional actions/providers/evaluators/models/services/adapter/tests | Swappable small interfaces, not an all-in-one dependency |
| Provider | [components.ts](https://github.com/NoranBits/eliza/blob/main/packages/core/src/types/components.ts) data provider returns text, values, structured data; [composeState](https://github.com/NoranBits/eliza/blob/main/packages/core/src/runtime.ts#L1671-L1777) selects providers, caches by message ID and combines state | Retrieve compact evidence for specific task; filter scope/revision first, use named providers only when warranted |
| Action | components.ts action has name, description, validator, handler, structured result | Allowlisted operation; deterministic permission/scope/budget gate, then handler and explicit result. Validation not authorization by itself |
| Evaluator | [runtime.ts](https://github.com/NoranBits/eliza/blob/main/packages/core/src/runtime.ts#L1288-L1330) validates evaluator applicability then calls handlers | Verify only relevant evidence; no blanket model critic after every action |
| Memory + model | [memory.ts](https://github.com/NoranBits/eliza/blob/main/packages/core/src/types/memory.ts), runtime memory calls delegate to storage adapter; model use through registered handlers | Adapter to canonical scoped Workshop / own Raven Memory Engine (selected SurrealDB backend); route eligible model if needed, log actual/unknown usage |
| Message service | [default-message-service.ts](https://github.com/NoranBits/eliza/blob/main/packages/core/src/services/default-message-service.ts#L270-L575) stores message (checks ID), queues embedding, off/muted gate, composes context, rule vs ambiguous model decision, single-shot vs multistep, actions and evaluators | Decide whether to respond/act at all; use direct route when sufficient; validate outcome and store short useful evidence. |

### Human-level Eliza flow
Message → memory and dedup → initial context/profile/providers → should-respond gate (rules first, small model for ambiguous cases) → simple response or selected multi-step path → actions (validation and handlers) → evaluator(s) → memory/log. It supports model and storage adapters and plugin-provided capabilities. Observed code includes a check for outdated response before sending and follow-up provider selection, not proof of our budget model or safety guarantees.
The fork's default-style composeState can invoke numerous nonprivate/nondynamic providers in parallel and evaluator checks may also fan out. For Raven, narrowly select providers, use revision/scope-aware caches, restrict concurrency and run only necessary evaluators; do not mirror global message embedding or every memory/log by default. Local worker uses tools, higher board consumes aggregate; same logical interface, not all tools everywhere.

## Related research principles only
- [CoALA](CoALA-Integration.md): memory/action/decision cycle per active unit, adaptive deliberation.
- [LLMCompiler](https://arxiv.org/abs/2312.04511): planner, ready-task dispatcher, executor; use dependency-aware scheduling only when independent operations really benefit, not unlimited fan-out.
- [Reflexion](https://arxiv.org/abs/2303.11366): use verified task feedback to store a concise episodic lesson and avoid repeating failure, no constant reflection or blind rule rewriting.
- [MemGPT](https://arxiv.org/abs/2310.08560): memory tiers and deliberate context loading; keep active task context small, retrieval on demand; not expanding actual model window.
- [Voyager](https://arxiv.org/abs/2305.16291): reusable tested skills as a library; only approved promotion and safe tool interfaces for Raven.
Do not install these packages or bring in every approach; the above are candidate design principles. Combine into the existing company, builder and memory design only after a small measured experiment. Do not count benchmarks from the research as evidence of Raven savings.

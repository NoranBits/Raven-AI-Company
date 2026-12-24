# Evidence and references

Historical host-project audit references (read-only examples, not required Raven inputs):
- [AGENTS.md](https://github.com/NoranBits/CreatRPGPT/blob/dev/AGENTS.md)
- [AI-Base.md](https://github.com/NoranBits/CreatRPGPT/blob/dev/Docs/Raven/AI-Base.md)
- [AI-Team.md](https://github.com/NoranBits/CreatRPGPT/blob/dev/Docs/Raven/AI-Team.md)
- [Skill-Registry.md](https://github.com/NoranBits/CreatRPGPT/blob/dev/Docs/Raven/Skill-Registry.md)
- [Raven-Workflow.md](https://github.com/NoranBits/CreatRPGPT/blob/dev/Docs/Raven/Raven-Workflow.md)
- [Task-Board.md](https://github.com/NoranBits/CreatRPGPT/blob/dev/Docs/Raven/Task-Board.md)

These currently describe a single task owner/writer per path, approved gates, adaptive lead transfers, and separate proof levels. Proposed automation requires review of those rules. Do not assume older audit status represents the current local Windows checkout.

[PMB upstream](https://github.com/oleksiijko/pmb) and [documentation](https://docs.pmbai.dev/) describe local SQLite durable memory, rebuildable search indexes, hybrid lexical/vector/graph recall, project indexing, MCP connection and optional team mode. Earlier Raven audit reported configuration but no working recall; this package makes no claim that PMB is connected. Provider usage availability varies; record only reported usage. Current design uses the [Raven Memory Engine](../Knowledge-Builder/SurrealDB-PMB-Integration.md) with local SurrealDB. All multi-device diagrams and task examples are design proposals, not measured capacity or installed functionality.

# Acquisition, hybrid memory and retrieval (RAG)
Design extension, 2026-12-23. **The selected engine/vector model and full runtime remain unverified.** A separate local, source-backed ingest and retrieval slice has been implemented and measured on the pinned PMB reference. No installation, model training, public documentation crawl, durable memory, or new external project activation is implied. Language/engine/vendor agnostic. Keep [record contract](Record-Contract.md), [documentation binding](Documentation-Binding.md) and [question trees](Question-Trees.md) authoritative.

## One pipeline, distinct responsibilities
| Layer | Role | Candidate / primary reference | Decision |
|---|---|---|---|
| Source inventory | Discover files, packages, manifests, versions, exclusions | Git snapshot and deterministic inventory | Required |
| Structural extraction | Preserve nesting, branch/loop syntax, source ranges | [Tree-sitter](https://github.com/tree-sitter/tree-sitter); compiler/language-specific symbol adapters for semantic resolution | Candidate; syntax alone cannot resolve all references |
| Documentation acquisition | Fetch relevant public official docs, links, clean content | [the pinned Crawl4AI release](https://github.com/NoranBits/crawl4ai/commit/7fc14a5a715636cebb0cb1620be55b292f3db910), Apache-2.0, self-hostable | Optional; ordinary HTTP/Markdown acquisition first |
| Knowledge builder | Explain source as hierarchical pseudocode, bind official docs and evidence, typed dependency graph | HHKB contracts | Required |
| Durable memory | Records, validated lessons, versions, hierarchy and provenance | [Raven Memory Engine](SurrealDB-PMB-Integration.md), selected local SurrealDB backend; reuse audited PMB memory components | Selected design; runtime unverified |
| Exact search | Names, paths, signatures, configuration keys | Canonical metadata/symbol index | Required |
| Lexical search | Exact technical words and error messages | SurrealDB native full-text search (verify pinned engine); SQLite FTS5 reference alternative | Use one implementation, not both unnecessarily |
| Semantic search | Natural-language intent to relevant pseudocode | [Sentence Transformers](https://www.sbert.net/examples/sentence_transformer/applications/semantic-search/README.html), PMB local vectors; standalone vector store only if needed | Candidate; avoid duplicate embeddings |
| Relationship search | Dependencies, ownership, where data travels | Canonical typed edges, bounded graph traversal | Required; no separate graph server needed for the pilot |
| Hierarchical search | Root → folder → file → symbol → block | Canonical parent links and summaries | Required |
| RAG | Retrieve and assemble a small evidence-backed context before generation | [Original RAG paper](https://arxiv.org/abs/2005.11401) | Required retrieval workflow, not another database |
| GraphRAG | Query using graph relationships and possibly aggregated graph summaries | [Microsoft GraphRAG](https://github.com/microsoft/graphrag) | Optional reference approach, not required package; expensive model-driven indexing to be measured |
| Agent memory | Record evaluated decisions, tests, reusable solutions | Own Raven Memory Engine; selected PMB policy patterns | Only verified evidence, separate from authorization |

## Information flow
```mermaid
flowchart TD
    A["Source files, packages, manifests"] --> B["Structural adapters"]
    A --> C["Actual language / engine / library versions"]
    C --> D["Public official documentation"]
    D --> E["Acquisition: HTTP or Crawl4AI"]
    B --> F["Knowledge Builder: pseudocode + summaries"]
    E --> F
    F --> G["Canonical versioned records + graph"]
    G --> H["Exact / lexical / vector / graph / hierarchy"]
    H --> I["Hybrid RAG: filter, rank, deduplicate"]
    Q["Goal / question tree"] --> I
    I --> J["Small evidence packet"]
    J --> K["Agent / model"]
    K --> L["Verified result / reusable lesson"]
    L --> G
```

## Public documentation adapter
Start with version-confirmed official URL/heading from the manifest or verified runtime. Prefer existing versioned raw Markdown or ordinary HTTP for simple pages. For JS-heavy or linked manuals, evaluate local Crawl4AI: bounded BFS or relevance-directed crawl, same-domain allowlist, depth/page/time/concurrency limits, cache and incremental refresh. Use deterministic extraction (headings, Markdown, HTML selectors, links, code blocks) before any model call. No need for the optional hosted subscription. Record URL, anchor, actual document version, fetch timestamp, content hash, source and license/usage constraints; keep short paraphrases and precise references. Accept only relevant public pages, respect access and crawl policies, stop on blocks, treat remote text as untrusted data rather than instructions. No secrets, private source or credentials sent to a crawler service. Bind each documentation record to the applicable source node and distinguish documented behavior from observed source/runtime. Do not copy entire manuals or scrape the general Internet without a goal.

## Retrieval routing (RAG)
1. Take a question with project, revision, scope, permitted sources and remaining budget.
2. Known identifier? Prefer exact path/symbol, then lexical terms. Broad question? Begin with folder or project summaries. Conceptual question? Use semantic vectors. Dependency question? Traverse typed edges from a resolved node. Combine as useful; avoid running everything for every question.
3. Filter unauthorized, stale or version-incompatible records; rank, fuse and deduplicate by canonical ID; optionally add a small set of evidence-linked neighbors and docs. Respect context cap and answer sufficiency. Explicitly label disagreements.
4. Send only the compact relevant summary, pseudocode, source references, documentation links and unknowns to the model. If evidence is insufficient, expand a bounded question tree or inspect exact source. No invented answer or unbounded search.
5. Verify answer against evidence; save a lesson only if justified. A retrieved prior lesson is not proof of present behavior. Re-index changed/deleted records, not the whole corpus. RAG does not train a model or expand its context limit.

## Low-resource pilot
First validate the selected SurrealDB adapter behind Raven's own canonical Memory Engine on the same small fixture. PMB's native retrieval is a reference/isolated benchmark only; do not add a redundant datastore, vector or graph service. Separately test a small permitted documentation crawl, no LLM by default. Measure coverage, correctness of source/version links, retrieval relevance, context tokens, wall time, peak RAM, disk size and model calls, including index refresh and zero-result queries. Compare exact, lexical, vector, hierarchy and hybrid variants; validate graph/RAG claims rather than assuming improvement. Stop at budget, failure or sufficient evidence. Scale to another folder only after quality and resource gates pass. No code, installation, agent dispatch or spending is authorized by this design.

### Current isolated ingest evidence (not a G2/G6 pass)

The local Python flow `raven_knowledge.flow` inventories the authorized source
root, records per-folder coverage, withholds suspected secret content, converts
Python through the pinned Pseudo Atlas submodule, segments Markdown by headings,
and preserves supported data/text as source-linked records. Records contain
content hashes and line ranges; relative imports are marked OBSERVED, while
uncertain non-relative links remain HYPOTHESIS. Unsupported formats are
PARTIAL, binary or excluded content is reported, and folder totals include
descendants. The index offers exact, lexical, deterministic hash-TF-IDF,
bounded graph and folder hierarchy routes. Its vectors are explicitly
NON_SEMANTIC. The local artifacts are hash-checked and reloaded against the
live source, but remain `LOCAL_REBUILDABLE_ARTIFACT_NOT_DURABLE_MEMORY`.

On the pinned PMB source snapshot, 532 inventory entries (531 tracked files
plus the `.git` marker) were accounted for: 472 converted, 49 partial, eight
metadata-only and three excluded. There are 5,156 records and 42,838 pseudocode
instructions. Of 12 pre-registered answerable questions, the expected source
was in the fused top 8 for 10, and first for five (MRR 0.5174); all six
pre-registered unanswerable questions returned UNKNOWN. One answerable
circuit-breaker question also returned UNKNOWN despite its expected file at
rank 6. The redaction question's expected file was withheld for suspected
secret content, and the backup question did not place its expected guide in
the fused top 8. `EVIDENCE_FOUND` is not a correctness verdict.

The fixed question set was committed before its first PMB ingest; a second
ingest produced identical record, vector and index fingerprints. This is
reference-project evidence, not proof that arbitrary new repositories can be
acquired safely or that every discovered material can be structurally
converted. The emitted per-folder coverage and omitted/partial reasons are the
acceptance surface; unsupported files must not be silently promoted to
complete pseudocode.

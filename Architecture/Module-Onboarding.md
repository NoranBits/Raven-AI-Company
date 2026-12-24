# Module onboarding and scaling

One module contract and one canonical graph entry; no provider-specific module
or new runtime instance is inferred from registration. The module's own
Markdown describes responsibility, inputs/outputs, authority, failure
handling and evidence. The graph owns module IDs and directed relationships.
Generated lists, connection sections and visual maps are not independent edits.

Register the new module and its gate/fixture links; add a glossary entry only for a genuinely new concept. The generated [quality reference](Quality-Guide.md) derives module and gate checklists automatically.

## Reusable template

Create `Architecture/Modules/<id>.md` with these sections (replace placeholders,
keep scope explicit):

```markdown
# <display-number> · <name>
[↑ Architecture index](../README.md)

**DESIGN ONLY / NOT RUNNING.**

## Responsibility
<One responsibility and boundary; existing capability or measured gap?>

## Inputs and outputs
- Input: <record, scope, revision and prerequisites>
- Output: <typed artifact, evidence and result>
- Tools / permissions: <minimum scope and actual capability>

## Connections
<!-- Generated from the canonical graph. Do not edit by hand. -->

## Runtime question graph
<How does it select the next step, terminate, report, and avoid loops?>

## Example (hypothetical, not executed)
<Small observable positive or expected-denial case.>

## Failure handling
<Retry bound, rollback or explicit blocker; preserve prior evidence.>

## Related sources
<Versioned contracts and actual source references.>
```

Register one new row in [Architecture-Graph.json](Architecture-Graph.json).
Its ordered fields are:

`[id, display_number, name, category, icon, short, behavior, example,
input, output, context, risk, unknown, related_source_paths]`.

Use a stable unique ID and number, and one existing category
(`governance`, `operations`, `builders` or `knowledge`). Register each genuine
directed edge once as `[from_id, to_id, relation, meaning]`. Record the
request and the return as separate edges when they are real; do not invent
a loop just to satisfy the diagram. If an external component is only a
reference, do not register it as an operational module.

## Acceptance and generated outputs

1. Inspect the canonical contracts and existing modules first; prefer
   extending an existing responsibility when it covers the goal. New
   dependencies require exact provenance and license review.
2. Add the module contract, graph entry, meaningful edges, assignment to
   the appropriate [generation gate](../.raven/generation-plan.json) and
   independently expected positive/negative
   [regression examples](Regression-Fixtures.json). A new gate, if needed,
   must preserve the acyclic dependency order. Bound runtime feedback.
3. Run `python Documentation/scripts/generate_module_views.py` from the
   repository root. This generates the module index, connection sections
   in both endpoint Markdown files and localized visual maps.
   Optional localized display text lives separately; missing or changed
   text falls back to the current English source, never stale topology.
   Run the same command with `--check --links` to detect stale derived output and invalid local links.
   Fix invalid endpoints, missing feedback paths, gate or fixture coverage
   before accepting. A registration is not runtime or test evidence.
4. Execute the affected real tests within scope and update
   [CONTINUE.md](../CONTINUE.md) / runtime evidence with the actual results.
   For a changed submodule update the approved Git pin and its linked
   contract. Refresh the [Connection Atlas](../Documentation/Visual/README.md)
   from the committed source revision; Docusaurus also rebuilds locally
   from the same generated graph. No extra AI or paid calls for rendering.
5. Apply [change-driven maintenance](Generation-State-and-Handoff.md#change-driven-maintenance)
   to subsequent changes, preserving evidence and avoiding duplicate data.

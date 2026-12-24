"""One derived quality reference; no additional execution, model calls or database."""
import posixpath

GLOSSARY = "Architecture/Glossary.json"
VIEW = "Architecture/Quality-Guide.md"

def link(label, path, origin=VIEW):
    file, sep, anchor = path.partition("#")
    return f"[{label}]({posixpath.relpath(file, posixpath.dirname(origin))}{sep}{anchor})"

def render_quality(core, plan, fixtures, glossary, exists, read):
    modules = {n[0]: n for n in core["data"]}
    terms = glossary["terms"]
    if len({t["id"] for t in terms}) != len(terms):
        raise ValueError("Duplicate glossary term ID")
    for term in terms:
        if not term["modules"] or set(term["modules"]) - modules.keys():
            raise ValueError("Unknown or missing glossary module")
        if not exists(term["definition"].split("#")[0]):
            raise ValueError("Missing glossary definition")
    cases = {f["id"]: f for f in fixtures["cases"]}
    lines = ["# Raven quality reference", "",
        "<!-- Generated from the canonical graph, glossary, generation plan and regression fixtures. Do not edit. -->", "",
        "Design reference only. Check the current gate and affected modules; do not rerun unrelated checks. Read the actual contract and use the listed examples as seed cases, not proof of execution. Missing evidence is BLOCKED or UNKNOWN, never PASS. Authorized real tests remain separate.", "",
        "Before G2, read the versioned repository. After verified G2 cutover, index these same documents, stable IDs and exact source revisions in the sole Raven Memory Engine. Resolve current authorized revision and scope; do not create or maintain a second glossary database.", "",
        "Reusable prompt: "+link("Quality Check","Organization/prompts/05-Quality-Check.md")+". Open only the relevant checklist and its evidence.", "",
        "## Glossary", "",
        "| Term | Canonical definition | Related modules |", "|---|---|---|"]
    for t in terms:
        lines.append(f"| {t['term']} | {link('Definition', t['definition'])} | " + ", ".join(f"[{modules[m][2]}](#module-{m})" for m in t["modules"])+" |")
    lines += ["", "## Generation gates", ""]
    for g in plan["nodes"]:
        lines += [f"- [{g.get('display_title',g['id'])}](#gate-{g['id'].lower().replace('_','-')})"]
    for g in plan["nodes"]:
        lines += ["", f"### Gate {g['id'].lower().replace('_','-')}", "", f"**{g.get('display_title',g['id'])}**", "",
                  "Acceptance (read against actual evidence):", ""]
        lines += [f"- [ ] {s}" for s in g.get("acceptance",[])]
        lines += ["", "Contracts and templates: " + ", ".join(link(p,p) for p in g["contracts"]), "",
                  "Modules: "+", ".join(f"[{modules[posixpath.basename(p)[:-3]][2]}](#module-{posixpath.basename(p)[:-3]})" for p in g["modules"]), "",
                  "Example IDs (expected results in the "+link("fixture catalog","Architecture/Regression-Fixtures.json")+"):",""]
        for fid in g["example_tests"]:
            reason=g.get("cross_module_examples",{}).get(fid)
            lines.append(f"- `{fid}`"+(f" — {reason}" if reason else ""))
    lines += ["", "## Modules", ""]
    for mid,n in modules.items():
        path=f"Architecture/Modules/{mid}.md"
        lines += [f"### Module {mid}", "", f"**{link(n[2],path)}** — {n[5]}", "",
                 f"Inputs: {n[8]}", "", f"Outputs: {n[9]}", "",
                 "Gate checks: "+", ".join(f"[{g.get('display_title',g['id'])}](#gate-{g['id'].lower().replace('_','-')})" for g in plan["nodes"] if path in g["modules"]), "",
                 "Relevant definitions: "+(", ".join(link(t["term"],t["definition"]) for t in terms if mid in t["modules"]) or link("Module contract",path)), "",
                 "Example IDs: "+", ".join(f"`{f['id']}`" for f in cases.values() if f["module"]==path), "",
                 "Related sources: "+", ".join(link(p,p) for p in n[13] if exists(p.split("#")[0])), ""]
    return "\n".join(lines)+"\n"

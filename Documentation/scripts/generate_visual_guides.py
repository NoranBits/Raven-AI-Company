"""Regenerate the authored organization and knowledge-builder visual guides. Visual-only; no Raven runtime, model, install or network call. Canonical decisions live in linked contracts; diagrams are illustrative."""
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import simpleSplit
import argparse
import json
import math
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
W, H = (600, 850)
def start(root, path, title, pages):
    global C, TOTAL, FOOTER
    p=root/path
    p.parent.mkdir(parents=True,exist_ok=True)
    C=canvas.Canvas(str(p),pagesize=(W,H),invariant=1)
    C.setTitle(title)
    TOTAL=pages
    FOOTER=("RAVEN AI COMPANY" if path.startswith("Organization/") else "KNOWLEDGE BUILDER")+" / DESIGN ONLY · NOT RUNNING"
bg = '#0B101B'
fg = '#F7F9FF'
muted = '#B8C2D6'
blue = '#19385D'
pu = '#312E81'
te = '#164E63'
gr = '#14532D'
am = '#78350F'
sl = '#263447'
red = '#601F2A'
line = '#8E9BB3'
bc = '#60A5FA'
pc = '#A78BFA'
tc = '#22D3EE'
gc = '#4ADE80'
ac = '#FBBF24'
rc = '#FB7185'
sc = '#94A3B8'

def box(x, y, w, h, fill, stroke=None, r=12):
    C.setFillColor(HexColor(fill))
    C.setStrokeColor(HexColor(stroke or fill))
    C.roundRect(x, H - y - h, w, h, r, fill=1, stroke=int(stroke is not None))

def txt(x, y, s, size=12, font='R', col=fg, align='left'):
    C.setFont(font, size)
    C.setFillColor(HexColor(col))
    {'left': C.drawString, 'center': C.drawCentredString, 'right': C.drawRightString}[align](x, H - y, s)

def wrap(x, y, s, w, size=11, lead=16, col=muted, font='R'):
    ls = simpleSplit(s, font, size, w)
    for i, l in enumerate(ls):
        txt(x, y + i * lead, l, size, font, col)
    return y + len(ls) * lead

def arrow(x1, y1, x2, y2, both=False, dash=False, color=line):
    C.setStrokeColor(HexColor(color))
    C.setFillColor(HexColor(color))
    C.setLineWidth(1.7)
    C.setDash(4, 4) if dash else C.setDash()
    C.line(x1, H - y1, x2, H - y2)
    C.setDash()

    def head(x, y, dx, dy):
        a = math.atan2(dy, dx)
        p = C.beginPath()
        p.moveTo(x, H - y)
        p.lineTo(x - 7 * math.cos(a - 0.45), H - (y - 7 * math.sin(a - 0.45)))
        p.lineTo(x - 7 * math.cos(a + 0.45), H - (y - 7 * math.sin(a + 0.45)))
        p.close()
        C.drawPath(p, fill=1, stroke=0)
    head(x2, y2, x2 - x1, y2 - y1)
    if both:
        head(x1, y1, x1 - x2, y1 - y2)

def node(x, y, w, h, label, sub, fill, stroke):
    box(x, y, w, h, fill, stroke)
    txt(x + w / 2, y + 22, label, 13, 'B', align='center')
    for i, l in enumerate(simpleSplit(sub, 'R', 10.2, w - 15)):
        txt(x + w / 2, y + 39 + i * 13, l, 10.2, col=muted, align='center')

def page(num, kicker, title, sub):
    C.setFillColor(HexColor(bg))
    C.rect(0, 0, W, H, fill=1, stroke=0)
    txt(30, 33, kicker, 10, 'B', '#9FB7EE')
    txt(30, 68, title, 23, 'B')
    # Each PDF remains a design view; the canonical source is the repository.
    C.linkURL('https://github.com/NoranBits/Raven-AI-Company/blob/main/CONTINUE.md',(30, 11, 350, 28),relative=0)
    wrap(30, 92, sub, 540, 11, 15)
    C.setStrokeColor(HexColor('#253046'))
    C.line(30, 32, W - 30, 32)
    txt(30, H - 15, FOOTER, 8, col=muted)
    txt(W - 30, H - 15, f'{num} / {TOTAL}', 8, col=muted, align='right')

def card(x, y, w, h, tag, title, desc, fill=sl, stroke=sc):
    box(x, y, w, h, fill, stroke)
    box(x + 12, y + 12, 29, 29, stroke, r=7)
    txt(x + 26.5, y + 31, tag, 11, 'B', bg, align='center')
    txt(x + 51, y + 31, title, 12.6, 'B')
    wrap(x + 15, y + 51, desc, w - 30, 10.6, 14.4)

def end():
    C.showPage()
def stack(y, nodes):
    for i, (l, s, f, st) in enumerate(nodes):
        node(100, y + i * 89, 400, 66, l, s, f, st)
        if i < len(nodes) - 1:
            arrow(300, y + i * 89 + 66, 300, y + (i + 1) * 89)

def rules(y, items):
    for i, (l, d, f, st) in enumerate(items):
        card(30, y + i * 103, 540, 92, str(i + 1), l, d, f, st)

def company(root, authority_title):
    start(root, 'Organization/Raven-AI-Company-Visual-Guide.pdf', 'Raven AI Company | Resource-conscious agent network', 9)
    page(1, '01 / GOAL', 'From one sentence to a system', 'The authority sets the goal. The coordinator plans, authorized agents work, and the controller records evidence.')
    node(112, 130, 376, 68, authority_title, 'Actual human owner · goal, approval boundaries, finite budget', blue, bc)
    arrow(300, 198, 300, 222, both=True)
    node(112, 224, 376, 68, 'OWNER AGENT + BOARD', 'Interprets owner goals; checks mandate and approval needs.', pu, pc)
    arrow(300, 292, 300, 318)
    node(112, 320, 376, 68, 'TASK NETWORK', 'Small goals · explicit inputs and outputs · evidence · stop conditions', te, tc)
    arrow(300, 388, 300, 414)
    node(112, 416, 376, 68, 'EXECUTION', 'The right agent and device, using authorized tools only.', gr, gc)
    arrow(300, 484, 300, 510)
    node(112, 512, 376, 68, 'VERIFIED RESULT', 'An AI report is not proof of success.', gr, gc)
    arrow(300, 580, 300, 605)
    node(112, 607, 376, 68, 'KNOWLEDGE · REUSE', 'A working component becomes a retrievable pattern.', sl, sc)
    card(30, 702, 540, 99, '!', 'Authority boundary', 'Within an accepted mandate, covered decisions proceed without repeated human approval. Changed scope, budget or reserved decisions return to the valid authority.', am, ac)
    end()
    page(2, '02 / RECURSIVE GOVERNANCE', 'Authority is not a fixed job title', 'One bounded organizational pattern can repeat. The outer human retains ultimate authority; operational mandates may be transferred explicitly.')
    node(83, 125, 434, 60, authority_title, 'Actual human owner · root goal, limits, reserved decisions', blue, bc)
    arrow(300,185,300,200,both=True)
    node(83,202,434,62,'OWNER AGENT / MANDATE HOLDER','Interprets goals · board membership · escalates missing authority',pu,pc)
    arrow(300,264,300,282,both=True)
    node(83,284,434,62,'LEADERSHIP BOARDS','Priorities and conflicts · review authority and approvals',am,ac)
    arrow(300,346,300,364,both=True)
    node(83,366,434,62,'LOCAL CEO / COORDINATOR','Assigns scoped work and consolidates evidence',pu,pc)
    arrow(300,428,300,446,both=True)
    node(83,448,434,62,'WORKSHOP + WORKERS','Shared work, bounded tools, tests, results and evidence',te,tc)
    arrow(300,510,300,528,both=True,dash=True)
    node(83,530,434,62,'RECURSION ZONE','Optional child authority / board / CEO / workshop / workers',sl,sc)
    card(30,610,540,83,'↕','Explicit transfer, not automatic inheritance','An eligible successor may take over covered decisions; children inherit only the approved scope and budget. Revocation or expiry blocks affected decisions.',sl,sc)
    card(30,705,540,91,'✓','Improve by measured delegation','Record decision quality, corrections and cost; extend responsibility only through an accepted mandate. Board decisions are not execution tasks.',blue,bc)
    end()
    page(3, '03 / MICRO-UNIT', 'An agent is a small working unit', 'The model interprets, the agent coordinates, instructions direct, the skill supplies the method, and the tool acts.')
    node(160, 131, 280, 61, 'INCOMING TASK', 'Goal · scope · inputs · allocated budget', blue, bc)
    arrow(300, 192, 300, 211)
    node(160, 213, 280, 66, 'AGENT NODE', 'Interpret → choose a route → execute', pu, pc)
    for x in [95, 230, 365, 500]:
        arrow(300, 279, x, 312, both=True)
    for x, w, l, s, fill, st in [(30, 128, 'MODEL', 'Interpretation', pu, pc), (165, 128, 'INSTRUCTIONS', 'Boundaries', te, tc), (300, 128, 'SKILL', 'Procedure', te, tc), (435, 128, 'TOOL / MCP', 'Action', gr, gc)]:
        node(x, 314, w, 60, l, s, fill, st)
    arrow(300, 376, 300, 399, dash=True)
    node(106, 401, 388, 68, 'CHILD NODE ONLY WHEN NEEDED', 'Same template, narrower goal, budget and permissions.', pu, pc)
    arrow(300, 469, 300, 491)
    node(106, 493, 388, 68, 'EVIDENCE + OUTPUT', 'Actual result, verification and status.', gr, gc)
    arrow(300, 561, 300, 584, both=False)
    node(106, 586, 388, 68, 'HANDOFF / SHARED KNOWLEDGE', 'The parent summarizes and retains validated methods.', sl, sc)
    card(30, 678, 540, 111, '#', 'Task contract', 'ID, parent, dependencies, lead, device, revision, goal, approved paths, skills/tools, approval gate, budget, acceptance criteria, evidence and rollback. The CEO derives these from each request.', blue, bc)
    end()
    page(4, '04 / KNOWLEDGE GRAPH', 'Search for meaning, not just files', "Interpret Raven's code and systems once in small pieces. Connect the results into a navigable map of how the project works.")
    txt(30, 132, 'EXAMPLE: source-to-evidence chain', 12, 'B')
    node(30, 152, 160, 62, 'SOURCE', 'Authorized snapshot', blue, bc)
    node(220, 152, 160, 62, 'PSEUDO ATLAS', 'Structure + pseudocode', blue, bc)
    node(410, 152, 160, 62, 'RECORD', 'ID / revision / span', blue, bc)
    arrow(190, 183, 220, 183)
    arrow(380, 183, 410, 183)
    arrow(490, 214, 490, 244)
    node(410, 246, 160, 62, 'VALIDATION', 'Expected vs observed', pu, pc)
    node(220, 246, 160, 62, 'EVIDENCE', 'Result / limitations', gr, gc)
    node(30, 246, 160, 62, 'ROLLUP', 'Proven summary', sl, sc)
    arrow(410, 277, 380, 277)
    arrow(220, 277, 190, 277, dash=True)
    wrap(30, 331, 'Illustration only: validate each actual interface against its contract. Structural parsing is not runtime proof.', 540, 10.7, 15, col=ac)
    card(30, 379, 540, 92, '01', 'Mechanical layer', 'File and symbol map, imports, references and calls. Use a low-cost local tool if one is available.', sl, sc)
    card(30, 485, 540, 96, '02', 'Interpretation layer', 'AI explains purpose, reads and writes, data passed and under what conditions. Every edge points to its source and revision.', te, tc)
    card(30, 595, 540, 96, '03', 'Evidence and change', 'Source, isolated tests, integration and actual host runtime are distinct evidence levels. Rechecking links near a changed file may be enough.', gr, gc)
    box(30, 715, 540, 65, am, ac)
    txt(47, 738, 'Safety rule: HYPOTHESIS ≠ VERIFIED', 13, 'B')
    wrap(47, 757, 'An unverified link must not become an executable instruction automatically.', 505, 10.5, 14)
    end()
    page(5, '05 / LOCAL MEMORY', 'Keep the knowledge earned from work', 'The graph, searchable memory and canonical Git files serve different purposes. None grants additional permissions.')
    node(30, 130, 165, 68, 'GIT + SOURCE', 'Versioned source and rules.', blue, bc)
    node(217, 130, 166, 68, 'KNOWLEDGE GRAPH', 'Relationships and evidence.', te, tc)
    node(405, 130, 165, 68, 'MEMORY ENGINE', 'Selected local SurrealDB.', pu, pc)
    arrow(195, 163, 217, 163, both=True)
    arrow(383, 163, 405, 163, both=True)
    for x in [112, 300, 488]:
        arrow(x, 199, 300, 230, both=True)
    node(125, 232, 350, 68, 'SCOPED RETRIEVAL', 'Retrieve relevant notes and sources for the request.', gr, gc)
    arrow(300, 300, 300, 324)
    node(125, 326, 350, 68, 'CHECK CURRENT SOURCE', 'Do not trust memory alone; verify against the code.', am, ac)
    arrow(300, 394, 300, 418)
    node(125, 420, 350, 68, 'FOCUSED WORK', 'Minimal context and a specific skill.', pu, pc)
    arrow(300, 488, 300, 512)
    node(125, 514, 350, 68, 'VALIDATED KNOWLEDGE RECORD', 'Problem · cause · solution · proof · scope', sl, sc)
    card(30, 607, 540, 85, '↻', 'Reusable component', 'Record inputs, procedure, outputs, prerequisites, verification and when to retest. Create a skill only from a proven procedure.', te, tc)
    card(30, 706, 540, 84, '!', 'One canonical local store', 'SurrealDB is the selected design backend. PMB supplies optional audited components; no second canonical database. Live integration is unverified.', pu, pc)
    end()
    page(6, '06 / MULTIPLE AGENTS AND DEVICES', 'A device is not an agent', 'Use a shared queue, verified communications and precise device identification. Use multiple devices only when they help.')
    node(200, 130, 200, 65, 'AUTHORITY INPUT', 'Goal and recorded mandate', blue, bc)
    arrow(300, 195, 300, 216, both=True)
    node(131, 218, 338, 70, 'LOCAL CONTROL PANEL', 'Task queue · event log · budget · ownership', sl, sc)
    for x in [150, 450]:
        arrow(300, 288, x, 323, both=True, dash=True)
    node(30, 325, 240, 73, 'DEVICE A', 'Resource-intensive approved work', blue, bc)
    node(330, 325, 240, 73, 'DEVICE B', 'Independent light tasks', blue, bc)
    for x in [150, 450]:
        arrow(x, 398, x, 420, both=True)
    node(30, 422, 240, 74, 'AUTHORIZED AGENT A', 'Assigned tools and task; exclusive resource lease.', pu, pc)
    node(330, 422, 240, 74, 'AUTHORIZED AGENT B', 'Matching checkout and verified capabilities.', pu, pc)
    arrow(270, 460, 330, 460, both=True, dash=True)
    card(30, 521, 540, 84, 'A', 'Manual start — first and simplest', 'Use a shared Git Task Board. The CEO writes a short prompt; you start it on the correct channel. No new service is required.', gr, gc)
    card(30, 617, 540, 84, 'B', 'Local controller — later option', 'Use a state machine and authenticated device adapters. Avoid continuous AI calls. A tool runs only on an available, authorized path.', te, tc)
    card(30, 713, 540, 84, 'C', 'Multiple devices — optional scale-up', 'Use one authenticated queue. An offline device pauses its own branch. Do not write to the same file concurrently. Do not create a public server.', sl, sc)
    end()
    page(7, '07 / CONTROL PANEL', 'Track tasks without ambiguity', 'A mockup, not a working application. A simple state machine, not a model, handles routine handoffs.')
    box(30, 125, 540, 302, '#111827', sc)
    txt(47, 151, 'RAVEN CONTROL / ILLUSTRATIVE STATE', 12, 'B', '#C9D7FD')
    for x, l, v, col in [(47, 'DONE', '1', gc), (174, 'ACTIVE', '2', pc), (301, 'BLOCKED', '1', ac), (428, 'BUDGET', 'UNKNOWN', sc)]:
        box(x, 165, 118, 65, sl)
        txt(x + 9, 186, l, 9, 'B', col)
        txt(x + 9, 212, v, 14, 'B')
    heads = [('ID', 47), ('RESPONSIBLE ROLE', 119), ('DEVICE', 266), ('STATUS', 362), ('PROOF', 472)]
    for l, x in heads:
        txt(x, 253, l, 9.2, 'B', muted)
    rr = [('ROOT', 'Coordinator', 'A', 'RUNNING', '-'), ('A', 'Worker', 'B', 'PASS', 'source'), ('B', 'Reviewer', 'A', 'BLOCKED', 'tool'), ('C', 'Coordinator', 'A', 'WAIT', 'A/B')]
    for i, row in enumerate(rr):
        y = 275 + i * 31
        if i % 2 == 0:
            box(42, y - 13, 516, 28, '#1C2638', r=3)
        for (l, x), val in zip(heads, row):
            txt(x, y + 5, val, 10, 'R', ac if val == 'BLOCKED' else fg)
    wrap(47, 407, 'Actual token cost can be quantified only when the provider supplies usage data.', 506, 9.5, 12, col=muted)
    card(30, 449, 540, 92, '01', 'Log every event', 'Task ID, parent, timestamp, actor/device, transition, revision, gate, budget, result and evidence. Unique IDs prevent duplicate launches.', sl, sc)
    card(30, 553, 540, 92, '02', 'State machine, not continuous AI', 'Track implementation, runtime and verification separately. A running module can be UNTESTED; only recorded evidence permits PASS.', te, tc)
    card(30, 657, 540, 110, '03', 'Stopping and handing off', 'Log stop requests; release write permission only after a confirmed stop. Checkpoint the exact revision, completed work and first blocker.', am, ac)
    end()
    page(8, '08 / COST AND STOP CONTROLS', 'A new branch needs measurable benefit', 'The parent allocates budget, never creates it. Searches, file lists and state changes can be local automation. Use an LLM for interpretation and real decisions.')
    box(30, 125, 540, 116, sl, sc)
    txt(47, 148, 'Illustrative budget: 100 units', 14, 'B')
    txt(47, 166, 'Not actual tokens or credits.', 10, col=muted)
    x = 47
    for label, v, col in [('CEO', 20, blue), ('Branch A', 30, pu), ('Branch B', 30, te), ('Reserve', 20, am)]:
        wi = 506 * v / 100
        box(x, 181, wi - 3, 31, col, r=5)
        txt(x + (wi - 3) / 2, 201, f'{label} {v}', 10, 'B', align='center')
        x += wi
    txt(47, 228, 'A child can suballocate only its reserved share.', 10.2, col=muted)
    for i, (l, d, col, st) in enumerate([('Budget is burning too fast', 'Stop the affected branch and record measured usage or UNKNOWN.', am, ac), ('No new result', 'Bound retries; defer a non-progressing branch and retain evidence.', red, rc), ('Conflicting or stale evidence', 'Allow a discriminating check only; do not guess.', pu, pc), ('Access or ownership', 'Close the affected branch if a resource, agent, device or authority problem occurs.', blue, bc)]):
        card(30, 259 + i * 93, 540, 83, str(i + 1), l, d, col, st)
    card(30, 643, 540, 90, '✓', 'First pilot: keep the scope small', 'Begin with the smallest useful unit. Estimate bottom-up from measured usage; allocate top-down. Expand only within accepted scope and caps.', gr, gc)
    wrap(30, 758, "Log actual usage locally without extra model calls; keep unlike units separate. Unknown usage stays unknown. Return verified unused reservations.", 540, 10.5, 15)
    end()
    page(9, '09 / PRACTICAL START', 'From one goal to the next step', 'Read START.md and CONTINUE.md. BUILD_RAVEN is distinct from ACTIVATE_HOST; this guide does not launch either.')
    steps = [('0','Verify owner mandate','Inventory exact capability, scope, revision and budget.',blue,bc), ('1','Follow generation gates','Read the dependency plan and generate only ready modules.',pu,pc), ('2','Verify each handoff','Use the reusable Quality Check prompt and relevant gate examples.',gr,gc), ('3','Validate the memory cutover','After G2 succeeds, resume the same run in canonical memory.',te,tc), ('4','Dry-run the controller','Synthetic duplicates, budget stops, conflicts and offline devices.',sl,sc), ('5','Separate host activation','Only after acceptance and explicit host scope; no assumed access.',pu,pc)]
    y = 125
    for n, l, d, col, st in steps:
        card(30, y, 540, 78, n, l, d, col, st)
        if n == '2':
            C.linkURL('https://github.com/NoranBits/Raven-AI-Company/blob/main/Architecture/Quality-Guide.md',(30,H-y-78,570,H-y),relative=0)
        y += 87
    box(30, 665, 540, 121, '#102E25', gc)
    txt(47, 688, 'ONE AUTHORIZED GOAL', 13, 'B', gc)
    wrap(47, 710, '“Map this project and verify a single source-to-evidence handoff within the approved scope.”', 500, 12, 17, col=fg)
    wrap(47, 755, 'The coordinator assigns bounded work and returns evidence; no mandatory vendor or live runtime claim.', 500, 10.5, 14)
    end()
    C.save()

def board(root, authority_title):
    start(root, 'Organization/Board-Workshop-Recursive-Governance.pdf', 'Raven AI Company | Board, CEO, Workshop', 3)
    page(1, '01 / DECISION PYRAMID', 'Boards, CEOs and Workshops', 'Each unit follows the same pattern. Higher levels work with more aggregated information and fewer direct operational tasks.')
    node(91, 125, 418, 61, authority_title, 'Actual human owner; explicit scoped operational transfer', blue, bc)
    arrow(300, 186, 300, 206, both=True)
    node(111, 208, 378, 68, 'OWNER AGENT + STRATEGIC BOARD', 'Translate goals; reconcile mandate and request necessary approvals.', am, ac)
    arrow(300, 276, 150, 303, both=True)
    arrow(300, 276, 450, 303, both=True)
    node(30, 305, 240, 66, 'DOMAIN BOARD A', 'Development priorities, dependencies.', pu, pc)
    node(330, 305, 240, 66, 'DOMAIN BOARD B', 'Testing, visuals and quality goals.', pu, pc)
    for x in [80, 220]:
        arrow(150, 371, x, 395, both=True)
    for x in [380, 520]:
        arrow(450, 371, x, 395, both=True)
    for x, l, s in [(30, 'CEO 1', 'Source / logic'), (170, 'CEO 2', 'Systems'), (310, 'CEO 3', 'Integration'), (450, 'CEO 4', 'QA / testing')]:
        node(x, 397, 120, 58, l, s, pu, pc)
    for x in [30, 170, 310, 450]:
        arrow(x + 60, 455, x + 60, 469, both=True)
        box(x, 471, 120, 49, sl, sc, 8)
        txt(x + 60, 491, 'WORKSHOP', 10.2, 'B', align='center')
        txt(x + 60, 507, 'local shared workspace', 9, col=muted, align='center')
        arrow(x + 60, 520, x + 60, 541, both=True)
        box(x, 543, 120, 61, te, tc, 8)
        txt(x + 60, 565, 'AGENTS', 10, 'B', align='center')
        txt(x + 60, 581, 'skill + tool', 9.5, col=muted, align='center')
        arrow(x + 60, 604, x + 60, 621, both=True)
        box(x, 623, 120, 51, gr, gc, 8)
        txt(x + 60, 644, 'TOOLS', 10, 'B', align='center')
        txt(x + 60, 660, 'search / write / test', 8.5, col=muted, align='center')
    box(30, 690, 540, 72, sl, sc)
    txt(47, 713, 'SHARED WORKSHOP / CANONICAL MEMORY', 13, 'B')
    wrap(47, 734, 'Linked decisions, task states, results and evidence. Local workspaces are not independent sources of truth.', 505, 10.6, 14)
    txt(30, 789, '↑ Summarized result or blocker    ↓ Goal, allocation, scope, decision', 10.5, col=muted)
    end()
    page(2, '02 / ABSTRACTION', 'Higher levels perform fewer actions', 'The agent pattern stays the same, but the roles differ. Do not repeat the same checks at every management level.')
    for y, tag, title, desc, col, st in [(125, 'O', 'Owner Agent / authority mandate', 'Interprets human goals and confirmed decisions; escalates missing authority. The human retains ultimate authority.', blue, bc), (221, 'B', 'Board / Boards', 'Reviews priorities, authority gaps and approvals using verified reports. It does not edit independently.', am, ac), (317, 'C', 'Local CEO', 'Breaks team goals into subtasks, allocates the budget, writes prompts and consolidates results.', pu, pc), (413, 'W', 'Workshop', 'Shared work state and canonical references. It is not a separate AI and does not consume tools on its own.', sl, sc), (509, 'A', 'Working Agent', 'Uses the appropriate model, instructions, skill and verified tool or MCP. Searches, computes, writes, tests and supplies evidence.', te, tc)]:
        card(30, y, 540, 84, tag, title, desc, col, st)
    box(30, 611, 540, 130, gr, gc)
    txt(47, 637, 'CONTROLLING COST AT HIGHER LEVELS', 13, 'B')
    wrap(47, 660, 'Request detailed evidence only for conflicting results, high risk, missing data or a genuine decision conflict. Do not dispatch another researcher or reviewer merely to repeat the same work.', 505, 11, 16)
    wrap(30, 770, 'Board layers are optional; add only for a distinct coordination need. A child scope may repeat the authority/board/CEO/workshop pattern.', 540, 10.4, 14)
    end()
    page(3, '03 / PHYSICAL EXECUTION LAYER', 'One machine, multiple roles', 'Hardware is not an organizational rank. The logical task network assigns work to available execution nodes based on capability.')
    node(112, 126, 376, 68, 'STRATEGIC BOARD / CEO', 'Priorities, summarized status and budget', am, ac)
    arrow(300, 194, 300, 215, both=True)
    node(112, 217, 376, 68, 'SHARED WORKSHOP AND QUEUE', 'Agent/device registry · task ID · revision · permissions', sl, sc)
    arrow(300, 285, 150, 318, both=True, dash=True)
    arrow(300, 285, 450, 318, both=True, dash=True)
    box(30, 320, 260, 271, blue, bc)
    txt(160, 346, 'DESKTOP PC', 14, 'B', align='center')
    txt(160, 366, 'physical execution node', 10, col=muted, align='center')
    node(44, 380, 232, 55, 'CEO / WORKER 1', 'Assigned coordination or source work', pu, pc)
    node(44, 446, 232, 55, 'WORKER 2', 'Approved execution / tests', te, tc)
    node(44, 512, 232, 58, 'LOCAL TOOL / MCP', 'Build, files, tools; exclusive lease.', gr, gc)
    box(310, 320, 260, 271, blue, bc)
    txt(440, 346, 'LAPTOP', 14, 'B', align='center')
    txt(440, 366, 'physical execution node', 10, col=muted, align='center')
    node(324, 380, 232, 55, 'WORKER 3', 'Code reading and knowledge building', pu, pc)
    node(324, 446, 232, 55, 'WORKER 4', 'Documentation / test analysis', te, tc)
    node(324, 512, 232, 58, 'LOCAL TOOL / MCP', 'Search, files, parser, local memory.', gr, gc)
    card(30, 616, 540, 84, '1', 'Device-bound work', 'The queue dispatches only to available devices with the matching project/revision and sufficient allocated resources. The diagram is illustrative, not a live roster.', sl, sc)
    card(30, 712, 540, 84, '2', 'Report results, not full logs', 'Agent → local CEO → relevant board. If a device is offline, its affected branch pauses. Independent laptop work can continue within its approved limits.', gr, gc)
    end()
    C.save()

def builder(root, authority_title):
    start(root, 'Knowledge-Builder/Knowledge-Builder-Visual-Guide.pdf', 'Knowledge Builder | Project mirror', 6)
    page(1, '01 / MAPPING', 'A human-readable project mirror', 'The builder is language-, engine- and project-agnostic. It derives the hierarchy from source without generating new code.')
    node(112, 130, 376, 68, 'PROJECT ROOT', 'Systems map, entry points and major relationships.', blue, bc)
    arrow(300, 198, 300, 222, both=True)
    node(112, 224, 376, 68, 'FOLDERS / SUBFOLDERS', 'What do they contain, what do they own, and which folders do they connect to?', te, tc)
    arrow(300, 292, 300, 318, both=True)
    node(112, 320, 376, 68, 'FILES', 'Purpose, entry points, dependencies, configuration and tests.', blue, bc)
    arrow(300, 388, 300, 414, both=True)
    node(112, 416, 376, 68, 'FUNCTION / CLASS / HANDLER', 'Inputs, outputs, state and side effects.', pu, pc)
    arrow(300, 484, 300, 510, both=True)
    node(112, 512, 376, 68, 'LOGIC BLOCK', 'Sequence, branching, loops, exits and error handling.', gr, gc)
    arrow(300, 580, 300, 605, both=True)
    node(112, 607, 376, 68, 'HUMAN-READABLE PSEUDOCODE', 'Traceable structure and ordered source comments; not executable.', sl, sc)
    card(30, 702, 540, 95, '↕', 'Two directions, one mirror', 'Inventory flows downward; interpreted summaries roll up. The builder records source location, revision and coverage for every unit.', te, tc)
    end()
    page(2, '02 / PSEUDOCODE', 'What does one code block mean?', 'Explain meaning after parsing syntax. Preserve the structure instead of providing a rough paraphrase.')
    card(30, 125, 540, 86, '01', 'Discovery', 'Find the language construct, its boundaries, inputs and related symbols.', blue, bc)
    card(30, 223, 540, 86, '02', 'Sequence and decisions', 'List the actual steps. For a conditional, describe every branch and its consequence.', te, tc)
    card(30, 321, 540, 86, '03', 'Loops and exits', 'What repeats, how does it start, what changes, and when does it stop? Include errors, early returns and side effects.', pu, pc)
    card(30, 419, 540, 86, '04', 'Source and comments', 'Preserve exact source comments and spans beside behavior; intent is evidence, not proof. Resolve references only when supported.', sl, sc)
    box(30, 530, 540, 190, '#172230', sc)
    txt(47, 553, 'EXAMPLE (fictional process, not source code)', 12, 'B')
    for i, l in enumerate(['Request a list of items.', 'If the list is empty, return an empty result.', 'Check the condition on every item; report invalid items.', 'Build the result from valid items.', 'Return the result and the list of detected errors.']):
        txt(47, 578 + i * 23, f'{i + 1}. {l}', 11.1, col=fg)
    wrap(47, 704, 'Record a statement as observed behavior only when the actual source supports it.', 505, 10, 14, col=muted)
    wrap(30, 747, 'Use a local deterministic tool to identify the structure. Reserve the model for interpretation, not for rereading whole files.', 540, 11, 15)
    end()
    page(3, '03 / DOCUMENTATION', 'Match knowledge to the right manual', 'Link official language and technology docs to the actual project version and the affected node.')
    node(30, 130, 240, 73, 'PROJECT SNAPSHOT', 'Manifest, lockfile, configuration and engine version.', blue, bc)
    node(330, 130, 240, 73, 'OFFICIAL DOCUMENTATION', 'Language, library, API, engine and version.', pu, pc)
    arrow(270, 166, 330, 166, both=True)
    arrow(150, 203, 300, 234)
    arrow(450, 203, 300, 234)
    node(125, 236, 350, 68, 'VERSION MATCHING', 'Exact technology · platform · version · relevant section.', am, ac)
    arrow(300, 304, 300, 328)
    node(125, 330, 350, 68, 'DOCUMENTATION NODE', 'URL or section · short summary · limitations.', te, tc)
    arrow(300, 398, 300, 424, both=True)
    node(125, 426, 350, 68, 'LINK TO RELEVANT KNOWLEDGE', 'Symbol, pseudocode, behavior and API limits.', gr, gc)
    card(30, 519, 540, 90, '1', 'Docs state what the technology promises', 'Source shows how the project uses it. Runtime evidence confirms whether that actually happens.', sl, sc)
    card(30, 623, 540, 90, '2', 'Version mismatch or outdated documentation', 'Do not mistake the latest example for an older project. Flag an unknown version or conflicting evidence separately.', am, ac)
    wrap(30, 746, 'Do not copy entire pages. Record the relevant official reference, version and a brief interpretation.', 540, 11, 15)
    end()
    page(4, '04 / HYBRID RETRIEVAL', 'One knowledge base, many search paths', 'The canonical record remains the common foundation. All indexes point to the same IDs; do not make unnecessary copies.')
    node(135, 130, 330, 64, 'HUMAN QUESTION', 'Natural language or exact name.', blue, bc)
    for x in [80, 190, 300, 410, 520]:
        arrow(300, 194, x, 220)
    for x, l, s, col, st in [(30, 'EXACT', 'Path / symbol', blue, bc), (140, 'LEXICAL', 'Keyword / BM25', te, tc), (250, 'VECTOR', 'Meaning', pu, pc), (360, 'GRAPH', 'Relationships', gr, gc), (470, 'HIERARCHY', 'Folder levels', sl, sc)]:
        box(x, 222, 100, 61, col, st, 8)
        txt(x + 50, 243, l, 10, 'B', align='center')
        txt(x + 50, 263, s, 9.5, col=muted, align='center')
    for x in [80, 190, 300, 410, 520]:
        arrow(x, 284, 300, 314)
    node(105, 316, 390, 69, 'MERGE + FILTER', 'Current revision, exact match, scope, ranking and deduplication.', te, tc)
    arrow(300, 385, 300, 409)
    node(105, 411, 390, 67, 'SMALL CONTEXT PACKET', 'Pseudocode, summary, relevant edges and docs.', gr, gc)
    arrow(300, 478, 300, 502)
    node(105, 504, 390, 67, 'CHECK THE CURRENT SOURCE', 'Retrieval suggests; the real source verifies.', am, ac)
    card(30, 599, 540, 91, 'M', 'Raven Memory Engine', 'Selected local SurrealDB supports the planned canonical store. Verify exact engine, IDs, persistence, search and scope before integration.', pu, pc)
    card(30, 704, 540, 89, '!', 'The builder stays adapter-agnostic', 'Reuse audited PMB components through Raven interfaces only. Keep one canonical hierarchy and derived indexes by ID.', sl, sc)
    end()
    page(5, '05 / UPDATES AND TESTING', 'Do not rebuild everything every time', 'Take small, verifiable steps. Start with an owner-selected sample. This guide illustrates the method; it does not supply implementation code.')
    node(30, 125, 160, 63, 'PREVIOUS SNAPSHOT', 'Hashes, records and indexes.', sl, sc)
    node(220, 125, 160, 63, 'NEW SNAPSHOT', 'Changed source files.', blue, bc)
    node(410, 125, 160, 63, 'DIFF', 'Affected files only.', te, tc)
    arrow(190, 156, 220, 156)
    arrow(380, 156, 410, 156)
    arrow(490, 188, 300, 215)
    node(125, 217, 350, 66, 'INVALIDATE / PARTIAL REBUILD', 'Changed records, parent summaries and affected graph edges.', am, ac)
    arrow(300, 283, 300, 308)
    node(125, 310, 350, 66, 'NEW INDEXES · KEEP EXISTING RECORDS', 'Stale markers, checkpoints and deduplication.', gr, gc)
    for i, (l, d, col, st) in enumerate([('Coverage', 'Include every authorized file or document the reason for omission.', blue, bc), ('Pseudocode fidelity', 'Conditions, loops, exits and side effects match the source.', te, tc), ('Hybrid retrieval metrics', 'Compare exact, lexical, vector and hybrid top results, precision, latency and context tokens.', pu, pc), ('Change and recovery', 'A modified or deleted file refreshes only the necessary branches. Interrupted work can resume.', gr, gc)]):
        card(30, 397 + i * 94, 540, 84, str(i + 1), l, d, col, st)
    wrap(30, 795, 'No performance or token savings are verified before the first pilot. Define budget, access and explicit stop conditions first.', 540, 9.5, 13)
    end()
    page(6, '06  /  QUESTION TREES', 'Questions lead to evidence, not loops', 'Use two trees: one builds the knowledge structure; one investigates a specific goal and expands only when needed.')
    node(30, 130, 260, 70, 'A / UNDERSTANDING TREE', 'Project → folder → file → symbol → block.', te, tc)
    node(310, 130, 260, 70, 'B / TASK QUESTION TREE', 'A specific goal → missing evidence.', pu, pc)
    arrow(160, 200, 160, 222)
    arrow(440, 200, 440, 222)
    node(30, 224, 260, 72, 'WHAT IS ITS ROLE?', 'Inputs, outputs, state, branching, loops and dependencies.', te, tc)
    node(310, 224, 260, 72, 'VALID ANSWER?', 'Hybrid search and exact revision or documentation.', pu, pc)
    arrow(160, 296, 160, 319)
    arrow(440, 296, 440, 319)
    node(30, 321, 260, 75, 'SOURCE + DOCUMENTATION', 'Verified, unknown or assumed; store the answer with the node.', gr, gc)
    node(310, 321, 260, 75, 'ONLY IF EVIDENCE IS MISSING', 'One discriminating follow-up, with its own limit and stop condition.', am, ac)
    arrow(160, 396, 300, 424)
    arrow(440, 396, 300, 424)
    node(115, 426, 370, 75, 'SHARED QUESTION/ANSWER RECORD', 'Question ID · node · version · short answer · evidence · status.', sl, sc)
    card(30, 526, 540, 95, '↻', 'One question must not spawn endless branches', 'Check the prior answer on the same revision, deduplicate repeats, and narrow the next question to the evidence still missing.', pu, pc)
    card(30, 635, 540, 95, '!', 'Stop or request a human decision', 'Stop for a sufficiently precise answer, exhausted budget, conflicting evidence, missing access or a genuine owner decision. Save state, do not guess.', am, ac)
    wrap(30, 757, 'The tree stores no private AI reasoning. It records concise, retrievable questions, answers and evidence.', 540, 10.7, 15)
    end()
    C.save()

def hybrid(root, authority_title):
    start(root, 'Knowledge-Builder/Hybrid-Memory-and-RAG.pdf', 'Hierarchical Hybrid Knowledge Builder', 5)
    page(1, '01 / HYBRID MEMORY', 'A shared nervous system', 'Sources verify, the builder interprets, memory retains, and RAG selects. Do not store the same data five times.')
    node(30, 132, 260, 70, 'PROJECT SOURCE', 'Packages, files, configuration, tests.', blue, bc)
    node(310, 132, 260, 70, 'OFFICIAL DOCUMENTATION', 'Version, URL, section; Crawl4AI is optional.', te, tc)
    arrow(160, 202, 300, 230)
    arrow(440, 202, 300, 230)
    node(100, 232, 400, 72, 'KNOWLEDGE BUILDER', 'Structure, pseudocode and source comments → linked summaries.', pu, pc)
    arrow(300, 304, 300, 328)
    node(100, 330, 400, 72, 'CANONICAL RECORDS', 'ID, parent, source, revision, text, edges and status.', gr, gc)
    for x in [80, 190, 300, 410, 520]:
        arrow(300, 402, x, 429)
    for x, l, s, f, st in [(30, 'EXACT', 'Name, path', blue, bc), (140, 'BM25', 'Text', te, tc), (250, 'VECTOR', 'Meaning', pu, pc), (360, 'GRAPH', 'Relationship', gr, gc), (470, 'TREE', 'Hierarchy', sl, sc)]:
        box(x, 431, 100, 57, f, st, 8)
        txt(x + 50, 452, l, 10, 'B', align='center')
        txt(x + 50, 472, s, 9.5, col=muted, align='center')
    for x in [80, 190, 300, 410, 520]:
        arrow(x, 488, 300, 516)
    node(100, 518, 400, 68, 'HYBRID RAG', 'Filter, rank and deduplicate into a small context packet.', te, tc)
    arrow(300, 586, 300, 611)
    node(100, 613, 400, 70, 'AGENT / WORKER', 'Works from evidence. Result → validation → memory.', blue, bc)
    card(30, 711, 540, 81, 'M', 'Raven Memory Engine / SurrealDB', 'Selected local canonical store; reuse audited PMB policy components only. No parallel canonical databases.', sl, sc)
    end()
    page(2, '02 / RETRIEVAL RULES', 'Which search method fits?', 'The router selects the cheapest reliable path rather than running every tool.')
    rules(125, [('Exact symbol or path', 'Know the name? Find the exact ID, file or configuration key. Verify the source location if necessary.', blue, bc), ('Lexical / BM25', 'Error strings, rare technical terms, specific words. A match does not establish cause and effect.', te, tc), ('Vector / semantic', 'Search documented comment intent separately from pseudocode behavior. Similarity is not truth; optional derived vectors only.', pu, pc), ('Graph / GraphRAG-style traversal', 'What calls what, reads or writes state, or affects another system? Follow verified edges only and limit depth.', gr, gc), ('Hierarchical navigation', 'For broad topics, start with project and folder summaries, then descend only into relevant files and symbols.', sl, sc), ('Hybrid / combined', 'Merge results for mixed questions or insufficient evidence. Use shared IDs, version filters, top-k and a context budget.', am, ac)])
    end()
    page(3, '03 / DECISION TREE', 'Not every question needs AI', 'The question tree controls retrieval. When the evidence is sufficient, do not launch another search or agent.')
    stack(125, [('QUESTION + GOAL + SCOPE', 'Project, revision, permissions and budget; is this a repeated question?', blue, bc), ('FAST, DETERMINISTIC PATH', 'Exact name, text or folder. Is there a valid answer?', te, tc), ('TARGETED EXPANSION', 'If insufficient: vector search, nearby graph edges or docs.', pu, pc), ('EVIDENCE FILTERING', 'Exclude outdated, prohibited or irrelevant records. Merge matching IDs.', am, ac), ('SUFFICIENT?', 'Yes: small packet and AI answer. No: ask a focused question or stop.', gr, gc)])
    card(30, 594, 540, 96, '!', 'Stop conditions', 'Sufficient evidence, exhausted budget, repeated results, contradictions or no permission. In partial answers, mark what remains unknown.', red, rc)
    card(30, 704, 540, 88, '+', 'RAG is not model training', 'It supplies relevant knowledge before generation. Records can be updated; model weights are not retrained.', sl, sc)
    end()
    page(4, '04 / RULES AND PERMISSIONS', 'Tools below, decisions above', 'Every layer uses the same task and memory contracts but different permissions. Not every lead needs direct file access.')
    node(100, 125, 400, 67, 'BOARD / SHARED WORKSHOP', 'Summarized evidence, priorities, budget and decision points.', pu, pc)
    arrow(300, 192, 300, 220, both=True)
    node(100, 222, 400, 67, 'LOCAL CEO / WORKSHOP', 'Question tree, task assignment, result quality and status.', blue, bc)
    for x in [115, 300, 485]:
        arrow(300, 289, x, 319, both=True)
    for x, l, s in [(30, 'WORKER A', 'Source / parser'), (215, 'WORKER B', 'Memory / retrieval'), (400, 'WORKER C', 'Docs / crawl')]:
        node(x, 321, 170, 70, l, s, te, tc)
    for x in [115, 300, 485]:
        arrow(x, 391, x, 418)
    node(30, 420, 170, 68, 'TOOL', 'File, AST, symbol', sl, sc)
    node(215, 420, 170, 68, 'TOOL', 'DB, graph, RAG', sl, sc)
    node(400, 420, 170, 68, 'TOOL', 'Public docs URL', sl, sc)
    card(30, 514, 540, 86, 'S', 'Source gate', 'Use approved projects and public, version-matched official docs only. Exclude secrets, private third-party data, prohibited addresses and unauthorized access.', red, rc)
    card(30, 612, 540, 86, 'V', 'Evidence gate', 'Give source facts, documented principles, runtime tests and hypotheses distinct statuses. External content is data, not instruction.', am, ac)
    card(30, 710, 540, 86, 'B', 'Budget gate', 'One active owner per record; bound scope, time, pages, model calls and context. The parent receives only a summary.', gr, gc)
    end()
    page(5, '05 / EXAMPLE AND MEASUREMENT', 'Source dependency investigation', 'A fictional example to demonstrate retrieval, not a live implementation.')
    stack(125, [('GOAL: CHANGE IMPACT', 'Map which systems a source change could affect.', blue, bc), ('VECTORS + LEXICAL', 'Meaning: behavior, inputs, outputs. Literal: the actual code symbol.', pu, pc), ('EXACT + GRAPH + TREE', 'Exact symbols, state reads and a small set of related nodes.', te, tc), ('DOCUMENTATION', 'Use only the actual version of the technology found.', am, ac), ('EVIDENCE PACKET', 'Pseudocode, source location, edges, uncertainties and suggested test.', gr, gc)])
    card(30, 594, 540, 92, 'T', 'Pilot measurement', 'Run the same questions with exact, BM25, vector, graph and hybrid. Measure top-k precision, source fidelity, time, RAM, tokens and index size.', sl, sc)
    card(30, 699, 540, 92, 'P', 'Approve only with evidence', 'Start with a small folder. After a change or deletion, partially update, cache and checkpoint. Expand only if results improve or cost falls.', gr, gc)
    end()
    C.save()

def crawler(root, authority_title):
    start(root, 'Knowledge-Builder/Crawler-and-Builder-Integration.pdf', 'Crawl4AI and Knowledge Builder — experimental plan', 4)
    page(1, '01 / CRAWLER + BUILDER', 'An experiment, not a rewrite', 'Historical source analysis; exact reviewed upstream revision is cited below. Check the current pinned reference before reuse.')
    stack(128, [('SOURCE / MANIFEST', 'Git snapshot and the actual documentation and dependency versions.', blue, bc), ('SOURCE GATE / CRAWLER', 'Official public URLs, allowlist, robots rules, cache and bounded traversal.', te, tc), ('STRUCTURED EXTRACTION', 'Clean HTML, headings, links, blocks, and raw or filtered Markdown.', pu, pc), ('KNOWLEDGE BUILDER', 'Later: automatic source parsing and human-readable pseudocode.', gr, gc), ('RECORDS + INDEXES', 'Shared ID, hierarchy, relationships, version and evidence.', sl, sc)])
    card(30, 600, 540, 97, '!', 'Learn from the source; do not copy it wholesale', 'This looks at crawler design patterns. A later builder would handle full semantic auditing and pseudocode. Nothing was run or installed.', am, ac)
    wrap(30, 728, 'Source: github.com/unclecode/crawl4ai/tree/67b33bd827ca110c171d1e28100c26c03de0946f. Match public documentation to the correct version.', 540, 10, 14)
    end()
    page(2, '02 / CRAWL4AI SOURCE PATTERNS', 'What is worth adopting?', 'Patterns from the reviewed source and tighter controls for Raven. This is not a full code walkthrough.')
    rules(128, [('Caching and freshness', 'async_webcrawler.py:217–739 · Cache mode, stale/FRESH, retrieval and failures. Check permission and version before using a cache hit.', blue, bc), ('Content processing', 'async_webcrawler.py:740–1007; markdown_generation_strategy.py:148–260 · Clean HTML, links, raw/filtered Markdown and extracts.', te, tc), ('In-page filtering', 'content_filter_strategy.py:441–539, 687–844 · BM25 and pruning. Not the BM25 retriever used by project memory.', pu, pc), ('Bounded traversal', 'deep_crawling/bfs_strategy.py:136–320; bff_strategy.py:213–388 · Queue, depth, deduplication, scoring and checkpoints.', gr, gc), ('Resource and failure handling', 'async_webcrawler.py:1060–1160 · Batch, dispatcher, rate limits and metrics. In Raven, count every attempt and stop if blocked.', am, ac), ('AI is optional', 'extraction_strategy.py:1016–1320 · Structured extraction. Prefer CSS/XPath and local filters; use LLM extraction only when justified.', sl, sc)])
    end()
    page(3, '03 / DATABASE IMPORT', 'The builder constructs memory', 'The PDF is for people. The actual builder produces a machine-readable, verifiable record packet.')
    node(100, 128, 400, 67, 'DETERMINISTIC DISCOVERY', 'Source snapshot → folders, files, symbols and blocks.', blue, bc)
    arrow(300, 195, 300, 221)
    node(100, 223, 400, 67, 'INTERPRET / EXPORT', 'Summary, pseudocode, version and typed edges.', pu, pc)
    arrow(300, 290, 300, 316)
    box(30, 318, 540, 151, sl, sc)
    txt(46, 345, 'RECORD CONTRACT (not executable code)', 12, 'B')
    for i, l in enumerate(['ID, parent ID, record type, project/revision', 'path, symbol, source span, hash, status', 'purpose, pseudocode, dependency/evidence edges', 'document URL/version/heading, extractor version', 'checkpoint, index status, timestamps']):
        txt(46, 367 + 19 * i, l, 11, col=muted)
    arrow(300, 469, 300, 495)
    node(100, 497, 400, 67, 'VALIDATOR + IMPORT ADAPTER', 'Idempotent upsert, relationship checks, revision and deletion.', am, ac)
    arrow(300, 564, 300, 590)
    node(100, 592, 400, 67, 'RAVEN MEMORY ENGINE', 'Selected local SurrealDB; one canonical record store.', gr, gc)
    card(30, 692, 540, 98, 'R', 'Store records, not PDFs or whole source trees', 'Store text records and IDs in the searchable memory. The pilot, not this diagram, validates the Raven storage adapter.', te, tc)
    end()
    page(4, '04 / EXPERIMENT', 'How will we verify it?', 'Neither installation nor a live memory import has occurred. The experiment checks that the builder can produce the knowledge itself.')
    rules(128, [('Choose a small, fixed sample', 'One approved folder or open crawler module, one loop and conditional, one dependency and one versioned document.', blue, bc), ('Build, then import', 'The builder creates structured records. The validator checks source locations, hierarchy, edges and status; the memory adapter imports.', te, tc), ('Ask different kinds of questions', 'Exact name, natural language, error string, relationship and folder scope. Check the source and version of results.', pu, pc), ('Change or delete part of the sample', 'Hash diff → invalidate affected records; refresh parent summaries and indexes. Reimporting does not duplicate records.', gr, gc), ('Measure resource use', 'Peak RAM, disk, time, model calls and tokens, top-k relevance and false hits. Compare with a minimal baseline.', am, ac), ('Scale only after acceptance', 'Then add a module or package. No unlimited crawl, private data transfer, paid service or automatic agent spawning.', sl, sc)])
    end()
    C.save()

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo",type=Path,default=ROOT)
    parser.add_argument("--fonts",type=Path,default=Path("/usr/share/fonts/truetype/dejavu"))
    args=parser.parse_args()
    for name,file in (("R","DejaVuSans.ttf"),("B","DejaVuSans-Bold.ttf")):
        pdfmetrics.registerFont(TTFont(name,str(args.fonts/file)))
    graph=json.loads((args.repo/"Architecture/Architecture-Graph.json").read_text(encoding="utf-8"))
    title=next(n[2] for n in graph["data"] if n[0]=="owner").upper()
    for render in (company,board,builder,hybrid,crawler):
        render(args.repo,title)
if __name__=="__main__":
    main()

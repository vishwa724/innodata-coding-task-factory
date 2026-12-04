"""Fill the official Innodata submission template with the Coding Task Factory content.

Usage: python3 build_deck.py <run-dir> <out.pptx>
Reads <run-dir>/state.json for the task results so every number on the slides comes from the run.
"""
import json
import sys
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

HERE = Path(__file__).parent
RUN = Path(sys.argv[1])
OUT = Path(sys.argv[2])

INK = RGBColor(0x1A, 0x1A, 0x1A)
MUTED = RGBColor(0x55, 0x5B, 0x66)
NAVY = RGBColor(0x0B, 0x2A, 0x4A)
BLUE = RGBColor(0x1F, 0x5F, 0xA8)
ORANGE = RGBColor(0xE0, 0x7A, 0x1F)
TINT = RGBColor(0xEE, 0xF3, 0xF9)
OTINT = RGBColor(0xFD, 0xF1, 0xE6)
GREEN = RGBColor(0x1E, 0x7B, 0x45)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
FONT = "Arial"

state = json.loads((RUN / "state.json").read_text())
prep = state["stages"]["prepare"]
base = state["stages"]["baseline"]
results = [r for r in state["results"] if r.get("harbor", {}).get("ok")]
calls = len(list((RUN / "llm-log").glob("*.response.md")))
drafts = sum(r.get("attempts", 0) if isinstance(r.get("attempts"), int) else len(r.get("attempts") or [])
             for r in results)
repro = json.loads((RUN / "reproduce.json").read_text()) if (RUN / "reproduce.json").exists() else None
solve = json.loads((RUN / "solve" / "summary.json").read_text()) \
    if (RUN / "solve" / "summary.json").exists() else None


def packaged_p2p(v):
    """pass_to_pass count in the package (runs before 0.2 stored the host count)."""
    return v["pass_to_pass"] if "pass_to_pass_host" in v else \
        v["pass_to_pass"] - v.get("pass_to_pass_dropped_env", 0)


def short(model):
    return model.split(":", 1)[-1].split("/")[-1]


def solve_means():
    """[(model, mean reward, tasks at 1.0, tasks)] from the blind-solve panel."""
    out = []
    for m, rows in (solve or {}).get("models", {}).items():
        graded = [r["reward"] for r in rows if r.get("reward") is not None]
        name = short(m) + (" (self-solve)" if m == state.get("model") else "")
        out.append((name, sum(graded) / len(graded) if graded else 0.0,
                    sum(1 for x in graded if x == 1.0), len(rows)))
    return out


def text(slide, x, y, w, h, paras, size=14, color=INK, bold=False, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, font=FONT, spacing=4):
    """paras: list of str or list of (str, dict) runs."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    for m in ("margin_left", "margin_right", "margin_top", "margin_bottom"):
        setattr(tf, m, Inches(0.04))
    for i, p in enumerate(paras):
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        para.alignment = align
        para.space_after = Pt(spacing)
        runs = p if isinstance(p, list) else [(p, {})]
        for t, o in runs:
            r = para.add_run()
            r.text = t
            f = r.font
            f.name = o.get("font", font)
            f.size = Pt(o.get("size", size))
            f.bold = o.get("bold", bold)
            f.color.rgb = o.get("color", color)
    return tb


def box(slide, x, y, w, h, fill, line=None, shape=MSO_SHAPE.ROUNDED_RECTANGLE):
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    s.fill.solid()
    s.fill.fore_color.rgb = fill
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line
        s.line.width = Pt(1)
    s.shadow.inherit = False
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = 0.12
    return s


def label_box(slide, x, y, w, h, title, body, fill=TINT, tcolor=NAVY, size=11, tsize=12):
    box(slide, x, y, w, h, fill)
    paras = [[(title, {"bold": True, "size": tsize, "color": tcolor})]]
    paras += [[(b, {"size": size, "color": INK})] for b in body]
    text(slide, x + 0.08, y + 0.06, w - 0.16, h - 0.12, paras, spacing=2)


def arrow(slide, x1, y1, x2, y2, color=MUTED):
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = color
    c.line.width = Pt(1.5)
    ln = c.line._get_or_add_ln()
    tail = ln.makeelement("{http://schemas.openxmlformats.org/drawingml/2006/main}tailEnd",
                          {"type": "triangle", "w": "med", "len": "med"})
    ln.append(tail)
    return c


def clear_body(slide):
    """Drop the template's sample text box; keep header image and bottom bar."""
    for sh in list(slide.shapes):
        if sh.shape_type == 17:  # text box
            sh._element.getparent().remove(sh._element)


def title(slide, t, y=0.72):
    text(slide, 0.4, y, 9.2, 0.5, [t], size=22, bold=True, color=NAVY)


prs = Presentation(HERE / "template.pptx")
S = prs.slides

# 1. Cover: fill the three labelled fields in place.
for sh in S[0].shapes:
    if not sh.has_text_frame:
        continue
    label = sh.text_frame.text.strip()
    value = {
        "Team Name :": "Vishwa Ranjan (solo entry)",
        "Team Leader Name :": "Vishwa Ranjan",
        "Problem Statement :": "Track 1, Coding Task Factory (pallets/click 8.5.1, Harbor 0.25)",
    }.get(label)
    if value:
        p = sh.text_frame.paragraphs[0]
        r = p.add_run()
        r.text = " " + value
        r.font.bold = True
        r.font.name = FONT
        r.font.size = p.runs[0].font.size or Pt(12)

# 2. Brief
s = S[1]; clear_body(s); title(s, "Brief about the idea")
text(s, 0.4, 1.3, 9.2, 1.4, [
    "An automated pipeline that reads a pinned open-source repository and turns it into realistic "
    "feature-development tasks for evaluating AI coding agents, packaged for Harbor 0.25.",
    "Every task ships with an instruction, a reference solution and hidden tests, and is accepted only "
    "after it proves itself by execution: Harbor's no-op agent scores 0.0, the oracle 1.0, and two cheating patches 0.0. "
    "Anyone can re-derive every task from the logs without model keys.",
], size=14)
n = len(results)
p2p_counts = sorted({packaged_p2p(r["validation"]) for r in results})
stats = [(str(n), "Harbor-valid tasks"),
         ("/".join(f"{c:,}" for c in p2p_counts), "existing tests re-run per task"),
         ("8", "variation axes"), ("0.0 / 1.0", "nop / oracle, every task")]
for i, (big, small) in enumerate(stats):
    x = 0.4 + i * 2.33
    box(s, x, 3.15, 2.13, 1.6, TINT)
    text(s, x, 3.3, 2.13, 0.75, [big], size=28, bold=True, color=BLUE, align=PP_ALIGN.CENTER)
    text(s, x, 4.05, 2.13, 0.55, [small], size=12, color=MUTED, align=PP_ALIGN.CENTER)

# 3. Opportunity / USP
s = S[2]; clear_body(s); title(s, "Opportunity and USP")
cols = [
    ("How is it different?", [
        "Hand-written benchmarks are slow and leak into training data. This factory generates fresh "
        "tasks from any release, so the set can be renewed on demand.",
        "Ideas are checked against the latest upstream source, so a task never asks for a feature "
        "that already exists."]),
    ("How does it solve the problem?", [
        "Each task is proven, not assumed: the patch applies, feature tests fail without it and pass "
        "with it, and the whole existing suite still passes.",
        "Mutation testing removes each solution hunk in turn; at least 80% of these mutants must make "
        "a test fail."]),
    ("USP", [
        "Validation is built in: Harbor nop 0.0 / oracle 1.0 is an acceptance gate, not an afterthought.",
        "A model from a different family reviews every test assertion against the instruction, so "
        "there are no hidden requirements.",
        "Checkable by judges: tasks are re-derived byte for byte with no model calls, and other "
        "models solve them from the instruction, graded by Harbor."]),
]
for i, (h, body) in enumerate(cols):
    x = 0.4 + i * 3.1
    label_box(s, x, 1.35, 2.95, 3.85, h, body, fill=TINT if i != 2 else OTINT,
              tcolor=NAVY if i != 2 else ORANGE, size=11.5, tsize=14)

# 4. Features
s = S[3]; clear_body(s); title(s, "Features")
feats = [
    ("Ideas over 8 axes, filtered", "One idea per axis of click's design; ideas that exist upstream, share a new name or read too alike are dropped."),
    ("Spec authoring", "Instruction, reference patch (search/replace edits) and a hidden pytest module per task."),
    ("Proof by execution", "fail-to-pass and pass-to-pass on the full suite, plus mutation testing of the solution hunks (80% must be caught)."),
    ("Hard gates and repair", "Mutation and fairness gates fail closed; failures go back with concrete errors, up to 4 drafts."),
    ("Harbor packaging and gate", "Writes the 0.25 package, runs harbor lint, then nop and oracle in Docker, plus two tamper runs that must score 0.0."),
    ("Evidence for judges", "Offline reproduce (byte-identical packages), blind-solve panel, EVIDENCE.md, Docker runner image."),
]
for i, (h, b) in enumerate(feats):
    x = 0.4 + (i % 3) * 3.1
    y = 1.4 + (i // 3) * 1.9
    label_box(s, x, y, 2.95, 1.7, h, [b], size=12, tsize=14)

# 5. Process flow
s = S[4]; clear_body(s); title(s, "Process flow")
steps = [("prepare", "clone 8.5.1, pin commit, suite green"),
         ("baseline", "run suite in task image"),
         ("ideas", "1 call, 8 axes, filters"),
         ("author", "instruction, patch, tests"),
         ("validate", "F2P, P2P, mutants"),
         ("review / repair", "fair asserts, retry x4"),
         ("package", "Harbor 0.25 + lint"),
         ("harbor gate", "nop 0.0, oracle 1.0, 2 tamper runs 0.0")]
w, h, gap = 2.05, 1.05, 0.33
for i, (a, b) in enumerate(steps):
    row, col = divmod(i, 4)
    x = 0.4 + col * (w + gap)
    y = 1.5 + row * 1.85
    fill = OTINT if a == "harbor gate" else TINT
    label_box(s, x, y, w, h, f"{i + 1}. {a}", [b], fill=fill, tcolor=ORANGE if a == "harbor gate" else NAVY,
              size=11, tsize=13)
    if col < 3:
        arrow(s, x + w + 0.03, y + h / 2, x + w + gap - 0.03, y + h / 2)
arrow(s, 0.4 + 3 * (w + gap) + w / 2, 1.5 + h + 0.05, 0.4 + w / 2, 1.5 + 1.85 - 0.05)
text(s, 0.4, 4.85, 9.2, 0.45, ["Any failure in steps 4-6 is sent back to the model with the concrete problem; "
                               "only tasks that pass step 8 are accepted into the report."],
     size=11, color=MUTED)

# 6. Interface (CLI) - "wireframes" slot
s = S[5]; clear_body(s); title(s, "Interface: one command, one report")
cli = [
    "$ python -m factory run --count 5 --model <backend:model>",
    f"prepare   click 8.5.1  {prep['base_commit'][:12]}  {prep['base_tests']} tests green",
    f"baseline  {len(base.get('container_failing', []))} tests fail only in container -> excluded from P2P",
    f"ideas     {state['stages']['ideas']['candidates']} candidates, {len(state['stages']['ideas']['selected'])} selected",
]
for r in results[:5]:
    hr = r["harbor"]["runs"]
    cli.append(f"accept  {r['task'].removeprefix('click-'):<24} nop {hr['nop']['reward']:.1f} "
               f"oracle {hr['oracle']['reward']:.1f}"
               + (" tampers " + "/".join(f"{hr[k]['reward']:.1f}" for k in ("tamper", "tamper-src") if k in hr)
                  if "tamper" in hr else ""))
cli.append(f"report    output/{RUN.name}/REPORT.md")
if repro:
    same = sum(1 for t in repro["tasks"] if t["ok"])
    cli += ["", f"$ python -m factory reproduce output/{RUN.name}{' --harbor' if repro['harbor'] else ''}",
            f"          {same}/{len(repro['tasks'])} re-derived, packages byte-identical, no model calls"]
box(s, 0.4, 1.3, 5.6, 3.95, RGBColor(0x14, 0x1B, 0x26))
text(s, 0.5, 1.4, 5.4, 3.75, cli, size=9.5, color=RGBColor(0xD6, 0xE4, 0xF0), font="Courier New", spacing=3)
label_box(s, 6.2, 1.3, 3.4, 3.95, "Outputs per run", [
    "tasks/  Harbor packages",
    "harbor-jobs/  nop, oracle, tamper jobs",
    "specs/  spec and generation log per task",
    "llm-log/  every prompt and response",
    "state.json, REPORT.md, EVIDENCE.md",
    "reproduce: REPRODUCE.md; solve: solve/SOLVE.md",
    "Options: --model, --reviewer, --attempts, --workers, --no-harbor",
], size=11, tsize=13)

# 7. Architecture
s = S[6]; clear_body(s); title(s, "Architecture")
label_box(s, 0.4, 1.35, 2.6, 1.5, "Model backends", ["opencode CLI, Anthropic API or any OpenAI-compatible endpoint", "Generator + reviewer"], size=10.5)
label_box(s, 3.6, 1.35, 2.8, 1.5, "Factory (Python)", ["repo, ideas, author, validate, package, harbor_check, report"], size=10.5)
label_box(s, 7.0, 1.35, 2.6, 1.5, "Local workspace", ["click clone at base commit", "Python 3.12 venv, pytest"], size=10.5)
arrow(s, 3.0, 2.1, 3.6, 2.1); arrow(s, 6.4, 2.1, 7.0, 2.1)
label_box(s, 0.4, 3.35, 4.4, 1.85, "Harbor 0.25 task package", [
    "instruction.md (all the agent sees)", "environment/Dockerfile (python 3.12-slim, pinned digest)",
    "solution/ patch + solve.sh", "tests/ hidden tests, F2P/P2P lists, grader"], fill=OTINT, tcolor=ORANGE, size=10.5)
label_box(s, 5.2, 3.35, 4.4, 1.85, "Docker: separate containers", [
    "Agent container: nop or oracle works on the repo",
    "Collect hook saves git diff vs base commit",
    "Verifier container: clean checkout, apply only src/click changes, restore tests, score",
    "Any P2P failure = 0.0; else share of F2P passing"], size=10.5)
arrow(s, 5.0, 2.85, 2.6, 3.35); arrow(s, 4.8, 4.27, 5.2, 4.27)

# 8. Technologies and models (declared)
s = S[7]; clear_body(s); title(s, "Technologies and models used")
label_box(s, 0.4, 1.35, 4.5, 3.85, "Stack", [
    "Python 3.13 (factory), Python 3.12 (task image)",
    "Harbor 0.25.0 (lint, nop, oracle and tamper runs)",
    "Docker with Compose (Colima on macOS)",
    "pytest 9.2, git",
    "opencode CLI as the model gateway",
    "Dockerfile + scripts/in_docker.sh: runs everything with only Docker",
    "Target repo: pallets/click 8.5.1 (BSD-3-Clause)",
], size=13, tsize=15)
label_box(s, 5.1, 1.35, 4.5, 3.85, "AI models (all declared)", [
    f"Task generator: {state['model'].split(':', 1)[1]}",
    f"Fairness reviewer: {state['reviewer'].split(':', 1)[1]}",
    *([f"Blind-solve panel: {', '.join(m for m, *_ in solve_means())}"] if solve else []),
    "Earlier trials: NVIDIA Nemotron 3 Ultra (generator, no valid drafts); Nemotron 3.5 Lightning "
    "and Claude Haiku 5.5 (reviewers)",
    "Independent audit of code and docs: OpenAI Codex (GPT-6 Astra), xAI Grok 4.7, Google Gemini 4 Carbon",
    "Pipeline code written with Claude Code (Claude Opus 5.5)",
], fill=OTINT, tcolor=ORANGE, size=11.5, tsize=15)

# 9. Cost
s = S[8]; clear_body(s); title(s, "Estimated implementation cost")
wall = state.get("finished", 0) - state.get("started", 0)
label_box(s, 0.4, 1.35, 4.5, 3.0, "Per run", [
    f"Wall time for this run: about {wall / 60:.0f} minutes on a laptop",
    f"{calls} model calls in all: 1 idea call, {drafts} drafts for {len(results)} tasks, and reviews",
    "Docker runs locally; no cloud infrastructure needed",
    "All prompts and responses are logged for cost and audit review",
], size=13, tsize=15)
label_box(s, 5.1, 1.35, 4.5, 3.0, "Running it at scale", [
    "Cost is dominated by the generator's tokens; the reviewer runs on NVIDIA's developer API",
    "--workers runs several tasks in parallel",
    "reproduce re-derives a run's tasks from saved replies with no model calls",
], fill=OTINT, tcolor=ORANGE, size=13, tsize=15)

# 10. Results / deliverables
s = S[9]; clear_body(s); title(s, "Results: validation evidence")
rows = [("Task", "Category", "F2P", "P2P", "Mutants", "nop", "oracle", "tampers")]
for r in results:
    v = r["validation"]; hr = r["harbor"]["runs"]
    rows.append((r["task"], r.get("category", ""), str(v["fail_to_pass"]), str(packaged_p2p(v)),
                 f"{v['mutants_killed']}/{v['mutants_total']}",
                 f"{hr['nop']['reward']:.1f}", f"{hr['oracle']['reward']:.1f}",
                 " / ".join(f"{hr[k]['reward']:.1f}" for k in ("tamper", "tamper-src") if k in hr) or "-"))
tbl = s.shapes.add_table(len(rows), 8, Inches(0.4), Inches(1.3), Inches(9.2), Inches(0.3 * len(rows))).table
widths = [2.8, 1.75, 0.6, 0.7, 0.9, 0.7, 0.85, 0.9]
for j, wd in enumerate(widths):
    tbl.columns[j].width = Inches(wd)
for i, row in enumerate(rows):
    for j, v in enumerate(row):
        c = tbl.cell(i, j)
        c.text = v
        p = c.text_frame.paragraphs[0]
        p.runs[0].font.size = Pt(10.5)
        p.runs[0].font.name = FONT
        p.runs[0].font.bold = i == 0
        p.runs[0].font.color.rgb = WHITE if i == 0 else INK
        c.fill.solid()
        c.fill.fore_color.rgb = NAVY if i == 0 else (TINT if i % 2 else WHITE)
notes = []
if repro:
    same = sum(1 for t in repro["tasks"] if t["ok"])
    notes.append(f"Reproduced without model calls: {same}/{len(repro['tasks'])} tasks re-derived from the "
                 f"logged replies, validation and mutants identical, packages byte-identical"
                 + (", Harbor nop 0.0 / oracle 1.0 / tampers 0.0 again." if repro["harbor"] else "."))
if solve:
    notes.append("Blind solve, graded by each task's Harbor verifier (mean reward, tasks at 1.0): " + "; ".join(
        f"{m} {mean:.2f} ({full}/{n})" for m, mean, full, n in solve_means()) + ".")
notes.append("Deliverables: runnable source, the packages above, every Harbor job log, REPORT.md and "
             "EVIDENCE.md with every failure case, the full LLM log, and a walkthrough video.")
text(s, 0.4, 1.45 + 0.3 * len(rows) + 0.15, 9.2, 1.6, notes, size=11, color=MUTED)

prs.save(OUT)
print("wrote", OUT, "tasks:", len(results))

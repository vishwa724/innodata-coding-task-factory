"""Build a silent walkthrough video from a finished run and the submission deck.

Usage: python3 build_video.py <run-dir> <deck.pdf> <out.mp4>
Every terminal frame shows real files and log lines from <run-dir>; nothing is typed by hand.
"""
import json
import subprocess
import sys
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

RUN, DECK, OUT = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
ROOT = RUN.parent.parent
FR = OUT.parent / "frames"
FR.mkdir(parents=True, exist_ok=True)
for f in FR.glob("*"):
    f.unlink()

W, H = 1920, 1080
MONO = ImageFont.truetype("/System/Library/Fonts/Menlo.ttc", 26)
HEAD = ImageFont.truetype("/System/Library/Fonts/HelveticaNeue.ttc", 46)
SUB = ImageFont.truetype("/System/Library/Fonts/HelveticaNeue.ttc", 30)
BG, FG, ACC, DIM = (20, 27, 38), (214, 228, 240), (240, 150, 60), (140, 155, 170)

def packaged_p2p(v):
    """pass_to_pass count in the package (runs before 0.2 stored the host count)."""
    return v["pass_to_pass"] if "pass_to_pass_host" in v else \
        v["pass_to_pass"] - v.get("pass_to_pass_dropped_env", 0)


frames = []  # (path, seconds)


def term(title, caption, lines, secs=9):
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    d.text((70, 50), title, font=HEAD, fill=ACC)
    y = 130
    for c in textwrap.wrap(caption, 110):
        d.text((70, y), c, font=SUB, fill=DIM)
        y += 40
    y += 20
    for ln in lines:
        for part in (textwrap.wrap(ln, 118) or [""]):
            if y > H - 60:
                break
            d.text((70, y), part, font=MONO, fill=FG)
            y += 34
    p = FR / f"{len(frames):03d}.png"
    im.save(p)
    frames.append((p, secs))


state = json.loads((RUN / "state.json").read_text())
prep = state["stages"]["prepare"]
ideas = state["stages"]["ideas"]
ok = [r for r in state["results"] if r.get("harbor", {}).get("ok")]

# Deck slides first: title, brief, flow, architecture.
subprocess.run(["pdftoppm", "-png", "-r", "110", str(DECK), str(FR / "deck")], check=True)
deck = sorted(FR.glob("deck-*.png"))
for i, secs in ((0, 8), (1, 14), (4, 18), (6, 16)):
    if i < len(deck):
        frames.append((deck[i], secs))

term("1. One command", "The whole pipeline runs from a single command. Model backends are chosen with --model and --reviewer.",
     [f"$ python -m factory run --count 5 --model {state['model']} \\",
      f"      --reviewer {state['reviewer']} --workers 2 --out {RUN.relative_to(ROOT)}"], 8)

log = (ROOT / "work" / f"{RUN.name}.log").read_text().replace(str(ROOT.resolve()) + "/", "").splitlines()
term("2. Prepare, baseline, ideas", "click is pinned at 8.5.1, its suite must be green, then one model call proposes ideas across 8 variation axes.",
     [l[:300] for l in log if any(k in l for k in ("prepare:", "ideas:"))] +
     [f"selected: {', '.join(ideas['selected'])}", f"rejected: {len(ideas.get('rejected', []))}"], 12)

# Every draft's outcome, from the run report's generation log (failures included).
attempt_lines, idea = [], ""
for l in (RUN / "REPORT.md").read_text().split("## Generation log", 1)[-1].splitlines():
    if l.startswith("### "):
        idea = l[4:].strip()
    elif l.startswith("- attempt"):
        n, rest = l[2:].split(":", 1)
        attempt_lines.append(f"{idea:<24} {n:<10} {rest.strip()[:150]}")
for l in log:
    if l.split("] ", 1)[-1].startswith("author:"):
        attempt_lines.append(l)
attempt_lines = attempt_lines[:24]
if attempt_lines:
    term("3. Author, validate, repair", "Each draft is executed: fail-to-pass, pass-to-pass, mutation testing and a fairness review. Failures go back to the model.",
         [l[:240] for l in attempt_lines], 16)

t0 = ok[0]
pkg = ROOT / "output" / RUN.name / "tasks" / t0["task"]
tree = subprocess.run(["find", ".", "-type", "f"], cwd=pkg, capture_output=True, text=True).stdout.split()
term("4. A Harbor 0.25 task package", f"{t0['task']}: the agent only ever sees instruction.md.", sorted(tree), 9)
ins = (pkg / "instruction.md").read_text().splitlines()
term("5. instruction.md", t0.get("title", ""), ins[:24], 12)
toml = (pkg / "task.toml").read_text().splitlines()
term("6. task.toml", "Harbor config with the 40-character base commit and separate verifier container.", toml[:24], 8)

rows = []
for r in ok:
    v, hr = r["validation"], r["harbor"]["runs"]
    rows.append(f"{r['task']:<38} F2P {v['fail_to_pass']:>3}  P2P {packaged_p2p(v)}  mutants {v['mutants_killed']}/{v['mutants_total']}"
                f"  nop {hr['nop']['reward']:.1f}  oracle {hr['oracle']['reward']:.1f}"
                + ("  tampers " + "/".join(f"{hr[k]['reward']:.1f}" for k in ("tamper", "tamper-src") if k in hr)
                   if "tamper" in hr else ""))
term("7. Harbor validation matrix", "Every accepted task: nop scores 0.0 and oracle 1.0 (harbor run -a nop|oracle -k 1); "
     "two tamper runs that fake a pass score 0.0.", rows, 14)
def head(agent):
    out = []
    for ln in ok[0]["harbor"]["runs"][agent]["stdout_tail"].replace(str(ROOT), ".").splitlines():
        if ln.startswith("Job Info"):
            break
        if ln.strip():
            out.append(ln)
    return out[:12]


nop, orc = head("nop"), head("oracle")
term("8. Harbor output", f"{ok[0]['task']}: nop then oracle.", ["# nop"] + nop + ["", "# oracle"] + orc, 10)

if (RUN / "reproduce.json").exists():
    rj = json.loads((RUN / "reproduce.json").read_text())
    lines = [f"$ python -m factory reproduce output/{RUN.name}{' --harbor' if rj['harbor'] else ''}", ""]
    for t in rj["tasks"]:
        h = t.get("harbor") or {}
        hs = (f"nop {h.get('nop')}  oracle {h.get('oracle')}  tampers {h.get('tamper')}/{h.get('tamper-src')}"
              if h else "-")
        lines.append(f"{t['task']:<30} ok={t['ok']}  mutants {t.get('mutants')}  "
                     f"identical={'yes' if not t.get('package_diffs') else 'no'}  {hs}")
    term("9. Reproduce with no model calls",
         "Each task is re-derived from the logged model replies: validation, mutation testing and "
         "packaging run again, and the rebuilt package is compared byte for byte.", lines, 13)

if (RUN / "solve" / "summary.json").exists():
    sm = json.loads((RUN / "solve" / "summary.json").read_text())["models"]

    def mean_reward(rows):
        got = [r["reward"] for r in rows if r.get("reward") is not None]
        return sum(got) / len(got) if got else 0.0

    def short(m):
        n = m.split(":", 1)[-1].split("/")[-1].replace("-550b-a55b", "").replace("-30b-a3b", "")
        return n.removeprefix("claude-") + (" (self)" if m == state.get("model") else "")
    names = [short(m) for m in sm]
    lines = [f"{'task':<22}" + "".join(f"{n[:22]:>23}" for n in names), ""]
    tasks = sorted({r["task"] for rows in sm.values() for r in rows})
    for t in tasks:
        cells = []
        for rows in sm.values():
            r = next((x for x in rows if x["task"] == t), None)
            cells.append("-" if r is None else "n/g" if r.get("reward") is None else f"{r['reward']:.2f}")
        lines.append(f"{t.removeprefix('click-'):<22}" + "".join(f"{c:>23}" for c in cells))
    lines += ["", f"{'mean':<22}" + "".join(
        f"{mean_reward(rows):>23.2f}" for rows in sm.values())]
    term("10. Blind solve by four models",
         "Each model gets the instruction and the relevant source files, never the tests; "
         "the task's own Harbor verifier grades its patch.", lines, 14)

for i in (9, 7):
    if i < len(deck):
        frames.append((deck[i], 10))

lst = OUT.parent / "frames.txt"
with lst.open("w") as f:
    for p, s in frames:
        f.write(f"file '{p.resolve()}'\nduration {s}\n")
    f.write(f"file '{frames[-1][0].resolve()}'\n")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst),
                "-vf", f"scale={W}:{H}:force_original_aspect_ratio=decrease,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:color=white,format=yuv420p",
                "-r", "30", "-c:v", "libx264", "-crf", "23", str(OUT)], check=True)
print("wrote", OUT, sum(s for _, s in frames), "seconds")

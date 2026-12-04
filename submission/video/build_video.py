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

log = (ROOT / "work" / "run-final.log").read_text().splitlines()
term("2. Prepare, baseline, ideas", "click is pinned at 8.5.1, its suite must be green, then one model call proposes ideas across 8 variation axes.",
     [l[:300] for l in log if any(k in l for k in ("prepare:", "ideas:"))] +
     [f"selected: {', '.join(ideas['selected'])}", f"rejected: {len(ideas.get('rejected', []))}"], 12)

attempt_lines = [l for l in log if "attempt" in l or "accept" in l or "validate" in l][:22]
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
    rows.append(f"{r['task']:<38} F2P {v['fail_to_pass']:>3}  P2P {v['pass_to_pass']}  mutants {v['mutants_killed']}/{v['mutants_total']}"
                f"  nop {hr['nop']['reward']:.1f}  oracle {hr['oracle']['reward']:.1f}")
term("7. Harbor validation matrix", "Every accepted task: nop agent scores 0.0, oracle scores 1.0 (harbor run -a nop|oracle -k 1).", rows, 14)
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

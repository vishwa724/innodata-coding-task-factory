# Innodata AI Hackathon: submission plan

Registered on 27 Nov 2026 as a solo entrant (team size 1–4).
Prototype submission closes on **Sun 6 Dec 2026 at 11:55 pm IST**. Team formation closes earlier the same day, at 4:06 pm.
Dashboard: https://hack2skill.com/event/innodata/dashboard/roadmap
Official guide: https://docs.google.com/document/d/1dk_C057AJFQsL5UzmNZ1YoQB7AWSml7go0NUrX-UrCM/mobilebasic
Deck template: https://docs.google.com/presentation/d/1fXZJ86GvJ-UnR4C7CkeWoTnzNqC7-gznV7efty8Su50

## Recommended track: Track 1, Coding Task Factory, on pallets/click

- Track 1 has a precise pass/fail definition. Harbor's `nop` run must score 0.0 and its `oracle` run must score 1.0, so you can prove your work meets the spec before judges see it.
- click is in Python, so its build and tests are just `pip install -e .` and `pytest`. The other two repositories need pnpm for zod or a CMake toolchain for jsoncpp.
- Track 2 is open-ended ("pick your own image family"). That makes it harder to score well on in 9 days.

## What the pipeline must do

1. Take a local clone of click at a release tag, where every existing test passes.
2. Generate **5 substantively different feature tasks**, either new features or changes to existing behaviour. Bug fixes don't count, and neither does renaming.
3. For each task, write one Harbor 0.25.x package:
   - `instruction.md`: the requirement, which is the only file the AI under test sees
   - `solution/`: the reference implementation as a patch
   - `tests/`: new feature tests, `fail_to_pass.json`, `pass_to_pass.json` and runners
   - `environment/Dockerfile`: builds click at the base commit
   - `task.toml`: metadata, including the 40-character `base_commit`
4. Validate every task with:
   - `harbor run -p <task> -a nop -k 1 -o <out> --no-delete -y`, which must score 0.0
   - `harbor run -p <task> -a oracle -k 1 -o <out> --no-delete -y`, which must score 1.0
5. Optional but recommended: mutation testing, which shows the tests catch a deliberately broken solution.

## Deliverables

1. Runnable source code with setup instructions. Judges re-run it in Docker, and an automated, repeatable pipeline is weighted above hand-fixed output.
2. Sample task packages tagged to the base commit.
3. Validation evidence: Harbor logs, nop/oracle results, failure cases and any manual fixes.
4. A technical write-up: design, assumptions, which models and tools were used (all must be declared), and the variation strategy.
5. A walkthrough video of the pipeline running end to end.
6. The submission deck, using the template above.

## Machine setup needed first (checked on 27 Nov)

| Tool | Status | Action |
|---|---|---|
| Docker | not installed | Install Docker Desktop (or OrbStack) and start it |
| Python | 3.9.6 (system) | Install Python 3.12 (e.g. `brew install python@3.12` or `uv`) and use a venv |
| Harbor | not installed | `pip install "harbor==0.25.*"` inside the venv |
| git, gh | installed | — |
| Model API key | needed | Kept in an environment variable only, never committed |

## Day plan (9 days)

| Dates | Work |
|---|---|
| 27–28 Nov | Install the tools. Clone click and pin a release tag. Confirm `pytest` passes. Run Harbor's own example task through nop and oracle. |
| 29 Nov – 1 Dec | Build the pipeline skeleton: feature-idea generation, then patch, tests and instruction, then packaging, then Harbor validation. Get one task fully green. |
| 2 Dec | Attend the AMA session with questions from the work so far. |
| 2–4 Dec | Scale to 5 varied tasks. Add a variation check and mutation testing. Write automatic retries for failures. |
| 5 Dec | Write the technical document, collect evidence, record the video and fill in the deck. |
| 6 Dec | Run the pipeline from a fresh clone, then submit before 6 pm, well ahead of the 11:55 pm cut-off. |

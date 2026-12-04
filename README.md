# Coding Task Factory (Innodata AI Hackathon, Track 1)

An automated pipeline that reads a pinned open-source repository and produces realistic
**feature-development** tasks as [Harbor](https://www.harborframework.com/) 0.25 task packages.
Each task comes with a reference solution and hidden tests, and is proven valid with Harbor's own
validation matrix (`nop` = 0.0, `oracle` = 1.0) before it is accepted.

Starter repository: [`pallets/click`](https://github.com/pallets/click) at release `8.5.1`
(commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`, where the existing suite passes).

## Results (submission run, `output/run-final/`)

Five tasks, generated and validated in one end-to-end run (`REPORT.md` in that folder, 1,759 s wall time):

| Task | Category | fail→pass | pass→pass | Mutants killed | nop | oracle |
|---|---|---|---|---|---|---|
| `click-bytesize-param-type` | parameter-types | 38 | 2433 | 2/2 | 0.0 | 1.0 |
| `click-option-conflicts-with` | option-semantics | 19 | 2433 | 6/6 | 0.0 | 1.0 |
| `click-option-help-heading` | help-output | 17 | 2433 | 3/3 | 0.0 | 1.0 |
| `click-group-default-command` | invocation-context | 19 | 2433 | 6/6 | 0.0 | 1.0 |
| `click-result-assert-exit-code` | testing-utilities | 18 | 2433 | 1/1 | 0.0 | 1.0 |

Evidence in the repository: the task packages (`output/run-final/tasks/`), every Harbor nop and
oracle job folder (`output/run-final/harbor-jobs/`), each task's spec and generation log (`specs/`),
and every model prompt and response (`llm-log/`). An earlier run, `output/tasks-batch1/`, produced three
more valid tasks. Local absolute paths in the logs were replaced with relative ones before publishing.

The submission deck is `submission/deck/Innodata_Coding_Task_Factory.pdf`; the walkthrough video
script is `submission/video/VOICEOVER.md`.

## How it works

```
repo @ base tag ──► prepare ──► container baseline ──► ideas ──► author+validate ──► package ──► harbor nop/oracle ──► report
```

| Stage | What happens | Code |
|---|---|---|
| prepare | Clone, check out the tag, record the 40-char commit, install into a venv, run the existing suite (must be green). | `factory/repo.py` |
| container baseline | Build the task image and run the suite inside it. Tests that only fail in the container (click's pager tests need `less`) are kept out of `pass_to_pass`. | `factory/container.py` |
| ideas | One model call proposes one idea per variation axis (8 axes). Ideas are rejected if their new API names already exist in the latest upstream source, if they share a new name with another idea, or if they are lexically too similar. | `factory/ideas.py` |
| author | The model writes the instruction, the solution (search/replace edits, turned into a git patch) and the hidden pytest module. | `factory/author.py` |
| validate | Patch applies; every feature test passes with it and **fails** without it; the whole existing suite still passes; **mutation testing** drops each solution hunk and requires a feature test to fail. | `factory/validate.py` |
| review | A second model checks that every test assertion is stated in the instruction (no hidden requirements). | `factory/author.py` |
| repair | Any failure is sent back with the concrete problems (failing tests, broken regressions, surviving mutants, unfair assertions), up to 4 attempts. | `factory/author.py` |
| package | Writes the Harbor task: `instruction.md`, `solution/`, `tests/` (incl. `fail_to_pass.json`, `pass_to_pass.json`), `environment/Dockerfile`, `task.toml` with `base_commit`. Then `harbor lint`. | `factory/package.py` |
| harbor | Runs `harbor run -p <task> -a nop|oracle -k 1 -o <dir> --no-delete -y` and checks the rewards. | `factory/harbor_check.py` |
| report | `state.json`, `REPORT.md`, every prompt and response in `llm-log/`. | `factory/report.py` |

### Task package layout

```
click-<slug>/
├── instruction.md            # the only file the evaluated agent sees
├── task.toml                 # Harbor config; [metadata] has repository, base_commit, license
├── environment/Dockerfile    # python:3.12-slim (pinned digest) + click at base_commit
├── solution/
│   ├── solution.patch        # reference implementation
│   └── solve.sh              # git apply
└── tests/
    ├── test.sh               # verifier entry point
    ├── grade.py              # applies the agent patch, restores original tests, scores
    ├── grade_plugin.py       # pytest plugin that records each node id's outcome
    ├── test_task_feature.py  # hidden feature tests
    ├── fail_to_pass.json     # SWE-bench style
    ├── pass_to_pass.json
    └── task_meta.json
```

### Grading

The verifier runs in a **separate** container (Harbor `environment_mode = "separate"`). After the
agent finishes, a collect hook saves its work as `git diff` against the base commit. The verifier
starts from a clean checkout, applies that patch (ignoring any edits to the test tree), restores
the original tests, adds the hidden feature tests and computes:

* any `pass_to_pass` test not passing → **0.0**
* otherwise the share of `fail_to_pass` tests that pass (all → **1.0**)

## Setup

Requirements: macOS or Linux, Docker with Compose, git, [uv](https://docs.astral.sh/uv/), and
model access (see below).

```bash
uv venv --python 3.13 .venv
uv pip install --python .venv/bin/python "harbor==0.25.*"
docker info          # Docker must be running (on macOS: Docker Desktop, OrbStack or `colima start`)
```

The workspace venv used to run click's tests (Python 3.12) is created automatically.

### Model access

Models are chosen with `--model` / `--reviewer` as `<backend>:<model>`:

| Backend | Example | Credentials |
|---|---|---|
| `opencode` | `opencode:nvidia/nvidia/nemotron-3-ultra-550b-a55b` | whatever the local `opencode` CLI is logged into |
| `anthropic` | `anthropic:claude-sonnet-5-5` | `ANTHROPIC_API_KEY` |
| `openai` | `openai:gpt-6-luna` | `OPENAI_API_KEY`, optional `OPENAI_BASE_URL` for any compatible endpoint |

Keys are read from environment variables only and never written to disk or logs.
The `opencode` backend uses the project-local text-only agent in `.opencode/agents/factory-writer.md`.

## Run

```bash
.venv/bin/python -m factory run --count 5
# options: --model, --reviewer, --attempts 4, --workers 2, --out <dir>, --no-harbor
```

Output (`output/run-<timestamp>/`): `tasks/` (Harbor packages), `harbor-jobs/` (nop and oracle
job folders), `specs/` (each task's spec and generation log), `ideas.json`, `llm-log/`,
`state.json`, `REPORT.md`.

Validate a task by hand:

```bash
harbor run -p output/run-*/tasks/click-<slug> -a nop    -k 1 -o /tmp/jobs --no-delete -y   # expect 0.0
harbor run -p output/run-*/tasks/click-<slug> -a oracle -k 1 -o /tmp/jobs --no-delete -y   # expect 1.0
```

## Models and tools used (declared as the rules require)

* Task generation: Anthropic Claude Sonnet 5.5 (`anthropic/claude-sonnet-5-5`) via opencode, for
  `output/run-final` and `output/tasks-batch1`.
* Spec/test fairness review: NVIDIA Nemotron 3.5 Lightning (`nvidia/nvidia/nemotron-3.5-lightning-30b-a3b`) via opencode.
* Earlier trials used NVIDIA Nemotron 3 Ultra (generator, too weak to pass validation) and
  Claude Haiku 5.5 (reviewer).
* The pipeline code was written with the help of Claude Code (Anthropic Claude Opus 5.5).
* Harbor 0.25.0, Docker (Colima on macOS), pytest 9.2.0, uv.

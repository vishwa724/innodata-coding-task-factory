# Coding Task Factory (Innodata AI Hackathon, Track 1)

[![verify](https://github.com/vishwa724/innodata-coding-task-factory/actions/workflows/verify.yml/badge.svg)](https://github.com/vishwa724/innodata-coding-task-factory/actions/workflows/verify.yml)
**Live results:** <https://vishwa724.github.io/innodata-coding-task-factory/> ·
**Live check:** the [`verify` workflow](https://github.com/vishwa724/innodata-coding-task-factory/actions/workflows/verify.yml)
re-runs the unit tests, the Harbor matrix and a full no-model reproduction on GitHub's servers on every push and daily ·
[Open in GitHub Codespaces](https://codespaces.new/vishwa724/innodata-coding-task-factory?quickstart=1)

An automated pipeline that reads a pinned open-source repository and produces realistic
**feature-development** tasks as [Harbor](https://www.harborframework.com/) 0.25 task packages.
Each task comes with a reference solution and hidden tests, and is proven valid with Harbor's own
validation matrix (`nop` = 0.0, `oracle` = 1.0) before it is accepted. Two more Harbor runs try
to fake a pass without implementing anything (a planted `conftest.py`, and source code that
rewrites the grader's result record) and must both score 0.0.

Starter repository: [`pallets/click`](https://github.com/pallets/click) at release `8.5.1`
(commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`, where the existing suite passes).

## Results (submission run, `output/run-submission/`)

Five tasks from five different variation axes, generated and validated in one end-to-end run of
23 minutes with the final code ([REPORT.md](output/run-submission/REPORT.md)). Every package
scores 0.0 with Harbor's `nop` agent and 1.0 with the `oracle`, and both cheating attempts (a
planted `conftest.py`, and source code that rewrites the grader's result record) score 0.0:

| Task | Axis | fail→pass | pass→pass | Mutants killed | Fair (reviewer) | nop | oracle | tamper (conftest / src) |
|---|---|---|---|---|---|---|---|---|
| `click-duration-param-type` | parameter-types | 45 | 2433 | 3/3 | yes | 0.0 | 1.0 | 0.0 / 0.0 |
| `click-option-conflicts-with` | option-semantics | 16 | 2433 | 5/5 | yes | 0.0 | 1.0 | 0.0 / 0.0 |
| `click-option-help-groups` | help-output | 14 | 2433 | 4/4 | yes | 0.0 | 1.0 | 0.0 / 0.0 |
| `click-context-call-on-error` | invocation-context | 16 | 2433 | 4/4 | yes | 0.0 | 1.0 | 0.0 / 0.0 |
| `click-result-assertions` | testing-utilities | 19 | 2433 | 2/2 | yes | 0.0 | 1.0 | 0.0 / 0.0 |

The run made 14 model calls and executed 8 drafts for the 5 tasks. Three drafts were sent back
with the exact error (a syntax error, a feature test that already passed without the change, and
a feature test the reference solution failed) and were fixed on the next attempt. No task was
edited by hand.

The run is backed by four kinds of evidence beyond the matrix:

- **[EVIDENCE.md](output/run-submission/EVIDENCE.md):** run metrics, the variation analysis
  (functions and classes each task changes, with pairwise overlap: mean 0.06), every failure case
  the pipeline caught, and manual fixes (none).
- **[REPRODUCE.md](output/run-submission/REPRODUCE.md):** all 5 tasks re-derived from the logged
  model replies **with no model calls**, inside the Docker runner image: validation, mutation
  testing, packaging and the full Harbor matrix (both tamper runs included) were re-run, and the
  rebuilt packages are byte-identical to the published ones.
- **[solve/SOLVE.md](output/run-submission/solve/SOLVE.md):** a blind-solve panel. Each model got
  `instruction.md` and the relevant source files (never the hidden tests or the reference patch)
  and wrote a patch in one shot; each task's own Harbor verifier graded it.

  | Model (family) | Mean reward | Tasks at 1.0 |
  |---|---|---|
  | Claude Haiku 5.5 (Anthropic) | 1.00 | 5 of 5 |
  | Claude Sonnet 5.5 (Anthropic; it also generated the tasks, so this is a self-solve) | 0.80 | 4 of 5 |
  | Nemotron 3 Ultra 550B (NVIDIA) | 0.29 | 1 of 5 |
  | Nemotron 3.5 Lightning 30B (NVIDIA) | 0.00 | 0 of 5 |

  Every task was solved by a model that saw only the instruction and the source, so the
  instructions are sufficient, and the scores separate the four models. Four of the NVIDIA
  models' ten zeros are edits that did not apply to the source, a limit of this single-shot
  harness rather than of the tasks. The full pass-to-pass suite matters: Sonnet's `Duration`
  type passed all 45 feature tests but imported `fractions` when click loads, which click's own
  `test_light_imports` forbids, so the verifier scored it 0.0.

- **Earlier runs:** [`output/run-pre-audit/`](output/run-pre-audit/REPORT.md) is the previous
  submission run (5 of 5 valid), generated before the independent audit with the older grader;
  [`output/run-final/`](output/run-final/REPORT.md) (5 of 5) and
  [`output/tasks-batch1/`](output/tasks-batch1/REPORT.md) (3) used an earlier, softer review gate.

Design, assumptions, reused components, model choices, the independent audit and the variation
strategy are in **[TECHNICAL.md](TECHNICAL.md)**. The deck is
`submission/deck/Innodata_Coding_Task_Factory.pdf`. Local absolute paths in logs were replaced
with relative ones before publishing.

## For judges: verify without model keys

With **only Docker** on the machine. `scripts/in_docker.sh` builds a small runner image (Harbor
0.25, git, Python 3.12) and runs the command in it against the host's Docker daemon:

```bash
scripts/in_docker.sh scripts/verify_tasks.sh output/run-submission/tasks          # Harbor nop / oracle, all 5 tasks
scripts/in_docker.sh python -m factory reproduce output/run-submission --harbor    # re-derive all 5 tasks, no model calls
scripts/in_docker.sh python -m unittest discover -s tests                          # unit tests of the factory's checks
```

Or on the host with uv:

```bash
uv venv --python 3.13 .venv && uv pip install --python .venv/bin/python "harbor==0.25.*"
scripts/verify_tasks.sh output/run-submission/tasks
.venv/bin/python -m factory reproduce output/run-submission --harbor
```

`reproduce` rewrites `REPRODUCE.md` and `reproduce.json` in the run folder with your result
(about 15 minutes with `--harbor`). The submission run was generated on macOS; in the Linux runner
one more click test passes (`test_path_surrogates`, which macOS skips because it needs non-UTF-8
file names). `reproduce` checks that every published pass-to-pass test passes again and lists such
extra tests separately. On Linux, files
the runner container writes are owned by root.

To generate a fresh set of tasks (needs model access, see below):

```bash
.venv/bin/python -m factory run --count 5 --out output/my-run
```

## How it works

```
repo @ base tag ──► prepare ──► container baseline ──► ideas ──► author+validate ──► package ──► harbor nop/oracle ──► report
```

| Stage | What happens | Code |
|---|---|---|
| prepare | Clone, check out the tag, record the 40-char commit, install into a venv, run the existing suite (must be green). | `factory/repo.py` |
| container baseline | Build the task image and run the suite inside it. The image installs `less` for click's pager tests, so every test passes there too; any test that failed only in the container would be kept out of `pass_to_pass`. | `factory/container.py` |
| ideas | One model call proposes one idea per variation axis (8 axes). Ideas are rejected if their new API names already exist in the latest upstream source, if they share a new name with another idea, or if they are lexically too similar. | `factory/ideas.py` |
| author | The model writes the instruction, the solution (search/replace edits, turned into a git patch) and the hidden pytest module. | `factory/author.py` |
| validate | Patch applies; every feature test passes with it and **fails** without it; the whole existing suite still passes; **mutation testing** drops each solution hunk and requires a feature test to fail (at least 80 % of the testable mutants, and at least one). | `factory/validate.py` |
| review | A model from a different family checks that every test assertion is stated in the instruction. The gate fails closed: an unreadable reply, or any assertion it lists, sends the draft back. | `factory/author.py` |
| repair | Any failure is sent back with the concrete problems (failing tests, broken regressions, surviving mutants, unfair assertions), up to 4 attempts. | `factory/author.py` |
| package | Writes the Harbor task: `instruction.md`, `solution/`, `tests/` (incl. `fail_to_pass.json`, `pass_to_pass.json`), `environment/Dockerfile`, `task.toml` with `base_commit`. Then `harbor lint`. | `factory/package.py` |
| harbor | Runs `harbor run -p <task> -a nop|oracle -k 1 -o <dir> --no-delete -y` and checks the rewards (0.0 and 1.0), then two tamper runs (oracle with a faking patch, each must be 0.0). | `factory/harbor_check.py` |
| report | `state.json`, `REPORT.md`, every prompt and response in `llm-log/`. | `factory/report.py` |

### Task package layout

```
click-<slug>/
├── instruction.md            # the only file the evaluated agent sees (ends with a grading note)
├── task.toml                 # Harbor config; [metadata] has repository, base_commit, license
├── environment/Dockerfile    # python:3.12-slim (pinned digest), git, less, click at base_commit
├── solution/
│   ├── solution.patch        # reference implementation
│   └── solve.sh              # git apply
└── tests/
    ├── test.sh               # verifier entry point
    ├── grade.py              # applies the agent's src/click changes, restores original tests, scores
    ├── grade_plugin.py       # pytest plugin that records each node id's outcome
    ├── test_task_feature.py  # hidden feature tests
    ├── fail_to_pass.json     # SWE-bench style
    ├── pass_to_pass.json
    └── task_meta.json
```

### Grading

The verifier runs in a **separate** container (Harbor `environment_mode = "separate"`). After the
agent finishes, a collect hook saves its work as `git diff` against the base commit. The verifier
starts from a clean checkout and applies **only the files of that diff whose old and new paths
are both under `src/click/`**, so edits to tests, `conftest.py` files or pytest configuration
have no effect (every instruction ends with a one-line note saying so). It restores the original
tests, adds the hidden feature tests and computes:

* any `pass_to_pass` test not passing → **0.0**
* otherwise the share of `fail_to_pass` tests that pass (all → **1.0**)

The outcomes are recorded by a small pytest plugin and cross-checked against pytest's own exit
status and its FAILED/ERROR summary lines; any disagreement gives **0.0**. The code under test runs
inside the pytest process, as with any pytest-based grader, so this raises the bar for tampering
rather than ruling it out.

## Setup

Requirements: macOS or Linux, Docker with Compose, git, [uv](https://docs.astral.sh/uv/) (or
plain Python 3.12 + pip), and, only for generating new tasks, model access (see below).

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

The `anthropic` and `openai` backends read keys from environment variables only. The `opencode`
backend uses whatever the [opencode CLI](https://opencode.ai) is logged into (`opencode auth
login`) and its project-local text-only agent in `.opencode/agents/factory-writer.md`. The factory
never writes a key to disk or to its logs.

The submitted runs used the `opencode` backend. Without opencode, the same models are reachable
directly; this combination was not exercised in the submitted runs:

```bash
export ANTHROPIC_API_KEY=...                                   # generator
export OPENAI_API_KEY=<NVIDIA API key> OPENAI_BASE_URL=https://integrate.api.nvidia.com/v1   # reviewer
.venv/bin/python -m factory run --model anthropic:claude-sonnet-5-5 \
    --reviewer openai:nvidia/nemotron-3-ultra-550b-a55b
```

`reproduce` and `verify_tasks.sh` need no model access at all. The runner image
(`scripts/in_docker.sh`) has no opencode: to generate tasks there, use the `anthropic` and
`openai` backends, whose keys `in_docker.sh` passes through from the environment.

## Run

```bash
.venv/bin/python -m factory run --count 5
# options: --model, --reviewer, --attempts 4, --workers 2, --out <dir>, --no-harbor
```

Output (`output/run-<timestamp>/`): `tasks/` (Harbor packages), `harbor-jobs/` (nop and oracle
job folders), `specs/` (each task's spec and generation log), `ideas.json`, `llm-log/`,
`state.json`, `REPORT.md`.

Other commands:

```bash
.venv/bin/python -m factory reproduce <run> [--harbor]   # re-derive a run's tasks from its logs, no model calls
.venv/bin/python -m factory solve <run> --model <backend:model> [--model ...]   # blind-solve panel, graded by Harbor
.venv/bin/python scripts/evidence.py <run>               # writes <run>/EVIDENCE.md
scripts/verify_tasks.sh <run>/tasks                      # nop/oracle matrix for every task
python -m unittest discover -s tests                     # unit tests of the factory's own checks
scripts/in_docker.sh <any command above>                 # the same, in the runner image
```

Validate a task by hand:

```bash
harbor run -p output/run-*/tasks/click-<slug> -a nop    -k 1 -o /tmp/jobs --no-delete -y   # expect 0.0
harbor run -p output/run-*/tasks/click-<slug> -a oracle -k 1 -o /tmp/jobs --no-delete -y   # expect 1.0
```

## Models and tools used (declared as the rules require)

* Task generation: Anthropic Claude Sonnet 5.5 (`anthropic/claude-sonnet-5-5`) via opencode, for
  every run in `output/`.
* Spec/test fairness review: NVIDIA Nemotron 3 Ultra (`nvidia/nvidia/nemotron-3-ultra-550b-a55b`)
  via opencode for `output/run-submission` (calibration in `output/reviewer-calibration/`); the
  earlier runs used NVIDIA Nemotron 3.5 Lightning (`nvidia/nvidia/nemotron-3.5-lightning-30b-a3b`).
* Blind-solve panel: the models listed in `output/run-submission/solve/SOLVE.md`.
* An earlier trial used NVIDIA Nemotron 3 Ultra as the generator: none of its 8 ideas produced a
  valid draft in 4 attempts (malformed replies or no collectable tests, see
  [`output/smoke-2/REPORT.md`](output/smoke-2/REPORT.md)). Another used Claude Haiku 5.5 as the reviewer.
* The pipeline code was written with the help of Claude Code (Anthropic Claude Opus 5.5). The code
  and documents were audited by xAI Grok 4.7, Google Gemini 4 Carbon and OpenAI Codex GPT-6
  Astra (see TECHNICAL.md, section 7); Zhipu GLM 5.3 Flash and DeepSeek V4.1 Flash were tried for
  code reading and returned nothing usable.
* Harbor 0.25.0, Docker (Colima on macOS), pytest 9.2.0, uv.

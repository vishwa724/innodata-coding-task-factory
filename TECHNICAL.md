# Coding Task Factory: technical explanation

This document covers the design decisions, core assumptions, reused components, model choices
and task-variation strategy of the factory, as the participant guide asks. Setup and usage are
in [README.md](README.md). The numbers for the submitted run are in generated files (listed at the
end), so this document never goes out of date with them.

## 1. What the factory does

It reads `pallets/click` at release `8.5.1` (commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`),
proposes feature ideas, and for each idea produces a Harbor 0.25 task package: an instruction
(the only thing the evaluated agent sees), a reference solution as a patch, hidden feature
tests, SWE-bench-style `fail_to_pass.json` / `pass_to_pass.json`, a Dockerfile that builds click
at the base commit, and `task.toml` with the 40-character `base_commit`. A task is published
only after it has proved itself by execution: locally first, then through Harbor's own
`nop` (must score 0.0) and `oracle` (must score 1.0) runs.

```
repo @ 8.5.1 -> prepare -> container baseline -> ideas (8 axes, novelty filters)
   -> author draft -> validate (F2P, full P2P, mutation) -> fairness review
   -> repair loop (max 4 drafts, failures fed back verbatim) -> package -> harbor lint
   -> harbor nop/oracle -> report + evidence
```

## 2. Design decisions

**Proof by execution, not by inspection.** Every draft is applied to a fresh `git worktree` of
the base commit and run. A draft is accepted only if:
1. the patch applies and the code parses;
2. with the patch, every new feature test passes **and the entire existing suite still passes**
   (every existing test that passes where the factory runs: 2,433 of click's 2,459 for the
   submission run, generated on macOS, where 25 Windows-only or filesystem-dependent tests are
   skipped and one is marked as an expected failure);
3. without the patch, every feature test fails (otherwise `nop` could score above 0.0);
4. **mutation testing**: each hunk of the reference solution is removed in turn, and at least
   80 % of these mutants must make a feature test fail (with at least one testable mutant).
   Mutants whose code shape (AST without docstrings and bare annotations) equals the full
   solution's are counted as equivalent, and a mutant whose patch no longer applies (a later
   hunk depends on it) is not counted at all: neither is evidence that the tests work;
5. an independent **fairness review** says the task is fair *and* lists no assertion that the
   instruction does not state.

**Hard gates that fail closed.** Mutation and fairness are hard gates: a draft that fails
either is repaired while attempts remain and the idea is **rejected** after the last one.
A missing or unreadable review counts as *not fair*, and so does a review that calls the task
fair while listing an unstated assertion. (Earlier versions waived the gates on the last attempt
and accepted such reviews; both were tightened before the submission run, see section 7.)

**Repair with concrete evidence.** A failing draft goes back to the generator with the exact
failures: failing test ids, broken regression tests with output, surviving mutants, or the
reviewer's unstated assertions. Most ideas converge in 1-3 drafts; the per-draft history is in
each run's `specs/<idea>.log.json` and summarised in `EVIDENCE.md`.

**Search/replace edits, not whole files or raw diffs.** The model writes edits as SEARCH/REPLACE
blocks against verbatim source. They apply exactly or fail with a precise message ("SEARCH text
not found in src/click/core.py: ..."), and the factory computes the patch itself with `git diff`,
so a patch is never malformed. Edits outside `src/click/` are refused, so a task can never
modify the existing tests.

**Separate verifier, untouchable tests.** Harbor runs with `environment_mode = "separate"`.
After the agent finishes, a collect hook saves its work as a `git diff` against the base
commit. The verifier starts from a clean checkout and applies only the files of that diff whose
old and new paths are both under `src/click/` (a rename from outside is dropped too), so changes
to tests, `conftest.py` files or pytest configuration have no effect; every instruction ends with
a one-line note telling the agent this. It then restores the original tests, adds the hidden
feature tests and scores: any `pass_to_pass` failure → 0.0, otherwise the share of
`fail_to_pass` passing. This is the reward rule from the guide. The outcomes a small pytest plugin
records must agree with pytest's own exit status and FAILED/ERROR summary lines, or the reward is
0.0.

**Two tamper checks on every task.** Besides `nop` and `oracle`, each package gets two more
Harbor runs in which the oracle applies a "solution" that implements nothing and tries to fake a
pass. `tamper` adds a root `conftest.py` forcing every outcome to `passed`; `tamper-src` adds
code to `src/click/__init__.py` that, on import, makes the result recorder store `passed` for
every test. Both must score 0.0. Before the audit fixes the grader scored the first 1.0 (see
section 7). The code under test runs inside the pytest process, as with any pytest-based grader,
so a more elaborate in-process attack could also fake pytest's exit status and output; the checks
raise the bar rather than rule this out.

**Container-true pass-to-pass.** Before authoring, the full suite runs inside the task image.
The image installs `less`, which click's pager tests call, so every existing test that passes
on the host also passes there; the run stops if any does not, rather than shrinking
`pass_to_pass`, so a broken image cannot weaken the regression check.

**Pinned, offline environment.** `python:3.12-slim` pinned by digest, `git` and `less` from
Debian, click installed at the base commit, `pytest==9.2.0`. Feature tests use only pytest, the standard library and
`click.testing`, with no network, real terminal, sleeps or randomness, so grading is
deterministic.

**Everything except the model is deterministic, and that is checked.** `python -m factory
reproduce <run>` finds each accepted draft in the logged model replies, re-applies it to a
fresh checkout, re-runs the whole validation including mutation testing, re-packages the task
and compares it byte for byte with the published package (optionally re-running Harbor). It
needs no model access, so judges can repeat the pipeline's work without API keys.

**Blind-solve evaluation.** `python -m factory solve <run> --model ...` gives a model a task's
`instruction.md` plus the source files it names and the files the reference solution edits (a
file hint; never the hidden tests or the reference patch), takes its patch, and grades it with
the task's own Harbor verifier (`harbor run -a oracle` with the model's patch as the solution).
This checks empirically that the instruction is enough to build the feature, and shows how
models of different strength fare. It is a single-shot check (one retry only if the edits do not
apply), not a full agent evaluation: the solver cannot run the tests or explore the repository.

## 3. Core assumptions

- `8.5.1` is a stable release whose full suite passes on the host (checked at every run start;
  the run aborts otherwise) and in the task image (checked too, see above).
- "Does not exist upstream" is checked against the latest upstream default branch at run time:
  every new API name an idea introduces is searched for in upstream's `src/`. Ideas with any
  hit are dropped (recorded in `ideas.json`).
- An instruction can specify behaviour completely in prose plus exact names, signatures,
  messages and exit codes. The generator is told to state every asserted value, and the reviewer
  checks it.
- The hidden tests are the specification. Mutation testing shows that they constrain the reference
  solution. The blind-solve evaluation shows that other models can meet them from the instruction
  plus a hint of which source files to read, without seeing the tests.
- Features are opt-in or additive, so default behaviour and existing outputs stay byte-for-byte
  the same. The full regression suite enforces this.

## 4. Reused components

| Component | Used for |
|---|---|
| Harbor 0.25.0 | `harbor lint`; `harbor run` with the built-in `nop` and `oracle` agents; task format and verifier protocol |
| click's own test suite (pytest) | the regression gate (`pass_to_pass`) and the style reference for generated tests |
| SWE-bench conventions | `fail_to_pass.json` / `pass_to_pass.json` semantics |
| git worktrees | isolated, parallel checkouts of the base commit for every validation and mutant |
| uv | fast, reproducible virtual environments |
| opencode CLI | one gateway to several model providers; keys stay in its own store |
| Docker (Colima on macOS) | Harbor's task environments |

The factory itself is about 2,000 lines of Python with no third-party runtime dependencies beyond
Harbor.

## 5. Model choices (all models and tools declared)

| Role | Model | Why |
|---|---|---|
| Idea generation and task authoring | Anthropic Claude Sonnet 5.5 (`anthropic/claude-sonnet-5-5`, via opencode) | Writes reference code that passes the full click suite and the mutation gate in few drafts. NVIDIA Nemotron 3 Ultra was tried first as the generator: none of its 8 ideas produced a valid draft in 4 attempts (malformed replies or no collectable tests, `output/smoke-2/REPORT.md`). |
| Fairness review | NVIDIA Nemotron 3 Ultra (`nvidia/nvidia/nemotron-3-ultra-550b-a55b`, via opencode) | A different model family from the generator, so it does not share its blind spots. It replaced Nemotron 3.5 Lightning 30B, which flagged a fair task as unfair. Calibrated before the run: it passed all 5 known-fair tasks and caught a planted unstated assertion 2 times out of 2 (`output/reviewer-calibration/`). |
| Blind-solve panel | see `output/run-submission/solve/SOLVE.md` | Models from different families, to show the tasks are solvable and discriminating. |
| Writing the factory's code | Claude Code (Anthropic Claude Opus 5.5) | Development assistant; the factory runs without it. |
| Auditing the code and documents (development only) | xAI Grok 4.7 (via opencode), Google Gemini 4 Carbon (Antigravity CLI), OpenAI Codex GPT-6 Astra (Codex CLI) | Reviewers from three other families; findings were checked against the code before acting (section 7). Zhipu GLM 5.3 Flash and DeepSeek V4.1 Flash were also tried for code reading and returned nothing usable. |

Earlier runs also used Claude Haiku 5.5 and Nemotron 3.5 Lightning as reviewers. The
`anthropic` and `openai` backends read keys from environment variables; the `opencode` backend
uses the opencode CLI's own login. The factory never writes a key to disk or logs.

## 6. Task variation strategy

Variation is built into the pipeline's structure, rather than left to the model's judgement:

1. **Eight variation axes** of click's design space: parameter types, option semantics, help
   output, invocation context, testing utilities, shell completion, terminal UI, and errors and
   exit codes. One model call proposes one idea per axis, so ideas start out spread across
   different subsystems.
2. **Selection filters** (`factory/ideas.py`): one idea per axis; no two ideas may introduce the
   same new API name; a lexical similarity check (threshold 0.35 on summary and behaviours)
   rejects near-duplicates; ideas whose new names already exist upstream are dropped.
3. **Behavioural, not cosmetic.** The idea prompt requires a different mechanism and code path
   for each idea ("not the same mechanism applied to different names"), opt-in behaviour, and
   20-150 changed lines.
4. **Measured afterwards.** `scripts/evidence.py` parses every file before and after each
   reference patch and lists the functions and classes each task changes or adds, then reports
   the pairwise overlap (Jaccard) between tasks. See the variation table in `EVIDENCE.md`.

## 7. Independent audit and what it changed

Before submission the code, the documents and a published run were audited by models from three
other families (section 5): xAI Grok and Google Gemini as first readers, then OpenAI Codex, which
confirmed or rejected their leads and added its own. Every finding was checked against the code
before anything changed. The real ones were fixed:

| Finding | Fix |
|---|---|
| The grader applied every agent change except the test tree, so a patch that only adds a root `conftest.py` forcing outcomes to `passed` scored **1.0** (reproduced with Harbor). | The verifier applies only files whose paths are under `src/click/`; the `tamper` run on every task must score 0.0. |
| `git apply --include` selects a rename by its destination, so a rename from outside `src/click/` would still be applied. | Both ends of every file in the patch are checked before applying. |
| Code under test can rewrite the grader's in-process result record. | Results are cross-checked against pytest's exit status and summary; the `tamper-src` run must score 0.0. |
| Reports showed the host pass-to-pass count (2,433), but each package checked only 2,409: the task image lacked `less`, so 24 pager tests were left out. | Reports show the count each package checks; the image installs `less`, and the run stops if the image fails any existing test. |
| An empty baseline (e.g. a timeout) counted as a green suite. | No results stop the run. |
| The fairness gate accepted a review that said "fair" while listing an unstated assertion (one pre-audit task). | Any listed assertion now fails the gate. |
| A mutant whose patch no longer applied was counted as killed; a draft with no testable mutants passed. | Such mutants are not counted; at least one testable mutant is required. |
| An edit path with `..` could leave `src/click/`. | Paths are normalised and checked. |
| `verify_tasks.sh` passed with no tasks or when Harbor failed; `reproduce` ignored mutant counts and could certify a subset of tasks; `solve` counted provider errors as failed patches. | All of these fail closed or are reported separately now. |
| The runner image lacked `less`, so `reproduce` in Docker would stop at the baseline. | Installed. |

Two more faults turned up while verifying the final run, and were fixed the same way:

| Finding | Fix |
|---|---|
| A model call could run far past its 15-minute timeout: `opencode run` starts helper processes that keep the output pipes open, so killing only the parent did not end the call (one blind-solve call ran for 2 hours). | Each call runs in its own process group, which is killed on timeout (unit-tested). |
| Reproducing in the Linux runner reported every task as different: pass-to-pass had been computed on macOS, where 26 platform-dependent click tests do not run, and one of them (`test_path_surrogates`, which needs non-UTF-8 file names) passes on Linux. | `reproduce` checks that every published pass-to-pass test passes again, and lists the tests that pass only on the reproducing platform separately instead of calling the package different. |

Because the grader and the package contents changed, the submission run was generated again with
the final code (`output/run-submission`). The earlier run is kept as `output/run-pre-audit`: its
tasks still pass `nop`/`oracle`, but with the older grader.

## 8. Limitations and next steps

- Pass-to-pass is computed where the factory runs. The submission run was generated on macOS,
  so its packages check 2,433 tests; generating on Linux would add `test_path_surrogates`, the
  one platform-dependent test that passes there.
- The upstream novelty check matches the new API *names* an idea introduces; an upstream feature
  with the same behaviour under different names would not be caught.
- Only the click profile is implemented; `factory/profiles.py` is the seam for zod and jsoncpp
  (test command, source and test directories, Dockerfile template).
- The fairness reviewer is a model; it is calibrated, and backed by the blind-solve check, but
  not infallible: the audit found one pre-audit task whose tests expect the new callbacks to run
  only once per context, which its instruction did not say.
- Grading runs the code under test inside the pytest process (as any pytest-based grader does);
  the cross-checks and tamper runs make faking a pass harder, not impossible.
- Mutation testing drops whole hunks; finer-grained mutants (operators, constants) would make
  the test-strength evidence stronger.
- The blind-solve check is single-shot. Running full agents (e.g. Harbor's `claude-code`,
  `codex` or `opencode` agents) needs provider keys inside the task container.

## 9. Where the evidence is

| File | Contents |
|---|---|
| `output/run-submission/REPORT.md` | the run's own report: tasks, attempts, rewards |
| `output/run-submission/EVIDENCE.md` | metrics, validation matrix, variation analysis, every failure case, manual fixes (none) |
| `output/run-submission/REPRODUCE.md` | re-derivation without model calls, byte-identical package check |
| `output/run-submission/solve/SOLVE.md` | blind-solve rewards per model and task, graded by Harbor |
| `output/run-submission/harbor-jobs/` | every Harbor job folder: nop, oracle and both tamper runs per task |
| `output/run-submission/llm-log/` | every prompt and response |
| `output/run-pre-audit/` | the previous submission run (5 of 5 valid), generated before the audit with the older grader |
| `output/run-final/`, `output/tasks-batch1/` | two earlier runs (5 and 3 valid tasks) with the earlier, softer review gate |

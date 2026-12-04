# Validation evidence: `run-submission`

## Run metrics

- Repository `8.5.1` at `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`; 2459 existing tests green at the base commit; all of them also pass inside the task image, so none is excluded.
- Generator `opencode:anthropic/claude-sonnet-5-5`, reviewer `opencode:nvidia/nvidia/nemotron-3-ultra-550b-a55b`.
- Wall time 23.4 min; 14 model calls; 8 ideas proposed, 7 kept after the novelty filters, 5 built, 5 accepted and Harbor-valid.
- 8 drafts executed in total (1.6 per idea built).

| Stage | Finished at (s) |
|---|---|
| prepare | 8.0 |
| baseline | 8.0 |
| ideas | 72.2 |
| author:duration-param-type | 207.9 |
| author:option-conflicts-with | 283.1 |
| author:option-help-groups | 454.6 |
| author:context-call-on-error | 454.6 |
| author:result-assertions | 585.9 |
| harbor:click-duration-param-type | 748.3 |
| harbor:click-option-conflicts-with | 908.0 |
| harbor:click-option-help-groups | 1077.1 |
| harbor:click-context-call-on-error | 1241.3 |
| harbor:click-result-assertions | 1406.5 |

## Validation matrix (Harbor 0.25)

| Task | F2P tests | P2P tests | Mutants killed | Fair (reviewer) | Lint | nop | oracle | tamper (conftest / src) |
|---|---|---|---|---|---|---|---|---|
| `click-duration-param-type` | 45 | 2433 | 3/3 | True | ok | 0.0 | 1.0 | 0.0 / 0.0 |
| `click-option-conflicts-with` | 16 | 2433 | 5/5 | True | ok | 0.0 | 1.0 | 0.0 / 0.0 |
| `click-option-help-groups` | 14 | 2433 | 4/4 | True | ok | 0.0 | 1.0 | 0.0 / 0.0 |
| `click-context-call-on-error` | 16 | 2433 | 4/4 | True | ok | 0.0 | 1.0 | 0.0 / 0.0 |
| `click-result-assertions` | 19 | 2433 | 2/2 | True | ok | 0.0 | 1.0 | 0.0 / 0.0 |

## Variation analysis

Each task comes from a different variation axis. The table shows what each reference solution actually changes, found by parsing each file before and after the patch: the existing functions/classes it modifies, the ones it adds, and size. Overlap is the Jaccard similarity of these sets between two tasks.

| Task | Axis | Files | Existing functions/classes changed | New functions/classes | +/- lines |
|---|---|---|---|---|---|
| `click-duration-param-type` | parameter-types | __init__.py, types.py | - | types.Duration | +116 / -0 |
| `click-option-conflicts-with` | option-semantics | core.py | core.Command.parse_args, core.Option.__init__, core.Option.to_info_dict | core.Command._check_option_conflicts | +74 / -1 |
| `click-option-help-groups` | help-output | core.py | core.Command.format_options, core.Option.__init__, core.Option.to_info_dict | - | +33 / -1 |
| `click-context-call-on-error` | invocation-context | core.py | core.Context.__init__, core.Context._close_with_exception_info, core.Context.exit | core.Context._is_error, core.Context._run_error_callbacks, core.Context.call_on_error | +62 / -5 |
| `click-result-assertions` | testing-utilities | testing.py | - | testing.Result.assert_exit_code, testing.Result.json | +47 / -0 |

- Distinct axes: 5 of 5 tasks (help-output, invocation-context, option-semantics, parameter-types, testing-utilities).
- Highest overlap of touched functions between any two tasks (Jaccard): 0.57 (`click-option-conflicts-with` vs `click-option-help-groups`).
- Mean pairwise overlap: 0.06.

## Failure cases caught by the pipeline

Every draft is executed. These are the reasons drafts were sent back (or ideas dropped) in this run, all recorded in `specs/<idea>.log.json`:

| Outcome of a draft | Count |
|---|---|
| accepted (`passed`) | 5 |
| feature test failed with the solution, or an existing test broke (`with-patch`) | 1 |
| reference edits did not apply / syntax error (`edits`) | 1 |
| feature test already passed without the solution (`without-patch`) | 1 |

Per idea:

- **context-call-on-error**: 2 draft(s), accepted.
  - draft 1: `with-patch` - feature test does not pass with the solution: tests/test_task_feature.py::test_callbacks_run_when_outermost_with_block_closes (failed)
- **duration-param-type**: 1 draft(s), accepted.
- **option-conflicts-with**: 3 draft(s), accepted.
  - draft 1: `edits` - after applying the edits, src/click/core.py has a syntax error at line 1370: unexpected character after line continuation character
    def _check_option_conflicts(
        self, ctx: Context, params: cabc.Sequence[Param
  - draft 2: `without-patch` - feature test already passes before the change (not a fail-to-pass test): tests/test_task_feature.py::test_normal_usage_without_conflicts_unaffected
- **option-help-groups**: 1 draft(s), accepted.
- **result-assertions**: 1 draft(s), accepted.

Ideas rejected before authoring (novelty and diversity filters):

- `choice-completion-descriptions`: new names already exist upstream: ['descriptions']

## Manual fixes

None. No task file was edited by hand: every package is exactly what the pipeline wrote. Local absolute paths in logs were rewritten to relative paths before publishing.

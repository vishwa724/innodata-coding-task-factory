# Validation evidence: `run-pre-audit`

## Run metrics

- Repository `8.5.1` at `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`; 2459 existing tests green at the base commit; 24 fail only inside the task image (click's pager tests need `less`) and are excluded from pass_to_pass.
- Generator `opencode:anthropic/claude-sonnet-5-5`, reviewer `opencode:nvidia/nvidia/nemotron-3-ultra-550b-a55b`.
- Wall time 16.4 min; 13 model calls; 8 ideas proposed, 7 kept after the novelty filters, 5 built, 5 accepted and Harbor-valid.
- 7 drafts executed in total (1.4 per idea built).

| Stage | Finished at (s) |
|---|---|
| prepare | 8.6 |
| baseline | 8.6 |
| ideas | 65.8 |
| author:duration-param-type | 195.1 |
| author:option-conflicts-with | 252.2 |
| author:option-help-groups | 358.2 |
| author:context-call-on-success | 452.9 |
| author:result-assert-helpers | 521.3 |
| harbor:click-duration-param-type | 617.4 |
| harbor:click-option-conflicts-with | 710.0 |
| harbor:click-option-help-groups | 796.5 |
| harbor:click-context-call-on-success | 892.5 |
| harbor:click-result-assert-helpers | 981.8 |

## Validation matrix (Harbor 0.25)

| Task | F2P tests | P2P tests | Mutants killed | Fair (reviewer) | Lint | nop | oracle |
|---|---|---|---|---|---|---|---|
| `click-duration-param-type` | 34 | 2409 | 3/3 | True | ok | 0.0 | 1.0 |
| `click-option-conflicts-with` | 22 | 2409 | 6/6 | True | ok | 0.0 | 1.0 |
| `click-option-help-groups` | 12 | 2409 | 4/4 | True | ok | 0.0 | 1.0 |
| `click-context-call-on-success` | 23 | 2409 | 4/5 | True | ok | 0.0 | 1.0 |
| `click-result-assert-helpers` | 19 | 2409 | 1/1 | True | ok | 0.0 | 1.0 |

## Variation analysis

Each task comes from a different variation axis. The table shows what each reference solution actually changes, found by parsing each file before and after the patch: the existing functions/classes it modifies, the ones it adds, and size. Overlap is the Jaccard similarity of these sets between two tasks.

| Task | Axis | Files | Existing functions/classes changed | New functions/classes | +/- lines |
|---|---|---|---|---|---|
| `click-duration-param-type` | parameter-types | __init__.py, types.py | - | types.Duration, types.DurationInfoDict | +122 / -0 |
| `click-option-conflicts-with` | option-semantics | core.py | core.Command.parse_args, core.Option.__init__, core.Option.to_info_dict | core.Command._check_option_conflicts | +73 / -1 |
| `click-option-help-groups` | help-output | core.py | core.Command.format_options, core.Option.__init__, core.Option.to_info_dict | - | +23 / -1 |
| `click-context-call-on-success` | invocation-context | core.py | core.Command.main, core.Context.__exit__, core.Context.__init__, core.Context._close_with_exception_info, core.Context.close | core.Context._run_success_callbacks, core.Context.call_on_success | +52 / -2 |
| `click-result-assert-helpers` | testing-utilities | testing.py | - | testing.Result._format_assertion_details, testing.Result.assert_failure, testing.Result.assert_success | +81 / -0 |

- Distinct axes: 5 of 5 tasks (help-output, invocation-context, option-semantics, parameter-types, testing-utilities).
- Highest overlap of touched functions between any two tasks (Jaccard): 0.50 (`click-option-conflicts-with` vs `click-option-help-groups`).
- Mean pairwise overlap: 0.06.

## Failure cases caught by the pipeline

Every draft is executed. These are the reasons drafts were sent back (or ideas dropped) in this run, all recorded in `specs/<idea>.log.json`:

| Outcome of a draft | Count |
|---|---|
| accepted (`passed`) | 5 |
| feature test failed with the solution, or an existing test broke (`with-patch`) | 1 |
| feature test already passed without the solution (`without-patch`) | 1 |

Per idea:

- **context-call-on-success**: 3 draft(s), accepted.
  - draft 1: `with-patch` - feature test does not pass with the solution: tests/test_task_feature.py::test_failing_success_callback_propagates_and_cleans_up (failed)
  - draft 2: `without-patch` - feature test already passes before the change (not a fail-to-pass test): tests/test_task_feature.py::test_group_subcommand_failure_skips_all_callbacks
- **duration-param-type**: 1 draft(s), accepted.
- **option-conflicts-with**: 1 draft(s), accepted.
- **option-help-groups**: 1 draft(s), accepted.
- **result-assert-helpers**: 1 draft(s), accepted.

Ideas rejected before authoring (novelty and diversity filters):

- `choice-completion-descriptions`: new names already exist upstream: ['descriptions']

## Manual fixes

None. No task file was edited by hand: every package is exactly what the pipeline wrote. Local absolute paths in logs were rewritten to relative paths before publishing.

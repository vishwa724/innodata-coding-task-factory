# Validation evidence: `run-final`

## Run metrics

- Repository `8.5.1` at `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`; 2459 existing tests green at the base commit; 24 fail only inside the task image (click's pager tests need `less`) and are excluded from pass_to_pass.
- Generator `opencode:anthropic/claude-sonnet-5-5`, reviewer `opencode:nvidia/nvidia/nemotron-3.5-lightning-30b-a3b`.
- Wall time 29.3 min; 23 model calls; 8 ideas proposed, 8 kept after the novelty filters, 5 built, 5 accepted and Harbor-valid.
- 13 drafts executed in total (2.6 per idea built).

| Stage | Finished at (s) |
|---|---|
| prepare | 8.5 |
| baseline | 8.5 |
| ideas | 75.9 |
| author:bytesize-param-type | 447.1 |
| author:option-conflicts-with | 619.9 |
| author:option-help-heading | 842.6 |
| author:group-default-command | 1174.6 |
| author:result-assert-exit-code | 1312.1 |
| harbor:click-bytesize-param-type | 1414.9 |
| harbor:click-option-conflicts-with | 1495.1 |
| harbor:click-option-help-heading | 1576.4 |
| harbor:click-group-default-command | 1661.8 |
| harbor:click-result-assert-exit-code | 1758.8 |

## Validation matrix (Harbor 0.25)

| Task | F2P tests | P2P tests | Mutants killed | Fair (reviewer) | Lint | nop | oracle |
|---|---|---|---|---|---|---|---|
| `click-bytesize-param-type` | 38 | 2433 | 2/2 | True | ok | 0.0 | 1.0 |
| `click-option-conflicts-with` | 19 | 2433 | 6/6 | True | ok | 0.0 | 1.0 |
| `click-option-help-heading` | 17 | 2433 | 3/3 | True | ok | 0.0 | 1.0 |
| `click-group-default-command` | 19 | 2433 | 6/6 | False | ok | 0.0 | 1.0 |
| `click-result-assert-exit-code` | 18 | 2433 | 1/1 | True | ok | 0.0 | 1.0 |

## Variation analysis

Each task comes from a different variation axis. The table shows what each reference solution actually changes, found by parsing each file before and after the patch: the existing functions/classes it modifies, the ones it adds, and size. Overlap is the Jaccard similarity of these sets between two tasks.

| Task | Axis | Files | Existing functions/classes changed | New functions/classes | +/- lines |
|---|---|---|---|---|---|
| `click-bytesize-param-type` | parameter-types | __init__.py, types.py | - | types.ByteSize, types.ByteSizeInfoDict | +103 / -0 |
| `click-option-conflicts-with` | option-semantics | core.py | core.Command.parse_args, core.Option.__init__, core.Option.to_info_dict | core.Command._check_conflicts, core._is_explicitly_supplied | +74 / -1 |
| `click-option-help-heading` | help-output | core.py | core.Command.format_options, core.Option.__init__ | - | +38 / -2 |
| `click-group-default-command` | invocation-context | core.py | core.Group.__init__, core.Group.invoke, core.Group.resolve_command, core.Group.to_info_dict | core.Group._resolve_with_default | +63 / -3 |
| `click-result-assert-exit-code` | testing-utilities | testing.py | - | testing.Result.assert_exit_code | +35 / -0 |

- Distinct axes: 5 of 5 tasks (help-output, invocation-context, option-semantics, parameter-types, testing-utilities).
- Highest overlap of touched functions between any two tasks (Jaccard): 0.38 (`click-option-conflicts-with` vs `click-option-help-heading`).
- Mean pairwise overlap: 0.04.

## Failure cases caught by the pipeline

Every draft is executed. These are the reasons drafts were sent back (or ideas dropped) in this run, all recorded in `specs/<idea>.log.json`:

| Outcome of a draft | Count |
|---|---|
| accepted (`passed`) | 5 |
| fairness review: assertion not stated in the instruction (`review`) | 4 |
| feature test failed with the solution, or an existing test broke (`with-patch`) | 3 |
| reference edits did not apply / syntax error (`edits`) | 1 |

Per idea:

- **bytesize-param-type**: 3 draft(s), accepted.
  - draft 1: `with-patch` - existing test broken by the solution: tests/test_imports.py::test_light_imports
  - draft 2: `review` - test_lenient_syntax_and_fractions: fractional numbers without a unit (1.9 and 5.) are not described in the instruction; test_invalid_values: input strings 1 2 MB and 1.5.2KB are not listed as invalid in the instruction; 
- **group-default-command**: 4 draft(s), accepted.
  - draft 1: `edits` - after applying the edits, src/click/core.py has a syntax error at line 2117: unexpected character after line continuation character
    def _resolve_with_default(
        self, ctx: Context, args: list[str]
    ) -> tupl
  - draft 2: `review` - test_help_is_handled_by_group: asserts that 'run fast' and 'group verbose' are not in help output, which is not guaranteed by the instruction
  - draft 3: `review` - test_no_args_runs_default; test_unknown_first_token_goes_to_default; test_explicit_commands_take_precedence; test_group_options_parsed_before_dispatch; test_help_is_handled_by_group; test_invoke_without_command_with_defa
- **option-conflicts-with**: 2 draft(s), accepted.
  - draft 1: `review` - test_single_or_no_option_succeeds: asserts exact output strings with specific values and trailing newline, not specified in the instruction; test_value_options_conflict: asserts exact output 'a None' with trailing newlin
- **option-help-heading**: 3 draft(s), accepted.
  - draft 1: `with-patch` - feature test does not pass with the solution: tests/test_task_feature.py::test_non_string_heading_raises_through_decorator (failed)
  - draft 2: `with-patch` - existing test broken by the solution: tests/test_info_dict.py::test_command[Command]
- **result-assert-exit-code**: 1 draft(s), accepted.

## Manual fixes

None. No task file was edited by hand: every package is exactly what the pipeline wrote. Local absolute paths in logs were rewritten to relative paths before publishing.

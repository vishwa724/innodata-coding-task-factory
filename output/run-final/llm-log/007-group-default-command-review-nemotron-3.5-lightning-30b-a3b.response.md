{
  "fair": false,
  "unspecified_assertions": [
    "test_no_args_runs_default",
    "test_unknown_first_token_goes_to_default",
    "test_explicit_commands_take_precedence",
    "test_group_options_parsed_before_dispatch",
    "test_help_is_handled_by_group",
    "test_invoke_without_command_with_default",
    "test_no_args_is_help_default_and_explicit"
  ],
  "notes": "Several tests assert exact output strings, help content, or specific substrings that are not explicitly stated in the instruction; the core behaviours are covered but these assertions go beyond the specification."
}
[
  {
    "slug": "bytesize-param-type",
    "title": "Add a ByteSize parameter type for human-readable data sizes",
    "category": "parameter-types",
    "summary": "Introduce `click.ByteSize`, a ParamType that converts strings such as `10MB`, `1.5GiB` or `512` into an integer number of bytes. Authors can optionally bound the result with `min` and `max`, so options like `--max-upload 25MB` do not need a custom callback.",
    "touches": ["src/click/types.py", "src/click/__init__.py"],
    "new_api_names": ["ByteSize", "click.BYTE_SIZE", "ByteSize.min", "ByteSize.max"],
    "behaviours": [
      "`ByteSize().convert('512', None, None)` returns 512, and a bare integer with no unit counts as bytes.",
      "Decimal units B, KB, MB, GB and TB use powers of 1000, so '10MB' gives 10_000_000. Binary units KiB, MiB, GiB and TiB use powers of 1024, so '1KiB' gives 1024.",
      "Unit matching is case-insensitive and tolerates whitespace between number and unit, so '2 gib' gives 2147483648. Fractional numbers are allowed, and the result is truncated to int, so '1.5KiB' gives 1536.",
      "An unknown unit ('5XB'), a non-numeric prefix ('abc'), or a negative number fails with BadParameter via `self.fail`, using a message that mentions the invalid value.",
      "When `min` and/or `max` are given (in bytes, inclusive), values outside the range fail with a BadParameter message that states the allowed range. For example, `ByteSize(max=1024)` rejects '2KiB'.",
      "An int input (for example a Python default of `1024`) is passed through unchanged after range validation, so `default=1024` works without being a string.",
      "`to_info_dict()` returns a dict with `param_type` 'ByteSize', `name` 'bytes' and the `min` and `max` values. `get_metavar` returns 'SIZE'.",
      "`type=click.ByteSize(min=1)` works on an `Option` end to end under `CliRunner`, e.g. `--limit 2KB` gives 2000 in the callback."
    ]
  },
  {
    "slug": "option-conflicts-with",
    "title": "Add a conflicts_with constraint to Option declarations",
    "category": "option-semantics",
    "summary": "Let an Option declare `conflicts_with=['other_param']`, listing parameter names it cannot be combined with. If the user explicitly supplies both on the command line or through an environment variable, Click fails with a usage error instead of making every command hand-roll the check.",
    "touches": ["src/click/core.py"],
    "new_api_names": ["Option(conflicts_with=...)", "Option.conflicts_with"],
    "behaviours": [
      "`@click.option('--json', 'as_json', is_flag=True, conflicts_with=['as_yaml'])` together with `--yaml` as `as_yaml` produces exit code 2 when both flags are passed, and a usage error message containing both option names, for example \"Option '--json' cannot be used together with '--yaml'.\"",
      "Passing only one of the two options succeeds, and passing neither succeeds.",
      "A value only counts as 'supplied' when its parameter source is COMMANDLINE or ENVIRONMENT. Values from DEFAULT, DEFAULT_MAP or PROMPT never trigger the conflict, so a default on the conflicting option does not cause an error.",
      "The declaration is effective from one side only: the check fires regardless of which of the two options appears first on the command line or is first in processing order.",
      "Names listed in `conflicts_with` that do not match any parameter of the command are ignored silently.",
      "`conflicts_with` accepts any sequence of strings, stores it as a list on the option, and defaults to an empty list.",
      "`Option.to_info_dict()` includes a `conflicts_with` key with the list of names.",
      "With `multiple=True` or `count=True` options, any non-empty explicit supply counts as supplied."
    ]
  },
  {
    "slug": "option-help-heading",
    "title": "Group options under custom headings in help output",
    "category": "help-output",
    "summary": "Add a `help_heading` keyword to Option so commands with many options can split their `--help` output into named sections such as 'Network options' or 'Output options'. Options without a heading stay in the standard 'Options:' section.",
    "touches": ["src/click/core.py"],
    "new_api_names": ["Option(help_heading=...)", "Option.help_heading"],
    "behaviours": [
      "Options with `help_heading=None` keep appearing under 'Options:' exactly as before, so output for existing commands is byte-for-byte unchanged.",
      "Options sharing a `help_heading` string are rendered together in their own section titled '<heading>:' after the 'Options:' section.",
      "Heading sections appear in order of first appearance among the command's params, and options inside a section keep declaration order.",
      "Hidden options are omitted. A heading section whose options are all hidden is not printed at all.",
      "If every visible option has a heading, the plain 'Options:' section is omitted. The auto-added `--help` option has no heading, so it remains in 'Options:'.",
      "Argument help records are unaffected, and `Group.format_options` still lists commands in its own 'Commands:' section after the option sections.",
      "`Option.to_info_dict()` includes a `help_heading` key, which is None when unset.",
      "Passing a non-string, non-None `help_heading` raises TypeError at construction."
    ]
  },
  {
    "slug": "group-default-command",
    "title": "Add default_command to Group for implicit subcommand dispatch",
    "category": "invocation-context",
    "summary": "Allow `Group(default_command='run')` so that invoking the group without a subcommand, or with a first token that is not a known subcommand, dispatches to the named default command. This avoids third-party default-group workarounds and keeps the group's own options working as usual.",
    "touches": ["src/click/core.py"],
    "new_api_names": ["Group(default_command=...)", "Group.default_command"],
    "behaviours": [
      "With `default_command='run'` and a registered 'run' command, invoking the group with no arguments runs 'run' with no arguments. `no_args_is_help` then defaults to False unless explicitly set.",
      "If the first remaining argument after group options is not a registered command name, the whole remaining argument list is passed to the default command (e.g. `cli --fast file.txt` runs `run --fast file.txt`).",
      "A first token that names a registered command still dispatches to that command, so explicit subcommands take precedence over the default.",
      "Group-level options are parsed before dispatch, so `cli --verbose run` and `cli --verbose` both set the group option and, in the second case, fall through to the default command.",
      "`ctx.invoked_subcommand` is the default command's name when it is dispatched implicitly, and the sub-context's `info_name` is that name.",
      "If `default_command` names a command that is not registered when dispatch happens, a UsageError with a message like \"Default command 'run' not found.\" is raised, giving exit code 2.",
      "With `default_command=None` (the default) behaviour is unchanged, including the 'No such command' error for unknown names.",
      "`Group.to_info_dict()` includes a `default_command` key."
    ]
  },
  {
    "slug": "result-assert-exit-code",
    "title": "Add Result.assert_exit_code for informative test failures",
    "category": "testing-utilities",
    "summary": "Add `Result.assert_exit_code(expected=0)` so tests can assert an exit code and, on failure, get a message that includes the captured output and any exception. This replaces the common `assert result.exit_code == 0, result.output` pattern and improves debugging when a CLI crashes.",
    "touches": ["src/click/testing.py"],
    "new_api_names": ["Result.assert_exit_code"],
    "behaviours": [
      "When `result.exit_code == expected`, the method returns the Result itself so calls can be chained, e.g. `result.assert_exit_code(0).output`.",
      "The default `expected` is 0.",
      "On mismatch it raises AssertionError whose message starts with 'Expected exit code {expected}, got {actual}'.",
      "The failure message includes a line 'Output:' followed by the combined `result.output` text.",
      "If `result.exception` is set and is not a SystemExit, the message also includes 'Exception: ' followed by the repr of the exception.",
      "If the exception is None or a SystemExit, no 'Exception:' line is included.",
      "When the invocation produced no output, the message shows an empty Output section rather than failing or omitting it.",
      "`expected` may also be a collection of ints, in which case any member matches. The message then lists the expected codes."
    ]
  },
  {
    "slug": "static-shell-complete-values",
    "title": "Accept a static list of values for the shell_complete parameter",
    "category": "shell-completion",
    "summary": "Allow `shell_complete=` on Option and Argument to be a sequence of strings or CompletionItem objects as well as a callable. Click filters the list by the incomplete text, so simple fixed completions no longer need a custom function.",
    "touches": ["src/click/core.py"],
    "new_api_names": ["Parameter(shell_complete=<sequence>)"],
    "behaviours": [
      "`@click.option('--env', shell_complete=['dev', 'staging', 'prod'])` completes 'st' to a single CompletionItem 'staging' of type 'plain'.",
      "An empty incomplete string returns every item, in the original list order.",
      "Entries may be CompletionItem instances. They are filtered by `value.startswith(incomplete)` and returned with their `type` and `help` preserved.",
      "A list mixing str and CompletionItem entries is supported.",
      "Tuples and other non-string sequences are accepted. A bare string such as `shell_complete='abc'` raises TypeError at Parameter construction, because it is ambiguous.",
      "When nothing matches, an empty list is returned and no error is raised.",
      "The static list is used by `ShellComplete.get_completions` for both options and arguments. For example, completing `--env st` through a BashComplete instance yields 'staging'.",
      "Existing callable `shell_complete` functions keep working unchanged, and a callable may still return a list of str or CompletionItem."
    ]
  },
  {
    "slug": "termui-select-menu",
    "title": "Add click.select for numbered-menu selection prompts",
    "category": "terminal-ui",
    "summary": "Add `click.select(text, choices, default=None)`, which prints a numbered menu of choices and prompts for the number, returning the chosen item. It re-prompts on invalid input, and a default index can be offered so users can press Enter to accept.",
    "touches": ["src/click/termui.py", "src/click/__init__.py"],
    "new_api_names": ["select"],
    "behaviours": [
      "`click.select('Pick one', ['red', 'green', 'blue'])` writes the text, then lines '1) red', '2) green' and '3) blue', and then prompts for a number.",
      "Entering '2' returns 'green'. The return value is the original item from `choices`, not its display string.",
      "A number out of range or non-numeric input prints an error message, via the normal prompt validation, and prompts again.",
      "When `default` is an item from `choices`, the prompt shows its 1-based index as the default, and an empty answer returns that item.",
      "A `default` that is not in `choices` raises ValueError. An empty `choices` raises ValueError.",
      "Items that are not strings are displayed with `str()` but returned unchanged.",
      "End of input, such as exhausted CliRunner input, raises Abort, matching `click.prompt`.",
      "The `err=True` option sends both the menu and the prompt to stderr."
    ]
  },
  {
    "slug": "main-error-exit-codes",
    "title": "Map unhandled exception types to exit codes in Command.main",
    "category": "errors-and-exit",
    "summary": "Add an `error_exit_codes` keyword to `Command.main` (and thus `CliRunner.invoke`) that maps exception types to exit codes. In standalone mode, a matching exception raised from the command is reported as a one-line 'Error:' message on stderr and the process exits with the mapped code, instead of printing a traceback.",
    "touches": ["src/click/core.py"],
    "new_api_names": ["Command.main(error_exit_codes=...)"],
    "behaviours": [
      "`cli.main(error_exit_codes={FileNotFoundError: 66}, standalone_mode=True)` exits with code 66 when the callback raises FileNotFoundError, and writes 'Error: <message>' to stderr with no traceback.",
      "Matching uses `isinstance` and checks the mapping in iteration order, so the first matching type wins, and subclasses of a listed type match.",
      "Exceptions that match no entry propagate unchanged, so the usual traceback and CliRunner `result.exception` behaviour is preserved.",
      "ClickException, Abort and Exit keep their existing handling and are never remapped, even if a mapping entry would match them.",
      "If `str(exc)` is empty, the message uses the exception class name, for example 'Error: TimeoutError'.",
      "With `standalone_mode=False` the mapping is ignored and the exception propagates.",
      "Under `CliRunner.invoke(cli, args, error_exit_codes={...})`, `result.exit_code` equals the mapped code and `result.stderr` contains the message.",
      "Values in the mapping must be ints, and a non-int value raises TypeError when `main` is called, before the command runs. Omitting the argument leaves behaviour unchanged."
    ]
  }
]
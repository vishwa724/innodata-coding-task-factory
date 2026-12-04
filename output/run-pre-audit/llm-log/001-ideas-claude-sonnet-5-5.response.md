```json
[
  {
    "slug": "duration-param-type",
    "title": "Add a Duration parameter type that converts strings like '1h30m' to timedelta",
    "category": "parameter-types",
    "summary": "Introduce `click.Duration`, a ParamType that parses compact duration strings such as `90s`, `1h30m` or `2w3d` into `datetime.timedelta`. It optionally enforces minimum and maximum durations, so CLIs can accept timeouts and intervals without hand-written parsing.",
    "touches": ["src/click/types.py", "src/click/__init__.py"],
    "new_api_names": ["Duration", "Duration.min", "Duration.max", "click.DURATION"],
    "behaviours": [
      "`Duration().convert('1h30m', None, None)` returns `timedelta(hours=1, minutes=30)`. Supported unit suffixes are `w`, `d`, `h`, `m` and `s`, and units may appear in any order, each at most once.",
      "Units are case-insensitive and surrounding whitespace is stripped, so `' 2H 15M '` equals `timedelta(hours=2, minutes=15)`.",
      "A bare number with no unit, an unknown unit (`5x`), an empty string, a repeated unit (`1h2h`), or a negative or fractional number fails with a BadParameter whose message says the value is not a valid duration.",
      "An existing `timedelta` instance passes through `convert` unchanged.",
      "`Duration(min=timedelta(seconds=5), max=timedelta(hours=1))` rejects `3s` and `2h` with a BadParameter that mentions the allowed range, and accepts `5s` and `1h` because the bounds are inclusive.",
      "`get_metavar` returns `DURATION`, and `to_info_dict()` has `param_type` `Duration` and includes `min` and `max` as total seconds, or `None` when unset.",
      "Used as `@click.option('--timeout', type=click.Duration())`, the callback receives a `timedelta`. An invalid value yields exit code 2 and a usage error naming `--timeout`."
    ]
  },
  {
    "slug": "option-conflicts-with",
    "title": "Add a `conflicts_with` argument to Option for mutually exclusive options",
    "category": "option-semantics",
    "summary": "Let an option declare the names of other parameters it cannot be combined with, using `conflicts_with=['verbose']`. If both are supplied explicitly on the command line, Click raises a usage error. Values from defaults or environment variables do not count as conflicting.",
    "touches": ["src/click/core.py"],
    "new_api_names": ["Option(conflicts_with=...)", "Option.conflicts_with"],
    "behaviours": [
      "`@click.option('--json', 'as_json', is_flag=True, conflicts_with=['as_yaml'])` and `@click.option('--yaml', 'as_yaml', is_flag=True)`: passing both `--json --yaml` exits with code 2 and prints a usage error. The error mentions both option names, e.g. `Option '--json' cannot be used together with '--yaml'.`",
      "Passing only one of the two options works normally.",
      "The conflict is symmetric. It is detected regardless of the order on the command line, and it is enough for only one of the two options to declare `conflicts_with`.",
      "Only values whose parameter source is COMMANDLINE count. If the other option is set through `envvar`, `default_map` or `default`, no error is raised.",
      "`conflicts_with` accepts a single string or a sequence of strings, and is stored as a tuple, or empty when unset. Naming a parameter that does not exist on the command raises a `TypeError` or `RuntimeError` naming the unknown parameter when the context is created or parsed, not a silent pass.",
      "`Option.to_info_dict()` includes a `conflicts_with` key listing the names.",
      "With `resilient_parsing=True` (completion mode) the conflict check is skipped and no error is raised."
    ]
  },
  {
    "slug": "option-help-groups",
    "title": "Add `help_group` to Option to render options under custom headings in --help",
    "category": "help-output",
    "summary": "Allow options to be given a `help_group` label so that `--help` renders them in separate titled sections (e.g. `Network options:`) instead of one flat `Options:` list. Options without a group stay in the default `Options:` section.",
    "touches": ["src/click/core.py"],
    "new_api_names": ["Option(help_group=...)", "Option.help_group"],
    "behaviours": [
      "`@click.option('--host', help_group='Network')` makes the help output contain a `Network:` section, after the main `Options:` section, with a `--host` row. `--host` no longer appears under `Options:`.",
      "Groups appear in order of first appearance among the command's params, and options within a group keep their declaration order.",
      "Options without `help_group`, including the automatic `--help` option, remain in the default `Options:` section.",
      "Hidden options (`hidden=True`) are omitted. A group whose options are all hidden produces no heading at all.",
      "Several options sharing the same label are collected into one section with a single heading.",
      "Column alignment within each section is computed independently per `write_dl` call, and the existing wrapping behaviour is unchanged.",
      "`Option.to_info_dict()` includes `help_group`, which is `None` when unset.",
      "A command whose options define no groups produces exactly the same help output as before."
    ]
  },
  {
    "slug": "context-call-on-success",
    "title": "Add Context.call_on_success for callbacks that run only on successful completion",
    "category": "invocation-context",
    "summary": "Add `Context.call_on_success(f)`, which registers a callback that runs when the context scope exits without any exception. Unlike `call_on_close`, it is skipped when the command fails. This is useful for committing a transaction or writing an output file only after the command finishes cleanly.",
    "touches": ["src/click/core.py"],
    "new_api_names": ["Context.call_on_success"],
    "behaviours": [
      "`ctx.call_on_success(f)` returns `f`, so it can be used as a decorator. `f` is invoked with no arguments when the outermost `with ctx` block exits normally.",
      "If the command callback raises any exception (ValueError, UsageError, Abort, or Exit including `ctx.exit(0)`), the registered success callbacks are not run, and the exception still propagates.",
      "Multiple callbacks run in reverse registration order, like `call_on_close`.",
      "Success callbacks run before the `call_on_close` callbacks and before resources registered with `with_resource` are cleaned up.",
      "If a success callback raises, the exception propagates out of the `with` block and the close callbacks and resources are still cleaned up.",
      "In nested `with ctx` usage (`ctx.scope(cleanup=False)`), callbacks only run when the final cleanup happens. For a group, a subcommand's own context runs its callbacks when that subcommand finishes.",
      "Under `CliRunner`, a command that registers a success callback printing 'committed' shows it in the output on exit code 0 and not when the command fails with exit code 1 or 2."
    ]
  },
  {
    "slug": "result-assert-helpers",
    "title": "Add assert_success and assert_failure helpers to click.testing.Result",
    "category": "testing-utilities",
    "summary": "Give `Result` two chainable assertion helpers, `assert_success()` and `assert_failure(exit_code=None)`. On a mismatch they raise AssertionError with a diagnostic message containing the exit code, captured output and exception, which makes failing CLI tests easier to debug.",
    "touches": ["src/click/testing.py"],
    "new_api_names": ["Result.assert_success", "Result.assert_failure"],
    "behaviours": [
      "`result.assert_success()` returns the Result itself when `exit_code == 0` and `exception` is None or a `SystemExit` with code 0, so calls can be chained.",
      "When the exit code is non-zero, `assert_success()` raises AssertionError. The message includes the actual exit code, the captured `output`, and `repr()` of the exception if there is one.",
      "`assert_failure()` with no argument passes for any non-zero exit code and raises AssertionError when the exit code is 0, with the output in the message.",
      "`assert_failure(exit_code=2)` passes only when the exit code is exactly 2. Otherwise the message states both expected and actual codes.",
      "If the invocation ended with an uncaught exception (`catch_exceptions=True`, exit code 1), the AssertionError message contains the exception type and message, and the original exception is chained as `__cause__`.",
      "`assert_success()` and `assert_failure()` do not modify the Result, and calling them repeatedly gives the same outcome.",
      "Passing a non-integer `exit_code` to `assert_failure` raises a `TypeError`, and `exit_code=0` raises `ValueError` since 0 is not a failure."
    ]
  },
  {
    "slug": "choice-completion-descriptions",
    "title": "Support per-choice descriptions in Choice for shell completion help",
    "category": "shell-completion",
    "summary": "Add an optional `descriptions` mapping to `click.Choice`. Shells that display completion help (zsh, fish, PowerShell) will then show a description next to each choice. Choices without a description complete exactly as before.",
    "touches": ["src/click/types.py"],
    "new_api_names": ["Choice(descriptions=...)", "Choice.descriptions"],
    "behaviours": [
      "`Choice(['json', 'yaml'], descriptions={'json': 'Machine readable'}).shell_complete(ctx, param, '')` returns CompletionItems where the `json` item has `help == 'Machine readable'` and the `yaml` item has `help is None`.",
      "Prefix filtering still applies. For incomplete `'j'` only the `json` item is returned, with its help text.",
      "With `case_sensitive=False`, description lookup and prefix matching use the normalized choice, so `'J'` matches `json` and carries its description.",
      "A key in `descriptions` that is not one of the choices raises `ValueError` at construction time, and the message names the unknown key.",
      "Without `descriptions`, `shell_complete` output is identical to the existing behaviour, and the default is None.",
      "`to_info_dict()` includes a `descriptions` entry, a plain dict or `None`, that does not change the existing `choices` entry.",
      "`convert`, metavar and error messages are unaffected by descriptions, and an invalid choice error still lists the choices without descriptions.",
      "Through `ZshComplete.format_completion` and `FishComplete.format_completion`, a described item renders with its help text via the existing CompletionItem formatting."
    ]
  },
  {
    "slug": "termui-choose-menu",
    "title": "Add click.choose, a numbered-menu prompt",
    "category": "terminal-ui",
    "summary": "Add `click.choose(text, choices, default=None)`. It prints a numbered list of choices and prompts the user to pick one, either by number or by typing the choice. It returns the chosen value and re-prompts on invalid input. It is built on the existing prompt machinery and can be tested through CliRunner input.",
    "touches": ["src/click/termui.py", "src/click/__init__.py"],
    "new_api_names": ["choose"],
    "behaviours": [
      "`click.choose('Pick a color', ['red', 'green', 'blue'])` prints the text followed by lines `1) red`, `2) green` and `3) blue`, then prompts for input. Entering `2` returns `'green'`.",
      "Entering the choice text itself (`blue`) also returns it. Matching is case-sensitive by default, and `case_sensitive=False` allows `BLUE`.",
      "Out-of-range numbers (`0`, `4`), non-numeric non-matching text and empty input without a default print an error such as `Error: invalid selection` and re-prompt. Only a valid input returns.",
      "With `default='green'`, an empty input returns `'green'`. The prompt shows the default's number, e.g. `[2]`, and a `default` not in `choices` raises `ValueError`.",
      "An empty `choices` list raises `ValueError`. Duplicate choices also raise `ValueError`.",
      "`err=True` writes the menu and prompt to stderr instead of stdout.",
      "EOF on stdin before a valid selection raises `click.Abort`, consistent with `click.prompt`.",
      "Non-string choices (e.g. ints) are displayed with `str()` and the original object is returned."
    ]
  },
  {
    "slug": "command-exit-codes-map",
    "title": "Add an `exit_codes` mapping to Command for exception-specific exit codes",
    "category": "errors-and-exit",
    "summary": "Allow a Command to be created with `exit_codes={FileNotFoundError: 66, ValueError: 65}`. In standalone mode, an uncaught exception of a mapped type is reported as a one-line `Error: ...` message on stderr and exits with the mapped code instead of producing a traceback. Unmapped exceptions behave as today.",
    "touches": ["src/click/core.py"],
    "new_api_names": ["Command(exit_codes=...)", "Command.exit_codes"],
    "behaviours": [
      "`@click.command(exit_codes={ValueError: 65})` whose callback raises `ValueError('bad input')` makes `CliRunner().invoke` return exit code 65 with `Error: bad input` on stderr, and `result.exception` is a `SystemExit`.",
      "Matching follows the exception's MRO. A mapping for `OSError` also applies to `FileNotFoundError`, and when several entries match, the most specific class wins.",
      "Exceptions not covered by the mapping propagate exactly as before.",
      "ClickException, Abort, Exit and `KeyboardInterrupt` are never intercepted by the mapping, even if a mapping is given for a base class such as `Exception`. Their existing exit codes (1, 2, 130 and so on) are unchanged.",
      "With `standalone_mode=False`, mapped exceptions are re-raised unchanged and no exit code is applied.",
      "In a Group, `exit_codes` configured on the group applies to exceptions from its subcommands. If the subcommand also has its own mapping, the subcommand's entry takes precedence.",
      "Exit codes must be ints in the range 1 to 255. Anything else raises `ValueError` at construction. The default is None or an empty mapping, which keeps current behaviour."
    ]
  }
]
```
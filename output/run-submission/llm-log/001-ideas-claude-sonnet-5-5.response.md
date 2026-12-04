[
  {
    "slug": "duration-param-type",
    "title": "Add a Duration parameter type that converts strings like '1h30m' to timedelta",
    "category": "parameter-types",
    "summary": "Introduce `click.Duration`, a ParamType that parses compact duration strings such as `90s`, `1h30m` or `2d` into `datetime.timedelta` objects. Optional `min` and `max` bounds let CLIs reject durations that are out of range.",
    "touches": ["src/click/types.py", "src/click/__init__.py"],
    "new_api_names": ["Duration", "Duration.__init__(min=None, max=None)", "DURATION"],
    "behaviours": [
      "`Duration().convert('1h30m', None, None)` returns `timedelta(hours=1, minutes=30)`; supported units are `w`, `d`, `h`, `m` and `s`, each written directly after its number.",
      "Decimal quantities are accepted, so `'1.5h'` becomes `timedelta(minutes=90)`.",
      "A bare number with no unit is interpreted as seconds, so `'45'` becomes `timedelta(seconds=45)`.",
      "A `timedelta` instance passed in is returned unchanged, so Python-supplied defaults work.",
      "An empty string, an unknown unit (`'5x'`), a negative value (`'-5s'`) or a unit repeated within one string (`'1h2h'`) fails with a BadParameter error whose message contains `is not a valid duration`.",
      "With `min=timedelta(seconds=10)`, `'5s'` fails with a message that mentions the minimum; likewise `max` rejects values above the bound. Values equal to a bound are accepted.",
      "`Duration().name` is `'duration'`, and `get_metavar` returns `'DURATION'`.",
      "When used as `@click.option('--timeout', type=click.Duration())`, the callback receives a `timedelta`; invalid input produces a normal usage error with exit code 2."
    ]
  },
  {
    "slug": "option-conflicts-with",
    "title": "Add a conflicts_with argument to Option for declaring mutually exclusive options",
    "category": "option-semantics",
    "summary": "Let an option declare the names of other parameters it cannot be combined with. If the user explicitly supplies two conflicting options, Click fails with a clear usage error instead of requiring hand-written validation in the command callback.",
    "touches": ["src/click/core.py", "src/click/decorators.py"],
    "new_api_names": ["Option(conflicts_with=...)", "Option.conflicts_with"],
    "behaviours": [
      "`@click.option('--json', 'as_json', is_flag=True, conflicts_with=['as_yaml'])` and `@click.option('--yaml', 'as_yaml', is_flag=True)` can each be used alone without error.",
      "Passing both `--json` and `--yaml` on the command line fails with exit code 2 and a message in the form `Error: Option '--json' cannot be used together with '--yaml'.`. The conflict is detected regardless of which option appears first.",
      "Only explicitly provided values count. A value that comes from `default`, `default_map` or the prompt default does not trigger the conflict; values from COMMANDLINE and ENVIRONMENT sources do.",
      "The conflict is checked after all parameters have been processed, so declaration and invocation order do not matter. The error is a `UsageError` and carries the context.",
      "`conflicts_with` accepts a single string or a sequence of strings; it is stored as a tuple. `to_info_dict()` includes a `conflicts_with` key listing the names.",
      "Naming a parameter that does not exist on the command raises `TypeError` or `RuntimeError` when the command's parameters are parsed, not silently ignored. The message names the unknown parameter.",
      "With resilient parsing (shell completion), the check is skipped and no error is raised."
    ]
  },
  {
    "slug": "option-help-groups",
    "title": "Add help_group to Option to render options under custom headings in --help",
    "category": "help-output",
    "summary": "Allow options to specify a `help_group` string. The help page then lists them in their own section with that heading instead of one flat 'Options:' list, which makes commands with many options easier to read.",
    "touches": ["src/click/core.py"],
    "new_api_names": ["Option(help_group=...)", "Option.help_group"],
    "behaviours": [
      "Options with no `help_group` stay in the standard `Options:` section, and the `--help` option is always listed there.",
      "Options sharing a `help_group` value are listed together under a heading `<group>:` that appears after the `Options:` section. Headings appear in order of first use among the command's parameters.",
      "Within each section, options keep declaration order and use the same two-column formatting, including default and envvar extras.",
      "Hidden options are not shown, and a group whose options are all hidden produces no heading.",
      "If every non-help option has a group, `Options:` still appears and contains just the help option.",
      "`Option.to_info_dict()` includes a `help_group` key, `None` by default.",
      "Output is unchanged for commands that do not use `help_group`, so existing help text stays byte-identical.",
      "Group headings respect the terminal width the same way `Options:` does. A help_group heading is written exactly as given, with `:` appended."
    ]
  },
  {
    "slug": "context-call-on-error",
    "title": "Add Context.call_on_error to register callbacks that run when a context exits with an exception",
    "category": "invocation-context",
    "summary": "Add a lifecycle hook, `Context.call_on_error(f)`, that registers a callback invoked with the exception when the context closes because of an error. It works like `call_on_close` but only runs on failure, which is useful for rollback or cleanup that should happen only if the command failed.",
    "touches": ["src/click/core.py"],
    "new_api_names": ["Context.call_on_error"],
    "behaviours": [
      "`ctx.call_on_error(f)` returns `f` so it can be used as a decorator.",
      "If the command callback raises an exception, each registered error callback is called with that exception as its only argument, then the normal `call_on_close` callbacks run.",
      "Error callbacks run in reverse registration order, like `ExitStack`/`call_on_close`.",
      "If the command succeeds, error callbacks are never called.",
      "`click.exceptions.Exit` with code 0 is treated as a success. `Exit` with a non-zero code, `Abort`, `UsageError` and any other exception count as errors.",
      "Error callbacks cannot swallow the exception. The original exception still propagates after they run, and the CliRunner result reflects the original failure.",
      "Callbacks run once, when the outermost `with ctx` block closes (the same time `close()` fires), and each context only runs its own callbacks. When a subcommand fails, its own error callbacks and the parent group's error callbacks all run."
    ]
  },
  {
    "slug": "result-assertions",
    "title": "Add assert_exit_code and json helpers to testing.Result",
    "category": "testing-utilities",
    "summary": "Add `Result.assert_exit_code(expected=0)`, which raises an AssertionError with the output, stderr and exception details when the exit code is wrong. Also add `Result.json()`, which parses stdout as JSON. These make test failures much easier to diagnose than a bare `assert result.exit_code == 0`.",
    "touches": ["src/click/testing.py"],
    "new_api_names": ["Result.assert_exit_code", "Result.json"],
    "behaviours": [
      "`result.assert_exit_code()` returns the result itself when `exit_code == 0`, so calls can be chained.",
      "`result.assert_exit_code(2)` passes when the exit code is 2 and raises `AssertionError` otherwise.",
      "The AssertionError message contains the expected code, the actual code, the captured stdout, the captured stderr text, and `repr(result.exception)` when an exception is present.",
      "When `result.exception` has a traceback (`exc_info` is set), the message includes the formatted traceback text; for a plain `SystemExit` it does not fail on the missing traceback.",
      "`result.json()` returns `json.loads(result.stdout)` for valid output, for example `{'a': 1}` from a command that echoes `'{\"a\": 1}'`.",
      "If stdout is not valid JSON, `result.json()` raises `ValueError` (not a bare `JSONDecodeError`) whose message includes the offending output.",
      "Neither helper modifies the existing attributes of Result, and both work with `CliRunner(catch_exceptions=False)` results."
    ]
  },
  {
    "slug": "choice-completion-descriptions",
    "title": "Add per-choice descriptions to Choice for richer shell completion",
    "category": "shell-completion",
    "summary": "Let `Choice` accept a mapping of choice to description, which is attached as the `help` of each `CompletionItem` it generates. Shells that support item help (zsh, fish, PowerShell) then show a description next to each suggestion.",
    "touches": ["src/click/types.py"],
    "new_api_names": ["Choice(descriptions=...)", "Choice.descriptions"],
    "behaviours": [
      "`Choice(['json', 'yaml'], descriptions={'json': 'Machine readable', 'yaml': 'Human friendly'})` returns items from `shell_complete` where each `CompletionItem.help` equals the matching description.",
      "Choices without an entry in `descriptions` produce items with `help=None`.",
      "Filtering by the incomplete prefix still works. With incomplete `'j'` only `json` is returned, still carrying its help text.",
      "Case-insensitive choices (`case_sensitive=False`) still attach the right description when the prefix is typed in a different case.",
      "A key in `descriptions` that is not one of the choices raises `ValueError` at construction time, and the message names the unknown key.",
      "Not passing `descriptions` leaves behaviour identical to today: all items have `help=None`, and `convert()` and the metavar are unaffected.",
      "Via `ZshComplete.format_completion`, an item with help is rendered as `plain`, the value, then the help on separate lines, which the Zsh completion format already supports.",
      "Enum-valued choices are supported: the mapping may be keyed by the original choice object, and the description is found through normalization."
    ]
  },
  {
    "slug": "termui-select-menu",
    "title": "Add click.select for choosing an item from a numbered menu prompt",
    "category": "terminal-ui",
    "summary": "Add `click.select(text, options, default=None)`, which prints a numbered list of options and prompts the user for a number, returning the chosen option. It re-prompts on invalid input and works with CliRunner input.",
    "touches": ["src/click/termui.py", "src/click/__init__.py"],
    "new_api_names": ["select"],
    "behaviours": [
      "`select('Pick one', ['red', 'green', 'blue'])` prints `Pick one`, then lines `1) red`, `2) green`, `3) blue`, then prompts with `Choice: ` (a `prompt_suffix` argument is accepted). Entering `2` returns `'green'`.",
      "The returned value is the original option object, not its string form, so non-string options such as ints or Path objects are returned as given. The menu lines use `str(option)`.",
      "Input that is not an integer, or is outside 1..len(options), prints `Error: invalid selection` and re-prompts until valid input arrives.",
      "`default` is a 1-based index shown in the prompt as `[2]`. Pressing enter on empty input returns that option, and an out-of-range `default` raises `ValueError` immediately.",
      "With no default, empty input is treated as invalid and re-prompts.",
      "An empty `options` list raises `ValueError` before anything is printed.",
      "EOF on stdin raises `click.Abort`, matching `click.prompt` behaviour.",
      "`err=True` sends the menu and prompt to stderr."
    ]
  },
  {
    "slug": "exception-exit-codes",
    "title": "Add exception_exit_codes to Command.main to map uncaught exceptions to exit codes",
    "category": "errors-and-exit",
    "summary": "Allow `main()` to receive a mapping from exception types to exit codes. In standalone mode, a matching uncaught exception is reported as `Error: <message>` on stderr and exits with the mapped code instead of producing a traceback.",
    "touches": ["src/click/core.py"],
    "new_api_names": ["Command.main(exception_exit_codes=...)"],
    "behaviours": [
      "`cli.main(exception_exit_codes={FileNotFoundError: 66})` makes a callback that raises `FileNotFoundError('x')` print `Error: x` to stderr and exit with code 66, with no traceback.",
      "Matching uses `isinstance`, so a subclass of a listed exception matches. The first matching entry in mapping order wins when several apply.",
      "Exceptions that Click already handles (ClickException and its subclasses, `Abort`, `Exit`, `EOFError`, `KeyboardInterrupt`, `OSError` EPIPE handling) keep their existing behaviour even if listed in the mapping.",
      "Exceptions not covered by the mapping propagate exactly as before.",
      "With `standalone_mode=False`, the mapping is ignored and the original exception is raised to the caller.",
      "Under `CliRunner.invoke(cli, args, exception_exit_codes={...})`, the keyword is forwarded to `main` through `**extra`. The result's `exit_code` equals the mapped code and `result.stderr` contains the message, while `result.exception` is a `SystemExit`.",
      "An exception whose `str()` is empty prints `Error: <ExceptionClassName>`.",
      "Exit codes must be integers; a non-int value raises `TypeError` when `main()` is called."
    ]
  }
]
## Add `default_command` to `click.Group` for implicit subcommand dispatch

Many CLIs want `tool file.txt` to behave like `tool run file.txt`, and want `tool` on its own to run a default action. Today this needs third-party "default group" workarounds. Add first-class support to `click.Group` (and therefore `click.group()`, `CommandCollection` and any other `Group` subclass).

### New API

`Group.__init__` gains a keyword parameter `default_command: str | None = None`. It is stored as the public attribute `Group.default_command`. It holds the *name* of a command registered on the group, and is looked up at dispatch time, not at construction. `@click.group(default_command="run")` must work as well.

### Required behaviours

With `default_command="run"` and a command registered as `"run"`:

1. **No arguments.** Invoking the group with no arguments (after any group options) runs `run` with no arguments. `no_args_is_help` defaults to `False` when `default_command` is set, unless the caller passes `no_args_is_help` explicitly, in which case the explicit value is stored on `Group.no_args_is_help` and used. An explicit `no_args_is_help=True` still shows the group help (usage text) when no arguments are given, without invoking the group callback or any command.
2. **Unknown first token.** Let the *remaining arguments* be what is left after the group's own options have been parsed. If the first remaining argument is not a registered command name, the whole remaining argument list is passed unchanged to the default command. This includes option-like tokens the group does not know. For example, `cli --fast file.txt` runs `run --fast file.txt`, `cli file.txt` runs `run file.txt`, and `cli a b` runs `run a b`. Unknown options must not make the group fail with a "no such option" error. For a group with `default_command` set, unknown options are kept and forwarded to the default command. The group's own known options, including `--help`, are still handled by the group: `cli --help` prints the group's help (its usage line contains the usage metavar described below), exits with code 0, and runs neither the group callback nor the default command.
3. **Explicit commands win.** If the first remaining argument names a registered command, that command is dispatched exactly as before (for example `cli build` or `cli run --fast a`). The default is never used in that case.
4. **Group options first.** Group-level options are parsed before dispatch. With a group option `--verbose`, `cli --verbose run` and `cli --verbose` both set `verbose`. In the second case dispatch falls through to the default command. `cli --verbose file.txt` sets `verbose` and runs `run file.txt`; `cli --verbose --fast x` sets `verbose` and runs `run --fast x`. The group callback runs exactly once per invocation (for explicit and implicit dispatch alike, including the no-arguments case), before the dispatched command's callback, and receives the group's option values.
5. **Context information.** When the default command is dispatched implicitly, the group context's `ctx.invoked_subcommand` is the default command's name (`"run"`); it is already set while the group callback runs. The sub-context created for the default command has `info_name == "run"`, and its parent is the group's context. For an explicitly named command, `ctx.invoked_subcommand` is that command's name.
6. **Missing default command.** If `default_command` names a command that is not registered on the group when dispatch happens (no arguments, or a first token that is not a command), raise `click.UsageError` with the message `Default command 'run' not found.` (with the actual name, formatted using `repr`). Through `main()` this prints `Error: Default command 'run' not found.` and exits with code 2.
7. **Default unchanged.** With `default_command=None` (the default), behaviour is unchanged, including the `No such command 'x'.` error for unknown names. `Group.default_command` is `None` in that case. `invoke_without_command`, `no_args_is_help` and the existing help output are unchanged.
8. **Introspection.** `Group.to_info_dict(ctx)` includes a `"default_command"` key whose value is the configured name when `default_command` is set. When `default_command` is `None` the key must not be present, so existing info dicts stay byte-for-byte identical.

### Additional rules

- `default_command` takes precedence over `invoke_without_command` when no subcommand is given. The group callback runs once and the default command is then dispatched, with `ctx.invoked_subcommand` set to its name.
- `default_command` cannot be combined with `chain=True`. Constructing such a group raises `TypeError` with the message `'default_command' cannot be used with 'chain=True'.`
- When `default_command` is set and `subcommand_metavar` is not given, the usage metavar is the optional form `[COMMAND] [ARGS]...`, as for `invoke_without_command`.

### Constraints

- Only groups constructed with `default_command` may behave differently. Don't change any existing help text, repr, `to_info_dict()` output or error message for groups that do not opt in.
- Keep the project's style, type hints and docstrings (document the new parameter on `Group`).

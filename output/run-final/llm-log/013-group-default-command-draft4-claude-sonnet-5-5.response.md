<instruction>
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
</instruction>

<edits>
<<<<<<< SEARCH src/click/core.py
        will be the value returned by the group's callback, or an empty list if
        ``chain`` is enabled.
    :param kwargs: Other arguments passed to :class:`Command`.

    .. versionchanged:: 8.0
        The ``commands`` argument can be a list of command objects.
=======
        will be the value returned by the group's callback, or an empty list if
        ``chain`` is enabled.
    :param default_command: Name of a registered command to dispatch to when no
        subcommand is given, or when the first remaining argument is not a
        registered command name. Unknown options are forwarded to the default
        command. Looked up at dispatch time. Cannot be used with ``chain``.
        ``no_args_is_help`` defaults to ``False`` when this is set.
    :param kwargs: Other arguments passed to :class:`Command`.

    .. versionchanged:: 8.6.0
        Added the ``default_command`` parameter.

    .. versionchanged:: 8.0
        The ``commands`` argument can be a list of command objects.
>>>>>>> REPLACE
<<<<<<< SEARCH src/click/core.py
    commands: cabc.MutableMapping[str, Command]
    invoke_without_command: bool
    subcommand_metavar: str
=======
    commands: cabc.MutableMapping[str, Command]
    invoke_without_command: bool
    default_command: str | None
    subcommand_metavar: str
>>>>>>> REPLACE
<<<<<<< SEARCH src/click/core.py
        result_callback: t.Callable[..., t.Any] | None = None,
        **kwargs: t.Any,
    ) -> None:
        super().__init__(name, **kwargs)

        if commands is None:
=======
        result_callback: t.Callable[..., t.Any] | None = None,
        default_command: str | None = None,
        **kwargs: t.Any,
    ) -> None:
        if default_command is not None and chain:
            raise TypeError("'default_command' cannot be used with 'chain=True'.")

        super().__init__(name, **kwargs)

        #: The name of the command dispatched when no subcommand is given.
        self.default_command = default_command

        if default_command is not None:
            # Unknown options are kept and forwarded to the default command.
            self.ignore_unknown_options = True

        if commands is None:
>>>>>>> REPLACE
<<<<<<< SEARCH src/click/core.py
            no_args_is_help = not invoke_without_command
=======
            no_args_is_help = not invoke_without_command and default_command is None
>>>>>>> REPLACE
<<<<<<< SEARCH src/click/core.py
            elif invoke_without_command:
                subcommand_metavar = "[COMMAND] [ARGS]..."
=======
            elif invoke_without_command or default_command is not None:
                subcommand_metavar = "[COMMAND] [ARGS]..."
>>>>>>> REPLACE
<<<<<<< SEARCH src/click/core.py
        info_dict.update(commands=commands, chain=self.chain)
        return info_dict
=======
        info_dict.update(commands=commands, chain=self.chain)

        if self.default_command is not None:
            info_dict["default_command"] = self.default_command

        return info_dict
>>>>>>> REPLACE
<<<<<<< SEARCH src/click/core.py
        if not ctx._protected_args:
            if self.invoke_without_command:
=======
        if not ctx._protected_args and self.default_command is None:
            if self.invoke_without_command:
>>>>>>> REPLACE
<<<<<<< SEARCH src/click/core.py
    def resolve_command(
        self, ctx: Context, args: list[str]
    ) -> tuple[str | None, Command | None, list[str]]:
        cmd_name = make_str(args[0])
=======
    def _resolve_with_default(
        self, ctx: Context, args: list[str]
    ) -> tuple[str | None, Command | None, list[str]]:
        """Resolve the command to dispatch, falling back to
        :attr:`default_command` when ``args`` is empty or does not start
        with a registered command name.
        """
        if args:
            cmd_name = make_str(args[0])
            cmd = self.get_command(ctx, cmd_name)

            if cmd is None and ctx.token_normalize_func is not None:
                cmd_name = ctx.token_normalize_func(cmd_name)
                cmd = self.get_command(ctx, cmd_name)

            if cmd is not None:
                return cmd_name, cmd, args[1:]

        default_name = self.default_command
        assert default_name is not None
        default_cmd = self.get_command(ctx, default_name)

        if default_cmd is None:
            if ctx.resilient_parsing:
                return None, None, args

            raise UsageError(
                _("Default command {name!r} not found.").format(name=default_name),
                ctx=ctx,
            )

        return default_name, default_cmd, args

    def resolve_command(
        self, ctx: Context, args: list[str]
    ) -> tuple[str | None, Command | None, list[str]]:
        if self.default_command is not None and not self.chain:
            return self._resolve_with_default(ctx, args)

        cmd_name = make_str(args[0])
>>>>>>> REPLACE
</edits>

<tests>
from __future__ import annotations

import pytest

import click


def make_cli(calls, **kwargs):
    @click.group(default_command="run", **kwargs)
    @click.option("--verbose", is_flag=True)
    @click.pass_context
    def cli(ctx, verbose):
        calls.append(("group", verbose, ctx.invoked_subcommand))

    @cli.command()
    @click.option("--fast", is_flag=True)
    @click.argument("files", nargs=-1)
    def run(fast, files):
        calls.append(("run", fast, files))

    @cli.command()
    def build():
        calls.append(("build",))

    return cli


def test_no_args_runs_default(runner):
    calls = []
    result = runner.invoke(make_cli(calls), [])
    assert result.exit_code == 0, result.output
    assert calls == [("group", False, "run"), ("run", False, ())]


def test_no_args_is_help_default_and_explicit(runner):
    assert make_cli([]).no_args_is_help is False
    assert make_cli([], no_args_is_help=True).no_args_is_help is True

    calls = []
    result = runner.invoke(make_cli(calls, no_args_is_help=True), [])
    assert "Usage:" in result.output
    assert calls == []


@pytest.mark.parametrize(
    ("args", "expected"),
    [
        (["--fast", "file.txt"], ("run", True, ("file.txt",))),
        (["file.txt"], ("run", False, ("file.txt",))),
        (["a", "b"], ("run", False, ("a", "b"))),
        (["--fast"], ("run", True, ())),
    ],
)
def test_unknown_first_token_goes_to_default(runner, args, expected):
    calls = []
    result = runner.invoke(make_cli(calls), args)
    assert result.exit_code == 0, result.output
    assert calls == [("group", False, "run"), expected]


def test_explicit_commands_take_precedence(runner):
    calls = []
    cli = make_cli(calls)

    result = runner.invoke(cli, ["build"])
    assert result.exit_code == 0, result.output
    assert calls == [("group", False, "build"), ("build",)]

    calls.clear()
    result = runner.invoke(cli, ["run", "--fast", "a"])
    assert result.exit_code == 0, result.output
    assert calls == [("group", False, "run"), ("run", True, ("a",))]


@pytest.mark.parametrize(
    ("args", "expected"),
    [
        (["--verbose", "run"], ("run", False, ())),
        (["--verbose"], ("run", False, ())),
        (["--verbose", "file.txt"], ("run", False, ("file.txt",))),
        (["--verbose", "--fast", "x"], ("run", True, ("x",))),
    ],
)
def test_group_options_parsed_before_dispatch(runner, args, expected):
    calls = []
    result = runner.invoke(make_cli(calls), args)
    assert result.exit_code == 0, result.output
    assert calls == [("group", True, "run"), expected]


def test_context_info_for_implicit_dispatch(runner):
    seen = {}

    @click.group(default_command="run")
    @click.pass_context
    def cli(ctx):
        seen["group"] = ctx

    @cli.command()
    @click.pass_context
    def run(ctx):
        seen["sub"] = ctx

    result = runner.invoke(cli, [])
    assert result.exit_code == 0
    assert seen["group"].invoked_subcommand == "run"
    assert seen["sub"].info_name == "run"
    assert seen["sub"].parent is seen["group"]


def test_help_is_handled_by_group(runner):
    calls = []
    result = runner.invoke(make_cli(calls), ["--help"])
    assert result.exit_code == 0
    assert "Usage:" in result.output
    assert "[COMMAND] [ARGS]..." in result.output
    assert calls == []


@pytest.mark.parametrize("args", [[], ["file.txt"]])
def test_missing_default_command(runner, args):
    @click.group(default_command="run")
    def cli():
        pass

    @cli.command()
    def other():
        pass

    result = runner.invoke(cli, args)
    assert result.exit_code == 2
    assert "Default command 'run' not found." in result.output
    assert "No such command" not in result.output

    ctx = cli.make_context("cli", list(args))
    with pytest.raises(click.UsageError, match="Default command 'run' not found."):
        cli.invoke(ctx)


def test_default_command_none_is_unchanged(runner):
    @click.group()
    def cli():
        pass

    @cli.command()
    def run():
        pass

    assert cli.default_command is None
    assert cli.no_args_is_help is True

    result = runner.invoke(cli, ["nope"])
    assert result.exit_code == 2
    assert "No such command 'nope'." in result.output

    info = cli.to_info_dict(click.Context(cli))
    assert "default_command" not in info


def test_to_info_dict_includes_default_command():
    cli = make_cli([])
    info = cli.to_info_dict(click.Context(cli))
    assert info["default_command"] == "run"
    assert "run" in info["commands"]


def test_invoke_without_command_with_default(runner):
    calls = []
    cli = make_cli(calls, invoke_without_command=True)
    result = runner.invoke(cli, [])
    assert result.exit_code == 0, result.output
    assert calls == [("group", False, "run"), ("run", False, ())]


def test_default_command_rejects_chain():
    with pytest.raises(TypeError, match="cannot be used with 'chain=True'"):
        click.Group("cli", default_command="run", chain=True)
</tests>
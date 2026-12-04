<instruction>
## Add `default_command` to `click.Group` for implicit subcommand dispatch

Many CLIs want `tool file.txt` to behave like `tool run file.txt`, and want `tool` on its own to run a default action. Today this needs third-party "default group" workarounds. Add first-class support to `click.Group` (and therefore `click.group()`, `CommandCollection` and any other `Group` subclass).

### New API

`Group.__init__` gains a keyword parameter `default_command: str | None = None`. It is stored as the public attribute `Group.default_command`. It holds the *name* of a command registered on the group, and is looked up at dispatch time, not at construction. `@click.group(default_command="run")` must work as well.

### Required behaviours

With `default_command="run"` and a command registered as `"run"`:

1. **No arguments.** Invoking the group with no arguments (after any group options) runs `run` with no arguments. `no_args_is_help` defaults to `False` when `default_command` is set, unless the caller passes `no_args_is_help` explicitly. An explicit `no_args_is_help=True` still shows the group help when no arguments are given.
2. **Unknown first token.** Let the *remaining arguments* be what is left after the group's own options have been parsed. If the first remaining argument is not a registered command name, the whole remaining argument list is passed unchanged to the default command. This includes option-like tokens the group does not know. For example, `cli --fast file.txt` runs `run --fast file.txt`, and `cli file.txt` runs `run file.txt`. Unknown options must not make the group fail with a "no such option" error. For a group with `default_command` set, unknown options are kept and forwarded to the default command. The group's own known options, including `--help`, are still handled by the group.
3. **Explicit commands win.** If the first remaining argument names a registered command, that command is dispatched exactly as before (for example `cli build` or `cli run --fast a`). The default is never used in that case.
4. **Group options first.** Group-level options are parsed before dispatch. With a group option `--verbose`, `cli --verbose run` and `cli --verbose` both set `verbose`. In the second case dispatch falls through to the default command. `cli --verbose file.txt` sets `verbose` and runs `run file.txt`. The group callback runs once, before the subcommand.
5. **Context information.** When the default command is dispatched implicitly, the group context's `ctx.invoked_subcommand` is the default command's name (`"run"`). The sub-context created for the default command has `info_name == "run"`, and its parent is the group's context.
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
    :param kwargs: Other arguments passed to :class:`Command`.

    .. versionchanged:: 8.0
        The ``commands`` argument can be a list of command objects.
=======
    :param default_command: Name of a registered command to dispatch to when no
        subcommand is given, or when the first remaining argument is not a
        registered command name. The whole remaining argument list is passed to
        the default command. ``no_args_is_help`` defaults to ``False`` when this
        is set. Cannot be combined with ``chain``.
    :param kwargs: Other arguments passed to :class:`Command`.

    .. versionchanged:: 8.6.0
        Added the ``default_command`` parameter.

    .. versionchanged:: 8.0
        The ``commands`` argument can be a list of command objects.
>>>>>>> REPLACE
<<<<<<< SEARCH src/click/core.py
    chain: bool
    _result_callback: t.Callable[..., t.Any] | None
=======
    chain: bool
    default_command: str | None
    _result_callback: t.Callable[..., t.Any] | None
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
        super().__init__(name, **kwargs)

        if default_command is not None and chain:
            raise TypeError("'default_command' cannot be used with 'chain=True'.")

        if commands is None:
>>>>>>> REPLACE
<<<<<<< SEARCH src/click/core.py
        if no_args_is_help is None:
            no_args_is_help = not invoke_without_command

        self.no_args_is_help = no_args_is_help
        self.invoke_without_command = invoke_without_command
=======
        if no_args_is_help is None:
            no_args_is_help = not invoke_without_command and default_command is None

        self.no_args_is_help = no_args_is_help
        self.invoke_without_command = invoke_without_command
        #: The name of the command dispatched when no subcommand is given.
        self.default_command = default_command

        if default_command is not None:
            # Unknown options are kept and forwarded to the default command.
            self.ignore_unknown_options = True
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
            with ctx:
                cmd_name, cmd, args = self.resolve_command(ctx, args)
                assert cmd is not None
                ctx.invoked_subcommand = cmd_name
                super().invoke(ctx)
=======
            with ctx:
                if self.default_command is not None:
                    cmd_name, cmd, args = self._resolve_with_default(ctx, args)
                else:
                    cmd_name, cmd, args = self.resolve_command(ctx, args)
                assert cmd is not None
                ctx.invoked_subcommand = cmd_name
                super().invoke(ctx)
>>>>>>> REPLACE
<<<<<<< SEARCH src/click/core.py
    def resolve_command(
        self, ctx: Context, args: list[str]
    ) -> tuple[str | None, Command | None, list[str]]:
=======
    def _resolve_with_default(
        self, ctx: Context, args: list[str]
    ) -> tuple[str | None, Command | None, list[str]]:
        \"\"\"Resolve the command to dispatch, falling back to
        :attr:`default_command` when ``args`` is empty or does not start
        with a registered command name.

        :meta private:
        \"\"\"
        if args:
            cmd_name = make_str(args[0])
            cmd = self.get_command(ctx, cmd_name)

            if cmd is None and ctx.token_normalize_func is not None:
                cmd = self.get_command(ctx, ctx.token_normalize_func(cmd_name))

            if cmd is not None:
                return self.resolve_command(ctx, args)

        default_name = self.default_command
        assert default_name is not None
        default_cmd = self.get_command(ctx, default_name)

        if default_cmd is None:
            ctx.fail(
                _("Default command {name!r} not found.").format(name=default_name)
            )

        return default_name, default_cmd, args

    def resolve_command(
        self, ctx: Context, args: list[str]
    ) -> tuple[str | None, Command | None, list[str]]:
>>>>>>> REPLACE
</edits>

<tests>
from __future__ import annotations

import pytest

import click


def make_cli(**kwargs):
    @click.group(default_command="run", **kwargs)
    @click.option("--verbose", is_flag=True)
    @click.pass_context
    def cli(ctx, verbose):
        click.echo(f"group verbose={verbose} invoked={ctx.invoked_subcommand}")

    @cli.command()
    @click.option("--fast", is_flag=True)
    @click.argument("files", nargs=-1)
    def run(fast, files):
        click.echo(f"run fast={fast} files={list(files)}")

    @cli.command()
    def build():
        click.echo("build")

    return cli


def test_no_args_runs_default(runner):
    cli = make_cli()
    result = runner.invoke(cli, [])
    assert result.exit_code == 0
    assert result.output == (
        "group verbose=False invoked=run\nrun fast=False files=[]\n"
    )


def test_no_args_is_help_default_and_explicit(runner):
    assert make_cli().no_args_is_help is False
    assert make_cli(no_args_is_help=True).no_args_is_help is True

    result = runner.invoke(make_cli(no_args_is_help=True), [])
    assert "Usage:" in result.output
    assert "run fast" not in result.output


@pytest.mark.parametrize(
    ("args", "expected"),
    [
        (["--fast", "file.txt"], "run fast=True files=['file.txt']"),
        (["file.txt"], "run fast=False files=['file.txt']"),
        (["a", "b"], "run fast=False files=['a', 'b']"),
        (["--fast"], "run fast=True files=[]"),
    ],
)
def test_unknown_first_token_goes_to_default(runner, args, expected):
    result = runner.invoke(make_cli(), args)
    assert result.exit_code == 0, result.output
    assert result.output.splitlines()[-1] == expected
    assert "invoked=run" in result.output


def test_explicit_commands_take_precedence(runner):
    cli = make_cli()

    result = runner.invoke(cli, ["build"])
    assert result.exit_code == 0
    assert result.output == "group verbose=False invoked=build\nbuild\n"

    result = runner.invoke(cli, ["run", "--fast", "a"])
    assert result.exit_code == 0
    assert result.output == (
        "group verbose=False invoked=run\nrun fast=True files=['a']\n"
    )


@pytest.mark.parametrize(
    ("args", "expected"),
    [
        (["--verbose", "run"], "run fast=False files=[]"),
        (["--verbose"], "run fast=False files=[]"),
        (["--verbose", "file.txt"], "run fast=False files=['file.txt']"),
        (["--verbose", "--fast", "x"], "run fast=True files=['x']"),
    ],
)
def test_group_options_parsed_before_dispatch(runner, args, expected):
    result = runner.invoke(make_cli(), args)
    assert result.exit_code == 0, result.output
    lines = result.output.splitlines()
    assert lines[0] == "group verbose=True invoked=run"
    assert lines[1] == expected
    assert len(lines) == 2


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

    result = runner.invoke(cli, ["whatever"], standalone_mode=False)
    # "whatever" is an unexpected argument for run, so use no args instead
    assert result.exception is not None

    result = runner.invoke(cli, [])
    assert result.exit_code == 0
    assert seen["group"].invoked_subcommand == "run"
    assert seen["sub"].info_name == "run"
    assert seen["sub"].parent is seen["group"]


def test_help_is_handled_by_group(runner):
    result = runner.invoke(make_cli(), ["--help"])
    assert result.exit_code == 0
    assert "Usage: cli" in result.output
    assert "run fast" not in result.output
    assert "group verbose" not in result.output


@pytest.mark.parametrize("args", [[], ["file.txt"]])
def test_missing_default_command(runner, args):
    @click.group(default_command="run")
    def cli():
        click.echo("group ran")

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
    cli = make_cli()
    info = cli.to_info_dict(click.Context(cli))
    assert info["default_command"] == "run"
    assert "run" in info["commands"]


def test_invoke_without_command_with_default(runner):
    cli = make_cli(invoke_without_command=True)
    result = runner.invoke(cli, [])
    assert result.exit_code == 0
    assert result.output == (
        "group verbose=False invoked=run\nrun fast=False files=[]\n"
    )


def test_default_command_rejects_chain():
    with pytest.raises(TypeError, match="cannot be used with 'chain=True'"):
        click.Group("cli", default_command="run", chain=True)
</tests>
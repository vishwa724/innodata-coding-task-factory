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

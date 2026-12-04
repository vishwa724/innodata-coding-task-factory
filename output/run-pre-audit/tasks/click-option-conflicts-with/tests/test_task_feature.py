from __future__ import annotations

import pytest

import click
from click.testing import CliRunner


def _make_cli(json_conflicts=("as_yaml",), yaml_conflicts=None, yaml_kwargs=None):
    yaml_kwargs = yaml_kwargs or {}

    @click.command()
    @click.option(
        "--json",
        "as_json",
        is_flag=True,
        conflicts_with=list(json_conflicts) if json_conflicts else None,
    )
    @click.option(
        "--yaml",
        "as_yaml",
        is_flag=True,
        conflicts_with=yaml_conflicts,
        **yaml_kwargs,
    )
    def cli(as_json, as_yaml):
        click.echo(f"{as_json} {as_yaml}")

    return cli


def test_both_options_raise_usage_error():
    cli = _make_cli()
    result = CliRunner().invoke(cli, ["--json", "--yaml"])
    assert result.exit_code == 2
    assert "Usage:" in result.output
    assert "Error: Option '--json' cannot be used together with '--yaml'." in (
        result.output
    )


@pytest.mark.parametrize(
    ("args", "expected"),
    [
        (["--json"], "True False\n"),
        (["--yaml"], "False True\n"),
        ([], "False False\n"),
    ],
)
def test_single_option_works(args, expected):
    cli = _make_cli()
    result = CliRunner().invoke(cli, args)
    assert result.exit_code == 0
    assert result.output == expected


@pytest.mark.parametrize(
    ("json_conflicts", "yaml_conflicts", "args", "first", "second"),
    [
        (("as_yaml",), None, ["--json", "--yaml"], "--json", "--yaml"),
        (("as_yaml",), None, ["--yaml", "--json"], "--json", "--yaml"),
        # Only the second option declares the conflict.
        (None, ["as_json"], ["--json", "--yaml"], "--yaml", "--json"),
        (None, ["as_json"], ["--yaml", "--json"], "--yaml", "--json"),
    ],
)
def test_conflict_is_symmetric(json_conflicts, yaml_conflicts, args, first, second):
    cli = _make_cli(json_conflicts=json_conflicts, yaml_conflicts=yaml_conflicts)
    result = CliRunner().invoke(cli, args)
    assert result.exit_code == 2
    assert f"Option '{first}' cannot be used together with '{second}'." in (
        result.output
    )


def test_environment_value_does_not_conflict(monkeypatch):
    monkeypatch.setenv("TEST_YAML_FLAG", "1")
    cli = _make_cli(yaml_kwargs={"envvar": "TEST_YAML_FLAG"})
    result = CliRunner().invoke(cli, ["--json"])
    assert result.exit_code == 0
    assert result.output == "True True\n"


def test_environment_value_on_declaring_side_does_not_conflict(monkeypatch):
    monkeypatch.setenv("TEST_JSON_FLAG", "1")

    @click.command()
    @click.option(
        "--json",
        "as_json",
        is_flag=True,
        envvar="TEST_JSON_FLAG",
        conflicts_with="as_yaml",
    )
    @click.option("--yaml", "as_yaml", is_flag=True)
    def cli(as_json, as_yaml):
        click.echo(f"{as_json} {as_yaml}")

    result = CliRunner().invoke(cli, ["--yaml"])
    assert result.exit_code == 0
    assert result.output == "True True\n"


def test_default_map_value_does_not_conflict():
    cli = _make_cli()
    result = CliRunner().invoke(cli, ["--json"], default_map={"as_yaml": True})
    assert result.exit_code == 0
    assert result.output == "True True\n"


def test_default_value_does_not_conflict():
    cli = _make_cli(yaml_kwargs={"default": True})
    result = CliRunner().invoke(cli, ["--json"])
    assert result.exit_code == 0
    assert result.output == "True True\n"


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("a", ("a",)),
        (["a", "b"], ("a", "b")),
        (("b", "a"), ("b", "a")),
        (None, ()),
    ],
)
def test_conflicts_with_stored_as_tuple(value, expected):
    opt = click.Option(["--x"], conflicts_with=value)
    assert opt.conflicts_with == expected
    assert isinstance(opt.conflicts_with, tuple)


def test_conflicts_with_default_is_empty_tuple():
    # Reading the attribute only exists with the feature implemented.
    opt = click.Option(["--x"])
    assert opt.conflicts_with == ()


def test_multiple_conflicting_names():
    @click.command()
    @click.option("--a", "a", is_flag=True, conflicts_with=["b", "c"])
    @click.option("--b", "b", is_flag=True)
    @click.option("--c", "c", is_flag=True)
    def cli(a, b, c):
        click.echo(f"{a} {b} {c}")

    runner = CliRunner()
    result = runner.invoke(cli, ["--a", "--c"])
    assert result.exit_code == 2
    assert "Option '--a' cannot be used together with '--c'." in result.output

    result = runner.invoke(cli, ["--b", "--a"])
    assert result.exit_code == 2
    assert "Option '--a' cannot be used together with '--b'." in result.output

    result = runner.invoke(cli, ["--b", "--c"])
    assert result.exit_code == 0
    assert result.output == "False True True\n"


def test_value_options_conflict():
    @click.command()
    @click.option("-o", "--output", conflicts_with="stdout")
    @click.option("--stdout", is_flag=True)
    def cli(output, stdout):
        click.echo(f"{output} {stdout}")

    runner = CliRunner()
    result = runner.invoke(cli, ["--stdout", "-o", "file.txt"])
    assert result.exit_code == 2
    assert "Option '-o' cannot be used together with '--stdout'." in result.output

    result = runner.invoke(cli, ["--output", "file.txt"])
    assert result.exit_code == 0
    assert result.output == "file.txt False\n"


def test_unknown_name_raises_runtime_error():
    @click.command()
    @click.option("--json", "as_json", is_flag=True, conflicts_with=["nonexistent_x"])
    def cli(as_json):
        pass

    with pytest.raises(RuntimeError, match="nonexistent_x"):
        cli.make_context("cli", [])

    result = CliRunner().invoke(cli, ["--json"])
    assert isinstance(result.exception, RuntimeError)
    assert "nonexistent_x" in str(result.exception)


def test_to_info_dict_includes_conflicts_with():
    opt = click.Option(["--json", "as_json"], is_flag=True, conflicts_with=("as_yaml", "z"))
    info = opt.to_info_dict()
    assert info["conflicts_with"] == ["as_yaml", "z"]

    plain = click.Option(["--other"], is_flag=True).to_info_dict()
    assert "conflicts_with" not in plain


def test_resilient_parsing_skips_check():
    cli = _make_cli()
    ctx = cli.make_context("cli", ["--json", "--yaml"], resilient_parsing=True)
    assert ctx.params == {"as_json": True, "as_yaml": True}

    with pytest.raises(click.UsageError, match="cannot be used together with"):
        cli.make_context("cli", ["--json", "--yaml"])

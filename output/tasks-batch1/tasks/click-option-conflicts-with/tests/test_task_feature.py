from __future__ import annotations

import pytest

import click


def make_cli(json_conflicts=None, yaml_conflicts=None, **settings):
    @click.command(context_settings=settings)
    @click.option("--json", "as_json", is_flag=True, conflicts_with=json_conflicts)
    @click.option(
        "--yaml",
        "as_yaml",
        is_flag=True,
        envvar="APP_YAML",
        conflicts_with=yaml_conflicts,
    )
    def cli(as_json, as_yaml):
        click.echo(f"json={as_json} yaml={as_yaml}")

    return cli


MESSAGE = "Option '--json' cannot be used together with '--yaml'."


@pytest.mark.parametrize("args", [["--json", "--yaml"], ["--yaml", "--json"]])
def test_conflict_declared_on_first(runner, args):
    cli = make_cli(json_conflicts=["as_yaml"])
    result = runner.invoke(cli, args)
    assert result.exit_code == 2
    assert f"Error: {MESSAGE}" in result.output
    assert "Usage:" in result.output


@pytest.mark.parametrize("args", [["--json", "--yaml"], ["--yaml", "--json"]])
def test_conflict_is_symmetric(runner, args):
    cli = make_cli(yaml_conflicts=["as_json"])
    result = runner.invoke(cli, args)
    assert result.exit_code == 2
    assert MESSAGE in result.output


def test_conflict_declared_on_both(runner):
    cli = make_cli(json_conflicts="as_yaml", yaml_conflicts="as_json")
    result = runner.invoke(cli, ["--yaml", "--json"])
    assert result.exit_code == 2
    assert MESSAGE in result.output


@pytest.mark.parametrize(
    ("args", "expected"),
    [
        (["--json"], "json=True yaml=False\n"),
        (["--yaml"], "json=False yaml=True\n"),
        ([], "json=False yaml=False\n"),
    ],
)
def test_no_conflict_runs_normally(runner, args, expected):
    cli = make_cli(json_conflicts=["as_yaml"])
    result = runner.invoke(cli, args)
    assert result.exit_code == 0
    assert result.output == expected


def test_single_string_and_sequence_equivalent(runner):
    for value in ("as_yaml", ["as_yaml"], ("as_yaml",)):
        cli = make_cli(json_conflicts=value)
        result = runner.invoke(cli, ["--json", "--yaml"])
        assert result.exit_code == 2
        assert MESSAGE in result.output


def test_attribute_is_tuple():
    assert click.Option(["--a"]).conflicts_with == ()
    assert click.Option(["--a"], conflicts_with="b").conflicts_with == ("b",)
    assert click.Option(["--a"], conflicts_with=["b", "c"]).conflicts_with == (
        "b",
        "c",
    )


def test_non_flag_options_conflict(runner):
    @click.command()
    @click.option("--a", conflicts_with=["b"])
    @click.option("--b")
    def cli(a, b):
        click.echo(f"{a}-{b}")

    result = runner.invoke(cli, ["--a", "1", "--b", "2"])
    assert result.exit_code == 2
    assert "Option '--a' cannot be used together with '--b'." in result.output

    result = runner.invoke(cli, ["--a", "1"])
    assert result.exit_code == 0
    assert result.output == "1-None\n"


def test_error_order_follows_declaration_not_command_line(runner):
    cli = make_cli(yaml_conflicts=["as_json"])
    result = runner.invoke(cli, ["--yaml", "--json"])
    assert MESSAGE in result.output
    assert "Option '--yaml'" not in result.output


def test_default_value_does_not_conflict(runner):
    @click.command()
    @click.option("--json", "as_json", is_flag=True, conflicts_with=["as_yaml"])
    @click.option("--yaml", "as_yaml", is_flag=True, default=True)
    def cli(as_json, as_yaml):
        click.echo(f"json={as_json} yaml={as_yaml}")

    result = runner.invoke(cli, ["--json"])
    assert result.exit_code == 0
    assert result.output == "json=True yaml=True\n"


def test_default_map_does_not_conflict(runner):
    cli = make_cli(json_conflicts=["as_yaml"], default_map={"as_yaml": True})
    result = runner.invoke(cli, ["--json"])
    assert result.exit_code == 0
    assert result.output == "json=True yaml=True\n"


def test_environment_counts_as_explicit(runner):
    cli = make_cli(json_conflicts=["as_yaml"])
    result = runner.invoke(cli, ["--json"], env={"APP_YAML": "1"})
    assert result.exit_code == 2
    assert MESSAGE in result.output

    result = runner.invoke(cli, [], env={"APP_YAML": "1"})
    assert result.exit_code == 0
    assert result.output == "json=False yaml=True\n"


def test_help_exits_before_conflict_check(runner):
    cli = make_cli(json_conflicts=["as_yaml"])
    result = runner.invoke(cli, ["--json", "--yaml", "--help"])
    assert result.exit_code == 0
    assert "Usage:" in result.output


def test_unknown_name_raises_value_error():
    cli = make_cli(json_conflicts=["as_yaml", "nope"])
    with pytest.raises(ValueError, match="nope"):
        cli.make_context("cli", [])


def test_unknown_name_raises_even_when_resilient():
    cli = make_cli(json_conflicts=["nope"])
    with pytest.raises(ValueError, match="nope"):
        cli.make_context("cli", [], resilient_parsing=True)


def test_own_name_is_ignored(runner):
    @click.command()
    @click.option("--a", is_flag=True, conflicts_with=["a"])
    def cli(a):
        click.echo(f"a={a}")

    result = runner.invoke(cli, ["--a"])
    assert result.exit_code == 0
    assert result.output == "a=True\n"


def test_unknown_name_via_runner(runner):
    @click.command()
    @click.option("--a", conflicts_with="missing_param")
    def cli(a):
        pass

    result = runner.invoke(cli, [])
    assert isinstance(result.exception, ValueError)
    assert "missing_param" in str(result.exception)


def test_to_info_dict_includes_sorted_conflicts():
    opt = click.Option(["--a"], conflicts_with=["zeta", "alpha", "mid", "alpha"])
    assert opt.to_info_dict()["conflicts_with"] == ["alpha", "mid", "zeta"]

    single = click.Option(["--b"], conflicts_with="only")
    assert single.to_info_dict()["conflicts_with"] == ["only"]


def test_to_info_dict_omits_key_when_unset():
    assert "conflicts_with" not in click.Option(["--c"]).to_info_dict()
    assert (
        "conflicts_with" not in click.Option(["--d"], conflicts_with=[]).to_info_dict()
    )


def test_resilient_parsing_never_raises():
    cli = make_cli(json_conflicts=["as_yaml"])
    ctx = cli.make_context("cli", ["--json", "--yaml"], resilient_parsing=True)
    assert ctx.params == {"as_json": True, "as_yaml": True}

    with pytest.raises(click.UsageError, match="cannot be used together with"):
        cli.make_context("cli", ["--json", "--yaml"])


def test_conflict_in_subcommand(runner):
    @click.group()
    def cli():
        pass

    @cli.command()
    @click.option("--json", "as_json", is_flag=True, conflicts_with=["as_yaml"])
    @click.option("--yaml", "as_yaml", is_flag=True)
    def run(as_json, as_yaml):
        click.echo("ran")

    result = runner.invoke(cli, ["run", "--json", "--yaml"])
    assert result.exit_code == 2
    assert MESSAGE in result.output

    result = runner.invoke(cli, ["run", "--json"])
    assert result.exit_code == 0
    assert result.output == "ran\n"

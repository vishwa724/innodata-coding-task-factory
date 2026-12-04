import pytest

import click


def _make_cli(**json_kwargs):
    @click.command()
    @click.option(
        "--json", "as_json", is_flag=True, conflicts_with=["as_yaml"], **json_kwargs
    )
    @click.option("--yaml", "as_yaml", is_flag=True)
    def cli(as_json, as_yaml):
        click.echo(f"json={as_json} yaml={as_yaml}")

    return cli


MESSAGE = "Error: Option '--json' cannot be used together with '--yaml'."


@pytest.mark.parametrize(
    ("args", "expected"),
    [
        ([], "json=False yaml=False\n"),
        (["--json"], "json=True yaml=False\n"),
        (["--yaml"], "json=False yaml=True\n"),
    ],
)
def test_options_work_alone(runner, args, expected):
    cli = _make_cli()
    result = runner.invoke(cli, args)
    assert result.exit_code == 0, result.output
    assert result.output == expected


@pytest.mark.parametrize("args", [["--json", "--yaml"], ["--yaml", "--json"]])
def test_conflict_is_reported_in_any_order(runner, args):
    cli = _make_cli()
    result = runner.invoke(cli, args)
    assert result.exit_code == 2
    assert MESSAGE in result.output


def test_conflict_error_is_usage_error_with_context():
    cli = _make_cli()
    with pytest.raises(click.UsageError) as excinfo:
        cli.make_context("cli", ["--yaml", "--json"])
    assert excinfo.value.ctx is not None
    assert excinfo.value.message == (
        "Option '--json' cannot be used together with '--yaml'."
    )


def test_conflicts_with_normalised_to_tuple():
    @click.command()
    @click.option("--a", "a_opt", conflicts_with="c_opt")
    @click.option("--b", "b_opt", conflicts_with=["a_opt", "c_opt"])
    @click.option("--c", "c_opt", conflicts_with=("a_opt",))
    @click.option("--d", "d_opt")
    def cli(a_opt, b_opt, c_opt, d_opt):
        pass

    by_name = {p.name: p for p in cli.params}
    assert by_name["a_opt"].conflicts_with == ("c_opt",)
    assert by_name["b_opt"].conflicts_with == ("a_opt", "c_opt")
    assert by_name["c_opt"].conflicts_with == ("a_opt",)
    assert by_name["d_opt"].conflicts_with == ()


def test_multiple_names_second_one_triggers(runner):
    @click.command()
    @click.option("--x", "x_opt", is_flag=True, conflicts_with=["y_opt", "z_opt"])
    @click.option("--y", "y_opt", is_flag=True)
    @click.option("--z", "z_opt", is_flag=True)
    def cli(x_opt, y_opt, z_opt):
        pass

    result = runner.invoke(cli, ["--z", "--x"])
    assert result.exit_code == 2
    assert "Error: Option '--x' cannot be used together with '--z'." in result.output

    result = runner.invoke(cli, ["--y", "--z"])
    assert result.exit_code == 0


def test_default_does_not_trigger_conflict(runner):
    @click.command()
    @click.option("--json", "as_json", is_flag=True, conflicts_with=["as_yaml"])
    @click.option("--yaml", "as_yaml", is_flag=True, default=True)
    def cli(as_json, as_yaml):
        click.echo(f"json={as_json} yaml={as_yaml}")

    result = runner.invoke(cli, ["--json"])
    assert result.exit_code == 0, result.output
    assert result.output == "json=True yaml=True\n"


def test_default_map_does_not_trigger_conflict(runner):
    cli = _make_cli()
    cli.context_settings = {"default_map": {"as_yaml": True}}

    result = runner.invoke(cli, ["--json"])
    assert result.exit_code == 0, result.output
    assert result.output == "json=True yaml=True\n"

    cli.context_settings = {"default_map": {"as_json": True}}
    result = runner.invoke(cli, ["--yaml"])
    assert result.exit_code == 0, result.output


def test_prompt_default_does_not_trigger_conflict(runner):
    @click.command()
    @click.option("--json", "as_json", is_flag=True, conflicts_with=["name"])
    @click.option("--name", prompt=True, default="bob")
    def cli(as_json, name):
        click.echo(f"json={as_json} name={name}")

    result = runner.invoke(cli, ["--json"], input="\n")
    assert result.exit_code == 0, result.output
    assert "json=True name=bob" in result.output


def test_environment_value_triggers_conflict(runner):
    @click.command()
    @click.option("--json", "as_json", is_flag=True, conflicts_with=["as_yaml"])
    @click.option("--yaml", "as_yaml", is_flag=True, envvar="TEST_CONFLICT_YAML")
    def cli(as_json, as_yaml):
        click.echo(f"json={as_json} yaml={as_yaml}")

    result = runner.invoke(cli, ["--json"], env={"TEST_CONFLICT_YAML": "1"})
    assert result.exit_code == 2
    assert MESSAGE in result.output

    result = runner.invoke(cli, [], env={"TEST_CONFLICT_YAML": "1"})
    assert result.exit_code == 0
    assert result.output == "json=False yaml=True\n"


def test_environment_declaring_option_triggers_conflict(runner):
    @click.command()
    @click.option(
        "--json",
        "as_json",
        is_flag=True,
        envvar="TEST_CONFLICT_JSON",
        conflicts_with=["as_yaml"],
    )
    @click.option("--yaml", "as_yaml", is_flag=True)
    def cli(as_json, as_yaml):
        pass

    result = runner.invoke(cli, ["--yaml"], env={"TEST_CONFLICT_JSON": "1"})
    assert result.exit_code == 2
    assert MESSAGE in result.output


def test_unknown_parameter_name_is_an_error(runner):
    @click.command()
    @click.option("--json", "as_json", is_flag=True, conflicts_with=["nope_opt"])
    def cli(as_json):
        pass

    with pytest.raises((TypeError, RuntimeError), match="nope_opt"):
        cli.make_context("cli", [])

    result = runner.invoke(cli, ["--json"])
    assert isinstance(result.exception, (TypeError, RuntimeError))
    assert "nope_opt" in str(result.exception)


def test_resilient_parsing_skips_check():
    cli = _make_cli()
    ctx = cli.make_context("cli", ["--json", "--yaml"], resilient_parsing=True)
    assert ctx.resilient_parsing

    @click.command()
    @click.option("--json", "as_json", is_flag=True, conflicts_with=["nope_opt"])
    def bad(as_json):
        pass

    bad.make_context("bad", ["--json"], resilient_parsing=True)


def test_info_dict_includes_conflicts_with():
    @click.command()
    @click.option("--json", "as_json", is_flag=True, conflicts_with=["as_yaml", "x"])
    @click.option("--yaml", "as_yaml", is_flag=True)
    @click.option("--x", "x", is_flag=True)
    def cli(as_json, as_yaml, x):
        pass

    json_opt, yaml_opt, _x = cli.params
    assert json_opt.to_info_dict()["conflicts_with"] == ["as_yaml", "x"]
    assert "conflicts_with" not in yaml_opt.to_info_dict()

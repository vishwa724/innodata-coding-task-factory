from __future__ import annotations

import pytest
from click.testing import CliRunner

import click


@pytest.fixture
def cli_runner():
    return CliRunner()


def _make_cli(seen=None, **json_kwargs):
    @click.command()
    @click.option(
        "--json",
        "as_json",
        is_flag=True,
        conflicts_with=["as_yaml"],
        **json_kwargs,
    )
    @click.option("--yaml", "as_yaml", is_flag=True)
    def cli(as_json, as_yaml):
        if seen is not None:
            seen.update(as_json=as_json, as_yaml=as_yaml)

    return cli


@pytest.mark.parametrize("args", [["--json", "--yaml"], ["--yaml", "--json"]])
def test_conflict_is_reported_in_any_order(cli_runner, args):
    result = cli_runner.invoke(_make_cli(), args)
    assert result.exit_code == 2
    assert "Option '--json' cannot be used together with '--yaml'." in result.output


@pytest.mark.parametrize(
    ("args", "expected"),
    [
        ([], (False, False)),
        (["--json"], (True, False)),
        (["--yaml"], (False, True)),
    ],
)
def test_single_or_no_option_succeeds(cli_runner, args, expected):
    seen = {}
    result = cli_runner.invoke(_make_cli(seen), args)
    assert result.exit_code == 0
    assert (seen["as_json"], seen["as_yaml"]) == expected


def test_declaration_on_second_option_is_enough(cli_runner):
    @click.command()
    @click.option("--json", "as_json", is_flag=True)
    @click.option("--yaml", "as_yaml", is_flag=True, conflicts_with=["as_json"])
    def cli(as_json, as_yaml):
        pass

    for args in (["--json", "--yaml"], ["--yaml", "--json"]):
        result = cli_runner.invoke(cli, args)
        assert result.exit_code == 2
        assert "Option '--yaml' cannot be used together with '--json'." in result.output


def test_declared_on_both_sides_still_fails(cli_runner):
    @click.command()
    @click.option("--a", "opt_a", is_flag=True, conflicts_with=["opt_b"])
    @click.option("--b", "opt_b", is_flag=True, conflicts_with=["opt_a"])
    def cli(opt_a, opt_b):
        pass

    result = cli_runner.invoke(cli, ["--a", "--b"])
    assert result.exit_code == 2
    assert "cannot be used together with" in result.output
    assert "'--a'" in result.output
    assert "'--b'" in result.output


def test_value_options_conflict(cli_runner):
    seen = {}

    @click.command()
    @click.option("--file", conflicts_with=["url"])
    @click.option("--url")
    def cli(file, url):
        seen.update(file=file, url=url)

    result = cli_runner.invoke(cli, ["--file", "a", "--url", "b"])
    assert result.exit_code == 2
    assert "Option '--file' cannot be used together with '--url'." in result.output

    result = cli_runner.invoke(cli, ["--file", "a"])
    assert result.exit_code == 0
    assert seen == {"file": "a", "url": None}


def test_environment_variables_count_as_supplied(cli_runner):
    seen = {}

    @click.command()
    @click.option(
        "--json",
        "as_json",
        is_flag=True,
        envvar="CW_JSON",
        conflicts_with=["as_yaml"],
    )
    @click.option("--yaml", "as_yaml", is_flag=True, envvar="CW_YAML")
    def cli2(as_json, as_yaml):
        seen.update(as_json=as_json, as_yaml=as_yaml)

    result = cli_runner.invoke(cli2, [], env={"CW_JSON": "1", "CW_YAML": "1"})
    assert result.exit_code == 2
    assert "Option '--json' cannot be used together with '--yaml'." in result.output

    result = cli_runner.invoke(cli2, ["--yaml"], env={"CW_JSON": "1"})
    assert result.exit_code == 2
    assert "cannot be used together with '--yaml'" in result.output

    result = cli_runner.invoke(cli2, [], env={"CW_JSON": "1"})
    assert result.exit_code == 0
    assert seen["as_json"] is True


def test_defaults_never_conflict(cli_runner):
    seen = {}

    @click.command()
    @click.option("--json", "as_json", is_flag=True, conflicts_with=["as_yaml"])
    @click.option("--yaml", "as_yaml", is_flag=True, default=True)
    def cli(as_json, as_yaml):
        seen.update(as_json=as_json, as_yaml=as_yaml)

    result = cli_runner.invoke(cli, ["--json"])
    assert result.exit_code == 0
    assert seen == {"as_json": True, "as_yaml": True}


def test_default_map_never_conflicts(cli_runner):
    seen = {}

    @click.command(context_settings={"default_map": {"as_yaml": True}})
    @click.option("--json", "as_json", is_flag=True, conflicts_with=["as_yaml"])
    @click.option("--yaml", "as_yaml", is_flag=True)
    def cli(as_json, as_yaml):
        seen.update(as_json=as_json, as_yaml=as_yaml)

    result = cli_runner.invoke(cli, ["--json"])
    assert result.exit_code == 0
    assert seen == {"as_json": True, "as_yaml": True}


def test_prompt_never_conflicts(cli_runner):
    seen = {}

    @click.command()
    @click.option("--name", prompt=True, conflicts_with=["token"])
    @click.option("--token", conflicts_with=["name"])
    def cli(name, token):
        seen.update(name=name, token=token)

    result = cli_runner.invoke(cli, ["--token", "abc"], input="bob\n")
    assert result.exit_code == 0
    assert seen == {"name": "bob", "token": "abc"}

    result = cli_runner.invoke(cli, ["--token", "abc", "--name", "bob"])
    assert result.exit_code == 2
    assert "cannot be used together with" in result.output


def test_unknown_names_are_ignored(cli_runner):
    seen = {}

    @click.command()
    @click.option("--json", "as_json", is_flag=True, conflicts_with=["nope", "as_json"])
    def cli(as_json):
        seen.update(as_json=as_json)

    result = cli_runner.invoke(cli, ["--json"])
    assert result.exit_code == 0
    assert seen == {"as_json": True}


def test_conflicts_with_stored_as_list():
    assert click.Option(["--a"]).conflicts_with == []

    opt = click.Option(["--a"], conflicts_with=("x", "y"))
    assert opt.conflicts_with == ["x", "y"]
    assert isinstance(opt.conflicts_with, list)

    names = ["x"]
    opt = click.Option(["--a"], conflicts_with=names)
    assert opt.conflicts_with == ["x"]
    assert opt.conflicts_with is not names


def test_to_info_dict_includes_conflicts_with():
    opt = click.Option(["--a"], conflicts_with=("x", "y"))
    info = opt.to_info_dict()
    assert info["conflicts_with"] == ["x", "y"]

    plain = click.Option(["--a"]).to_info_dict()
    assert "conflicts_with" not in plain


def test_multiple_option_conflicts_when_supplied(cli_runner):
    seen = {}

    @click.command()
    @click.option("--tag", multiple=True, conflicts_with=["name"])
    @click.option("--name")
    def cli(tag, name):
        seen.update(tag=tag, name=name)

    result = cli_runner.invoke(cli, ["--tag", "a", "--tag", "b", "--name", "x"])
    assert result.exit_code == 2
    assert "Option '--tag' cannot be used together with '--name'." in result.output

    result = cli_runner.invoke(cli, ["--name", "x", "--tag", "a"])
    assert result.exit_code == 2

    result = cli_runner.invoke(cli, ["--name", "x"])
    assert result.exit_code == 0
    assert seen == {"tag": (), "name": "x"}

    result = cli_runner.invoke(cli, ["--tag", "a"])
    assert result.exit_code == 0
    assert seen == {"tag": ("a",), "name": None}


def test_multiple_option_as_conflicting_target(cli_runner):
    seen = {}

    @click.command()
    @click.option("--name", conflicts_with=["tag"])
    @click.option("--tag", multiple=True, default=("d",))
    def cli(name, tag):
        seen.update(name=name, tag=tag)

    # The default of ``tag`` does not count as supplied.
    result = cli_runner.invoke(cli, ["--name", "x"])
    assert result.exit_code == 0
    assert seen == {"name": "x", "tag": ("d",)}

    result = cli_runner.invoke(cli, ["--name", "x", "--tag", "a"])
    assert result.exit_code == 2
    assert "Option '--name' cannot be used together with '--tag'." in result.output


def test_count_option_conflicts_when_supplied(cli_runner):
    seen = {}

    @click.command()
    @click.option("-v", "--verbose", count=True, conflicts_with=["quiet"])
    @click.option("--quiet", is_flag=True)
    def cli(verbose, quiet):
        seen.update(verbose=verbose, quiet=quiet)

    result = cli_runner.invoke(cli, ["-vv", "--quiet"])
    assert result.exit_code == 2
    assert "Option '-v' cannot be used together with '--quiet'." in result.output

    result = cli_runner.invoke(cli, ["--quiet"])
    assert result.exit_code == 0
    assert seen == {"verbose": 0, "quiet": True}

    result = cli_runner.invoke(cli, ["-v"])
    assert result.exit_code == 0
    assert seen == {"verbose": 1, "quiet": False}


def test_conflict_raises_usage_error_without_standalone_mode():
    cli = _make_cli()

    with pytest.raises(click.UsageError) as excinfo:
        cli.main(["--json", "--yaml"], standalone_mode=False)

    assert excinfo.value.message == (
        "Option '--json' cannot be used together with '--yaml'."
    )

You review a coding task before it is published. The agent will only see the instruction.
Check whether the hidden tests are fair: every assertion must follow from the instruction
(exact names, messages, values and types must be stated there), and the instruction must not
promise behaviour that no test checks in an important way.

<instruction>
## Add a `conflicts_with` argument to `click.Option`

Applications often have options that cannot be combined, such as `--json` and `--yaml`. Today every app has to check this by hand inside the command callback. Add a `conflicts_with` argument to `click.Option` (and therefore `@click.option`) so Click rejects the combination itself with a normal usage error.

### Required behaviour

1. **New argument.** `click.Option.__init__` accepts a new keyword argument `conflicts_with: str | Sequence[str] | None = None`. Each entry is the *name* of another parameter on the same command, i.e. the `Parameter.name` that becomes the callback keyword. For example, `--yaml` with an explicit name `as_yaml` is referenced as `"as_yaml"`. A single string is treated as a one-element list, and `None` or an empty sequence means no conflicts. `@click.option(..., conflicts_with=[...])` must work through the decorator. The value is stored on the option as the tuple attribute `conflicts_with`, in the order given (`()` when unset).

2. **Conflict detection.** Suppose two parameters conflict and both received an explicit value while the command's arguments were being parsed. Parsing must then fail with a `click.UsageError`, so the CLI exit code is `2` and the usage error output is shown. For example, `--json` declared with `conflicts_with=["as_yaml"]` together with `--yaml` (name `as_yaml`) fails when both `--json` and `--yaml` are given. The check runs in `Command.parse_args` after all parameters have been processed. It must not run when the command exits early, for instance through `--help`.

3. **Symmetry.** The conflict is symmetric. It is enough for either of the two parameters to declare the other in `conflicts_with`, and the order of the options on the command line does not matter.

4. **Error message.** The message is exactly `Option {first} cannot be used together with {second}.`, where `{first}` and `{second}` are the parameters' `get_error_hint(ctx)` strings. With default settings these are the quoted option names, for example:
   `Option '--json' cannot be used together with '--yaml'.`
   `{first}` is the parameter that comes first in the command's parameter order (`Command.params`, i.e. top-to-bottom decorator order). It does not depend on which parameter declared `conflicts_with` or on the command-line order. Only the first conflicting pair found is reported. The error is raised with the current context attached (`ctx.fail`), so it is rendered like other usage errors (`Error: ...` after the usage line).

5. **What counts as explicit.** A parameter counts as explicitly supplied only if `ctx.get_parameter_source(param.name)` is `ParameterSource.COMMANDLINE` or `ParameterSource.ENVIRONMENT`. A value that comes from `DEFAULT`, from `DEFAULT_MAP`, or from a prompt never causes a conflict. For example, a flag whose `default=True` does not conflict with another option that is given on the command line, and neither does a value supplied through `context_settings={"default_map": {...}}`. A value from an environment variable does count, so `--json` together with `APP_YAML=1` (for a `--yaml` option with `envvar="APP_YAML"`) is a conflict.

6. **No conflict.** If only one of two conflicting options is supplied, or neither, the command runs normally.

7. **Unknown names.** If a `conflicts_with` entry does not match the `name` of any parameter of the command, `ValueError` is raised when the command's arguments are parsed, for example from `Command.make_context(...)` or `CliRunner.invoke(...)`. The message must contain the unknown name. This validation happens at the start of parsing, before any option values are processed, and it applies even when `ctx.resilient_parsing` is true. Naming a parameter's own name is simply ignored.

8. **Introspection.** When `conflicts_with` was declared with at least one name, `Option.to_info_dict()` gains a `"conflicts_with"` key. Its value is a sorted `list` of the declared names, de-duplicated. When `conflicts_with` is `None` or empty, the key is omitted entirely, so the introspection output of options that do not use the feature is exactly what it was before (existing introspection tests must keep passing unchanged).

9. **Resilient parsing.** When `ctx.resilient_parsing` is `True` (as used by shell completion), the conflict error is never raised, even if both conflicting options were supplied.

### Constraints

- Options that do not use `conflicts_with` must behave exactly as before, including their `to_info_dict()` output, and no existing public signature may change other than adding the keyword argument above.
- Document the new parameter in the `Option` docstring.
</instruction>

<tests>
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

</tests>

Reply with JSON only:
{"fair": true or false,
  "unspecified_assertions": ["test name: what it asserts that the instruction does not state"],
  "notes": "one or two sentences"}

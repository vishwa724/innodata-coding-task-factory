<instruction>
## Add `conflicts_with` to `click.Option` for mutually exclusive options

Mutually exclusive options currently need hand-written checks in the command callback. Let an option declare which other parameters it cannot be combined with, and have Click fail with a normal usage error when two conflicting options are both given explicitly.

### Required behaviour

1. **New argument.** `click.Option` (and therefore `@click.option(...)`) accepts a new keyword argument `conflicts_with`, defaulting to `None`. It is a single string or a sequence of strings. Each string is the *name* of another parameter on the same command, i.e. the `Parameter.name` (for `--yaml` declared as `@click.option('--yaml', 'as_yaml', ...)` the name is `"as_yaml"`).
   - It is stored on the option as `option.conflicts_with`, always as a `tuple` of strings.
   - `None` gives `()`.
   - A single string `"x"` gives `("x",)`.
   - A list or tuple of strings gives a tuple with the same elements in the same order.

2. **Each option alone is fine.** With `@click.option('--json', 'as_json', is_flag=True, conflicts_with=['as_yaml'])` and `@click.option('--yaml', 'as_yaml', is_flag=True)`, using either one on its own, or neither, runs normally.

3. **Conflict error.** If the user explicitly supplies an option that declares `conflicts_with` and also explicitly supplies one of the parameters it names, parsing fails with a `click.UsageError`, so the exit code is 2 under `CliRunner`/`main`. The message is exactly:

   `Option '--json' cannot be used together with '--yaml'.`

   - The first quoted name is the option that declares `conflicts_with`.
   - The second quoted name is the conflicting parameter.
   - Each name is the first entry of that parameter's `opts` (for example `--json`). If the parameter has no `opts`, use its `human_readable_name`.
   - The printed output therefore contains the line `Error: Option '--json' cannot be used together with '--yaml'.`
   - Which of the two options appears first on the command line must not matter, and the message stays the same.
   - If several declared conflicts apply, report the first one found, going through the command's parameters in declaration order and, within an option, its `conflicts_with` names in order.
   - The raised `UsageError` carries the context (`exc.ctx` is not `None`), and `exc.message` is the message above.

4. **Only explicit values count.** A parameter counts as "supplied" only if `ctx.get_parameter_source(name)` is `ParameterSource.COMMANDLINE` or `ParameterSource.ENVIRONMENT`. Values that come from the option's `default`, from `default_map`, or from a prompt (`ParameterSource.PROMPT`) never trigger a conflict. For example, a flag with `default=True` that conflicts with `--json` does not cause an error when only `--json` is passed. A conflicting option set through its environment variable does cause an error when the declaring option is given on the command line.

5. **Checked after all parameters are processed.** The check runs once every parameter of the command has been processed, so declaration order and invocation order do not matter. It runs as part of the command's argument parsing, so it also happens in `Command.make_context`.

6. **Unknown names.** If any option's `conflicts_with` names a parameter that does not exist on the command (looked up by `Parameter.name` among the command's parameters), parsing the command's parameters raises `RuntimeError`. The message contains the unknown name. This is checked for every option that declares `conflicts_with`, whether or not it was supplied, so it is never silently ignored.

7. **Introspection.** `Option.to_info_dict()` includes a `"conflicts_with"` key whose value is a `list` of the names, but only when the option declares at least one. For options without `conflicts_with`, the info dict must stay exactly as it is today (no new key). `Context.to_info_dict()` of existing commands must not change.

8. **Resilient parsing.** When `ctx.resilient_parsing` is true (shell completion), the whole check is skipped, including the unknown-name check. No error is raised.

### Constraints

- Default behaviour must stay byte-for-byte unchanged for options that do not use `conflicts_with`: help output, reprs, error messages and `to_info_dict()` results.
- Only `click.Option` gets the new argument. `Argument` is not required to support it.
- Keep the project's style, type hints and docstrings.
</instruction>

<edits>
<<<<<<< SEARCH src/click/core.py
    def parse_args(self, ctx: Context, args: list[str]) -> list[str]:
        if not args and self.no_args_is_help and not ctx.resilient_parsing:
            raise NoArgsIsHelpError(ctx)

        parser = self.make_parser(ctx)
        opts, args, param_order = parser.parse_args(args=args)

        for param in iter_params_for_processing(param_order, self.get_params(ctx)):
            _, args = param.handle_parse_result(ctx, opts, args)
=======
    def _check_option_conflicts(
        self, ctx: Context, params: cabc.Sequence[Parameter]
    ) -> None:
        \"\"\"Fail if two options declared as mutually exclusive through
        ``conflicts_with`` were both given explicitly.

        Only values coming from the command line or the environment count as
        explicit. The check is skipped with resilient parsing.
        \"\"\"
        if ctx.resilient_parsing:
            return

        by_name = {param.name: param for param in params}

        # Validate the declarations first, so a typo is never silently ignored.
        for param in params:
            for other_name in getattr(param, "conflicts_with", ()):
                if other_name not in by_name:
                    raise RuntimeError(
                        f"Option {param.name!r} declares a conflict with the"
                        f" unknown parameter {other_name!r}."
                    )

        explicit = (ParameterSource.COMMANDLINE, ParameterSource.ENVIRONMENT)

        def label(param: Parameter) -> str:
            return param.opts[0] if param.opts else param.human_readable_name

        for param in params:
            conflicts = getattr(param, "conflicts_with", ())

            if not conflicts or ctx.get_parameter_source(param.name) not in explicit:
                continue

            for other_name in conflicts:
                other = by_name[other_name]

                if other is not param and (
                    ctx.get_parameter_source(other.name) in explicit
                ):
                    raise UsageError(
                        _("Option '{name}' cannot be used together with '{other}'.")
                        .format(name=label(param), other=label(other)),
                        ctx,
                    )

    def parse_args(self, ctx: Context, args: list[str]) -> list[str]:
        if not args and self.no_args_is_help and not ctx.resilient_parsing:
            raise NoArgsIsHelpError(ctx)

        parser = self.make_parser(ctx)
        opts, args, param_order = parser.parse_args(args=args)
        all_params = self.get_params(ctx)

        for param in iter_params_for_processing(param_order, all_params):
            _, args = param.handle_parse_result(ctx, opts, args)

        self._check_option_conflicts(ctx, all_params)
>>>>>>> REPLACE
<<<<<<< SEARCH src/click/core.py
    :param help: the help string.
    :param hidden: hide this option from help outputs.
    :param attrs: Other command arguments described in :class:`Parameter`.

    .. versionchanged:: 8.4.0
        Non-basic ``flag_value`` types
=======
    :param help: the help string.
    :param hidden: hide this option from help outputs.
    :param conflicts_with: the name, or a sequence of names, of other
        parameters of the command that cannot be given together with this
        option. Only values from the command line or the environment count.
        Stored as a tuple.
    :param attrs: Other command arguments described in :class:`Parameter`.

    .. versionchanged:: 8.6.0
        Added the ``conflicts_with`` parameter.

    .. versionchanged:: 8.4.0
        Non-basic ``flag_value`` types
>>>>>>> REPLACE
<<<<<<< SEARCH src/click/core.py
    show_envvar: bool

    def __init__(
=======
    show_envvar: bool
    conflicts_with: tuple[str, ...]

    def __init__(
>>>>>>> REPLACE
<<<<<<< SEARCH src/click/core.py
        show_envvar: bool = False,
        deprecated: bool | str = False,
        **attrs: t.Any,
    ) -> None:
        super().__init__(
            param_decls,
            type=type,
            multiple=multiple,
=======
        show_envvar: bool = False,
        deprecated: bool | str = False,
        conflicts_with: str | cabc.Sequence[str] | None = None,
        **attrs: t.Any,
    ) -> None:
        super().__init__(
            param_decls,
            type=type,
            multiple=multiple,
>>>>>>> REPLACE
<<<<<<< SEARCH src/click/core.py
        self.show_choices = show_choices
        self.show_envvar = show_envvar
=======
        self.show_choices = show_choices
        self.show_envvar = show_envvar

        if conflicts_with is None:
            self.conflicts_with = ()
        elif isinstance(conflicts_with, str):
            self.conflicts_with = (conflicts_with,)
        else:
            self.conflicts_with = tuple(conflicts_with)
>>>>>>> REPLACE
<<<<<<< SEARCH src/click/core.py
            count=self.count,
            hidden=self.hidden,
        )
        return info_dict
=======
            count=self.count,
            hidden=self.hidden,
        )

        if self.conflicts_with:
            info_dict["conflicts_with"] = list(self.conflicts_with)

        return info_dict
>>>>>>> REPLACE
</edits>

<tests>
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

    # Explicit command line value still conflicts with the default-map one.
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

    # Also raised when the declaring option is not used at all.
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


def test_normal_usage_without_conflicts_unaffected(runner):
    @click.command()
    @click.option("--a", "a_opt", default="1")
    @click.option("--b", "b_opt", default="2")
    def cli(a_opt, b_opt):
        click.echo(f"{a_opt} {b_opt}")

    result = runner.invoke(cli, ["--a", "x", "--b", "y"])
    assert result.exit_code == 0
    assert result.output == "x y\n"
    assert "conflicts_with" not in cli.params[0].to_info_dict()
</tests>
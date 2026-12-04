<instruction>
# Add a `conflicts_with` argument to `click.Option` for mutually exclusive options

Some options cannot be meaningfully combined (for example `--json` and `--yaml`). Today every command has to write its own check in the callback. Please let an option declare the parameters it cannot be combined with, and have Click raise a standard usage error when a user passes both on the command line.

## Required behaviour

1. **New keyword argument.** `click.Option` (and therefore `@click.option(...)`) accepts `conflicts_with`, either a single string or a sequence of strings. Each string is the *parameter name* (`param.name`, e.g. `as_yaml`), not the flag spelling. The default is `None`, meaning no conflicts.

   ```python
   @click.command()
   @click.option("--json", "as_json", is_flag=True, conflicts_with=["as_yaml"])
   @click.option("--yaml", "as_yaml", is_flag=True)
   def cli(as_json, as_yaml): ...
   ```

2. **Stored attribute.** The value is stored on the option as `Option.conflicts_with`, always a `tuple[str, ...]`. A single string `"x"` becomes `("x",)`, a list or other sequence becomes a tuple of the same items in the same order, and an unset value becomes `()`.

3. **Usage error on conflict.** If an option that declares `conflicts_with` and one of the parameters it names are *both* supplied explicitly on the command line, parsing fails with a `click.UsageError` (CLI exit code 2, shown as `Error: ...` after the usage line). The message is exactly:

   ```
   Option '--json' cannot be used together with '--yaml'.
   ```

   The first name is the first spelling in `opts` of the option that declares `conflicts_with`; the second is the first spelling in `opts` of the other parameter (if the other parameter has no option spellings, use its `human_readable_name`). If two options declare conflicts with each other, the one earlier in the command's parameter declaration order (`Command.get_params`) is reported first. Passing only one of the two options works normally.

4. **Symmetric.** The conflict is detected regardless of the order of the options on the command line. It is enough for only one of the two options to declare `conflicts_with`; the other does not need to mention it back.

5. **Only command-line values count.** A parameter counts as "supplied" only if `ctx.get_parameter_source(name)` is `ParameterSource.COMMANDLINE`. Values that come from `envvar`, `default_map`, or `default` never trigger a conflict, on either side of the pair. A value coming from a prompt does not count either.

6. **Unknown names.** If a name in `conflicts_with` does not match the `name` of any parameter of the command, parsing raises a `RuntimeError` (not a silent pass) whose message contains the unknown name. This is raised while the context is created / arguments are parsed (for example from `Command.make_context`), not at decoration time.

7. **Introspection.** When an option has a non-empty `conflicts_with`, `Option.to_info_dict()` contains a `"conflicts_with"` key whose value is a `list` of the names, in order, e.g. `["as_yaml"]`. When `conflicts_with` is empty, the key must **not** be present at all, so the existing `to_info_dict()` output stays unchanged for every option that does not use the feature.

8. **Resilient parsing.** With `resilient_parsing=True` on the context (used for shell completion) the conflict check is skipped and no error is raised, even if both options are passed.

## Constraints

- Only the default-off behaviour matters for existing code: for options that do not use `conflicts_with`, help output, reprs, error messages, `to_info_dict()` results and parsing behaviour must remain exactly as before.
- Do not emit extra warnings when parsing (for example do not make additional calls that trigger duplicate-parameter warnings in a way that changes the number of warnings).
- Keep the project's style: type hints and docstrings, and document the new argument in the `Option` docstring.
</instruction>

<edits>
<<<<<<< SEARCH src/click/core.py
    :param help: the help string.
    :param hidden: hide this option from help outputs.
    :param attrs: Other command arguments described in :class:`Parameter`.

    .. versionchanged:: 8.4.0
=======
    :param help: the help string.
    :param hidden: hide this option from help outputs.
    :param conflicts_with: the name (or a sequence of names) of other
        parameters of the command that cannot be used together with this
        option. If both are given explicitly on the command line, a
        :exc:`UsageError` is raised. Values coming from the environment, the
        default map or defaults are not considered. Stored as a tuple.
    :param attrs: Other command arguments described in :class:`Parameter`.

    .. versionadded:: 8.6
        The ``conflicts_with`` parameter.

    .. versionchanged:: 8.4.0
>>>>>>> REPLACE
<<<<<<< SEARCH src/click/core.py
    count: bool
    allow_from_autoenv: bool
    show_default: bool | str | None
    show_choices: bool
    show_envvar: bool

    def __init__(
=======
    count: bool
    allow_from_autoenv: bool
    show_default: bool | str | None
    show_choices: bool
    show_envvar: bool
    conflicts_with: tuple[str, ...]

    def __init__(
>>>>>>> REPLACE
<<<<<<< SEARCH src/click/core.py
        deprecated: bool | str = False,
        **attrs: t.Any,
    ) -> None:
        super().__init__(
            param_decls,
            type=type,
            multiple=multiple,
=======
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
        self.show_envvar = show_envvar

        # Phase 5: validate. Raises on illegal kwarg combinations.
=======
        self.show_envvar = show_envvar

        if conflicts_with is None:
            self.conflicts_with = ()
        elif isinstance(conflicts_with, str):
            self.conflicts_with = (conflicts_with,)
        else:
            self.conflicts_with = tuple(conflicts_with)

        # Phase 5: validate. Raises on illegal kwarg combinations.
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
<<<<<<< SEARCH src/click/core.py
        parser = self.make_parser(ctx)
        opts, args, param_order = parser.parse_args(args=args)

        for param in iter_params_for_processing(param_order, self.get_params(ctx)):
            _, args = param.handle_parse_result(ctx, opts, args)
=======
        parser = self.make_parser(ctx)
        opts, args, param_order = parser.parse_args(args=args)

        all_params = self.get_params(ctx)

        for param in iter_params_for_processing(param_order, all_params):
            _, args = param.handle_parse_result(ctx, opts, args)
>>>>>>> REPLACE
<<<<<<< SEARCH src/click/core.py
        if args and not ctx.allow_extra_args and not ctx.resilient_parsing:
            ctx.fail(
                ngettext(
                    "Got unexpected extra argument ({args})",
                    "Got unexpected extra arguments ({args})",
                    len(args),
                ).format(args=" ".join(map(str, args)))
            )

        ctx.args = args
        ctx._opt_prefixes.update(parser._opt_prefixes)
        return args
=======
        self._check_option_conflicts(ctx, all_params)

        if args and not ctx.allow_extra_args and not ctx.resilient_parsing:
            ctx.fail(
                ngettext(
                    "Got unexpected extra argument ({args})",
                    "Got unexpected extra arguments ({args})",
                    len(args),
                ).format(args=" ".join(map(str, args)))
            )

        ctx.args = args
        ctx._opt_prefixes.update(parser._opt_prefixes)
        return args

    def _check_option_conflicts(
        self, ctx: Context, params: cabc.Sequence[Parameter]
    ) -> None:
        """Validate and enforce :attr:`Option.conflicts_with` declarations.

        Raises :exc:`RuntimeError` if a declared name does not match any parameter
        of the command, and fails the context with a usage error if two conflicting
        parameters were both given on the command line. The conflict check itself
        is skipped during resilient parsing.
        """
        by_name = {param.name: param for param in params}

        for param in params:
            if not isinstance(param, Option):
                continue

            for other_name in param.conflicts_with:
                if other_name not in by_name:
                    raise RuntimeError(
                        f"Option {param.name!r} declares conflicts_with"
                        f" {other_name!r}, but the command has no parameter"
                        " with that name."
                    )

        if ctx.resilient_parsing:
            return

        def hint(p: Parameter) -> str:
            return p.opts[0] if p.opts else p.human_readable_name

        for param in params:
            if not isinstance(param, Option) or not param.conflicts_with:
                continue

            if ctx.get_parameter_source(param.name) is not ParameterSource.COMMANDLINE:
                continue

            for other_name in param.conflicts_with:
                if (
                    ctx.get_parameter_source(other_name)
                    is ParameterSource.COMMANDLINE
                ):
                    ctx.fail(
                        _("Option '{first}' cannot be used together with '{second}'.")
                        .format(first=hint(param), second=hint(by_name[other_name]))
                    )
>>>>>>> REPLACE
</edits>

<tests>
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
</tests>
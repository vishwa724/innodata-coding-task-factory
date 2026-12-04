<instruction>
# Add a `conflicts_with` constraint to `Option`

Commands often have options that are mutually exclusive, such as `--json` and `--yaml`. Today every command has to hand-roll that check. Let an `Option` declare the parameters it cannot be combined with, and have Click report the conflict as a usage error.

## Required behaviour

1. **New keyword argument.** `click.Option(...)` and `@click.option(...)` accept `conflicts_with`, a sequence of parameter names (the Python names, as in `ctx.params`, not the flag spellings). It is optional and defaults to no conflicts.
   - `conflicts_with` accepts any sequence of strings (list, tuple, ...).
   - It is stored on the option as `Option.conflicts_with`, always as a `list` (a copy of the input).
   - When it is not given, `Option.conflicts_with == []`.

2. **Conflict detection.** If an option that declares `conflicts_with=[...]` is supplied, and any parameter listed there is also supplied, parsing fails with a `click.UsageError`. In standalone mode this means exit code 2 and an `Error: ...` message on the usage-error output.
   - The message is `Option '<A>' cannot be used together with '<B>'.`, with exactly this wording.
   - `<A>` is the first declared flag string (`opts[0]`) of the option that declares the conflict.
   - `<B>` is the first declared flag string (`opts[0]`) of the conflicting parameter.
   - Example: for `@click.option('--json', 'as_json', is_flag=True, conflicts_with=['as_yaml'])` and `@click.option('--yaml', 'as_yaml', is_flag=True)`, passing both gives `Option '--json' cannot be used together with '--yaml'.`
   - The check runs after all parameters have been processed. Passing only one of the two options, or neither, succeeds (the command runs normally and the parameter values received by the callback are the usual ones).

3. **What counts as "supplied".** A parameter counts as supplied only if the source of its value, as reported by `Context.get_parameter_source`, is `ParameterSource.COMMANDLINE` or `ParameterSource.ENVIRONMENT`.
   - Values coming from `DEFAULT`, `DEFAULT_MAP` or `PROMPT` never trigger a conflict. In particular, a default on the conflicting option does not cause an error.

4. **One-sided declaration.** It is enough for one of the two options to declare the conflict. The check fires regardless of the order of the two options on the command line, in the declaration order, and in the processing order. The error message always names the declaring option first.

5. **Unknown names.** Names in `conflicts_with` that do not match any parameter of the command are ignored silently, as is a name equal to the option's own name.

6. **`multiple=True` and `count=True`.** For these options, any non-empty explicit supply counts as supplied.
   - `--tag a --tag b` supplies a `multiple` option, so it conflicts.
   - `-vv` supplies a `count` option, so it conflicts.
   - An option left at its default (an empty or default tuple, or a count of 0 from the default) does not conflict.

7. **Introspection.** `Option.to_info_dict()` contains a `"conflicts_with"` key holding the list of names when the option declares at least one name. When no conflicts are declared, the key is **not** added, so existing output stays unchanged.

## Constraints

- Behaviour must stay unchanged for options that do not use `conflicts_with`. Help output, reprs, error messages and every existing `to_info_dict()` result stay byte-for-byte identical.
- The conflict check is skipped when `ctx.resilient_parsing` is true (shell completion).
- Do not change the public signatures of anything other than adding the optional `conflicts_with` keyword to `Option`.
</instruction>

<edits>
<<<<<<< SEARCH src/click/core.py
@contextmanager
def augment_usage_errors(
=======
def _is_explicitly_supplied(ctx: Context, name: str) -> bool:
    """Whether the parameter ``name`` got a non-empty value from the command line
    or from an environment variable.
    """
    if not name:
        return False

    source = ctx.get_parameter_source(name)

    if source not in (ParameterSource.COMMANDLINE, ParameterSource.ENVIRONMENT):
        return False

    value = ctx.params.get(name)

    if isinstance(value, (tuple, list)) and len(value) == 0:
        return False

    return True


@contextmanager
def augment_usage_errors(
>>>>>>> REPLACE
<<<<<<< SEARCH src/click/core.py
        for param in iter_params_for_processing(param_order, self.get_params(ctx)):
            _, args = param.handle_parse_result(ctx, opts, args)

=======
        all_params = self.get_params(ctx)

        for param in iter_params_for_processing(param_order, all_params):
            _, args = param.handle_parse_result(ctx, opts, args)

        if not ctx.resilient_parsing:
            self._check_conflicts(ctx, all_params)

>>>>>>> REPLACE
<<<<<<< SEARCH src/click/core.py
        ctx.args = args
        ctx._opt_prefixes.update(parser._opt_prefixes)
        return args
=======
        ctx.args = args
        ctx._opt_prefixes.update(parser._opt_prefixes)
        return args

    def _check_conflicts(self, ctx: Context, params: list[Parameter]) -> None:
        """Fail with a usage error if an option declaring ``conflicts_with`` was
        supplied together with one of the parameters it conflicts with.
        """
        for param in params:
            if not isinstance(param, Option) or not param.conflicts_with:
                continue

            if not _is_explicitly_supplied(ctx, param.name):
                continue

            for other_name in param.conflicts_with:
                if other_name == param.name:
                    continue

                if not _is_explicitly_supplied(ctx, other_name):
                    continue

                other = next((p for p in params if p.name == other_name), None)

                if other is None:
                    continue

                first = param.opts[0] if param.opts else param.human_readable_name
                second = other.opts[0] if other.opts else other.human_readable_name
                ctx.fail(
                    _("Option '{first}' cannot be used together with '{second}'.").format(
                        first=first, second=second
                    )
                )
>>>>>>> REPLACE
<<<<<<< SEARCH src/click/core.py
    :param hidden: hide this option from help outputs.
    :param attrs: Other command arguments described in :class:`Parameter`.
=======
    :param hidden: hide this option from help outputs.
    :param conflicts_with: a sequence of parameter names this option cannot be
        combined with. If this option and one of the listed parameters are both
        supplied on the command line or through an environment variable, a usage
        error is raised. Unknown names are ignored. Stored as a list.
    :param attrs: Other command arguments described in :class:`Parameter`.
>>>>>>> REPLACE
<<<<<<< SEARCH src/click/core.py
    show_choices: bool
    show_envvar: bool

=======
    show_choices: bool
    show_envvar: bool
    conflicts_with: list[str]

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
        conflicts_with: cabc.Sequence[str] | None = None,
        **attrs: t.Any,
    ) -> None:
        super().__init__(
            param_decls,
            type=type,
            multiple=multiple,
>>>>>>> REPLACE
<<<<<<< SEARCH src/click/core.py
        self.show_envvar = show_envvar

        # Phase 5
=======
        self.show_envvar = show_envvar

        if conflicts_with is None:
            conflicts_with = []
        elif isinstance(conflicts_with, str):
            conflicts_with = [conflicts_with]

        self.conflicts_with = list(conflicts_with)

        # Phase 5
>>>>>>> REPLACE
<<<<<<< SEARCH src/click/core.py
            hidden=self.hidden,
        )
        return info_dict
=======
            hidden=self.hidden,
        )

        if self.conflicts_with:
            info_dict["conflicts_with"] = list(self.conflicts_with)

        return info_dict
>>>>>>> REPLACE
</edits>

<tests>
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
</tests>
<instruction>
## Group options under custom headings in `--help`

Commands with many options produce one long `Options:` block. Add a `help_heading` keyword to `click.Option` so an option can be placed in a named section of the help page, such as "Network options" or "Output options".

### Required behaviours

1. `click.Option` (and therefore `@click.option(...)`) accepts a new keyword argument `help_heading: str | None = None`. It is stored on the option as the attribute `help_heading`. It is keyword-only in practice: put it after `deprecated` in the signature, and do not change the position of existing parameters.

2. Options with `help_heading=None` (the default) are rendered under the standard `Options:` section exactly as before. Help output for commands that do not use the feature must be byte-for-byte unchanged. Passing `help_heading=None` explicitly is the same as omitting it.

3. Options that share the same `help_heading` string are rendered together in their own section titled `"<heading>:"`. The heading text is used verbatim, so the heading `"Network options"` produces a section line `Network options:`. These sections are written after the plain `Options:` section. Each section is laid out like the `Options:` section.

4. Heading sections appear in order of first appearance among the command's parameters, in the order of `Command.get_params(ctx)`. Options inside a section keep their declaration order. Options with the same heading are grouped even when other options sit between them.

5. Hidden options (`hidden=True`) are omitted from their section. A heading section whose options are all hidden is not printed at all.

6. If no visible option is left without a heading, the plain `Options:` section is not printed. The automatically added `--help` option never has a heading, so it stays in `Options:`. The plain section therefore disappears only when the help option is absent, for example with `add_help_option=False`.

7. Arguments are unaffected. The `Positional arguments:` section is built as before. `Group.format_options` still writes the `Commands:` section after all option sections, including the heading sections.

8. `Option.to_info_dict()` includes a `"help_heading"` key. It holds the heading string, or `None` when unset. No other `to_info_dict()` result changes (the `Option` entries in the info dicts of commands and contexts naturally gain the key too).

9. Passing a `help_heading` that is neither `None` nor a `str` (for example `5`, `["x"]`, `True` or `b"x"`) raises `TypeError` when the option is constructed. The message is exactly `"'help_heading' must be a string or None, got <type name>."`, where `<type name>` is the name of the value's class. For example, `help_heading=5` gives `'help_heading' must be a string or None, got int.`. The error also applies when the option is created through `@click.option(...)`. Note that `Option.__init__` has a parameter named `type` that shadows the builtin, so the class name must be obtained without calling the builtin `type`.

### Constraints

- Only the behaviour above may change. Existing help text, reprs, error messages and parsing behaviour must not change.
- Do not add `help_heading` to `Argument`, `Parameter` or `Command`.
- Keep type hints and docstrings in the project's style.
</instruction>

<edits>
<<<<<<< SEARCH src/click/core.py
        """Writes all the options into the formatter if they exist."""
        opts = []
        for param in self.get_params(ctx):
            rv = param.get_help_record(ctx)
            if rv is not None and not isinstance(param, Argument):
                opts.append(rv)

        if opts:
            with formatter.section(_("Options")):
                formatter.write_dl(opts)
=======
        """Writes all the options into the formatter if they exist."""
        opts: list[tuple[str, str]] = []
        # Dicts keep insertion order, so headings are listed in order of first
        # appearance among the parameters.
        headed: dict[str, list[tuple[str, str]]] = {}

        for param in self.get_params(ctx):
            if isinstance(param, Argument):
                continue

            rv = param.get_help_record(ctx)

            if rv is None:
                continue

            heading = getattr(param, "help_heading", None)

            if heading is None:
                opts.append(rv)
            else:
                headed.setdefault(heading, []).append(rv)

        if opts:
            with formatter.section(_("Options")):
                formatter.write_dl(opts)

        for heading, records in headed.items():
            with formatter.section(heading):
                formatter.write_dl(records)
>>>>>>> REPLACE
<<<<<<< SEARCH src/click/core.py
    :param hidden: hide this option from help outputs.
    :param attrs: Other command arguments described in :class:`Parameter`.

    .. versionchanged:: 8.4.0
=======
    :param hidden: hide this option from help outputs.
    :param help_heading: if set, the option is listed in its own section of
        the help page titled ``"<help_heading>:"`` instead of in the standard
        ``Options:`` section. Options sharing a heading are grouped together.
    :param attrs: Other command arguments described in :class:`Parameter`.

    .. versionchanged:: 8.6
        Added the ``help_heading`` parameter.

    .. versionchanged:: 8.4.0
>>>>>>> REPLACE
<<<<<<< SEARCH src/click/core.py
    hide_input: bool
    hidden: bool

    _flag_needs_value: bool
=======
    hide_input: bool
    hidden: bool
    help_heading: str | None

    _flag_needs_value: bool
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
        help_heading: str | None = None,
        **attrs: t.Any,
    ) -> None:
        # ``type`` is a parameter of this method and shadows the builtin, so use
        # ``__class__`` to get the name of the offending value's class.
        if help_heading is not None and not isinstance(help_heading, str):
            raise TypeError(
                "'help_heading' must be a string or None, got"
                f" {help_heading.__class__.__name__}."
            )

        super().__init__(
            param_decls,
            type=type,
            multiple=multiple,
>>>>>>> REPLACE
<<<<<<< SEARCH src/click/core.py
        self.hidden = hidden

        # Phase 2: flag-kind inference.
=======
        self.hidden = hidden
        self.help_heading = help_heading

        # Phase 2: flag-kind inference.
>>>>>>> REPLACE
<<<<<<< SEARCH src/click/core.py
            count=self.count,
            hidden=self.hidden,
        )
        return info_dict
=======
            count=self.count,
            hidden=self.hidden,
            help_heading=self.help_heading,
        )
        return info_dict
>>>>>>> REPLACE
</edits>

<tests>
from __future__ import annotations

import pytest

import click


def _sections(output):
    """Parse help output into a list of ``(title, [first token of each row])``."""
    result = []
    for line in output.splitlines():
        if not line.strip():
            continue
        if not line.startswith(" ") and line.endswith(":"):
            result.append((line[:-1], []))
        elif line.startswith("  ") and result:
            result[-1][1].append(line.split()[0].rstrip(","))
    return result


def _help(cmd):
    from click.testing import CliRunner

    result = CliRunner().invoke(cmd, ["--help"])
    assert result.exit_code == 0, result.output
    return result.output


def _help_no_help_flag(cmd):
    return cmd.get_help(click.Context(cmd))


def test_heading_none_is_identical_to_unset():
    plain = click.Command(
        "cli",
        params=[
            click.Option(["--alpha"], help="Alpha."),
            click.Option(["--beta"], help="Beta."),
        ],
    )
    explicit = click.Command(
        "cli",
        params=[
            click.Option(["--alpha"], help="Alpha.", help_heading=None),
            click.Option(["--beta"], help="Beta.", help_heading=None),
        ],
    )
    assert explicit.params[0].help_heading is None
    assert _help(explicit) == _help(plain)
    assert _sections(_help(explicit)) == [("Options", ["--alpha", "--beta", "--help"])]


def test_heading_sections_order_and_grouping():
    cli = click.Command(
        "cli",
        params=[
            click.Option(["--a"], help="A.", help_heading="Network options"),
            click.Option(["--b"], help="B."),
            click.Option(["--c"], help="C.", help_heading="Output options"),
            click.Option(["--d"], help="D.", help_heading="Network options"),
            click.Option(["--e"], help="E.", help_heading="Output options"),
        ],
    )
    output = _help(cli)
    assert "\nNetwork options:\n" in output
    assert "\nOutput options:\n" in output
    assert _sections(output) == [
        ("Options", ["--b", "--help"]),
        ("Network options", ["--a", "--d"]),
        ("Output options", ["--c", "--e"]),
    ]


def test_heading_sections_follow_first_appearance_not_alphabetical():
    cli = click.Command(
        "cli",
        params=[
            click.Option(["--z"], help_heading="Zeta"),
            click.Option(["--y"], help_heading="Alpha"),
            click.Option(["--x"], help_heading="Zeta"),
        ],
    )
    assert _sections(_help(cli)) == [
        ("Options", ["--help"]),
        ("Zeta", ["--z", "--x"]),
        ("Alpha", ["--y"]),
    ]


def test_hidden_options_omitted_from_heading_section():
    cli = click.Command(
        "cli",
        params=[
            click.Option(["--shown"], help_heading="Extra"),
            click.Option(["--secret"], help_heading="Extra", hidden=True),
        ],
    )
    output = _help(cli)
    assert "--secret" not in output
    assert _sections(output) == [("Options", ["--help"]), ("Extra", ["--shown"])]


def test_heading_with_only_hidden_options_not_printed():
    cli = click.Command(
        "cli",
        params=[
            click.Option(["--secret"], help_heading="Hidden stuff", hidden=True),
            click.Option(["--visible"]),
        ],
    )
    output = _help(cli)
    assert "Hidden stuff" not in output
    assert "--secret" not in output
    assert _sections(output) == [("Options", ["--visible", "--help"])]


def test_plain_section_omitted_when_all_options_have_headings():
    cli = click.Command(
        "cli",
        add_help_option=False,
        params=[
            click.Option(["--a"], help_heading="One"),
            click.Option(["--b"], help_heading="Two"),
        ],
    )
    output = _help_no_help_flag(cli)
    assert _sections(output) == [("One", ["--a"]), ("Two", ["--b"])]


def test_help_option_stays_in_plain_section_when_all_others_have_headings():
    cli = click.Command(
        "cli",
        params=[click.Option(["--a"], help_heading="One")],
    )
    assert _sections(_help(cli)) == [("Options", ["--help"]), ("One", ["--a"])]


def test_arguments_unaffected_by_headings():
    cli = click.Command(
        "cli",
        params=[
            click.Argument(["src"], help="Source."),
            click.Option(["--a"], help_heading="One"),
        ],
    )
    output = _help(cli)
    assert _sections(output) == [
        ("Positional arguments", ["SRC"]),
        ("Options", ["--help"]),
        ("One", ["--a"]),
    ]


def test_group_commands_section_after_heading_sections():
    @click.group(params=[click.Option(["--net"], help_heading="Network options")])
    def cli():
        pass

    @cli.command()
    def sub():
        """Do sub."""

    output = _help(cli)
    sections = _sections(output)
    titles = [title for title, _ in sections]
    assert titles == ["Options", "Network options", "Commands"]
    assert sections[1][1] == ["--net"]
    assert sections[2][1] == ["sub"]


def test_decorator_accepts_help_heading():
    @click.command()
    @click.option("--a", help_heading="Group A")
    @click.option("--b")
    def cli(a, b):
        pass

    assert _sections(_help(cli)) == [
        ("Options", ["--b", "--help"]),
        ("Group A", ["--a"]),
    ]


def test_to_info_dict_includes_help_heading():
    info = click.Option(["--a"], help_heading="Net").to_info_dict()
    assert info["help_heading"] == "Net"
    unset = click.Option(["--a"]).to_info_dict()
    assert "help_heading" in unset
    assert unset["help_heading"] is None


def test_info_dict_in_context_tree_has_help_heading():
    cli = click.Command("cli", params=[click.Option(["--a"], help_heading="Net")])
    with click.Context(cli) as ctx:
        params = ctx.to_info_dict()["command"]["params"]
    by_name = {p["name"]: p for p in params}
    assert by_name["a"]["help_heading"] == "Net"


@pytest.mark.parametrize(
    ("value", "type_name"),
    [(5, "int"), (["x"], "list"), (True, "bool"), (b"x", "bytes"), (1.5, "float")],
)
def test_non_string_heading_raises_type_error(value, type_name):
    with pytest.raises(TypeError) as excinfo:
        click.Option(["--a"], help_heading=value)
    assert str(excinfo.value) == (
        f"'help_heading' must be a string or None, got {type_name}."
    )


def test_non_string_heading_raises_through_decorator():
    with pytest.raises(TypeError, match="'help_heading' must be a string or None"):

        @click.command()
        @click.option("--a", help_heading=3)
        def cli(a):
            pass
</tests>
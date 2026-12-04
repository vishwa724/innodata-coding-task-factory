<instruction>
## Add `help_group` to `click.Option` so `--help` can render options under custom headings

Large commands often have dozens of options, and a single flat `Options:` list is hard to scan. Options should be able to declare a group label, and `--help` should render each group as its own titled section.

### Required behaviour

1. **New parameter.** `click.Option.__init__` (and therefore `@click.option(...)`) accepts a new keyword-only-by-convention argument `help_group: str | None = None`. It is stored on the instance as the attribute `Option.help_group`, which is `None` when not given. Passing `help_group` must not change parsing, defaults, callbacks or anything else besides help rendering and introspection.

2. **Grouped options get their own section.** `@click.option("--host", help_group="Network")` makes `--help` contain a section headed `Network:`. The heading is formatted exactly like the existing `Options:` heading: the label, a colon, then the rows indented below. The `--host` row appears in that section and no longer appears under `Options:`. Grouped sections are rendered after the main `Options:` section. For a `click.Group`, they are rendered before the `Commands:` section.

3. **Ordering.** Groups appear in order of first appearance among the command's parameters, in the order returned by `Command.get_params()`. Options inside a group keep their declaration order.

4. **Ungrouped options stay in `Options:`.** Options with no `help_group` stay in the default `Options:` section. This includes the automatic `--help` option, which always stays there, so `Options:` is always present for a command with the automatic help option. Arguments are unaffected.

5. **Hidden options.** Options with `hidden=True` are omitted from the help output, including when they have a `help_group`. A group whose options are all hidden produces no heading at all.

6. **Shared labels.** Several options using the same label are collected into one section with a single heading, even if other options with different labels are declared between them.

7. **Alignment and wrapping.** Each section is written with its own `HelpFormatter.write_dl` call, so the first column width is computed independently for each section. Existing wrapping behaviour is unchanged: wrapped help lines inside a group are indented to that section's second column.

8. **Introspection.** `Option.to_info_dict()` contains the key `"help_group"` with the label when a group is set. To keep the output of existing commands identical, the key is only present when `help_group` is not `None`. When no group is set the key is absent, so `info.get("help_group")` is `None`.

9. **Backwards compatibility.** A command whose options define no groups produces byte-for-byte the same help output as before, and its options' `to_info_dict()` results are unchanged. An empty-string label is treated like `None` (the option stays in the default section).

### Constraints

- Only help rendering and `Option` introspection change. Do not change existing help text, reprs, error messages or the keys of any existing `to_info_dict()` result for options without a group.
- Keep the existing project style, type hints and docstrings.
</instruction>

<edits>
<<<<<<< SEARCH src/click/core.py
    :param hidden: hide this option from help outputs.
    :param attrs: Other command arguments described in :class:`Parameter`.
=======
    :param hidden: hide this option from help outputs.
    :param help_group: label of a titled section in ``--help`` under which
        this option is listed instead of the default ``Options`` section.
        Sections appear in order of first appearance, after ``Options``.
    :param attrs: Other command arguments described in :class:`Parameter`.
>>>>>>> REPLACE
<<<<<<< SEARCH src/click/core.py
    hide_input: bool
    hidden: bool

=======
    hide_input: bool
    hidden: bool
    help_group: str | None

>>>>>>> REPLACE
<<<<<<< SEARCH src/click/core.py
        hidden: bool = False,
        show_choices: bool = True,
=======
        hidden: bool = False,
        help_group: str | None = None,
        show_choices: bool = True,
>>>>>>> REPLACE
<<<<<<< SEARCH src/click/core.py
        self.hide_input = hide_input
        self.hidden = hidden

=======
        self.hide_input = hide_input
        self.hidden = hidden
        self.help_group = help_group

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

        if self.help_group is not None:
            info_dict["help_group"] = self.help_group

        return info_dict
>>>>>>> REPLACE
<<<<<<< SEARCH src/click/core.py
        opts = []
        for param in self.get_params(ctx):
            rv = param.get_help_record(ctx)
            if rv is not None and not isinstance(param, Argument):
                opts.append(rv)

        if opts:
            with formatter.section(_("Options")):
                formatter.write_dl(opts)
=======
        opts = []
        groups: dict[str, list[tuple[str, str]]] = {}
        for param in self.get_params(ctx):
            rv = param.get_help_record(ctx)
            if rv is None or isinstance(param, Argument):
                continue

            group = param.help_group if isinstance(param, Option) else None

            if group:
                groups.setdefault(group, []).append(rv)
            else:
                opts.append(rv)

        if opts:
            with formatter.section(_("Options")):
                formatter.write_dl(opts)

        for group_name, records in groups.items():
            with formatter.section(group_name):
                formatter.write_dl(records)
>>>>>>> REPLACE
</edits>

<tests>
from __future__ import annotations

import click
from click.testing import CliRunner

SETTINGS = {"terminal_width": 80, "max_content_width": 80}


def _help(cmd):
    result = CliRunner().invoke(cmd, ["--help"])
    assert result.exit_code == 0, result.output
    return result.output


def _sections(output):
    """Map heading -> list of raw rows, preserving heading order."""
    result = {}
    current = None
    for line in output.splitlines():
        if not line.strip():
            current = None
        elif not line.startswith(" ") and line.endswith(":"):
            current = line[:-1]
            result[current] = []
        elif current is not None:
            result[current].append(line)
    return result


def _norm(rows):
    return [" ".join(r.split()) for r in rows]


def test_exact_grouped_output():
    @click.command(context_settings=SETTINGS)
    @click.option("--host", help_group="Network", help="Host name.")
    @click.option("--verbose", is_flag=True, help="Be loud.")
    def cli():
        pass

    assert _help(cli) == (
        "Usage: cli [OPTIONS]\n"
        "\n"
        "Options:\n"
        "  --verbose  Be loud.\n"
        "  --help     Show this message and exit.\n"
        "\n"
        "Network:\n"
        "  --host TEXT  Host name.\n"
    )


def test_grouped_option_not_in_default_section():
    @click.command(context_settings=SETTINGS)
    @click.option("--host", help_group="Network", help="Host.")
    @click.option("--name", help="Name.")
    def cli():
        pass

    sections = _sections(_help(cli))
    assert list(sections) == ["Options", "Network"]
    assert _norm(sections["Network"]) == ["--host TEXT Host."]
    assert all("--host" not in row for row in sections["Options"])
    assert any("--name" in row for row in sections["Options"])
    assert any("--help" in row for row in sections["Options"])


def test_group_order_is_first_appearance_and_declaration_order():
    @click.command(context_settings=SETTINGS)
    @click.option("--b1", help_group="B", help="b1")
    @click.option("--a1", help_group="A", help="a1")
    @click.option("--b2", help_group="B", help="b2")
    @click.option("--plain", help="plain")
    @click.option("--a2", help_group="A", help="a2")
    def cli():
        pass

    sections = _sections(_help(cli))
    assert list(sections) == ["Options", "B", "A"]
    assert _norm(sections["B"]) == ["--b1 TEXT b1", "--b2 TEXT b2"]
    assert _norm(sections["A"]) == ["--a1 TEXT a1", "--a2 TEXT a2"]


def test_shared_label_has_single_heading():
    @click.command(context_settings=SETTINGS)
    @click.option("--x", help_group="Shared", help="x")
    @click.option("--y", help_group="Other", help="y")
    @click.option("--z", help_group="Shared", help="z")
    def cli():
        pass

    output = _help(cli)
    assert output.count("Shared:") == 1
    sections = _sections(output)
    assert list(sections) == ["Options", "Shared", "Other"]
    assert _norm(sections["Shared"]) == ["--x TEXT x", "--z TEXT z"]


def test_hidden_option_in_group_is_omitted():
    @click.command(context_settings=SETTINGS)
    @click.option("--shown", help_group="G", help="shown")
    @click.option("--secret", help_group="G", hidden=True, help="secret")
    def cli():
        pass

    output = _help(cli)
    assert "--secret" not in output
    sections = _sections(output)
    assert _norm(sections["G"]) == ["--shown TEXT shown"]


def test_group_with_only_hidden_options_has_no_heading():
    @click.command(context_settings=SETTINGS)
    @click.option("--secret", help_group="Hidden Stuff", hidden=True)
    @click.option("--name", help="Name.")
    def cli():
        pass

    output = _help(cli)
    assert "Hidden Stuff" not in output
    assert "--secret" not in output
    assert list(_sections(output)) == ["Options"]


def test_alignment_is_independent_per_section():
    @click.command(context_settings=SETTINGS)
    @click.option("--a", "-a", "aa", is_flag=True, help_group="Short", help="One.")
    @click.option("--bb", "bb", is_flag=True, help_group="Short", help="Two.")
    @click.option("--a-very-long-option-name", is_flag=True, help="Long.")
    def cli():
        pass

    sections = _sections(_help(cli))
    assert sections["Short"] == ["  -a, --a  One.", "  --bb     Two."]
    assert "  --a-very-long-option-name  Long." in sections["Options"]


def test_wrapping_inside_group_is_unchanged():
    text = " ".join(["word"] * 40)

    @click.command(context_settings={"terminal_width": 60, "max_content_width": 60})
    @click.option("--host", is_flag=True, help_group="Net", help=text)
    def cli():
        pass

    rows = _sections(_help(cli))["Net"]
    assert len(rows) > 1
    assert rows[0].startswith("  --host  word")
    for row in rows[1:]:
        assert row.startswith(" " * 10 + "word")
    assert " ".join(" ".join(r.split()) for r in rows).replace("--host ", "") == text


def test_default_section_unchanged_without_groups():
    @click.command(context_settings=SETTINGS)
    @click.option("--name", help="Name.")
    @click.option("--count", default=1, show_default=True, help="Times.")
    def cli():
        pass

    assert all(
        p.help_group is None for p in cli.params if isinstance(p, click.Option)
    )
    assert _help(cli) == (
        "Usage: cli [OPTIONS]\n"
        "\n"
        "Options:\n"
        "  --name TEXT      Name.\n"
        "  --count INTEGER  Times.  [default: 1]\n"
        "  --help           Show this message and exit.\n"
    )


def test_group_command_puts_groups_before_commands():
    @click.group(context_settings=SETTINGS)
    @click.option("--host", help_group="Network", help="Host.")
    def cli():
        pass

    @cli.command()
    def sub():
        """Sub help."""

    sections = _sections(_help(cli))
    assert list(sections) == ["Options", "Network", "Commands"]
    assert _norm(sections["Network"]) == ["--host TEXT Host."]
    assert _norm(sections["Commands"]) == ["sub Sub help."]


def test_to_info_dict_help_group():
    grouped = click.Option(["--host"], help_group="Network")
    plain = click.Option(["--name"])

    assert grouped.help_group == "Network"
    assert grouped.to_info_dict()["help_group"] == "Network"
    assert plain.help_group is None
    assert plain.to_info_dict().get("help_group") is None
    assert "help_group" not in plain.to_info_dict()


def test_help_group_does_not_affect_parsing():
    @click.command(context_settings=SETTINGS)
    @click.option("--host", default="localhost", help_group="Network")
    def cli(host):
        click.echo(host)

    result = CliRunner().invoke(cli, ["--host", "example.org"])
    assert result.exit_code == 0
    assert result.output == "example.org\n"
    assert cli.params[0].help_group == "Network"
</tests>
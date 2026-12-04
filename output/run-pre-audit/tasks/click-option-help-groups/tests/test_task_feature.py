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

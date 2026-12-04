from __future__ import annotations

import pytest
from click.testing import CliRunner

import click


def _sections(output):
    """Map each heading (without the trailing colon) to the first tokens of
    the rows below it, preserving the order of appearance.
    """
    result = {}
    current = None
    for line in output.splitlines():
        if (
            line
            and not line.startswith(" ")
            and line.endswith(":")
            and not line.startswith("Usage:")
        ):
            current = line[:-1]
            result[current] = []
        elif current is not None and line.strip():
            result[current].append(line.split()[0])
    return result


def _help(cmd, **kwargs):
    result = CliRunner().invoke(cmd, ["--help"], **kwargs)
    assert result.exit_code == 0, result.output
    return result.output


def test_basic_group_exact_output_and_plain_unchanged():
    @click.command()
    @click.option("--a", help="Alpha.")
    @click.option("--b", help="Beta.", help_group="Network")
    @click.option("--c", help="Gamma.")
    def grouped(a, b, c):
        pass

    @click.command()
    @click.option("--a", help="Alpha.")
    @click.option("--c", help="Gamma.")
    def plain(a, c):
        pass

    assert _help(grouped) == (
        "Usage: grouped [OPTIONS]\n"
        "\n"
        "Options:\n"
        "  --a TEXT  Alpha.\n"
        "  --c TEXT  Gamma.\n"
        "  --help    Show this message and exit.\n"
        "\n"
        "Network:\n"
        "  --b TEXT  Beta.\n"
    )
    assert _help(plain) == (
        "Usage: plain [OPTIONS]\n"
        "\n"
        "Options:\n"
        "  --a TEXT  Alpha.\n"
        "  --c TEXT  Gamma.\n"
        "  --help    Show this message and exit.\n"
    )
    assert grouped.params[1].help_group == "Network"
    assert grouped.params[0].help_group is None


def test_headings_in_order_of_first_use_and_declaration_order():
    @click.command()
    @click.option("--a", help_group="B")
    @click.option("--b", help_group="A")
    @click.option("--c", help_group="B")
    @click.option("--d")
    @click.option("--e", help_group="A")
    @click.option("--f", help_group="B")
    def cli(a, b, c, d, e, f):
        pass

    sections = _sections(_help(cli))
    assert list(sections) == ["Options", "B", "A"]
    assert sections["Options"] == ["--d", "--help"]
    assert sections["B"] == ["--a", "--c", "--f"]
    assert sections["A"] == ["--b", "--e"]


def test_all_options_grouped_keeps_options_with_help_only():
    @click.command()
    @click.option("--a", help_group="One")
    @click.option("--b", help_group="Two")
    def cli(a, b):
        pass

    sections = _sections(_help(cli))
    assert list(sections) == ["Options", "One", "Two"]
    assert sections["Options"] == ["--help"]
    assert sections["One"] == ["--a"]
    assert sections["Two"] == ["--b"]


def test_hidden_options_and_fully_hidden_group():
    @click.command()
    @click.option("--secret", hidden=True, help_group="Hidden Group")
    @click.option("--also-secret", hidden=True, help_group="Hidden Group")
    @click.option("--mixed-hidden", hidden=True, help_group="Mixed")
    @click.option("--mixed-shown", help_group="Mixed")
    @click.option("--plain")
    def cli(secret, also_secret, mixed_hidden, mixed_shown, plain):
        pass

    output = _help(cli)
    sections = _sections(output)
    assert "Hidden Group" not in output
    assert "--secret" not in output
    assert "--also-secret" not in output
    assert "--mixed-hidden" not in output
    assert list(sections) == ["Options", "Mixed"]
    assert sections["Mixed"] == ["--mixed-shown"]
    assert sections["Options"] == ["--plain", "--help"]


def test_extras_formatting_inside_group():
    @click.command()
    @click.option(
        "--port",
        type=int,
        default=8080,
        show_default=True,
        envvar="APP_PORT",
        show_envvar=True,
        help="Port.",
        help_group="Server",
    )
    @click.option("--host", required=True, help="Host.", help_group="Server")
    def cli(port, host):
        pass

    output = _help(cli)
    assert "--port INTEGER  Port.  [env var: APP_PORT; default: 8080]" in output
    assert "--host TEXT     Host.  [required]" in output
    sections = _sections(output)
    assert sections["Server"] == ["--port", "--host"]
    assert "--port" not in sections["Options"]


@pytest.mark.parametrize(
    "heading",
    ["Network", "Network & Auth", "lower case heading", "Net:", "ALL CAPS"],
)
def test_heading_written_as_given_with_colon(heading):
    @click.command()
    @click.option("--x", help_group=heading)
    def cli(x):
        pass

    lines = _help(cli).splitlines()
    assert f"{heading}:" in lines
    index = lines.index(f"{heading}:")
    assert lines[index + 1] == "  --x TEXT"


def test_group_help_places_grouped_sections_before_commands():
    @click.group()
    @click.option("--verbose", is_flag=True, help="Chatty.", help_group="Output")
    def cli(verbose):
        pass

    @cli.command()
    def sub():
        """Sub command."""

    output = _help(cli)
    assert (
        output.index("Options:")
        < output.index("Output:")
        < output.index("Commands:")
    )
    sections = _sections(output)
    assert sections["Output"] == ["--verbose"]
    assert sections["Commands"] == ["sub"]


def test_info_dict_reports_help_group_when_set():
    grouped = click.Option(["--a"], help_group="Network")
    plain = click.Option(["--b"])

    assert grouped.help_group == "Network"
    assert grouped.to_info_dict()["help_group"] == "Network"
    # Options that do not use the feature keep their old info dict.
    assert "help_group" not in plain.to_info_dict()
    assert plain.help_group is None


def test_heading_respects_terminal_width():
    long_help = " ".join(["word"] * 30)

    @click.command(context_settings={"terminal_width": 40})
    @click.option("--aa", help=long_help)
    @click.option("--bb", help=long_help, help_group="Wrapped Section")
    def cli(aa, bb):
        pass

    output = _help(cli)
    lines = output.splitlines()
    assert "Wrapped Section:" in lines
    assert all(len(line) <= 40 for line in lines)

    start = lines.index("Wrapped Section:")
    section_lines = [line for line in lines[start + 1 :] if line.strip()]
    # The help text was wrapped over several lines within the group.
    assert len(section_lines) > 1
    assert section_lines[0].startswith("  --bb TEXT")
    assert all(line.startswith("  ") for line in section_lines)


def test_grouped_option_still_parses_normally():
    @click.command()
    @click.option("--name", default="x", help_group="Identity")
    @click.option("--count", type=int, default=1)
    def cli(name, count):
        click.echo(f"{name}:{count}")

    result = CliRunner().invoke(cli, ["--name", "bob", "--count", "3"])
    assert result.exit_code == 0
    assert result.output == "bob:3\n"

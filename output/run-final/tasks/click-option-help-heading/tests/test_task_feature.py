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


def test_info_dict_unchanged_by_help_heading():
    plain = click.Option(["--a"]).to_info_dict()
    headed = click.Option(["--a"], help_heading="Net").to_info_dict()
    assert "help_heading" not in plain
    assert headed == plain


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

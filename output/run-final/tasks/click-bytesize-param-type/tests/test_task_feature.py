from __future__ import annotations

import pytest
from click.testing import CliRunner

import click


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("512", 512),
        ("0", 0),
        ("10B", 10),
        ("1KB", 1000),
        ("10MB", 10_000_000),
        ("3GB", 3 * 1000**3),
        ("2TB", 2 * 1000**4),
        ("1KiB", 1024),
        ("1MiB", 1024**2),
        ("1GiB", 1024**3),
        ("1TiB", 1024**4),
    ],
)
def test_units(text, expected):
    rv = click.ByteSize().convert(text, None, None)
    assert rv == expected
    assert type(rv) is int


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("2 gib", 2147483648),
        ("2GIB", 2147483648),
        ("2GiB", 2147483648),
        ("  5   kb  ", 5000),
        ("1mB", 1_000_000),
        ("1.5KiB", 1536),
        (".5KB", 500),
        ("0.29KB", 290),
        ("1.1KB", 1100),
        ("1.9", 1),
        ("5.", 5),
    ],
)
def test_lenient_syntax_and_fractions(text, expected):
    assert click.ByteSize().convert(text, None, None) == expected


@pytest.mark.parametrize("text", ["5XB", "abc", "-5MB", "", "MB", "1 2 MB", "1.5.2KB"])
def test_invalid_values(text):
    with pytest.raises(click.BadParameter) as exc_info:
        click.ByteSize().convert(text, None, None)

    assert exc_info.value.message == f"{text!r} is not a valid byte size."


def test_max_range():
    t = click.ByteSize(max=1024)
    assert t.convert("1KiB", None, None) == 1024
    with pytest.raises(click.BadParameter) as exc_info:
        t.convert("2KiB", None, None)
    assert exc_info.value.message == "2048 is not in the range x<=1024."


def test_min_range():
    t = click.ByteSize(min=1)
    assert t.convert("1", None, None) == 1
    with pytest.raises(click.BadParameter) as exc_info:
        t.convert("0", None, None)
    assert exc_info.value.message == "0 is not in the range x>=1."


def test_min_and_max_range():
    t = click.ByteSize(min=100, max=2000)
    assert t.convert("100", None, None) == 100
    assert t.convert("2KB", None, None) == 2000
    for bad, shown in (("99", 99), ("2001", 2001)):
        with pytest.raises(click.BadParameter) as exc_info:
            t.convert(bad, None, None)
        assert exc_info.value.message == f"{shown} is not in the range 100<=x<=2000."


def test_int_passthrough():
    t = click.ByteSize()
    assert t.convert(1024, None, None) == 1024
    assert t(2048) == 2048


def test_int_passthrough_validates_range():
    t = click.ByteSize(max=10)
    assert t.convert(10, None, None) == 10
    with pytest.raises(click.BadParameter) as exc_info:
        t.convert(11, None, None)
    assert exc_info.value.message == "11 is not in the range x<=10."


def test_to_info_dict_and_metavar():
    assert click.ByteSize(min=1, max=10).to_info_dict() == {
        "param_type": "ByteSize",
        "name": "bytes",
        "min": 1,
        "max": 10,
    }
    assert click.ByteSize().to_info_dict() == {
        "param_type": "ByteSize",
        "name": "bytes",
        "min": None,
        "max": None,
    }
    assert click.ByteSize().name == "bytes"
    assert click.ByteSize().get_metavar(None, None) == "SIZE"


def _make_cli(**kwargs):
    @click.command()
    @click.option("--limit", type=click.ByteSize(min=1), **kwargs)
    def cli(limit):
        click.echo(repr(limit))

    return cli


def test_option_end_to_end():
    result = CliRunner().invoke(_make_cli(), ["--limit", "2KB"])
    assert result.exit_code == 0
    assert result.output == "2000\n"


def test_option_error_output():
    runner = CliRunner()
    result = runner.invoke(_make_cli(), ["--limit", "0"])
    assert result.exit_code == 2
    assert "Invalid value for '--limit': 0 is not in the range x>=1." in result.output

    result = runner.invoke(_make_cli(), ["--limit", "5XB"])
    assert result.exit_code == 2
    assert "Invalid value for '--limit': '5XB' is not a valid byte size." in (
        result.output
    )


def test_option_int_default_and_help():
    runner = CliRunner()
    cli = _make_cli(default=1024)
    result = runner.invoke(cli, [])
    assert result.exit_code == 0
    assert result.output == "1024\n"

    result = runner.invoke(cli, ["--help"])
    assert "--limit SIZE" in result.output

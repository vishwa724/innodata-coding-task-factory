from __future__ import annotations

from datetime import timedelta

import pytest
from click.testing import CliRunner

import click


def _fail_message(value, **kwargs):
    with pytest.raises(click.BadParameter) as excinfo:
        click.Duration(**kwargs).convert(value, None, None)
    return str(excinfo.value.message)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("1h30m", timedelta(hours=1, minutes=30)),
        ("2d", timedelta(days=2)),
        ("90s", timedelta(seconds=90)),
        ("1w", timedelta(weeks=1)),
        ("5m", timedelta(minutes=5)),
        ("1w2d3h4m5s", timedelta(weeks=1, days=2, hours=3, minutes=4, seconds=5)),
        ("30m1h", timedelta(hours=1, minutes=30)),
        ("  10s ", timedelta(seconds=10)),
        ("0s", timedelta(0)),
    ],
)
def test_unit_strings(text, expected):
    rv = click.Duration().convert(text, None, None)
    assert isinstance(rv, timedelta)
    assert rv == expected


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("1.5h", timedelta(minutes=90)),
        ("0.5m", timedelta(seconds=30)),
        ("1.5d", timedelta(days=1, hours=12)),
        ("2.5s", timedelta(seconds=2.5)),
    ],
)
def test_decimal_quantities(text, expected):
    assert click.Duration().convert(text, None, None) == expected


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("45", timedelta(seconds=45)),
        ("0", timedelta(0)),
        ("1.5", timedelta(seconds=1.5)),
    ],
)
def test_bare_number_is_seconds(text, expected):
    assert click.Duration().convert(text, None, None) == expected


def test_timedelta_passthrough():
    td = timedelta(hours=3)
    assert click.Duration().convert(td, None, None) is td


def test_timedelta_passthrough_checks_bounds():
    msg = _fail_message(timedelta(seconds=1), min=timedelta(seconds=10))
    assert "minimum" in msg


@pytest.mark.parametrize(
    "text",
    ["", "   ", "5x", "-5s", "1h2h", "abc", "h", "1h30", "1.h", ".5h", "1h 30m", "1H"],
)
def test_invalid_strings(text):
    msg = _fail_message(text)
    assert msg == f"{text!r} is not a valid duration."


@pytest.mark.parametrize("value", [5, 1.5, b"5s", ["5s"]])
def test_invalid_types(value):
    assert "is not a valid duration" in _fail_message(value)


def test_overflow_is_invalid():
    assert "is not a valid duration" in _fail_message("9" * 30 + "w")


def test_min_bound():
    bound = timedelta(seconds=10)
    msg = _fail_message("5s", min=bound)
    assert "minimum" in msg
    assert "maximum" not in msg
    assert "is not a valid duration" not in msg

    conv = click.Duration(min=bound)
    assert conv.convert("10s", None, None) == bound
    assert conv.convert("11s", None, None) == timedelta(seconds=11)


def test_max_bound():
    bound = timedelta(hours=1)
    msg = _fail_message("61m", max=bound)
    assert "maximum" in msg
    assert "minimum" not in msg
    assert "is not a valid duration" not in msg

    conv = click.Duration(max=bound)
    assert conv.convert("1h", None, None) == bound
    assert conv.convert("59m", None, None) == timedelta(minutes=59)


def test_min_and_max_together():
    conv = click.Duration(min=timedelta(seconds=10), max=timedelta(minutes=1))
    assert conv.min == timedelta(seconds=10)
    assert conv.max == timedelta(minutes=1)
    assert conv.convert("30s", None, None) == timedelta(seconds=30)
    assert "minimum" in _fail_message("9s", min=conv.min, max=conv.max)
    assert "maximum" in _fail_message("61s", min=conv.min, max=conv.max)


def test_defaults_have_no_bounds():
    conv = click.Duration()
    assert conv.min is None
    assert conv.max is None
    assert conv.convert("52w", None, None) == timedelta(weeks=52)


def test_name_and_metavar():
    conv = click.Duration()
    assert conv.name == "duration"
    assert conv.get_metavar(click.Option(["--x"]), click.Context(click.Command("c"))) == (
        "DURATION"
    )


def test_option_receives_timedelta():
    @click.command()
    @click.option("--timeout", type=click.Duration())
    def cli(timeout):
        click.echo(repr(timeout))

    result = CliRunner().invoke(cli, ["--timeout", "1h30m"])
    assert result.exit_code == 0
    assert result.output == repr(timedelta(hours=1, minutes=30)) + "\n"


def test_option_default_timedelta():
    @click.command()
    @click.option("--timeout", type=click.Duration(), default=timedelta(minutes=2))
    def cli(timeout):
        click.echo(repr(timeout))

    result = CliRunner().invoke(cli, [])
    assert result.exit_code == 0
    assert result.output == repr(timedelta(minutes=2)) + "\n"


def test_option_invalid_value_usage_error():
    @click.command()
    @click.option("--timeout", type=click.Duration())
    def cli(timeout):
        click.echo("ran")

    result = CliRunner().invoke(cli, ["--timeout", "5x"])
    assert result.exit_code == 2
    assert "Invalid value for '--timeout': '5x' is not a valid duration." in (
        result.output
    )
    assert "ran" not in result.output


def test_option_bound_usage_error():
    @click.command()
    @click.option("--timeout", type=click.Duration(min=timedelta(seconds=10)))
    def cli(timeout):
        click.echo("ran")

    result = CliRunner().invoke(cli, ["--timeout", "5s"])
    assert result.exit_code == 2
    assert "Invalid value for '--timeout'" in result.output
    assert "minimum" in result.output

    result = CliRunner().invoke(cli, ["--timeout", "10s"])
    assert result.exit_code == 0
    assert "ran" in result.output


def test_help_shows_metavar():
    @click.command()
    @click.option("--timeout", type=click.Duration())
    def cli(timeout):
        pass

    result = CliRunner().invoke(cli, ["--help"])
    assert "--timeout DURATION" in result.output

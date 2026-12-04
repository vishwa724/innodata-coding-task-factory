from __future__ import annotations

from datetime import timedelta

import pytest

import click
from click.testing import CliRunner


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("1h30m", timedelta(hours=1, minutes=30)),
        ("90s", timedelta(seconds=90)),
        ("2w3d", timedelta(weeks=2, days=3)),
        ("30m1h", timedelta(hours=1, minutes=30)),
        ("1w1d1h1m1s", timedelta(weeks=1, days=1, hours=1, minutes=1, seconds=1)),
        ("0s", timedelta(0)),
        ("1h 30m", timedelta(hours=1, minutes=30)),
    ],
)
def test_duration_parses(text, expected):
    rv = click.Duration().convert(text, None, None)
    assert isinstance(rv, timedelta)
    assert rv == expected


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        (" 2H 15M ", timedelta(hours=2, minutes=15)),
        ("1D", timedelta(days=1)),
        ("\t45S\n", timedelta(seconds=45)),
        ("1W2d", timedelta(weeks=1, days=2)),
    ],
)
def test_duration_case_and_whitespace(text, expected):
    assert click.Duration().convert(text, None, None) == expected


@pytest.mark.parametrize(
    "text",
    ["5", "5x", "", "   ", "1h2h", "-5s", "1.5h", "abc", "h", "1 h", "1h30"],
)
def test_duration_invalid_strings(text):
    with pytest.raises(click.BadParameter) as exc_info:
        click.Duration().convert(text, None, None)
    assert exc_info.value.message == f"{text!r} is not a valid duration."


def test_duration_invalid_message_uses_original_value():
    with pytest.raises(click.BadParameter) as exc_info:
        click.Duration().convert(" 5x ", None, None)
    assert exc_info.value.message == "' 5x ' is not a valid duration."


def test_duration_non_string_and_overflow():
    with pytest.raises(click.BadParameter, match="is not a valid duration"):
        click.Duration().convert(5, None, None)
    with pytest.raises(click.BadParameter, match="is not a valid duration"):
        click.Duration().convert("9" * 30 + "w", None, None)


def test_duration_timedelta_passthrough():
    td = timedelta(minutes=7)
    assert click.Duration().convert(td, None, None) is td
    # Calling the type directly behaves the same, and None stays None.
    assert click.Duration()(td) is td
    assert click.Duration()(None) is None


def test_duration_bounds_reject():
    ty = click.Duration(min=timedelta(seconds=5), max=timedelta(hours=1))

    with pytest.raises(click.BadParameter) as exc_info:
        ty.convert("3s", None, None)
    assert exc_info.value.message == (
        "0:00:03 is not in the range 0:00:05<=x<=1:00:00."
    )

    with pytest.raises(click.BadParameter) as exc_info:
        ty.convert("2h", None, None)
    assert exc_info.value.message == (
        "2:00:00 is not in the range 0:00:05<=x<=1:00:00."
    )


def test_duration_bounds_inclusive():
    ty = click.Duration(min=timedelta(seconds=5), max=timedelta(hours=1))
    assert ty.convert("5s", None, None) == timedelta(seconds=5)
    assert ty.convert("1h", None, None) == timedelta(hours=1)
    assert ty.convert("60m", None, None) == timedelta(hours=1)


def test_duration_one_sided_bounds():
    only_min = click.Duration(min=timedelta(minutes=1))
    with pytest.raises(click.BadParameter) as exc_info:
        only_min.convert("10s", None, None)
    assert exc_info.value.message == "0:00:10 is not in the range x>=0:01:00."
    assert only_min.convert("1d", None, None) == timedelta(days=1)

    only_max = click.Duration(max=timedelta(minutes=1))
    with pytest.raises(click.BadParameter) as exc_info:
        only_max.convert("2m", None, None)
    assert exc_info.value.message == "0:02:00 is not in the range x<=0:01:00."
    assert only_max.convert("0s", None, None) == timedelta(0)


def test_duration_bounds_apply_to_timedelta_instances():
    ty = click.Duration(max=timedelta(minutes=1))
    ok = timedelta(seconds=30)
    assert ty.convert(ok, None, None) is ok
    with pytest.raises(click.BadParameter, match="is not in the range"):
        ty.convert(timedelta(hours=1), None, None)


def test_duration_metavar_and_attributes():
    ty = click.Duration()
    assert ty.get_metavar(None, None) == "DURATION"
    assert ty.name == "duration"
    assert ty.min is None
    assert ty.max is None


def test_duration_info_dict():
    assert click.Duration().to_info_dict() == {
        "param_type": "Duration",
        "name": "duration",
        "min": None,
        "max": None,
    }

    info = click.Duration(
        min=timedelta(seconds=5), max=timedelta(hours=1)
    ).to_info_dict()
    assert info == {
        "param_type": "Duration",
        "name": "duration",
        "min": 5.0,
        "max": 3600.0,
    }

    only_max = click.Duration(max=timedelta(minutes=2)).to_info_dict()
    assert only_max["min"] is None
    assert only_max["max"] == 120.0


def test_duration_option_success():
    runner = CliRunner()

    @click.command()
    @click.option("--timeout", type=click.Duration())
    def cli(timeout):
        click.echo(f"{type(timeout).__name__}:{timeout.total_seconds()}")

    result = runner.invoke(cli, ["--timeout", "1h30m"])
    assert result.exit_code == 0
    assert result.output == "timedelta:5400.0\n"


def test_duration_option_invalid():
    runner = CliRunner()

    @click.command()
    @click.option("--timeout", type=click.Duration())
    def cli(timeout):
        click.echo("ran")

    result = runner.invoke(cli, ["--timeout", "5x"])
    assert result.exit_code == 2
    assert "ran" not in result.output
    assert "Invalid value for '--timeout': '5x' is not a valid duration." in (
        result.output
    )


def test_duration_option_out_of_range_and_help():
    runner = CliRunner()

    @click.command()
    @click.option(
        "--timeout",
        type=click.Duration(min=timedelta(seconds=5), max=timedelta(hours=1)),
    )
    def cli(timeout):
        click.echo(str(timeout))

    result = runner.invoke(cli, ["--timeout", "2h"])
    assert result.exit_code == 2
    assert "Invalid value for '--timeout'" in result.output
    assert "is not in the range 0:00:05<=x<=1:00:00" in result.output

    result = runner.invoke(cli, ["--timeout", "5s"])
    assert result.exit_code == 0
    assert result.output == "0:00:05\n"

    result = runner.invoke(cli, ["--help"])
    assert "--timeout DURATION" in result.output

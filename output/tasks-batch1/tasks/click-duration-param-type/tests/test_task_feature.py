from __future__ import annotations

from datetime import timedelta

import pytest

import click
from click.testing import CliRunner


def convert(value, ty=None):
    ty = ty if ty is not None else click.Duration()
    return ty.convert(value, None, None)


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("1h30m", timedelta(hours=1, minutes=30)),
        ("2d4h10m", timedelta(days=2, hours=4, minutes=10)),
        ("10m1h", timedelta(hours=1, minutes=10)),
        ("1w", timedelta(weeks=1)),
        ("1w2d3h4m5s", timedelta(weeks=1, days=2, hours=3, minutes=4, seconds=5)),
        ("45s", timedelta(seconds=45)),
    ],
)
def test_units(value, expected):
    assert convert(value) == expected


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("90", timedelta(seconds=90)),
        ("1.5", timedelta(seconds=1.5)),
        ("0", timedelta(0)),
        ("1.5h", timedelta(hours=1.5)),
        ("0.5m", timedelta(seconds=30)),
        ("1.5d2.5h", timedelta(days=1.5, hours=2.5)),
    ],
)
def test_bare_numbers_and_fractions(value, expected):
    assert convert(value) == expected


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("1H 30M", timedelta(hours=1, minutes=30)),
        ("  2 d  4 h ", timedelta(days=2, hours=4)),
        ("1D", timedelta(days=1)),
        ("\t5S\n", timedelta(seconds=5)),
    ],
)
def test_case_and_whitespace(value, expected):
    assert convert(value) == expected


@pytest.mark.parametrize(
    "value",
    ["", "   ", "5x", "1h2h", "-5", "-5s", "1h30", "abc", "h", "1.h", "1h-5m", "1,5s"],
)
def test_invalid_values(value):
    with pytest.raises(click.BadParameter) as excinfo:
        convert(value)

    assert excinfo.value.message == f"{value!r} is not a valid duration."


def test_non_string_value_is_invalid():
    with pytest.raises(click.BadParameter) as excinfo:
        convert(object.__name__.__class__)

    assert "is not a valid duration." in excinfo.value.message


def test_timedelta_passthrough():
    td = timedelta(minutes=5)
    assert convert(td) is td


def test_timedelta_default_in_option():
    @click.command()
    @click.option("--timeout", type=click.DURATION, default=timedelta(minutes=5))
    def cli(timeout):
        return timeout

    result = CliRunner().invoke(cli, [], standalone_mode=False)
    assert result.exception is None
    assert result.return_value == timedelta(minutes=5)


def test_bounds_accept_edges_and_inside():
    ty = click.Duration(min=timedelta(seconds=1), max=timedelta(days=1))
    assert convert("1s", ty) == timedelta(seconds=1)
    assert convert("1d", ty) == timedelta(days=1)
    assert convert("24h", ty) == timedelta(days=1)
    assert convert("1h", ty) == timedelta(hours=1)


def test_bounds_below_minimum():
    ty = click.Duration(min=timedelta(seconds=1), max=timedelta(days=1))

    with pytest.raises(click.BadParameter) as excinfo:
        convert("0.5s", ty)

    assert (
        excinfo.value.message
        == "0:00:00.500000 is shorter than the minimum of 0:00:01."
    )


def test_bounds_above_maximum():
    ty = click.Duration(min=timedelta(seconds=1), max=timedelta(days=1))

    with pytest.raises(click.BadParameter) as excinfo:
        convert("1d1s", ty)

    message = excinfo.value.message
    assert "longer than the maximum" in message
    assert "1 day, 0:00:00" in message


def test_bounds_apply_to_timedelta_instances():
    ty = click.Duration(max=timedelta(minutes=1))
    assert convert(timedelta(minutes=1), ty) == timedelta(minutes=1)

    with pytest.raises(click.BadParameter, match="longer than the maximum"):
        convert(timedelta(minutes=2), ty)


def test_only_one_bound():
    ty = click.Duration(min=timedelta(seconds=10))
    assert convert("1d", ty) == timedelta(days=1)

    with pytest.raises(click.BadParameter, match="shorter than the minimum"):
        convert("5s", ty)


def test_metavar_and_name():
    ty = click.Duration()
    assert ty.get_metavar() == "DURATION"
    assert ty.name == "duration"
    assert click.DURATION.name == "duration"
    assert isinstance(click.DURATION, click.Duration)


def test_to_info_dict():
    assert click.Duration().to_info_dict() == {
        "param_type": "Duration",
        "name": "duration",
        "min": None,
        "max": None,
    }
    ty = click.Duration(min=timedelta(seconds=1), max=timedelta(days=1))
    assert ty.to_info_dict() == {
        "param_type": "Duration",
        "name": "duration",
        "min": 1.0,
        "max": 86400.0,
    }


def test_option_default_string_converted():
    @click.command()
    @click.option("--timeout", type=click.DURATION, default="30s")
    def cli(timeout):
        return timeout

    runner = CliRunner()
    result = runner.invoke(cli, [], standalone_mode=False)
    assert result.exception is None
    assert result.return_value == timedelta(seconds=30)

    result = runner.invoke(cli, ["--timeout", "1h30m"], standalone_mode=False)
    assert result.return_value == timedelta(hours=1, minutes=30)


def test_option_error_output_and_help():
    @click.command()
    @click.option("--timeout", type=click.DURATION, default="30s")
    def cli(timeout):
        pass

    runner = CliRunner()
    result = runner.invoke(cli, ["--timeout", "5x"])
    assert result.exit_code == 2
    assert (
        "Invalid value for '--timeout': '5x' is not a valid duration." in result.output
    )

    result = runner.invoke(cli, ["--timeout=-5"])
    assert result.exit_code == 2
    assert "'-5' is not a valid duration." in result.output

    result = runner.invoke(cli, ["--help"])
    assert "--timeout DURATION" in result.output

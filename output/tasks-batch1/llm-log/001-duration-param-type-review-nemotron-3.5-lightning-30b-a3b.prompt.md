You review a coding task before it is published. The agent will only see the instruction.
Check whether the hidden tests are fair: every assertion must follow from the instruction
(exact names, messages, values and types must be stated there), and the instruction must not
promise behaviour that no test checks in an important way.

<instruction>
## Add a `Duration` parameter type that converts strings like `1h30m` to `timedelta`

Many CLIs take timeouts and intervals and each ends up hand-writing the same parsing code. Click should ship a parameter type that turns human-friendly duration strings into `datetime.timedelta` objects, with optional bounds.

### New public API

Add a `click.types.Duration` class and a module-level constant `click.types.DURATION = Duration()`. Export both from the top-level package as `click.Duration` and `click.DURATION`. `Duration` is a `ParamType` that converts to `datetime.timedelta`.

Signature: `Duration(min: timedelta | None = None, max: timedelta | None = None)`. Both arguments are keyword-capable, and both default to `None` (unbounded). The class attribute `name` is `"duration"`.

### Required behaviours

1. **Unit syntax.** `Duration().convert("1h30m", None, None)` returns `timedelta(hours=1, minutes=30)`. The supported unit suffixes are `w` (weeks), `d` (days), `h` (hours), `m` (minutes) and `s` (seconds). Components can be combined in any order, but each unit may appear at most once. For example, `"2d4h10m"` gives `timedelta(days=2, hours=4, minutes=10)` and `"10m1h"` gives `timedelta(hours=1, minutes=10)`.

2. **Bare numbers and fractions.** A bare non-negative number such as `"90"` or `"1.5"` is interpreted as seconds. It returns `timedelta(seconds=90)` and `timedelta(seconds=1.5)` respectively. Fractional values with units are supported, so `"1.5h"` gives `timedelta(hours=1.5)`. A number is one or more ASCII digits, optionally followed by `.` and one or more digits.

3. **Case and whitespace.** Unit matching is case-insensitive. Leading and trailing whitespace, whitespace between components, and whitespace between a number and its unit are all tolerated. `"1H 30M"` equals `"1h30m"`, and `"  2 d  4 h "` equals `"2d4h"`.

4. **Invalid input.** The following fail by raising `click.BadParameter`:
   - an empty string (or one containing only whitespace);
   - an unknown unit, such as `"5x"`;
   - a repeated unit, such as `"1h2h"`;
   - a negative value, such as `"-5"` or `"-5s"`;
   - a bare number mixed with units, such as `"1h30"`;
   - any other string that doesn't match the grammar above, or any value that is neither a `str` nor a `timedelta`.

   The exception's `message` must be exactly `"{value!r} is not a valid duration."`, where `value` is the original, unmodified input. For example, `'5x' is not a valid duration.`. When used on a command line option, the usual output is therefore `Error: Invalid value for '--timeout': '5x' is not a valid duration.`.

5. **Python-side values.** A `timedelta` instance passed as the value is returned unchanged (the very same object when no bounds are violated), so defaults like `default=timedelta(minutes=5)` work. Bounds (see 6) also apply to `timedelta` instances.

6. **Bounds.** With `Duration(min=timedelta(seconds=1), max=timedelta(days=1))`, values outside the range are rejected by raising `click.BadParameter`. Values exactly equal to a bound are accepted. Bounds apply to the converted `timedelta`. The `message` formats are exactly:
   - below the minimum: `"{value} is shorter than the minimum of {min}."`
   - above the maximum: `"{value} is longer than the maximum of {max}."`

   Here `{value}`, `{min}` and `{max}` are the `str()` of the converted value and of the bound `timedelta`. For example, `Duration(min=timedelta(seconds=1)).convert("0.5s", None, None)` fails with `0:00:00.500000 is shorter than the minimum of 0:00:01.`.

7. **Metadata.** `Duration().get_metavar()` returns `"DURATION"`. It must be callable with no arguments, and also with the usual `param` and `ctx` arguments, passed positionally or by keyword. `to_info_dict()` returns the standard keys (`param_type` is `"Duration"`, `name` is `"duration"`) plus `min` and `max`. These are the bounds as total seconds (floats, via `timedelta.total_seconds()`), or `None` when unset. For example, `Duration(min=timedelta(seconds=1), max=timedelta(days=1)).to_info_dict()` equals `{"param_type": "Duration", "name": "duration", "min": 1.0, "max": 86400.0}`. In help output, an option using this type shows the metavar `DURATION` (e.g. `--timeout DURATION`).

8. **Option integration.** With `@click.option("--timeout", type=click.DURATION, default="30s")`, the string default is converted, so the callback receives `timedelta(seconds=30)`. A value passed on the command line (`--timeout 1h30m`) is converted the same way.

### Constraints

- Do not change the behaviour of any existing parameter type or of `convert_type`.
- Follow the project's existing style, with type hints and docstrings. Only add code under `src/click/`.
</instruction>

<tests>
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

</tests>

Reply with JSON only:
{"fair": true or false,
  "unspecified_assertions": ["test name: what it asserts that the instruction does not state"],
  "notes": "one or two sentences"}

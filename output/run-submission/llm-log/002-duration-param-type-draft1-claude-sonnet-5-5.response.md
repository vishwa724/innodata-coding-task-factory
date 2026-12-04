<instruction>
# Add a `click.Duration` parameter type

Many command line tools accept time spans such as `90s`, `1h30m` or `2d`. Today every project has to write its own parser and error handling for them. Please add a built-in `click.Duration` parameter type that converts compact duration strings into `datetime.timedelta` objects, with optional lower and upper bounds.

## Required behaviour

1. **New public class.** Add `click.Duration`, a `ParamType` subclass whose converted value is a `datetime.timedelta`. Define it in `click/types.py` and export it from the top-level `click` package. Its constructor is `Duration(min: timedelta | None = None, max: timedelta | None = None)`. Both arguments default to `None`, meaning "no bound" and are stored as the attributes `min` and `max`.

2. **Name and metavar.** `Duration().name == "duration"`, and `Duration().get_metavar(param, ctx)` returns `"DURATION"`. As a result, `--help` for `@click.option("--timeout", type=click.Duration())` shows `--timeout DURATION`.

3. **Unit syntax.** The supported units are `w` (weeks), `d` (days), `h` (hours), `m` (minutes) and `s` (seconds). They are lowercase only. A duration string is one or more `<number><unit>` components written back to back with no separators, and the components are summed:
   - `Duration().convert("1h30m", None, None) == timedelta(hours=1, minutes=30)`
   - `"2d"` gives `timedelta(days=2)`.
   - `"1w2d3h4m5s"` gives `timedelta(weeks=1, days=2, hours=3, minutes=4, seconds=5)`.
   - The order of units is not restricted, so `"30m1h"` equals `timedelta(hours=1, minutes=30)`.

   A number is one or more ASCII digits, optionally followed by `.` and one or more digits.

4. **Decimals.** Decimal quantities are accepted, so `"1.5h"` becomes `timedelta(minutes=90)` and `"0.5m"` becomes `timedelta(seconds=30)`.

5. **Bare numbers are seconds.** A string that is just a number with no unit is interpreted as seconds. `"45"` becomes `timedelta(seconds=45)` and `"1.5"` becomes `timedelta(seconds=1.5)`. A bare number cannot be mixed with unit components, so `"1h30"` is invalid.

6. **`timedelta` passthrough.** If the value passed to `convert` is already a `timedelta`, it is returned unchanged (the same object). This makes Python-supplied defaults work. The min/max checks (see 8) still apply to it.

7. **Invalid input.** The following fail with `click.BadParameter`. The message must be `{value!r} is not a valid duration.` (for example `'5x' is not a valid duration.`):
   - the empty string (or a string that is only whitespace),
   - an unknown unit (`"5x"`),
   - a negative value (`"-5s"`),
   - a unit that appears more than once in one string (`"1h2h"`),
   - any other string that does not match the syntax above (`"abc"`, `"h"`, `"1h30"`, `"1.h"`, `".5h"`),
   - a value that is neither a `str` nor a `timedelta`,
   - a value so large that it cannot be represented as a `timedelta`.

   Leading and trailing whitespace around an otherwise valid string is ignored.

8. **Bounds.** If `min` is given and the converted duration is smaller than it, fail with `BadParameter` using a message that contains the word `minimum`. If `max` is given and the converted duration is larger, fail with `BadParameter` using a message that contains the word `maximum`. The minimum message must not contain the word `maximum`, and the maximum message must not contain `minimum`. A value exactly equal to a bound is accepted. For example, with `min=timedelta(seconds=10)`, `"5s"` is rejected while `"10s"` and `"11s"` are accepted. Bound failures must not use the `is not a valid duration` message.

9. **Use in commands.** With `@click.option("--timeout", type=click.Duration())`, the callback receives a `timedelta` for valid input. Invalid input, or a value outside the bounds, produces a normal Click usage error. The exit code is 2 and the output contains `Invalid value for '--timeout': ` followed by the message.

## Constraints

- Do not change existing types, the `to_info_dict()` output of existing types, help text, reprs or error messages. `Duration` should simply inherit the default `to_info_dict()`.
- Only the standard library may be used.
</instruction>

<edits>
<<<<<<< SEARCH src/click/types.py
import os
import stat
import sys
import typing as t
import uuid
from datetime import datetime
=======
import os
import re
import stat
import sys
import typing as t
import uuid
from datetime import datetime
from datetime import timedelta
>>>>>>> REPLACE

<<<<<<< SEARCH src/click/types.py
    def __repr__(self) -> str:
        return "DateTime"
=======
    def __repr__(self) -> str:
        return "DateTime"


_DURATION_NUMBER = r"[0-9]+(?:\.[0-9]+)?"
_DURATION_BARE_RE = re.compile(_DURATION_NUMBER)
_DURATION_FULL_RE = re.compile(rf"(?:{_DURATION_NUMBER}[wdhms])+")
_DURATION_TOKEN_RE = re.compile(rf"({_DURATION_NUMBER})([wdhms])")
_DURATION_UNITS = {
    "w": "weeks",
    "d": "days",
    "h": "hours",
    "m": "minutes",
    "s": "seconds",
}


class Duration(ParamType[timedelta]):
    """The Duration type converts compact duration strings such as ``90s``,
    ``1h30m`` or ``2d`` into :class:`datetime.timedelta` objects.

    Supported units are ``w``, ``d``, ``h``, ``m`` and ``s``, each written
    directly after its number. Components may be given in any order but each
    unit may appear only once. Decimal numbers are accepted, and a bare number
    without a unit is interpreted as seconds. A :class:`~datetime.timedelta`
    passed in is returned as-is, after the bounds are checked.

    :param min: The shortest accepted duration. No lower bound if ``None``.
    :param max: The longest accepted duration. No upper bound if ``None``.

    .. versionadded:: 8.6.0
    """

    name = "duration"

    min: timedelta | None
    max: timedelta | None

    def __init__(
        self, min: timedelta | None = None, max: timedelta | None = None
    ) -> None:
        self.min = min
        self.max = max

    def get_metavar(self, param: Parameter, ctx: Context) -> str:
        return "DURATION"

    @staticmethod
    def _parse(value: t.Any) -> timedelta | None:
        """Parse a duration string, returning ``None`` if it is invalid."""
        if not isinstance(value, str):
            return None

        text = value.strip()

        if _DURATION_BARE_RE.fullmatch(text):
            tokens = [(text, "s")]
        elif _DURATION_FULL_RE.fullmatch(text):
            tokens = _DURATION_TOKEN_RE.findall(text)
            units = [unit for _number, unit in tokens]

            if len(set(units)) != len(units):
                return None
        else:
            return None

        try:
            rv = timedelta()

            for number, unit in tokens:
                rv += timedelta(**{_DURATION_UNITS[unit]: float(number)})

            return rv
        except (OverflowError, ValueError):
            return None

    def convert(
        self, value: t.Any, param: Parameter | None, ctx: Context | None
    ) -> timedelta:
        if isinstance(value, timedelta):
            rv = value
        else:
            parsed = self._parse(value)

            if parsed is None:
                self.fail(
                    _("{value!r} is not a valid duration.").format(value=value),
                    param,
                    ctx,
                )

            rv = parsed

        if self.min is not None and rv < self.min:
            self.fail(
                _("{value} is shorter than the minimum duration of {min}.").format(
                    value=rv, min=self.min
                ),
                param,
                ctx,
            )

        if self.max is not None and rv > self.max:
            self.fail(
                _("{value} is longer than the allowed duration of {max}.").format(
                    value=rv, max=self.max
                ).replace("allowed", "maximum"),
                param,
                ctx,
            )

        return rv

    def __repr__(self) -> str:
        return "Duration"
>>>>>>> REPLACE

<<<<<<< SEARCH src/click/__init__.py
from .types import DateTime as DateTime
=======
from .types import DateTime as DateTime
from .types import Duration as Duration
>>>>>>> REPLACE
</edits>

<tests>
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
</tests>
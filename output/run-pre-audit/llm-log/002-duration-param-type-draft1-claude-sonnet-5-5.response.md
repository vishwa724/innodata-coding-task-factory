<instruction>
## Add a `click.Duration` parameter type

CLIs often need timeouts and intervals such as `90s`, `1h30m` or `2w3d`, and today every project has to hand-write the parsing. Add a new parameter type, `click.Duration`, that converts compact duration strings into `datetime.timedelta` objects. It can optionally enforce minimum and maximum durations.

### Required behaviour

1. **API.** Add a class `Duration` to `click.types` and export it as `click.Duration`. Its constructor is `Duration(min: timedelta | None = None, max: timedelta | None = None)`. Both arguments default to `None`, meaning unbounded in that direction. The instance exposes them as the attributes `min` and `max`. The type's `name` is `"duration"`.

2. **Parsing.** `Duration().convert(value, None, None)` must work with `param` and `ctx` set to `None`.
   - A string is a sequence of one or more components. Each component is a non-negative integer written with ASCII digits `0-9`, immediately followed by a single unit letter.
   - The units are `w` (weeks), `d` (days), `h` (hours), `m` (minutes) and `s` (seconds).
   - Components may appear in any order, and the result is the sum of all components. Examples:
     - `'1h30m'` → `timedelta(hours=1, minutes=30)`
     - `'90s'` → `timedelta(seconds=90)`
     - `'2w3d'` → `timedelta(weeks=2, days=3)`
     - `'30m1h'` → `timedelta(hours=1, minutes=30)`
   - Each unit may appear at most once. `'1h2h'` is invalid.
   - Whitespace may separate components, and it is stripped at both ends of the whole string. For example `'1h 30m'` is valid.
   - There is no whitespace between a number and its unit.
   - Unit letters are case-insensitive. For example `' 2H 15M '` → `timedelta(hours=2, minutes=15)`.

3. **Invalid strings.** Each of the following fails with `click.BadParameter`:
   - a bare number with no unit (`'5'`)
   - an unknown unit (`'5x'`)
   - an empty or whitespace-only string
   - a repeated unit (`'1h2h'`)
   - a negative number (`'-5s'`)
   - a fractional number (`'1.5h'`)
   - any other malformed text (`'abc'`)
   - any value that is neither a `str` nor a `timedelta`, such as an `int`
   - a value so large that it overflows `timedelta`

   The error message is exactly `{value!r} is not a valid duration.`, where `value` is the original, unstripped input. For example `'5x' is not a valid duration.`. When used through a command, the usual usage-error wrapping applies.

4. **Pass-through.** If the value is already a `timedelta`, `convert` returns that same object unchanged. If bounds are configured, they are still checked against it (see item 5).

5. **Bounds.** After parsing, the duration is compared with `min` and `max`. Both bounds are inclusive. If the duration is below `min` or above `max`, fail with `click.BadParameter`. The message is `{value} is not in the range {range}.`, where `value` is `str()` of the parsed `timedelta` and `range` is built from `str()` of the bounds:
   - both bounds set: `{min}<=x<={max}`
   - only `min` set: `x>={min}`
   - only `max` set: `x<={max}`

   Example: with `Duration(min=timedelta(seconds=5), max=timedelta(hours=1))`, converting `'3s'` fails with `0:00:03 is not in the range 0:00:05<=x<=1:00:00.`. Converting `'2h'` fails with `2:00:00 is not in the range 0:00:05<=x<=1:00:00.`. Converting `'5s'` and `'1h'` succeeds.

6. **Metadata.**
   - `get_metavar(param, ctx)` returns the string `DURATION`. It is therefore shown in help as `--timeout DURATION`.
   - `to_info_dict()` returns the usual keys with `param_type` equal to `"Duration"` and `name` equal to `"duration"`. It additionally contains `min` and `max`. Each is the bound's `total_seconds()`, or `None` when that bound is unset.

7. **Command-line use.** With `@click.option('--timeout', type=click.Duration())`, the callback receives a `timedelta`. An invalid value makes the command exit with code 2 and print a usage error of the form `Invalid value for '--timeout': '5x' is not a valid duration.`.

### Constraints

- Do not change the behaviour, help output, reprs, error messages or `to_info_dict()` results of any existing type.
- Add type hints and a docstring in the project's style.
</instruction>

<edits>
<<<<<<< SEARCH src/click/types.py
import enum
import os
import stat
=======
import enum
import os
import re
import stat
>>>>>>> REPLACE
<<<<<<< SEARCH src/click/types.py
from datetime import datetime
from gettext import gettext as _
=======
from datetime import datetime
from datetime import timedelta
from gettext import gettext as _
>>>>>>> REPLACE
<<<<<<< SEARCH src/click/types.py
    def __repr__(self) -> str:
        return "DateTime"
=======
    def __repr__(self) -> str:
        return "DateTime"


class DurationInfoDict(ParamTypeInfoDict):
    min: float | None
    max: float | None


_DURATION_RE = re.compile(r"(?:[0-9]+[wdhms]\s*)+")
_DURATION_COMPONENT_RE = re.compile(r"([0-9]+)([wdhms])")
_DURATION_UNITS = {
    "w": "weeks",
    "d": "days",
    "h": "hours",
    "m": "minutes",
    "s": "seconds",
}


class Duration(ParamType[timedelta]):
    """The Duration type converts compact duration strings such as
    ``90s``, ``1h30m`` or ``2w3d`` into :class:`datetime.timedelta`
    objects.

    Supported units are ``w``, ``d``, ``h``, ``m`` and ``s``. They are
    case-insensitive, may appear in any order and each at most once.
    Surrounding whitespace is stripped.

    :param min: The shortest accepted duration, inclusive. ``None``
        means unbounded.
    :param max: The longest accepted duration, inclusive. ``None``
        means unbounded.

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

    def to_info_dict(self) -> DurationInfoDict:
        return {
            "min": self.min.total_seconds() if self.min is not None else None,
            "max": self.max.total_seconds() if self.max is not None else None,
            **super().to_info_dict(),
        }

    def get_metavar(self, param: Parameter, ctx: Context) -> str:
        return "DURATION"

    @staticmethod
    def _parse(value: t.Any) -> timedelta | None:
        if not isinstance(value, str):
            return None

        text = value.strip().lower()

        if _DURATION_RE.fullmatch(text) is None:
            return None

        parts: dict[str, int] = {}

        for number, unit in _DURATION_COMPONENT_RE.findall(text):
            key = _DURATION_UNITS[unit]

            if key in parts:
                return None

            parts[key] = int(number)

        try:
            return timedelta(**parts)
        except OverflowError:
            return None

    def _describe_range(self) -> str:
        if self.min is None:
            return f"x<={self.max}"

        if self.max is None:
            return f"x>={self.min}"

        return f"{self.min}<=x<={self.max}"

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

        if (self.min is not None and rv < self.min) or (
            self.max is not None and rv > self.max
        ):
            self.fail(
                _("{value} is not in the range {range}.").format(
                    value=rv, range=self._describe_range()
                ),
                param,
                ctx,
            )

        return rv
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
</tests>
<instruction>
## Add a `click.ByteSize` parameter type for human-readable data sizes

Options such as `--max-upload 25MB` currently need a custom callback to turn a human-readable size into a number of bytes. Please add a `ByteSize` parameter type to Click that does this conversion and optionally bounds the result.

### API

Add `class ByteSize(ParamType)` to `src/click/types.py` and export it as `click.ByteSize` from `src/click/__init__.py`, using the same `from .types import ByteSize as ByteSize` style as the other types.

```python
click.ByteSize(min: int | None = None, max: int | None = None)
```

- `min` and `max` are inclusive bounds in bytes. `None` means unbounded in that direction.
- Both are stored as the attributes `self.min` and `self.max`.
- The class attribute `name` is `"bytes"`.

### Required behaviours

1. **Plain numbers.** A string with a number and no unit is a number of bytes, so `ByteSize().convert("512", None, None)` returns `512`. The result is always an `int`. A fractional number with no unit is truncated towards zero, so `"1.9"` gives `1`, and a number with a trailing dot such as `"5."` gives `5`.

2. **Units.** The recognised units are:
   - Decimal units, powers of 1000: `B` (1), `KB` (1000), `MB` (1000**2), `GB` (1000**3), `TB` (1000**4).
   - Binary units, powers of 1024: `KiB` (1024), `MiB` (1024**2), `GiB` (1024**3), `TiB` (1024**4).

   For example `"10MB"` gives `10_000_000` and `"1KiB"` gives `1024`.

3. **Lenient syntax.**
   - Unit matching is case-insensitive, so `"2 gib"`, `"2GIB"` and `"2GiB"` all give `2147483648`.
   - Whitespace is allowed between the number and the unit, and around the whole value.
   - The value consists of exactly one number optionally followed by exactly one unit. A number is one of: digits (`"5"`), digits with a dot and optional further digits (`"1.5"`, `"5."`), or a dot followed by digits (`".5"`).
   - The final byte count is truncated towards zero to an `int`, so `"1.5KiB"` gives `1536` and `".5KB"` gives `500`.
   - Fractional values must be computed exactly. `"0.29KB"` gives `290`, and `"1.1KB"` gives `1100`, with no floating point error.

4. **Invalid input.** The following fail by calling `self.fail`, which raises `click.BadParameter`, with the message `"{value!r} is not a valid byte size."`. Here `value` is the original input string, so for `5XB` the message is `'5XB' is not a valid byte size.`.
   - An unknown unit, such as `"5XB"`.
   - A non-numeric prefix, such as `"abc"`.
   - A negative number, such as `"-5MB"`.
   - An empty string or a string with no number, such as `"MB"`.
   - Anything that is not exactly one number optionally followed by one unit, such as two numbers (`"1 2 MB"`) or a number with two dots (`"1.5.2KB"`).

5. **Range validation.** After conversion the byte count is checked against `min` and `max` (inclusive). A value outside the range fails with `click.BadParameter` and the message `"{bytes} is not in the range {range}."`. `{bytes}` is the converted integer, and `{range}` is formatted as follows:
   - both bounds given: `"{min}<=x<={max}"`
   - only `max` given: `"x<={max}"`
   - only `min` given: `"x>={min}"`

   For example `ByteSize(max=1024)` rejects `"2KiB"` with the message `2048 is not in the range x<=1024.`. `ByteSize(min=1)` rejects `"0"` with `0 is not in the range x>=1.`. Values equal to a bound are accepted.

6. **Integer input.** If `convert` receives an `int` (for example a Python default `default=1024`), it is not parsed. It is range-validated using the same rule as above and returned unchanged. Values of other non-string types are converted with `str()` and then parsed.

7. **Introspection.**
   - `ByteSize(min=1, max=10).to_info_dict()` returns `{"param_type": "ByteSize", "name": "bytes", "min": 1, "max": 10}`. With no bounds, `min` and `max` are `None`.
   - `get_metavar(param, ctx)` returns `"SIZE"`, so help output shows e.g. `--limit SIZE`.

8. **End to end.** `@click.option("--limit", type=click.ByteSize(min=1))` works under `CliRunner`. For example `--limit 2KB` gives `2000` in the callback. Invalid values exit with code 2 and the usual `Invalid value for '--limit': ...` error line that contains the messages above. `default=1024` with this type yields `1024`.

### Constraints

- Do not change the behaviour, `to_info_dict()` output, help text, reprs or error messages of any existing type.
- Importing `click` must not pull in any new standard-library modules, because `tests/test_imports.py::test_light_imports` restricts what is imported at start-up. In particular, do not import `decimal` (or anything else not already allowed) at module level; compute fractional values with exact integer arithmetic instead, and import `re` lazily inside the function that needs it.
- Follow the project's existing style (type hints, docstrings with a `versionadded` note).
</instruction>

<edits>
<<<<<<< SEARCH src/click/__init__.py
from .types import BOOL as BOOL
=======
from .types import BOOL as BOOL
from .types import ByteSize as ByteSize
>>>>>>> REPLACE

<<<<<<< SEARCH src/click/types.py
class BoolParamType(ParamType[bool]):
=======
class ByteSizeInfoDict(ParamTypeInfoDict):
    min: int | None
    max: int | None


_BYTE_SIZE_UNITS: dict[str, int] = {
    "": 1,
    "b": 1,
    "kb": 1000,
    "mb": 1000**2,
    "gb": 1000**3,
    "tb": 1000**4,
    "kib": 1024,
    "mib": 1024**2,
    "gib": 1024**3,
    "tib": 1024**4,
}


class ByteSize(ParamType[int, str | int]):
    """Convert human-readable data sizes such as ``10MB``, ``1.5GiB`` or
    ``512`` into an integer number of bytes.

    Decimal units (``B``, ``KB``, ``MB``, ``GB``, ``TB``) use powers of
    1000, binary units (``KiB``, ``MiB``, ``GiB``, ``TiB``) use powers
    of 1024. Units are case-insensitive and a bare number counts as
    bytes. Fractional results are truncated to an ``int``.

    :param min: Smallest accepted number of bytes, inclusive.
    :param max: Largest accepted number of bytes, inclusive.

    .. versionadded:: 8.6.0
    """

    name = "bytes"

    min: int | None
    max: int | None

    def __init__(self, min: int | None = None, max: int | None = None) -> None:
        self.min = min
        self.max = max

    def to_info_dict(self) -> ByteSizeInfoDict:
        return {"min": self.min, "max": self.max, **super().to_info_dict()}

    def get_metavar(self, param: Parameter, ctx: Context) -> str:
        return "SIZE"

    def _describe_range(self) -> str:
        if self.min is None:
            return f"x<={self.max}"

        if self.max is None:
            return f"x>={self.min}"

        return f"{self.min}<=x<={self.max}"

    def convert(
        self, value: t.Any, param: Parameter | None, ctx: Context | None
    ) -> int:
        rv: int

        if isinstance(value, int):
            rv = value
        else:
            import re

            match = re.fullmatch(
                r"\s*([0-9]+\.?[0-9]*|\.[0-9]+)\s*([A-Za-z]*)\s*", str(value)
            )
            multiplier = None

            if match is not None:
                multiplier = _BYTE_SIZE_UNITS.get(match.group(2).lower())

            if match is None or multiplier is None:
                self.fail(
                    _("{value!r} is not a valid byte size.").format(value=value),
                    param,
                    ctx,
                )

            # Exact integer arithmetic, no floating point involved.
            whole, _sep, frac = match.group(1).partition(".")
            digits = int((whole or "0") + frac)
            rv = digits * multiplier // 10 ** len(frac)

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


class BoolParamType(ParamType[bool]):
>>>>>>> REPLACE
</edits>

<tests>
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
</tests>
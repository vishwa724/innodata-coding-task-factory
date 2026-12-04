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

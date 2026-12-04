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

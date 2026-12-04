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

---

Grading note: only your changes under `src/click/` are applied before the hidden tests run. Changes to tests, test configuration or any other file are ignored.

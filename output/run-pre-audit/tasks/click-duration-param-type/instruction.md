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

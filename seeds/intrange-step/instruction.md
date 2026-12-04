# Add a `step` option to `click.IntRange`

`click.IntRange` can restrict an integer to a range, but it cannot say that only every Nth value in that range is allowed (for example "port offsets in steps of 10" or "page sizes in multiples of 25"). Add a `step` argument to `IntRange` that does this.

## Required behaviour

1. `click.IntRange(min=None, max=None, min_open=False, max_open=False, clamp=False, step=None)`. `step` is the last parameter and defaults to `None`, which keeps today's behaviour exactly.
2. The instance exposes the value as the attribute `step` (`None` when not set).
3. When `step` is set, a converted value is valid only if `(value - origin) % step == 0`, where `origin` is `min` when `min` is given and `0` otherwise. `min_open` does not change the origin.
4. The normal range check runs first. A value outside the range fails with the existing "is not in the range" message, not with a step message.
5. An in-range value that is off-step fails through the parameter type's usual failure path (so the command exits with a usage error, code 2) with exactly this message:
   `{value} is not a multiple of {step} counted from {origin}.`
   For example: `15 is not a multiple of 5 counted from 1.`
6. Validation of the argument when the type is created:
   - `step` that is not an `int` (including `bool`, `float` and `str`) raises `TypeError` with the message `'step' must be an integer.`
   - `step` less than 1 raises `ValueError` with the message `'step' must be a positive integer.`
   - `step` together with `clamp=True` raises `ValueError` whose message contains the word `clamp`.
7. `repr()` appends ` step=N` before the closing `>` when a step is set, for example `<IntRange 0<=x<=10 step=2>`. Without a step the repr is unchanged.

Do not change `FloatRange`, the help-text range description, or the output of `to_info_dict()`. All existing tests must keep passing.

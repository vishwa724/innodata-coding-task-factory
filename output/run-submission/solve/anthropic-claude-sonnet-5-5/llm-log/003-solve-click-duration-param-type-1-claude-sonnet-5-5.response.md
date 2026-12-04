<edits>
<<<<<<< SEARCH src/click/types.py
import os
import stat
=======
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
from fractions import Fraction
from gettext import gettext as _
>>>>>>> REPLACE
<<<<<<< SEARCH src/click/types.py
class _NumberParamTypeBase(
    ParamType[_ValueT_co], t.Generic[_ValueT_contra, _ValueT_co]
):
=======
_DURATION_NUMBER = r"[0-9]+(?:\.[0-9]+)?"
_DURATION_NUMBER_RE = re.compile(_DURATION_NUMBER)
_DURATION_COMPONENT_RE = re.compile(rf"({_DURATION_NUMBER})([wdhms])")
_DURATION_FULL_RE = re.compile(rf"(?:{_DURATION_NUMBER}[wdhms])+")
_DURATION_UNIT_MICROSECONDS = {
    "w": 7 * 24 * 3600 * 1_000_000,
    "d": 24 * 3600 * 1_000_000,
    "h": 3600 * 1_000_000,
    "m": 60 * 1_000_000,
    "s": 1_000_000,
}


class Duration(ParamType[timedelta]):
    """Converts compact duration strings such as ``90s``, ``1h30m`` or
    ``2d`` into :class:`datetime.timedelta` objects.

    Supported (lowercase) units are ``w``, ``d``, ``h``, ``m`` and ``s``.
    A bare number is interpreted as seconds.

    :param min: Minimum accepted duration, inclusive.
    :param max: Maximum accepted duration, inclusive.

    .. versionadded:: 8.5.1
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

    def _parse(self, text: str) -> timedelta | None:
        text = text.strip()

        if not text:
            return None

        try:
            if _DURATION_NUMBER_RE.fullmatch(text):
                total = Fraction(text) * _DURATION_UNIT_MICROSECONDS["s"]
            elif _DURATION_FULL_RE.fullmatch(text):
                seen: set[str] = set()
                total = Fraction(0)

                for number, unit in _DURATION_COMPONENT_RE.findall(text):
                    if unit in seen:
                        return None

                    seen.add(unit)
                    total += Fraction(number) * _DURATION_UNIT_MICROSECONDS[unit]
            else:
                return None

            return timedelta(microseconds=round(total))
        except (OverflowError, ValueError):
            return None

    def convert(
        self, value: t.Any, param: Parameter | None, ctx: Context | None
    ) -> timedelta:
        if isinstance(value, timedelta):
            rv = value
        elif isinstance(value, str):
            parsed = self._parse(value)

            if parsed is None:
                self.fail(
                    _("{value!r} is not a valid duration.").format(value=value),
                    param,
                    ctx,
                )

            rv = parsed
        else:
            self.fail(
                _("{value!r} is not a valid duration.").format(value=value),
                param,
                ctx,
            )

        if self.min is not None and rv < self.min:
            self.fail(
                _("{value} is shorter than the minimum of {bound}.").format(
                    value=rv, bound=self.min
                ),
                param,
                ctx,
            )

        if self.max is not None and rv > self.max:
            self.fail(
                _("{value} is longer than the maximum of {bound}.").format(
                    value=rv, bound=self.max
                ),
                param,
                ctx,
            )

        return rv

    def __repr__(self) -> str:
        return "Duration"


class _NumberParamTypeBase(
    ParamType[_ValueT_co], t.Generic[_ValueT_contra, _ValueT_co]
):
>>>>>>> REPLACE
<<<<<<< SEARCH src/click/__init__.py
from .types import DateTime as DateTime
=======
from .types import DateTime as DateTime
from .types import Duration as Duration
>>>>>>> REPLACE
</edits>
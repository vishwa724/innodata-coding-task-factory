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
=======
from datetime import datetime
from datetime import timedelta
>>>>>>> REPLACE
<<<<<<< SEARCH src/click/types.py
class FileInfoDict(ParamTypeInfoDict):
=======
_DURATION_UNITS: t.Final[dict[str, str]] = {
    "w": "weeks",
    "d": "days",
    "h": "hours",
    "m": "minutes",
    "s": "seconds",
}
_DURATION_NUMBER = r"[0-9]+(?:\.[0-9]+)?"
_DURATION_BARE_RE = re.compile(_DURATION_NUMBER)
_DURATION_COMPONENTS_RE = re.compile(rf"(?:{_DURATION_NUMBER}[wdhms])+")
_DURATION_COMPONENT_RE = re.compile(rf"({_DURATION_NUMBER})([wdhms])")


class Duration(ParamType[timedelta]):
    """Converts a compact duration string such as ``90s``, ``1h30m`` or
    ``2d`` into a :class:`datetime.timedelta`.

    Supported units are ``w`` (weeks), ``d`` (days), ``h`` (hours),
    ``m`` (minutes) and ``s`` (seconds). Components are summed, may
    be decimal (``1.5h``), and may appear in any order. A bare number
    is interpreted as seconds.

    :param min: The minimum allowed duration, inclusive. ``None`` means
        no lower bound.
    :param max: The maximum allowed duration, inclusive. ``None`` means
        no upper bound.
    """

    name = "duration"

    def __init__(
        self, min: timedelta | None = None, max: timedelta | None = None
    ) -> None:
        self.min = min
        self.max = max

    def get_metavar(self, param: Parameter, ctx: Context) -> str | None:
        return "DURATION"

    def _parse(self, value: t.Any, param: Parameter | None, ctx: Context | None) -> timedelta:
        invalid = _("{value!r} is not a valid duration.").format(value=value)

        if not isinstance(value, str):
            self.fail(invalid, param, ctx)

        text = value.strip()

        try:
            if _DURATION_BARE_RE.fullmatch(text):
                return timedelta(seconds=float(text))

            if not _DURATION_COMPONENTS_RE.fullmatch(text):
                self.fail(invalid, param, ctx)

            seen: set[str] = set()
            total = timedelta()

            for number, unit in _DURATION_COMPONENT_RE.findall(text):
                if unit in seen:
                    self.fail(invalid, param, ctx)

                seen.add(unit)
                total += timedelta(**{_DURATION_UNITS[unit]: float(number)})

            return total
        except OverflowError:
            self.fail(invalid, param, ctx)

    def convert(
        self, value: t.Any, param: Parameter | None, ctx: Context | None
    ) -> timedelta:
        if isinstance(value, timedelta):
            rv = value
        else:
            rv = self._parse(value, param, ctx)

        if self.min is not None and rv < self.min:
            self.fail(
                _("{value!r} is shorter than the minimum duration of {min}.").format(
                    value=value, min=self.min
                ),
                param,
                ctx,
            )

        if self.max is not None and rv > self.max:
            self.fail(
                _("{value!r} is longer than the maximum duration of {max}.").format(
                    value=value, max=self.max
                ),
                param,
                ctx,
            )

        return rv


class FileInfoDict(ParamTypeInfoDict):
>>>>>>> REPLACE
<<<<<<< SEARCH src/click/__init__.py
from .types import DateTime as DateTime
=======
from .types import DateTime as DateTime
from .types import Duration as Duration
>>>>>>> REPLACE
</edits>
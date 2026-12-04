<<<<<<< SEARCH src/click/types.py
import uuid
from datetime import datetime
=======
import uuid
import re
from datetime import datetime, timedelta
>>>>>>> REPLACE
<<<<<<< SEARCH src/click/types.py
class FileInfoDict(ParamTypeInfoDict):
=======
class Duration(ParamType):
    """Parameter type for compact duration strings, producing :class:`datetime.timedelta`."""

    name = "duration"

    def __init__(
        self,
        min: timedelta | None = None,
        max: timedelta | None = None,
    ) -> None:
        self.min = min
        self.max = max

    def get_metavar(self, param: Parameter, ctx: Context) -> str:
        return "DURATION"

    def convert(
        self,
        value: _InputT_contra,
        param: Parameter | None,
        ctx: Context | None,
    ) -> timedelta:
        # timedelta passthrough
        if isinstance(value, timedelta):
            if self.min is not None and value < self.min:
                self.fail(
                    _("{value!r} is below the minimum duration.").format(value=value),
                    param,
                    ctx,
                )
            if self.max is not None and value > self.max:
                self.fail(
                    _("{value!r} is above the maximum duration.").format(value=value),
                    param,
                    ctx,
                )
            return value

        # Must be a string
        if not isinstance(value, str):
            self.fail(
                _("{value!r} is not a valid duration."), param, ctx,
            )

        # Strip leading/trailing whitespace
        s = value.strip()

        # Handle empty string
        if not s:
            self.fail(
                _("{value!r} is not a valid duration."), param, ctx,
            )

        # Check if it's a bare number (no unit characters: w, d, h, m, s)
        if not re.search(r"[wds]", s):
            # It's a bare number - interpret as seconds
            if not re.fullmatch(r"\d+(?:\.\d+)?", s):
                self.fail(
                    _("{value!r} is not a valid duration."), param, ctx,
                )
            try:
                val = float(s)
            except (ValueError, OverflowError):
                self.fail(
                    _("{value!r} is not a valid duration."), param, ctx,
                )
            if val < 0:
                self.fail(
                    _("{value!r} is not a valid duration."), param, ctx,
                )
            result = timedelta(seconds=val)
            # Check bounds
            if self.min is not None and result < self.min:
                self.fail(
                    _("{value!r} is below the minimum duration.").format(value=value), param, ctx,
                )
            if self.max is not None and result > self.max:
                self.fail(
                    _("{value!r} is above the maximum duration.").format(value=value), param, ctx,
                )
            return result

        # It has unit components - parse them
        pattern = r"(\d+(?:\.\d+)?)(w|d|h|m|s)"
        matches = re.findall(pattern, s)

        # Check that the entire string was consumed by valid components
        reconstructed = "".join(num + unit for num, unit in matches)
        if reconstructed != s:
            self.fail(
                _("{value!r} is not a valid duration."), param, ctx,
            )

        # Check for duplicate units
        units_used = [unit for _, unit in matches]
        if len(units_used) != len(set(units_used)):
            self.fail(
                _("{value!r} is not a valid duration."), param, ctx,
            )

        # Build timedelta
        days = 0
        hours = 0
        minutes = 0
        seconds = 0
        weeks = 0

        for num_str, unit in matches:
            num = float(num_str)
            if unit == "w":
                weeks += num
            elif unit == "d":
                days += num
            elif unit == "h":
                hours += num
            elif unit == "m":
                minutes += num
            elif unit == "s":
                seconds += num

        try:
            result = timedelta(weeks=weeks, days=days, hours=hours, minutes=minutes, seconds=seconds)
        except (OverflowError, ValueError):
            self.fail(
                _("{value!r} is not a valid duration."), param, ctx,
            )

        # Check bounds
        if self.min is not None and result < self.min:
            self.fail(
                _("{value!r} is below the minimum duration.").format(value=value), param, ctx,
            )
        if self.max is not None and result > self.max:
            self.fail(
                _("{value!r} is above the maximum duration.").format(value=value), param, ctx,
            )

        return result


class FileInfoDict(ParamTypeInfoDict):
>>>>>>> REPLACE
<<<<<<< SEARCH src/click/types.py
UUID: t.Final[UUIDParameterType] = UUIDParameterType()
=======
UUID: t.Final[UUIDParameterType] = UUIDParameterType()

#: A duration parameter.
Duration: t.Final[Duration] = Duration()
>>>>>>> REPLACE
<<<<<<< SEARCH src/click/__init__.py
from .types import UUID as UUID
=======
from .types import UUID as UUID
from .types import Duration as Duration
>>>>>>> REPLACE
```
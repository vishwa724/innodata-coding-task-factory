<<<<<<< SEARCH src/click/testing.py
from types import TracebackType
=======
from types import TracebackType

import json
import traceback
>>>>>>> REPLACE

<<<<<<< SEARCH src/click/testing.py
    def __repr__(self) -> str:
        exc_str = repr(self.exception) if self.exception else "okay"
        return f"<{type(self).__name__} {exc_str}>"
<<<<<<< REPLACE
    def __repr__(self) -> str:
        exc_str = repr(self.exception) if self.exception else "okay"
        return f"<{type(self).__name__} {exc_str}>"

    def assert_exit_code(self, expected: int = 0) -> Result:
        """Asserts the exit code of the result.

        :param expected: The expected exit code. Defaults to 0.
        .. versionadded:: 8.5.1
        """
        if self.exit_code == expected:
            return self

        actual = self.exit_code
        lines: list[str] = [f"Expected exit code {expected}, got {actual}."]

        # Add stdout verbatim
        lines.append(self.stdout)

        # Add stderr verbatim
        lines.append(self.stderr)

        # Add exception repr if exception is not None
        if self.exception is not None:
            lines.append(repr(self.exception))

        # Add traceback if exc_info is not None
        if self.exc_info is not None:
            lines.append("".join(traceback.format_exception(*self.exc_info)))

        message = "\n".join(lines)
        raise AssertionError(message)

    def json(self) -> t.Any:
        """Returns the stdout as parsed JSON.

        :raises ValueError: If stdout is not valid JSON.
        .. versionadded:: 8.5.1
        """
        try:
            return json.loads(self.stdout)
        except json.JSONDecodeError as e:
            raise ValueError(self.stdout) from e
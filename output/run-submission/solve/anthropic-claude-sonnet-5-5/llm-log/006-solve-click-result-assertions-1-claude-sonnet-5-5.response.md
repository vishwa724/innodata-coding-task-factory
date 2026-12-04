<edits>
<<<<<<< SEARCH src/click/testing.py
import io
import os
import pdb
=======
import io
import json
import os
import pdb
>>>>>>> REPLACE

<<<<<<< SEARCH src/click/testing.py
import tempfile
import typing as t
from types import TracebackType
=======
import tempfile
import traceback
import typing as t
from types import TracebackType
>>>>>>> REPLACE

<<<<<<< SEARCH src/click/testing.py
    def __repr__(self) -> str:
        exc_str = repr(self.exception) if self.exception else "okay"
=======
    def assert_exit_code(self, expected: int = 0) -> Result:
        """Assert that the exit code is ``expected``, otherwise raise an
        :exc:`AssertionError` whose message includes the captured stdout,
        stderr, the exception and its traceback if available.

        :param expected: The expected exit code. Defaults to ``0``.
        :return: This result, so calls can be chained.

        .. versionadded:: 8.6
        """
        if self.exit_code == expected:
            return self

        parts = [
            f"Expected exit code {expected}, got {self.exit_code}.",
            "stdout:",
            self.stdout,
            "stderr:",
            self.stderr,
        ]

        if self.exception is not None:
            parts.append(f"exception: {self.exception!r}")

        if self.exc_info:
            tb = "".join(traceback.format_exception(*self.exc_info))
            parts.append("traceback:")
            parts.append(tb)

        raise AssertionError("\n".join(parts))

    def json(self) -> t.Any:
        """Parse the standard output as JSON and return the result.

        :raises ValueError: If stdout is not valid JSON. The message
            includes the stdout text.

        .. versionadded:: 8.6
        """
        text = self.stdout

        try:
            return json.loads(text)
        except json.JSONDecodeError as e:
            raise ValueError(f"Output is not valid JSON: {text}") from e

    def __repr__(self) -> str:
        exc_str = repr(self.exception) if self.exception else "okay"
>>>>>>> REPLACE
</edits>
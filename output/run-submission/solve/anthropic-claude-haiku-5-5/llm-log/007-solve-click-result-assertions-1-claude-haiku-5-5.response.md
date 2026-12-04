<edits>
<<<<<<< SEARCH src/click/testing.py
import collections.abc as cabc
import contextlib
import io
import os
import pdb
import shlex
import sys
import tempfile
import typing as t
=======
import collections.abc as cabc
import contextlib
import io
import json
import os
import pdb
import shlex
import sys
import tempfile
import traceback
import typing as t
>>>>>>> REPLACE
<<<<<<< SEARCH src/click/testing.py
        return f"<{type(self).__name__} {exc_str}>"
=======
        return f"<{type(self).__name__} {exc_str}>"

    def assert_exit_code(self, expected: int = 0) -> Result:
        """Assert that the exit code equals ``expected``, returning ``self``
        so calls can be chained.

        On failure, the raised :exc:`AssertionError` message includes the
        actual exit code, the captured stdout and stderr, the exception
        repr if there is one, and the formatted traceback if available.

        :param expected: The expected exit code. Defaults to ``0``.

        .. versionadded:: 8.6.0
        """
        if self.exit_code == expected:
            return self

        parts = [
            f"Expected exit code {expected}, got {self.exit_code}.",
            "",
            "--- stdout ---",
            self.stdout,
            "--- stderr ---",
            self.stderr,
        ]

        if self.exception is not None:
            parts.append(f"exception: {self.exception!r}")

        if self.exc_info is not None:
            parts.append("--- traceback ---")
            parts.append(
                "".join(traceback.format_exception(*self.exc_info)).rstrip()
            )

        raise AssertionError("\n".join(parts))

    def json(self) -> t.Any:
        """Parse the captured stdout as JSON and return the resulting value.

        Only stdout is parsed; stderr is ignored.

        :raises ValueError: If stdout is not valid JSON. The original
            :exc:`json.JSONDecodeError` is chained as the cause.

        .. versionadded:: 8.6.0
        """
        try:
            return json.loads(self.stdout)
        except json.JSONDecodeError as e:
            raise ValueError(
                f"Result stdout is not valid JSON:\n{self.stdout}"
            ) from e
>>>>>>> REPLACE
</edits>
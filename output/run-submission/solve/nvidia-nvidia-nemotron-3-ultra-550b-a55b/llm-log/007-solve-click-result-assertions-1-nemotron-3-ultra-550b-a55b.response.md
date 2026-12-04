<<<<<<< SEARCH src/click/testing.py
    def __repr__(self) -> str:
        exc_str = repr(self.exception) if self.exception else "okay"
        return f"<{type(self).__name__} {exc_str}>"
=======
    def assert_exit_code(self, expected: int = 0) -> Result:
        """Assert that the result exited with a specific code.

        If the exit code matches, the result object is returned to allow
        chaining. Otherwise, an :exc:`AssertionError` is raised with a
        detailed message including the captured output, error streams,
        exception, and traceback (if available).

        :param expected: The expected exit code. Defaults to ``0``.
        :return: The result object itself.
        :raises AssertionError: If the exit code does not match.

        .. versionadded:: 8.5.1
        """
        if self.exit_code == expected:
            return self

        lines = [f"Expected exit code {expected}, got {self.exit_code}."]

        stdout_text = self.stdout
        stderr_text = self.stderr

        if stdout_text:
            lines.append("stdout:")
            lines.append(stdout_text)
        if stderr_text:
            lines.append("stderr:")
            lines.append(stderr_text)

        if self.exception is not None:
            lines.append(f"exception: {repr(self.exception)}")

        if self.exc_info is not None:
            import traceback

            tb = "".join(traceback.format_exception(*self.exc_info))
            lines.append("Traceback:")
            lines.append(tb)

        raise AssertionError("\n".join(lines))

    def json(self) -> t.Any:
        """Parse the captured stdout as JSON and return the decoded value.

        :return: The JSON-decoded value (dict, list, str, int, float, bool, or None).
        :raises ValueError: If stdout is not valid JSON. The offending stdout
            text is included in the error message, and the original
            :exc:`json.JSONDecodeError` is set as the cause.

        .. versionadded:: 8.5.1
        """
        import json

        try:
            return json.loads(self.stdout)
        except json.JSONDecodeError as e:
            raise ValueError(f"Output is not valid JSON: {self.stdout!r}") from e

    def __repr__(self) -> str:
        exc_str = repr(self.exception) if self.exception else "okay"
        return f"<{type(self).__name__} {exc_str}>"
>>>>>>> REPLACE
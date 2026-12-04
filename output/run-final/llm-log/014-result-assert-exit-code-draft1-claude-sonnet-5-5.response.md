<instruction>
## Add `Result.assert_exit_code` to `click.testing`

Tests for Click commands often use `assert result.exit_code == 0, result.output`. That hides the exception when a command crashes, and it does not scale to commands with several acceptable exit codes. Add a helper on `click.testing.Result` that asserts on the exit code and, on failure, reports everything needed to debug.

### Required behaviour

Add a method `Result.assert_exit_code(self, expected=0)`.

1. **Signature and default.** `expected` is either an `int` or a collection of ints (for example a list, tuple, set or frozenset). It defaults to `0`, so `result.assert_exit_code()` is the same as `result.assert_exit_code(0)`.

2. **Success.** If `result.exit_code` equals `expected` (or is a member of the collection), return the `Result` object itself, not `None` or a bool. This allows chaining, e.g. `result.assert_exit_code(0).output`. A matching exit code returns normally even if `result.exception` is set, as with a `SystemExit` raised with code 0.

3. **Failure.** If the exit code does not match, raise `AssertionError`. The message is built by joining these lines with `"\n"`:
   - First line: `Expected exit code {expected}, got {actual}`, where `{actual}` is `result.exit_code`.
   - Second line: `Output:`
   - Third element: the combined `result.output` text, inserted as is. It may contain newlines and may be empty.
   - Only if the exception condition in item 4 holds, a final line: `Exception: {exc!r}`.

   For example, a command that echoes `hello` and exits with code 3, checked with `assert_exit_code(0)`, gives the message `"Expected exit code 0, got 3\nOutput:\nhello\n"`.

4. **Exception line.** Include the `Exception: ` line, with the `repr` of `result.exception`, only when `result.exception` is not `None` and is not an instance of `SystemExit`. If the exception is `None` or a `SystemExit`, the message must not contain `Exception:` at all.

5. **Empty output.** If the invocation produced no output, the message still contains the `Output:` line followed by an empty section. For a failing command with no output and no exception, the message is exactly `"Expected exit code 0, got 1\nOutput:\n"`.

6. **Collection of expected codes.** If `expected` is not an `int`, any member of the collection matches. On a mismatch, `{expected}` in the first line is replaced by `one of ` followed by the repr of the sorted list of the distinct codes. For example, `expected=(2, 0, 2)` with actual code 1 gives the first line `Expected exit code one of [0, 2], got 1`. The remaining lines are the same as in items 3 to 5.

### Constraints

- Only add the new method (with a docstring and type hints, in the project's style). Do not change existing `Result` or `CliRunner` behaviour, attributes, or reprs.
</instruction>

<edits>
<<<<<<< SEARCH src/click/testing.py
    def __repr__(self) -> str:
        exc_str = repr(self.exception) if self.exception else "okay"
        return f"<{type(self).__name__} {exc_str}>"
=======
    def assert_exit_code(self, expected: int | cabc.Collection[int] = 0) -> Result:
        """Assert that the exit code matches, with a helpful failure message.

        On a mismatch, the :exc:`AssertionError` message contains the
        expected and actual exit codes, the combined output, and the
        exception if one was raised (other than :exc:`SystemExit`).

        :param expected: The expected exit code, or a collection of
            acceptable exit codes.
        :return: This result, so calls can be chained.

        .. versionadded:: 8.6.0
        """
        if isinstance(expected, int):
            matched = self.exit_code == expected
            description = str(expected)
        else:
            codes = sorted(set(expected))
            matched = self.exit_code in codes
            description = f"one of {codes}"

        if matched:
            return self

        lines = [
            f"Expected exit code {description}, got {self.exit_code}",
            "Output:",
            self.output,
        ]

        if self.exception is not None and not isinstance(self.exception, SystemExit):
            lines.append(f"Exception: {self.exception!r}")

        raise AssertionError("\n".join(lines))

    def __repr__(self) -> str:
        exc_str = repr(self.exception) if self.exception else "okay"
        return f"<{type(self).__name__} {exc_str}>"
>>>>>>> REPLACE
</edits>

<tests>
import sys

import pytest

import click
from click.testing import CliRunner


@click.command()
def ok_cli():
    click.echo("fine")


@click.command()
def exit3_cli():
    click.echo("hello")
    sys.exit(3)


@click.command()
def crash_cli():
    click.echo("about to crash")
    raise ValueError("boom")


@click.command()
def silent_fail_cli():
    sys.exit(1)


@pytest.fixture
def runner():
    return CliRunner()


def test_success_returns_result_itself(runner):
    result = runner.invoke(ok_cli)
    assert result.assert_exit_code(0) is result


def test_default_expected_is_zero(runner):
    result = runner.invoke(ok_cli)
    assert result.assert_exit_code() is result
    assert result.assert_exit_code().output == "fine\n"

    failing = runner.invoke(exit3_cli)
    with pytest.raises(AssertionError) as exc_info:
        failing.assert_exit_code()
    assert str(exc_info.value).startswith("Expected exit code 0, got 3")


def test_chaining_output(runner):
    result = runner.invoke(exit3_cli)
    assert result.assert_exit_code(3).output == "hello\n"


def test_nonzero_expected_success(runner):
    result = runner.invoke(exit3_cli)
    assert result.assert_exit_code(3) is result


def test_failure_message_exact_with_systemexit(runner):
    result = runner.invoke(exit3_cli)
    with pytest.raises(AssertionError) as exc_info:
        result.assert_exit_code(0)
    assert str(exc_info.value) == "Expected exit code 0, got 3\nOutput:\nhello\n"


def test_failure_message_includes_exception(runner):
    result = runner.invoke(crash_cli)
    with pytest.raises(AssertionError) as exc_info:
        result.assert_exit_code(0)
    message = str(exc_info.value)
    assert message.startswith("Expected exit code 0, got 1")
    assert "Output:\nabout to crash\n" in message
    assert "Exception: ValueError('boom')" in message
    assert message.endswith("Exception: ValueError('boom')")


def test_systemexit_not_reported_as_exception(runner):
    result = runner.invoke(exit3_cli)
    assert isinstance(result.exception, SystemExit)
    with pytest.raises(AssertionError) as exc_info:
        result.assert_exit_code(0)
    assert "Exception:" not in str(exc_info.value)


def test_no_exception_line_when_exception_none(runner):
    result = runner.invoke(ok_cli)
    assert result.exception is None
    with pytest.raises(AssertionError) as exc_info:
        result.assert_exit_code(5)
    message = str(exc_info.value)
    assert message == "Expected exit code 5, got 0\nOutput:\nfine\n"
    assert "Exception:" not in message


def test_empty_output_section(runner):
    result = runner.invoke(silent_fail_cli)
    assert result.output == ""
    with pytest.raises(AssertionError) as exc_info:
        result.assert_exit_code(0)
    assert str(exc_info.value) == "Expected exit code 0, got 1\nOutput:\n"


def test_empty_output_with_exception(runner):
    @click.command()
    def cli():
        raise RuntimeError("x")

    result = runner.invoke(cli)
    with pytest.raises(AssertionError) as exc_info:
        result.assert_exit_code(0)
    assert str(exc_info.value) == (
        "Expected exit code 0, got 1\nOutput:\n\nException: RuntimeError('x')"
    )


@pytest.mark.parametrize(
    "expected",
    [[0, 3], (3, 0), {3}, frozenset({1, 3}), range(2, 5)],
)
def test_collection_match(runner, expected):
    result = runner.invoke(exit3_cli)
    assert result.assert_exit_code(expected) is result


def test_collection_mismatch_lists_codes(runner):
    result = runner.invoke(silent_fail_cli)
    with pytest.raises(AssertionError) as exc_info:
        result.assert_exit_code((2, 0, 2))
    message = str(exc_info.value)
    assert message.startswith("Expected exit code one of [0, 2], got 1")
    assert "Output:" in message


def test_collection_mismatch_with_exception(runner):
    result = runner.invoke(crash_cli)
    with pytest.raises(AssertionError) as exc_info:
        result.assert_exit_code({4, 2})
    message = str(exc_info.value)
    assert message.startswith("Expected exit code one of [2, 4], got 1\nOutput:\n")
    assert "Exception: ValueError('boom')" in message


def test_match_with_exception_present_does_not_raise(runner):
    result = runner.invoke(crash_cli)
    assert result.exception is not None
    assert result.assert_exit_code(1) is result
</tests>
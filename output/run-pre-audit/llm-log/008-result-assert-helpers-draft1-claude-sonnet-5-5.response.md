<instruction>
## Add `assert_success()` and `assert_failure()` to `click.testing.Result`

When a CLI test fails on a bare `assert result.exit_code == 0`, you see only `assert 1 == 0` and have to go digging for the output and exception. `Result` should offer two chainable assertion helpers that fail with a message containing everything needed to debug the invocation.

Add these two public methods to `click.testing.Result`.

### Required behaviour

1. **`Result.assert_success(self) -> Result`**
   - It succeeds if `exit_code == 0` and `exception` is either `None` or a `SystemExit` whose `code` is `0` or `None`. On success it returns the `Result` itself (`return self`), so calls can be chained.
   - Otherwise it raises `AssertionError`. This includes the case where `exit_code` is non-zero, and the case where `exit_code` is 0 but `exception` is some other exception.

2. **Failure message format.** The `AssertionError` message from `assert_success()` must start with this first line, where `N` is the actual `exit_code`:

   `Expected a successful invocation (exit code 0) but got exit code N.`

   It must then contain, on following lines:
   - a line `Output:` followed by the captured `result.output`;
   - if `result.exception` is not `None`, a line `Exception: ` followed by `repr(result.exception)`.

3. **`Result.assert_failure(self, exit_code: int | None = None) -> Result`**
   - With no argument, it succeeds for any non-zero `exit_code` and returns the `Result` itself (chainable).
   - If `exit_code` is 0, it raises `AssertionError`. The first line of the message is:

     `Expected a failing invocation (non-zero exit code) but got exit code 0.`

   - With an explicit `exit_code`, it succeeds only if `result.exit_code == exit_code` exactly, and returns the `Result` itself. Otherwise it raises `AssertionError` whose first line is, for example with expected 2 and actual 1:

     `Expected exit code 2 but got exit code 1.`

   - Every `assert_failure()` `AssertionError` message also contains the `Output:` line and the optional `Exception: ` line described in behaviour 2.
   - Negative integers are accepted as the expected `exit_code`.

4. **Argument validation in `assert_failure`.** Validation happens before the result is inspected, so it applies even when the result would otherwise pass.
   - If `exit_code` is not `None` and not an `int`, raise `TypeError`. `bool` counts as a non-integer here, so `True` raises `TypeError`, as do `"2"` and `2.0`.
   - If `exit_code` is the integer `0`, raise `ValueError`, since 0 is not a failure.

5. **Exception chaining.** Whenever either method raises `AssertionError` and `result.exception` is not `None`, the exception is chained as the assertion's `__cause__` (`raise AssertionError(...) from result.exception`). For example, a command that raises `ValueError("boom")` with `catch_exceptions=True` has exit code 1. Calling `assert_success()` on it raises an `AssertionError` whose message contains `ValueError` and `boom` (via the `repr`) and whose `__cause__` is that same `ValueError` instance. If there is no exception, `__cause__` is `None`.

6. **No side effects.** Neither method modifies the `Result`, and calling them repeatedly on the same result gives the same outcome and, for failures, the same message.

### Constraints

- Only add the two methods, and any private helper needed for formatting, to `Result`. Do not change existing behaviour, attributes, `__repr__`, or the other classes in `click.testing`.
- Keep type hints and a docstring with a `versionadded` note in the project's style.
</instruction>
<edits>
<<<<<<< SEARCH src/click/testing.py
    def __repr__(self) -> str:
        exc_str = repr(self.exception) if self.exception else "okay"
        return f"<{type(self).__name__} {exc_str}>"
=======
    def __repr__(self) -> str:
        exc_str = repr(self.exception) if self.exception else "okay"
        return f"<{type(self).__name__} {exc_str}>"

    def _format_assertion_details(self, header: str) -> str:
        """Build an assertion message from a header line, the captured
        output and the exception, if any.
        """
        lines = [header, "Output:", self.output]
        if self.exception is not None:
            lines.append(f"Exception: {self.exception!r}")
        return "\n".join(lines)

    def assert_success(self) -> Result:
        """Assert that the invocation succeeded and return this result so
        that calls can be chained.

        The invocation succeeded if the exit code is 0 and there is no
        exception, or the exception is a ``SystemExit`` with code ``0``
        or :data:`None`.

        :raises AssertionError: If the invocation did not succeed. The
            message contains the exit code, the output and the
            exception. The exception, if any, is set as ``__cause__``.

        .. versionadded:: 8.6.0
        """
        exc = self.exception

        if self.exit_code == 0 and (
            exc is None or (isinstance(exc, SystemExit) and exc.code in (0, None))
        ):
            return self

        message = self._format_assertion_details(
            "Expected a successful invocation (exit code 0) but got exit code"
            f" {self.exit_code}."
        )
        raise AssertionError(message) from exc

    def assert_failure(self, exit_code: int | None = None) -> Result:
        """Assert that the invocation failed and return this result so
        that calls can be chained.

        :param exit_code: If given, the exit code must be exactly this
            value. Otherwise any non-zero exit code is accepted.
        :raises TypeError: If ``exit_code`` is not an integer.
        :raises ValueError: If ``exit_code`` is ``0``.
        :raises AssertionError: If the invocation did not fail as
            expected. The message contains the exit code, the output and
            the exception. The exception, if any, is set as
            ``__cause__``.

        .. versionadded:: 8.6.0
        """
        if exit_code is not None:
            if isinstance(exit_code, bool) or not isinstance(exit_code, int):
                raise TypeError(
                    f"'exit_code' must be an integer or None, not"
                    f" {type(exit_code).__name__!r}."
                )

            if exit_code == 0:
                raise ValueError("'exit_code' must not be 0, which is not a failure.")

        if exit_code is None:
            if self.exit_code != 0:
                return self

            header = (
                "Expected a failing invocation (non-zero exit code) but got exit"
                " code 0."
            )
        else:
            if self.exit_code == exit_code:
                return self

            header = (
                f"Expected exit code {exit_code} but got exit code {self.exit_code}."
            )

        raise AssertionError(self._format_assertion_details(header)) from (
            self.exception
        )
>>>>>>> REPLACE
</edits>
<tests>
import pytest

import click
from click.testing import CliRunner
from click.testing import Result


@click.command()
def ok_cli():
    click.echo("all good")


@click.command()
@click.pass_context
def exit3_cli(ctx):
    click.echo("bad out")
    ctx.exit(3)


@click.command()
def usage_cli():
    raise click.UsageError("wrong usage")


@click.command()
def crash_cli():
    click.echo("before crash")
    raise ValueError("boom")


@pytest.fixture
def runner():
    return CliRunner()


def test_assert_success_returns_self(runner):
    result = runner.invoke(ok_cli)
    assert result.assert_success() is result
    assert result.assert_success().assert_success() is result


def test_assert_success_accepts_systemexit_zero():
    result = Result(CliRunner(), b"", b"", b"", None, 0, SystemExit(0))
    assert result.assert_success() is result


def test_assert_success_rejects_other_exception_with_zero_exit():
    exc = RuntimeError("weird")
    result = Result(CliRunner(), b"", b"", b"out", None, 0, exc)
    with pytest.raises(AssertionError) as ei:
        result.assert_success()
    msg = str(ei.value)
    assert msg.startswith(
        "Expected a successful invocation (exit code 0) but got exit code 0."
    )
    assert repr(exc) in msg
    assert ei.value.__cause__ is exc


def test_assert_success_failure_message(runner):
    result = runner.invoke(exit3_cli)
    with pytest.raises(AssertionError) as ei:
        result.assert_success()
    msg = str(ei.value)
    assert msg.splitlines()[0] == (
        "Expected a successful invocation (exit code 0) but got exit code 3."
    )
    assert "Output:" in msg
    assert "bad out" in msg
    assert f"Exception: {result.exception!r}" in msg


def test_assert_success_message_without_exception_has_no_exception_line():
    result = Result(CliRunner(), b"hi\n", b"", b"hi\n", None, 4, None)
    with pytest.raises(AssertionError) as ei:
        result.assert_success()
    msg = str(ei.value)
    assert "got exit code 4." in msg
    assert "hi" in msg
    assert "Exception:" not in msg
    assert ei.value.__cause__ is None


def test_assert_failure_any_nonzero(runner):
    result = runner.invoke(exit3_cli)
    assert result.assert_failure() is result
    result = runner.invoke(usage_cli)
    assert result.assert_failure() is result


def test_assert_failure_on_success_raises(runner):
    result = runner.invoke(ok_cli)
    with pytest.raises(AssertionError) as ei:
        result.assert_failure()
    msg = str(ei.value)
    assert msg.splitlines()[0] == (
        "Expected a failing invocation (non-zero exit code) but got exit code 0."
    )
    assert "Output:" in msg
    assert "all good" in msg


def test_assert_failure_specific_exit_code(runner):
    result = runner.invoke(usage_cli)
    assert result.exit_code == 2
    assert result.assert_failure(exit_code=2) is result
    assert result.assert_failure(2) is result

    with pytest.raises(AssertionError) as ei:
        result.assert_failure(exit_code=3)
    msg = str(ei.value)
    assert msg.splitlines()[0] == "Expected exit code 3 but got exit code 2."
    assert "wrong usage" in msg


def test_assert_failure_specific_code_on_success(runner):
    result = runner.invoke(ok_cli)
    with pytest.raises(AssertionError) as ei:
        result.assert_failure(exit_code=1)
    assert "Expected exit code 1 but got exit code 0." in str(ei.value)


def test_assert_failure_negative_exit_code_allowed():
    result = Result(CliRunner(), b"", b"", b"", None, -1, None)
    assert result.assert_failure(exit_code=-1) is result


@pytest.mark.parametrize("bad", ["2", 2.0, True, [2], object()])
def test_assert_failure_non_integer_raises_type_error(runner, bad):
    result = runner.invoke(usage_cli)
    with pytest.raises(TypeError):
        result.assert_failure(exit_code=bad)


def test_assert_failure_zero_raises_value_error(runner):
    # Raised even when the result is a success or a failure.
    for cli in (ok_cli, usage_cli):
        result = runner.invoke(cli)
        with pytest.raises(ValueError):
            result.assert_failure(exit_code=0)


def test_uncaught_exception_is_chained_in_assert_success(runner):
    result = runner.invoke(crash_cli)
    assert result.exit_code == 1
    assert isinstance(result.exception, ValueError)
    with pytest.raises(AssertionError) as ei:
        result.assert_success()
    msg = str(ei.value)
    assert "ValueError" in msg
    assert "boom" in msg
    assert "before crash" in msg
    assert ei.value.__cause__ is result.exception


def test_uncaught_exception_is_chained_in_assert_failure(runner):
    result = runner.invoke(crash_cli)
    assert result.assert_failure() is result
    assert result.assert_failure(exit_code=1) is result

    with pytest.raises(AssertionError) as ei:
        result.assert_failure(exit_code=2)
    msg = str(ei.value)
    assert "Expected exit code 2 but got exit code 1." in msg
    assert "ValueError" in msg
    assert "boom" in msg
    assert ei.value.__cause__ is result.exception


def test_assertions_do_not_modify_result_and_are_repeatable(runner):
    result = runner.invoke(exit3_cli)
    before = dict(vars(result))

    messages = []
    for _ in range(3):
        with pytest.raises(AssertionError) as ei:
            result.assert_success()
        messages.append(str(ei.value))
        assert result.assert_failure() is result
        assert result.assert_failure(3) is result

    assert len(set(messages)) == 1
    assert "exit code 3" in messages[0]
    assert dict(vars(result)) == before
</tests>
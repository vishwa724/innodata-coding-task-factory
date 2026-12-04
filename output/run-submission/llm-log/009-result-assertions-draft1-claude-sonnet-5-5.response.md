<instruction>
## Add `assert_exit_code()` and `json()` helpers to `click.testing.Result`

Tests written with `CliRunner` often use a bare `assert result.exit_code == 0`. When that fails, the output, stderr and exception are not shown, so the cause is hard to find. Please add two helper methods to `click.testing.Result` that make failures easier to diagnose and make JSON-emitting commands easier to test.

### Required behaviours

1. **`Result.assert_exit_code(expected: int = 0) -> Result`**
   - If `self.exit_code == expected`, it returns the result object itself (`return self`), so calls can be chained.
   - The default for `expected` is `0`.
   - Otherwise it raises `AssertionError`.

2. **Message contents.** The `AssertionError` message must satisfy all of the following:
   - The first line is exactly `Expected exit code {expected}, got {actual}.`, for example `Expected exit code 2, got 0.`.
   - It contains the captured stdout text (`result.stdout`) verbatim.
   - It contains the captured stderr text (`result.stderr`) verbatim.
   - When `result.exception` is not `None`, it contains `repr(result.exception)`. When the exception is `None`, the message must not contain the substring `exception:`.

3. **Traceback.**
   - When `result.exc_info` is set, the message also includes the formatted traceback text, as produced by `traceback.format_exception(*result.exc_info)`. For an exception raised by the command this includes `Traceback (most recent call last)` and a line such as `RuntimeError: boom`.
   - When `result.exc_info` is `None`, the helper must not fail because the traceback is missing. This applies, for example, to a `Result` constructed by hand with `exception=SystemExit(3)` and no `exc_info`. In that case the message simply has no traceback section and does not contain `Traceback`.

4. **`Result.json() -> Any`**
   - It returns `json.loads(result.stdout)`. For example, a command that does `click.echo('{"a": 1}')` gives `{"a": 1}`. It works for any valid JSON value, including lists and numbers.
   - If stdout is not valid JSON, it raises `ValueError`. The exception type must be exactly `ValueError`, not `json.JSONDecodeError`. The message must contain the offending stdout text. The original `JSONDecodeError` should be chained as the cause. Empty stdout counts as invalid JSON.
   - Only stdout is parsed. Text written to stderr is ignored.

5. **Compatibility.**
   - Neither helper modifies any existing attribute of `Result`.
   - Both work on results produced by `CliRunner(catch_exceptions=False)`, for example for commands that exit with `sys.exit(3)` or `ctx.exit(2)`.

### Constraints

- The change goes in `src/click/testing.py`. Keep type hints and docstrings consistent with the rest of the module, and add a `.. versionadded::` note.
- Do not change the existing `Result` attributes, `__repr__`, or `CliRunner` behaviour.
</instruction>

<edits>
<<<<<<< SEARCH src/click/testing.py
import io
import os
import pdb
import shlex
import sys
import tempfile
import typing as t
from types import TracebackType
=======
import io
import json
import os
import pdb
import shlex
import sys
import tempfile
import traceback
import typing as t
from types import TracebackType
>>>>>>> REPLACE
<<<<<<< SEARCH src/click/testing.py
    def __repr__(self) -> str:
        exc_str = repr(self.exception) if self.exception else "okay"
        return f"<{type(self).__name__} {exc_str}>"
=======
    def assert_exit_code(self, expected: int = 0) -> Result:
        """Assert that the exit code is ``expected`` and return the result.

        If the exit code differs, an :exc:`AssertionError` is raised whose
        message contains the expected and actual codes, the captured
        stdout and stderr, the exception (if any) and its traceback (if
        available).

        :param expected: The expected exit code.

        .. versionadded:: 8.5.2
        """
        if self.exit_code == expected:
            return self

        parts = [
            f"Expected exit code {expected}, got {self.exit_code}.",
            f"stdout:\n{self.stdout}",
            f"stderr:\n{self.stderr}",
        ]

        if self.exception is not None:
            parts.append(f"exception: {self.exception!r}")

        if self.exc_info is not None:
            tb_text = "".join(traceback.format_exception(*self.exc_info))
            parts.append(f"traceback:\n{tb_text}")

        raise AssertionError("\n".join(parts))

    def json(self) -> t.Any:
        """Parse :attr:`stdout` as JSON and return the result.

        :raises ValueError: If stdout is not valid JSON. The message
            includes the offending output.

        .. versionadded:: 8.5.2
        """
        text = self.stdout

        try:
            return json.loads(text)
        except json.JSONDecodeError as e:
            raise ValueError(f"stdout is not valid JSON ({e}). Output was:\n{text}") from e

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
from click.testing import Result


def _make_result(**overrides):
    kwargs = dict(
        runner=CliRunner(),
        stdout_bytes=b"out-text",
        stderr_bytes=b"err-text",
        output_bytes=b"out-texterr-text",
        return_value=None,
        exit_code=3,
        exception=SystemExit(3),
        exc_info=None,
    )
    kwargs.update(overrides)
    return Result(**kwargs)


def test_assert_exit_code_default_returns_self():
    @click.command()
    def cli():
        click.echo("hi")

    result = CliRunner().invoke(cli)
    assert result.assert_exit_code() is result
    assert result.assert_exit_code().assert_exit_code(0) is result


def test_assert_exit_code_custom_expected_passes():
    @click.command()
    @click.option("--n", type=int)
    def cli(n):
        pass

    result = CliRunner().invoke(cli, ["--n", "abc"])
    assert result.exit_code == 2
    assert result.assert_exit_code(2) is result


def test_assert_exit_code_mismatch_message_first_line():
    @click.command()
    @click.option("--n", type=int)
    def cli(n):
        pass

    result = CliRunner().invoke(cli, ["--n", "abc"])
    with pytest.raises(AssertionError) as excinfo:
        result.assert_exit_code()
    message = str(excinfo.value)
    assert message.splitlines()[0] == "Expected exit code 0, got 2."


def test_assert_exit_code_expected_nonzero_but_zero():
    @click.command()
    def cli():
        click.echo("fine")

    result = CliRunner().invoke(cli)
    with pytest.raises(AssertionError) as excinfo:
        result.assert_exit_code(2)
    message = str(excinfo.value)
    assert message.splitlines()[0] == "Expected exit code 2, got 0."
    assert "fine" in message
    assert "exception:" not in message


def test_assert_exit_code_message_has_stdout_and_stderr():
    @click.command()
    def cli():
        click.echo("hello-stdout")
        click.echo("hello-stderr", err=True)
        sys.exit(4)

    result = CliRunner().invoke(cli)
    with pytest.raises(AssertionError) as excinfo:
        result.assert_exit_code(0)
    message = str(excinfo.value)
    assert message.splitlines()[0] == "Expected exit code 0, got 4."
    assert "hello-stdout" in message
    assert "hello-stderr" in message
    assert repr(result.exception) in message


def test_assert_exit_code_message_has_exception_and_traceback():
    @click.command()
    def cli():
        raise RuntimeError("boom")

    result = CliRunner().invoke(cli)
    assert result.exit_code == 1
    with pytest.raises(AssertionError) as excinfo:
        result.assert_exit_code()
    message = str(excinfo.value)
    assert "Expected exit code 0, got 1." in message
    assert repr(result.exception) in message
    assert "RuntimeError('boom')" in message
    assert "Traceback (most recent call last)" in message
    assert "RuntimeError: boom" in message


def test_assert_exit_code_without_exc_info_has_no_traceback():
    result = _make_result()
    with pytest.raises(AssertionError) as excinfo:
        result.assert_exit_code(0)
    message = str(excinfo.value)
    assert message.splitlines()[0] == "Expected exit code 0, got 3."
    assert "out-text" in message
    assert "err-text" in message
    assert repr(SystemExit(3)) in message
    assert "Traceback" not in message


def test_assert_exit_code_plain_system_exit_from_runner():
    @click.command()
    def cli():
        sys.exit(5)

    result = CliRunner().invoke(cli)
    with pytest.raises(AssertionError) as excinfo:
        result.assert_exit_code(0)
    message = str(excinfo.value)
    assert "Expected exit code 0, got 5." in message
    assert "SystemExit(5)" in message


def test_assert_exit_code_with_catch_exceptions_false():
    @click.command()
    @click.pass_context
    def cli(ctx):
        click.echo("bye")
        ctx.exit(3)

    result = CliRunner(catch_exceptions=False).invoke(cli)
    assert result.assert_exit_code(3) is result
    with pytest.raises(AssertionError) as excinfo:
        result.assert_exit_code()
    assert "Expected exit code 0, got 3." in str(excinfo.value)
    assert "bye" in str(excinfo.value)


def test_json_valid_object():
    @click.command()
    def cli():
        click.echo('{"a": 1}')

    result = CliRunner().invoke(cli)
    assert result.json() == {"a": 1}


@pytest.mark.parametrize(
    "text, expected",
    [
        ("[1, 2, 3]", [1, 2, 3]),
        ("42", 42),
        ('"s"', "s"),
        ("null", None),
        ('{"x": {"y": [true, false]}}', {"x": {"y": [True, False]}}),
    ],
)
def test_json_various_values(text, expected):
    @click.command()
    def cli():
        click.echo(text)

    result = CliRunner(catch_exceptions=False).invoke(cli)
    assert result.json() == expected


def test_json_ignores_stderr():
    @click.command()
    def cli():
        click.echo("not json at all", err=True)
        click.echo('{"ok": true}')

    result = CliRunner().invoke(cli)
    assert result.json() == {"ok": True}


def test_json_invalid_raises_plain_value_error_with_output():
    import json

    @click.command()
    def cli():
        click.echo("definitely not json")

    result = CliRunner().invoke(cli)
    with pytest.raises(ValueError) as excinfo:
        result.json()
    assert type(excinfo.value) is ValueError
    assert "definitely not json" in str(excinfo.value)
    assert isinstance(excinfo.value.__cause__, json.JSONDecodeError)


def test_json_empty_output_raises_value_error():
    @click.command()
    def cli():
        pass

    result = CliRunner().invoke(cli)
    with pytest.raises(ValueError) as excinfo:
        result.json()
    assert type(excinfo.value) is ValueError


def test_helpers_do_not_modify_result():
    @click.command()
    def cli():
        click.echo('{"a": 1}')
        click.echo("warn", err=True)

    result = CliRunner().invoke(cli)
    before = dict(vars(result))
    result.assert_exit_code()
    result.json()
    with pytest.raises(AssertionError):
        result.assert_exit_code(9)
    assert dict(vars(result)) == before
</tests>
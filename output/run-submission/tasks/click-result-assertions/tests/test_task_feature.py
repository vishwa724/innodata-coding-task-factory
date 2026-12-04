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

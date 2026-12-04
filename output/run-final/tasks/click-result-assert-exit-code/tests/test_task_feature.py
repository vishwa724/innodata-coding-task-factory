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

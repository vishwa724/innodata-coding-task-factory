from __future__ import annotations

import pytest
from click.testing import CliRunner

import click
from click.exceptions import Exit


def _make_cli(log, exc=None):
    @click.command()
    @click.pass_context
    def cli(ctx):
        ctx.call_on_error(lambda e: log.append(("error", e)))
        ctx.call_on_close(lambda: log.append("close"))
        if exc is not None:
            raise exc

    return cli


def test_call_on_error_returns_function_and_works_as_decorator():
    ctx = click.Context(click.Command("x"))
    seen = []

    def plain(e):
        seen.append(("plain", e))

    assert ctx.call_on_error(plain) is plain

    @ctx.call_on_error
    def decorated(e):
        seen.append(("decorated", e))

    assert callable(decorated)

    err = ValueError("x")
    with pytest.raises(ValueError):
        with ctx:
            raise err

    assert seen == [("decorated", err), ("plain", err)]


def test_error_callback_receives_exception_and_original_propagates():
    log = []
    err = ValueError("boom")
    cli = _make_cli(log, err)

    with pytest.raises(ValueError, match="boom") as info:
        cli.main([], standalone_mode=False)

    assert info.value is err
    assert log[0][0] == "error"
    assert log[0][1] is err
    assert log[1] == "close"


def test_success_does_not_call_error_callbacks_but_calls_close():
    log = []
    cli = _make_cli(log)

    cli.main([], standalone_mode=False)

    assert log == ["close"]


def test_lifo_order_and_before_close_callbacks():
    log = []

    @click.command()
    @click.pass_context
    def cli(ctx):
        ctx.call_on_close(lambda: log.append("close1"))
        ctx.call_on_error(lambda e: log.append("err1"))
        ctx.call_on_close(lambda: log.append("close2"))
        ctx.call_on_error(lambda e: log.append("err2"))
        ctx.call_on_error(lambda e: log.append("err3"))
        raise RuntimeError("fail")

    with pytest.raises(RuntimeError, match="fail"):
        cli.main([], standalone_mode=False)

    assert log == ["err3", "err2", "err1", "close2", "close1"]


@pytest.mark.parametrize(
    ("make_exc", "should_fire"),
    [
        (lambda: Exit(0), False),
        (lambda: Exit(1), True),
        (lambda: Exit(3), True),
        (lambda: click.Abort(), True),
        (lambda: click.UsageError("bad usage"), True),
        (lambda: RuntimeError("generic"), True),
    ],
    ids=["exit0", "exit1", "exit3", "abort", "usage", "runtime"],
)
def test_which_exceptions_trigger_error_callbacks(make_exc, should_fire):
    log = []
    exc = make_exc()
    cli = _make_cli(log, exc)

    CliRunner().invoke(cli, [])

    if should_fire:
        assert len(log) == 2
        assert log[0][0] == "error"
        assert log[0][1] is exc
        assert log[1] == "close"
    else:
        assert log == ["close"]


def test_ctx_exit_nonzero_runs_error_callbacks_once_before_close():
    log = []

    @click.command()
    @click.pass_context
    def cli(ctx):
        ctx.call_on_close(lambda: log.append("close"))
        ctx.call_on_error(lambda e: log.append(("error", type(e).__name__, e.exit_code)))
        ctx.exit(2)

    rv = cli.main([], standalone_mode=False)

    assert rv == 2
    assert log == [("error", "Exit", 2), "close"]


def test_ctx_exit_zero_does_not_run_error_callbacks():
    log = []

    @click.command()
    @click.pass_context
    def cli(ctx):
        ctx.call_on_close(lambda: log.append("close"))
        ctx.call_on_error(lambda e: log.append("error"))
        ctx.exit(0)

    rv = cli.main([], standalone_mode=False)

    assert rv == 0
    assert log == ["close"]


def test_close_directly_does_not_run_error_callbacks():
    ctx = click.Context(click.Command("x"))
    log = []
    ctx.call_on_error(lambda e: log.append("error"))
    ctx.call_on_close(lambda: log.append("close"))

    ctx.close()

    assert log == ["close"]


def test_nested_contexts_child_first_then_parent_same_exception():
    log = []

    @click.group()
    @click.pass_context
    def cli(ctx):
        ctx.call_on_error(lambda e: log.append(("parent", e)))
        ctx.call_on_close(lambda: log.append("parent-close"))

    @cli.command()
    @click.pass_context
    def sub(ctx):
        ctx.call_on_error(lambda e: log.append(("child", e)))
        ctx.call_on_close(lambda: log.append("child-close"))
        raise ValueError("nested")

    with pytest.raises(ValueError, match="nested") as info:
        cli.main(["sub"], standalone_mode=False)

    assert [x[0] if isinstance(x, tuple) else x for x in log] == [
        "child",
        "child-close",
        "parent",
        "parent-close",
    ]
    assert log[0][1] is info.value
    assert log[2][1] is info.value


def test_nested_contexts_success_runs_no_error_callbacks():
    log = []

    @click.group()
    @click.pass_context
    def cli(ctx):
        ctx.call_on_error(lambda e: log.append("parent-error"))

    @cli.command()
    @click.pass_context
    def sub(ctx):
        ctx.call_on_error(lambda e: log.append("child-error"))
        ctx.call_on_close(lambda: log.append("child-close"))

    cli.main(["sub"], standalone_mode=False)

    assert log == ["child-close"]


def test_failing_error_callback_does_not_block_others_or_replace_exception():
    log = []

    @click.command()
    @click.pass_context
    def cli(ctx):
        ctx.call_on_close(lambda: log.append("close"))
        ctx.call_on_error(lambda e: log.append("first-registered"))

        def bad(e):
            log.append("bad")
            raise KeyError("from callback")

        ctx.call_on_error(bad)
        ctx.call_on_error(lambda e: log.append("last-registered"))
        raise ValueError("original")

    with pytest.raises(ValueError, match="original"):
        cli.main([], standalone_mode=False)

    assert log == ["last-registered", "bad", "first-registered", "close"]


def test_scope_cleanup_false_defers_error_callbacks_until_final_exit():
    ctx = click.Context(click.Command("x"))
    log = []

    final = RuntimeError("final")

    with pytest.raises(RuntimeError, match="final"):
        with ctx:
            with pytest.raises(ValueError):
                with ctx.scope(cleanup=False):
                    ctx.call_on_error(lambda e: log.append(e))
                    raise ValueError("inner")

            assert log == []
            raise final

    assert log == [final]


def test_scope_cleanup_false_not_fired_without_final_error():
    ctx = click.Context(click.Command("x"))
    log = []

    with ctx:
        with pytest.raises(ValueError):
            with ctx.scope(cleanup=False):
                ctx.call_on_error(lambda e: log.append(e))
                raise ValueError("inner")

    assert log == []


def test_error_callbacks_not_rerun_when_context_reused():
    ctx = click.Context(click.Command("x"))
    log = []
    ctx.call_on_error(lambda e: log.append(str(e)))

    with pytest.raises(ValueError):
        with ctx:
            raise ValueError("one")

    with pytest.raises(ValueError):
        with ctx:
            raise ValueError("two")

    assert log == ["one"]

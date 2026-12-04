You review a coding task before it is published. The agent will only see the instruction.
Check whether the hidden tests are fair: every assertion must follow from the instruction
(exact names, messages, values and types must be stated there), and the instruction must not
promise behaviour that no test checks in an important way.

<instruction>
## Add `Context.call_on_error` to register callbacks that run when a command fails

`Context.call_on_close` runs its callbacks unconditionally, so a command cannot tell whether it is cleaning up after a success or a failure. Add `Context.call_on_error(f)` so a command can register callbacks that run only if the context is exited because of an exception, for example to roll back partial work or log a failure at the level that owns the resource.

### Required behaviour

1. **Signature and registration.** Add the method `Context.call_on_error(self, f)`, where `f` is a callable taking one argument, the exception instance.
   - It registers `f` and returns `f` unchanged, so it can be used as a decorator.
   - When the context's `with` block exits because of an exception, `f(exc)` is called with the exception instance.

2. **Success path.**
   - If the context exits without an exception, error callbacks are not called.
   - `call_on_close` callbacks still run exactly as before.

3. **Ordering.**
   - Error callbacks run in LIFO order (last registered runs first).
   - All error callbacks of a context run before that context's `call_on_close` callbacks and `with_resource` context managers are torn down.

4. **Propagation.**
   - The original exception still propagates after the callbacks run.
   - For example, a `ValueError` raised in a command reaches the caller of `main(standalone_mode=False)` unchanged.
   - Click's normal handling of exceptions is not otherwise altered.

5. **What counts as an error.**
   - `click.exceptions.Exit` with `exit_code == 0` is not an error and does not trigger error callbacks.
   - Every other exception does trigger them, including `Exit` with a non-zero code, `Abort`, `UsageError` and arbitrary exceptions such as `RuntimeError`.
   - This applies when the exception is raised directly in the command callback.
   - It also applies when the command calls `ctx.exit(code)`. In that case `Context.exit(code)` with a non-zero `code` must run the error callbacks, passing them the `Exit` exception that is about to be raised.
     - The error callbacks run before the close callbacks that `ctx.exit` already runs.
     - The error callbacks must not run a second time when that `Exit` later propagates through the `with` block.
   - `ctx.exit(0)` does not run error callbacks.
   - Calling `ctx.close()` directly never runs error callbacks.

6. **Nested contexts (group → subcommand).**
   - When a subcommand fails, the subcommand context's error callbacks run first, then the parent group context's error callbacks.
   - Each callback receives the same exception object, so identity (`is`) holds.

7. **Failing callbacks.**
   - If an error callback itself raises an exception, the remaining error callbacks and then the close callbacks still run.
   - The exception raised by the callback is discarded, and the original exception remains the one that propagates.

8. **`scope(cleanup=False)`.**
   - Error callbacks registered inside a `ctx.scope(cleanup=False)` block (or any nested entry of the context) do not fire when that inner block exits with an exception.
   - They fire only when the context is finally exited (the outermost `with ctx:` exits), and only if that final exit is caused by an exception.
   - The callbacks receive the exception of that final exit.

### Constraints

- Do not change the behaviour of `call_on_close`, `with_resource` or `close`, other than the ordering relative to error callbacks described above.
- Error callbacks are discarded once the context has been closed, so a reused context does not re-run old callbacks.
- Keep type hints and docstrings consistent with the rest of `src/click/core.py`.
</instruction>

<tests>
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

</tests>

Reply with JSON only:
{"fair": true or false,
  "unspecified_assertions": ["test name: what it asserts that the instruction does not state"],
  "notes": "one or two sentences"}

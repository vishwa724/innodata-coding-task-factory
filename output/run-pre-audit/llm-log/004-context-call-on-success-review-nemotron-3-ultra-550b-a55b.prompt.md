You review a coding task before it is published. The agent will only see the instruction.
Check whether the hidden tests are fair: every assertion must follow from the instruction
(exact names, messages, values and types must be stated there), and the instruction must not
promise behaviour that no test checks in an important way. The agent also has the repository:
an assertion about behaviour the repository already has, which the instruction says stays
unchanged, is fair. Judge each assertion against the instruction text, quoting it if unsure.

<instruction>
## Add `Context.call_on_success` for callbacks that run only on successful completion

`Context.call_on_close` always runs when a context is torn down, whether or not the command succeeded. That makes it a poor fit for work like committing a transaction or writing an output file, which should only happen when the command finishes cleanly. Add a sibling API, `Context.call_on_success`, for callbacks that run only on success.

### Required behaviour

1. **Registration.** `Context.call_on_success(f)` registers `f` and returns `f` unchanged, so it works as a decorator:

   ```python
   @ctx.call_on_success
   def commit():
       ...
   ```

   `f` is called with no arguments.

2. **When it runs.** The registered callbacks run when the outermost `with ctx:` block exits without an exception, for example `with click.Context(cmd) as ctx: ...`. A command run through `Command.main` counts as exiting without an exception when the command callback returns normally. This applies in both standalone and non-standalone mode.

3. **When it does not run.** If the body of the `with` block raises any exception, no success callbacks run, and the exception still propagates unchanged. This covers `ValueError`, `click.UsageError` (including `ctx.fail(...)`), `click.Abort` (including `ctx.abort()`), and `click.exceptions.Exit`. It includes `ctx.exit(0)` and `ctx.exit(1)`, so a command that calls `ctx.exit(0)` explicitly does not trigger them. Calling `ctx.close()` directly never runs them either.

4. **Ordering among success callbacks.** Multiple callbacks run in reverse registration order (last registered runs first), like `call_on_close`.

5. **Ordering relative to cleanup.** On a successful exit, success callbacks run before the callbacks registered with `call_on_close` and before the resources registered with `with_resource` are cleaned up. For example, with a resource, a close callback and a success callback registered in that order, the events are: success callback, then close callback, then resource exit.

6. **A failing success callback.** If a success callback raises, the exception propagates out of the `with` block. The remaining unrun success callbacks are skipped. All `call_on_close` callbacks and `with_resource` resources are still cleaned up, and the original exception is the one that propagates.

7. **Nesting.** The context may be entered several times (nested `with ctx:`, or `ctx.scope(cleanup=False)`). Success callbacks run only when the final, outermost cleanup happens, and not when an inner level exits. A `ctx.scope(cleanup=False)` block on its own never triggers them. For a group, each subcommand has its own context, and its callbacks run when that subcommand finishes, before the group's own callbacks, which run when the root invocation finishes. If the subcommand fails, neither the subcommand's nor the group's success callbacks run.

8. **CliRunner.** Under `click.testing.CliRunner`, a command that registers a success callback which echoes `committed` shows that text in the output when the command exits with code 0. It does not show it when the command fails with exit code 1 (an uncaught exception or `Abort`) or exit code 2 (a usage error).

### Constraints

- Everything is in `src/click/core.py`.
- Existing behaviour must not change for code that never calls `call_on_success`. This includes `call_on_close`, `with_resource`, `ctx.exit`, `Context.close`, and exit codes and messages from `Command.main`.
- Do not add keys to any `to_info_dict()` result, and do not change help text, reprs or error messages.
- Give the new method a docstring and type hints in the project's style.
</instruction>

<tests>
import contextlib

import pytest

import click
from click.exceptions import Exit


def make_ctx():
    return click.Context(click.Command("cli"))


def test_call_on_success_returns_function_and_works_as_decorator():
    ctx = make_ctx()
    calls = []

    def plain():
        calls.append("plain")

    assert ctx.call_on_success(plain) is plain

    @ctx.call_on_success
    def decorated():
        calls.append("decorated")

    assert callable(decorated)
    assert calls == []

    with ctx:
        pass

    assert calls == ["decorated", "plain"]


def test_runs_once_with_no_arguments_on_normal_exit():
    ctx = make_ctx()
    calls = []

    def cb(*args, **kwargs):
        calls.append((args, kwargs))

    ctx.call_on_success(cb)
    with ctx:
        assert calls == []
    assert calls == [((), {})]

    # A second use of the context does not call it again.
    with ctx:
        pass
    assert calls == [((), {})]


def _raise_value_error(ctx):
    raise ValueError("nope")


def _raise_usage_error(ctx):
    ctx.fail("bad usage")


def _raise_abort(ctx):
    ctx.abort()


def _exit_zero(ctx):
    ctx.exit(0)


def _exit_one(ctx):
    ctx.exit(1)


@pytest.mark.parametrize(
    ("raiser", "exc_type"),
    [
        (_raise_value_error, ValueError),
        (_raise_usage_error, click.UsageError),
        (_raise_abort, click.Abort),
        (_exit_zero, Exit),
        (_exit_one, Exit),
    ],
    ids=["value-error", "usage-error", "abort", "exit-0", "exit-1"],
)
def test_not_run_when_body_raises(raiser, exc_type):
    ctx = make_ctx()
    calls = []
    closed = []
    ctx.call_on_close(lambda: closed.append("close"))

    with pytest.raises(exc_type):
        with ctx:
            ctx.call_on_success(lambda: calls.append("success"))
            raiser(ctx)

    assert calls == []
    assert closed == ["close"]


def test_close_does_not_run_success_callbacks():
    ctx = make_ctx()
    calls = []
    ctx.call_on_success(lambda: calls.append("success"))
    ctx.call_on_close(lambda: calls.append("close"))
    ctx.close()
    assert calls == ["close"]


def test_reverse_registration_order():
    ctx = make_ctx()
    calls = []
    for i in range(3):
        ctx.call_on_success(lambda i=i: calls.append(i))
    with ctx:
        pass
    assert calls == [2, 1, 0]


def test_runs_before_close_callbacks_and_resources():
    ctx = make_ctx()
    events = []

    @contextlib.contextmanager
    def resource():
        events.append("resource-enter")
        yield
        events.append("resource-exit")

    with ctx:
        ctx.with_resource(resource())
        ctx.call_on_close(lambda: events.append("close"))
        ctx.call_on_success(lambda: events.append("success"))
        assert events == ["resource-enter"]

    assert events == ["resource-enter", "success", "close", "resource-exit"]


def test_failing_success_callback_propagates_and_cleans_up():
    ctx = make_ctx()
    events = []

    @contextlib.contextmanager
    def resource():
        try:
            yield
        finally:
            events.append("resource-exit")

    def boom():
        raise RuntimeError("commit failed")

    with pytest.raises(RuntimeError, match="commit failed"):
        with ctx:
            ctx.with_resource(resource())
            ctx.call_on_close(lambda: events.append("close"))
            # Registered first, so it would run last: it must be skipped.
            ctx.call_on_success(lambda: events.append("skipped"))
            ctx.call_on_success(boom)

    assert events == ["close", "resource-exit"]


def test_nested_with_only_runs_on_outermost_exit():
    ctx = make_ctx()
    calls = []

    with ctx:
        ctx.call_on_success(lambda: calls.append("success"))
        with ctx:
            pass
        assert calls == []
        with ctx.scope(cleanup=False):
            pass
        assert calls == []

    assert calls == ["success"]


def test_scope_without_cleanup_defers_callbacks():
    ctx = make_ctx()
    calls = []

    with ctx.scope(cleanup=False):
        ctx.call_on_success(lambda: calls.append("success"))
    assert calls == []

    with ctx:
        pass
    assert calls == ["success"]


def test_nested_failure_skips_callbacks():
    ctx = make_ctx()
    calls = []

    with pytest.raises(ValueError, match="inner"):
        with ctx:
            ctx.call_on_success(lambda: calls.append("success"))
            with ctx:
                raise ValueError("inner")

    assert calls == []


def test_runner_success_prints_committed(runner):
    @click.command()
    @click.pass_context
    def cli(ctx):
        ctx.call_on_success(lambda: click.echo("committed"))
        ctx.call_on_close(lambda: click.echo("closed"))
        click.echo("working")

    result = runner.invoke(cli, [])
    assert result.exit_code == 0
    assert result.output == "working\ncommitted\nclosed\n"


@pytest.mark.parametrize(
    ("kind", "exit_code"),
    [("error", 1), ("abort", 1), ("usage", 2)],
)
def test_runner_failure_skips_committed(runner, kind, exit_code):
    @click.command()
    @click.pass_context
    def cli(ctx):
        ctx.call_on_success(lambda: click.echo("committed"))
        ctx.call_on_close(lambda: click.echo("closed"))
        if kind == "error":
            raise ValueError("kaboom")
        if kind == "abort":
            ctx.abort()
        ctx.fail("bad")

    result = runner.invoke(cli, [])
    assert result.exit_code == exit_code
    assert "committed" not in result.output
    assert "closed" in result.output


def test_runner_explicit_exit_zero_skips_committed(runner):
    @click.command()
    @click.pass_context
    def cli(ctx):
        ctx.call_on_success(lambda: click.echo("committed"))
        ctx.exit(0)

    result = runner.invoke(cli, [])
    assert result.exit_code == 0
    assert "committed" not in result.output


def test_runner_failing_success_callback_exit_code(runner):
    @click.command()
    @click.pass_context
    def cli(ctx):
        def boom():
            raise RuntimeError("commit failed")

        ctx.call_on_close(lambda: click.echo("closed"))
        ctx.call_on_success(boom)

    result = runner.invoke(cli, [])
    assert result.exit_code == 1
    assert isinstance(result.exception, RuntimeError)
    assert "closed" in result.output


def test_group_and_subcommand_callbacks_order(runner):
    @click.group()
    @click.pass_context
    def cli(ctx):
        ctx.call_on_success(lambda: click.echo("group-success"))

    @cli.command()
    @click.pass_context
    def sub(ctx):
        ctx.call_on_success(lambda: click.echo("sub-success"))
        click.echo("sub-run")

    result = runner.invoke(cli, ["sub"])
    assert result.exit_code == 0
    assert result.output == "sub-run\nsub-success\ngroup-success\n"


def test_group_subcommand_failure_skips_all_callbacks(runner):
    @click.group()
    @click.pass_context
    def cli(ctx):
        ctx.call_on_success(lambda: click.echo("group-success"))
        ctx.call_on_close(lambda: click.echo("group-closed"))

    @cli.command()
    @click.pass_context
    def sub(ctx):
        ctx.call_on_success(lambda: click.echo("sub-success"))
        ctx.call_on_close(lambda: click.echo("sub-closed"))
        raise ValueError("sub failed")

    result = runner.invoke(cli, ["sub"])
    assert result.exit_code == 1
    assert isinstance(result.exception, ValueError)
    assert "sub failed" in str(result.exception)
    assert "group-success" not in result.output
    assert "sub-success" not in result.output
    assert "sub-closed" in result.output
    assert "group-closed" in result.output


def test_non_standalone_main_runs_success_callbacks():
    calls = []

    @click.command()
    @click.pass_context
    def cli(ctx):
        ctx.call_on_success(lambda: calls.append("success"))
        return 42

    assert cli.main([], standalone_mode=False) == 42
    assert calls == ["success"]

</tests>

Reply with JSON only:
{"fair": true or false,
  "unspecified_assertions": ["test name: what it asserts that the instruction does not state"],
  "notes": "one or two sentences"}

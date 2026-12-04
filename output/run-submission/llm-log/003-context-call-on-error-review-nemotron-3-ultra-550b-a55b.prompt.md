You review a coding task before it is published. The agent will only see the instruction.
Check whether the hidden tests are fair: every assertion must follow from the instruction
(exact names, messages, values and types must be stated there), and the instruction must not
promise behaviour that no test checks in an important way. The agent also has the repository:
an assertion about behaviour the repository already has, which the instruction says stays
unchanged, is fair. Judge each assertion against the instruction text, quoting it if unsure.
List only the assertions that are not fair. If that list is not empty, "fair" must be false.

<instruction>
# Add `Context.call_on_error` to run callbacks only when a context exits with an error

`Context.call_on_close` runs cleanup whether or not the command succeeded. There is no built-in way to register a callback that should run only if the command failed, for example to roll back a transaction or delete a partial output file. Add a lifecycle hook, `Context.call_on_error`, for this.

## Required behaviour

1. **Registration.** Add `Context.call_on_error(self, f)`. It registers `f` as an error callback and returns `f` unchanged, so it can be used as a decorator:

   ```python
   @ctx.call_on_error
   def rollback(exc):
       ...
   ```

   `f` is a callable taking a single positional argument, the exception.

2. **When it runs.** If the code running inside the context raises, every registered error callback is called with that exception object as its only argument. This happens when the context closes, i.e. when the outermost `with ctx:` block exits. For a normal command run via `Command.main`, `CliRunner.invoke` or `Command.invoke` inside `with ctx`, that is when the command fails. The error callbacks run first, and then the normal teardown runs: callbacks registered with `call_on_close` and resources registered with `with_resource`.

3. **Ordering.** Error callbacks run in reverse registration order, last registered first, like `call_on_close`. Each callback runs at most once.

4. **Success.** If the context exits without an error, error callbacks are never called. Calling `ctx.close()` directly, with no exception in flight, also never calls them.

5. **What counts as an error.**
   - `click.exceptions.Exit` with exit code `0` is a success. This covers both `ctx.exit()` / `ctx.exit(0)` and explicitly raising `Exit(0)`.
   - `Exit` with a non-zero code is an error. This covers `ctx.exit(3)` and explicitly raising `Exit(3)`. The callback receives the `Exit` exception, whose `exit_code` is that code. When a command calls `ctx.exit(code)` with a non-zero code, the error callbacks must run once, before the `call_on_close` callbacks.
   - `click.Abort` (for example from `ctx.abort()`), `click.UsageError` (for example from `ctx.fail(...)`) and any other exception, including ones that derive from `BaseException`, are errors.

6. **No swallowing.** Error callbacks cannot suppress the exception, whatever they return. After they run, the original exception still propagates. The `CliRunner` result must show the original failure with the same exit code and output it would have had without the callbacks. For example, a `ValueError` still gives `exit_code == 1` with `result.exception` being the raised `ValueError` instance, and `Abort` still prints `Aborted!`. A `UsageError` still gives exit code 2.

7. **Scope and timing.**
   - Callbacks run once, when the outermost `with ctx` block closes, which is the same moment `close()` would fire. A nested `with ctx:` inside an outer `with ctx:` does not trigger them. If an exception raised inside the inner block is caught before it reaches the outer block, the callbacks do not run.
   - Each context runs only the callbacks registered on itself. When a subcommand fails, the subcommand context's error callbacks run first, then the parent group's error callbacks run as the exception propagates out of the group's context. Each runs exactly once. Callbacks registered on a parent are not run by the child context, and the reverse also holds.

## Constraints

- Do not change the behaviour of `call_on_close`, `with_resource` or `close()`.
- Do not add keys to any `to_info_dict()` result, and do not change existing help text, reprs or error messages.
- Existing behaviour for contexts that never call `call_on_error` must be unchanged.
- Include a docstring that describes the new method and how it differs from `call_on_close`.
</instruction>

<tests>
from __future__ import annotations

import pytest
from click.testing import CliRunner

import click
from click.exceptions import Exit


def test_call_on_error_returns_function():
    @click.command()
    def cli():
        pass

    with click.Context(cli) as ctx:

        def handler(exc):
            pass

        assert ctx.call_on_error(handler) is handler

        @ctx.call_on_error
        def decorated(exc):
            pass

        assert callable(decorated)
        assert decorated.__name__ == "decorated"


def test_error_callback_receives_exception_and_original_propagates():
    runner = CliRunner()
    seen = []
    raised = []

    @click.command()
    @click.pass_context
    def cli(ctx):
        ctx.call_on_error(lambda exc: seen.append(exc))
        err = ValueError("boom")
        raised.append(err)
        raise err

    result = runner.invoke(cli, [])
    assert result.exit_code == 1
    assert result.exception is raised[0]
    assert len(seen) == 1
    assert seen[0] is raised[0]


def test_error_callbacks_reverse_order_before_close_callbacks():
    runner = CliRunner()
    events = []

    @click.command()
    @click.pass_context
    def cli(ctx):
        ctx.call_on_close(lambda: events.append("close1"))
        ctx.call_on_error(lambda exc: events.append("error1"))
        ctx.call_on_close(lambda: events.append("close2"))
        ctx.call_on_error(lambda exc: events.append("error2"))
        ctx.call_on_error(lambda exc: events.append("error3"))
        raise RuntimeError("fail")

    result = runner.invoke(cli, [])
    assert result.exit_code == 1
    assert events == ["error3", "error2", "error1", "close2", "close1"]


def test_error_callbacks_not_called_on_success():
    runner = CliRunner()
    events = []

    @click.command()
    @click.pass_context
    def cli(ctx):
        ctx.call_on_error(lambda exc: events.append("error"))
        ctx.call_on_close(lambda: events.append("close"))
        click.echo("fine")

    result = runner.invoke(cli, [])
    assert result.exit_code == 0
    assert result.output == "fine\n"
    assert events == ["close"]


@pytest.mark.parametrize("how", ["ctx_exit_default", "ctx_exit_zero", "raise_exit_zero"])
def test_exit_zero_is_success(how):
    runner = CliRunner()
    events = []

    @click.command()
    @click.pass_context
    def cli(ctx):
        ctx.call_on_error(lambda exc: events.append("error"))
        ctx.call_on_close(lambda: events.append("close"))
        if how == "ctx_exit_default":
            ctx.exit()
        elif how == "ctx_exit_zero":
            ctx.exit(0)
        else:
            raise Exit(0)

    result = runner.invoke(cli, [])
    assert result.exit_code == 0
    assert "error" not in events
    assert "close" in events


@pytest.mark.parametrize("how", ["ctx_exit", "raise_exit"])
def test_exit_nonzero_is_error(how):
    runner = CliRunner()
    events = []

    @click.command()
    @click.pass_context
    def cli(ctx):
        ctx.call_on_close(lambda: events.append("close"))
        ctx.call_on_error(
            lambda exc: events.append(("error", type(exc), exc.exit_code))
        )
        if how == "ctx_exit":
            ctx.exit(3)
        else:
            raise Exit(3)

    result = runner.invoke(cli, [])
    assert result.exit_code == 3
    assert events == [("error", Exit, 3), "close"]


def test_abort_is_error():
    runner = CliRunner()
    seen = []

    @click.command()
    @click.pass_context
    def cli(ctx):
        ctx.call_on_error(lambda exc: seen.append(exc))
        ctx.abort()

    result = runner.invoke(cli, [])
    assert result.exit_code == 1
    assert "Aborted!" in result.output
    assert len(seen) == 1
    assert isinstance(seen[0], click.Abort)


def test_usage_error_is_error_and_output_unchanged():
    runner = CliRunner()
    seen = []

    @click.command()
    @click.pass_context
    def cli(ctx):
        ctx.call_on_error(lambda exc: seen.append(exc))
        ctx.fail("bad thing")

    result = runner.invoke(cli, [])
    assert result.exit_code == 2
    assert "Error: bad thing" in result.output
    assert len(seen) == 1
    assert isinstance(seen[0], click.UsageError)
    assert seen[0].message == "bad thing"


def test_error_callback_cannot_swallow_exception():
    runner = CliRunner()

    @click.command()
    @click.pass_context
    def cli(ctx):
        # Returning a truthy value must not suppress the exception.
        ctx.call_on_error(lambda exc: True)
        raise KeyError("original")

    result = runner.invoke(cli, [])
    assert result.exit_code == 1
    assert isinstance(result.exception, KeyError)
    assert result.exception.args == ("original",)


def test_subcommand_failure_runs_own_and_parent_callbacks_once():
    runner = CliRunner()
    events = []

    @click.group()
    @click.pass_context
    def cli(ctx):
        ctx.call_on_error(lambda exc: events.append(("group", type(exc).__name__)))
        ctx.call_on_close(lambda: events.append("group-close"))

    @cli.command()
    @click.pass_context
    def sub(ctx):
        ctx.call_on_error(lambda exc: events.append(("sub", type(exc).__name__)))
        ctx.call_on_close(lambda: events.append("sub-close"))
        raise ValueError("nope")

    result = runner.invoke(cli, ["sub"])
    assert result.exit_code == 1
    assert isinstance(result.exception, ValueError)
    assert events == [
        ("sub", "ValueError"),
        "sub-close",
        ("group", "ValueError"),
        "group-close",
    ]


def test_each_context_only_runs_own_callbacks():
    runner = CliRunner()
    events = []

    @click.group()
    @click.pass_context
    def cli(ctx):
        ctx.call_on_error(lambda exc: events.append("group"))

    @cli.command()
    @click.pass_context
    def ok(ctx):
        ctx.call_on_error(lambda exc: events.append("sub"))

    @cli.command()
    @click.pass_context
    def bad(ctx):
        raise RuntimeError

    # Succeeding subcommand: nothing runs.
    result = runner.invoke(cli, ["ok"])
    assert result.exit_code == 0
    assert events == []

    # Failing subcommand without own callbacks: only the group's runs.
    result = runner.invoke(cli, ["bad"])
    assert result.exit_code == 1
    assert events == ["group"]


def test_callbacks_run_when_outermost_with_block_closes():
    @click.command()
    def cli():
        pass

    calls = []
    ctx = click.Context(cli)
    ctx.call_on_error(lambda exc: calls.append(exc))

    with ctx:
        try:
            with ctx:
                raise ValueError("inner")
        except ValueError:
            pass
        # Inner block closing must not fire callbacks.
        assert calls == []

    # Outer block ended cleanly, so they never fire.
    assert calls == []

    # Use a fresh context so earlier registrations do not interfere.
    outer_calls = []
    error = RuntimeError("outer")
    ctx2 = click.Context(cli)
    with pytest.raises(RuntimeError) as excinfo:
        with ctx2:
            ctx2.call_on_error(lambda exc: outer_calls.append(exc))
            with ctx2:
                raise error
    assert excinfo.value is error
    assert outer_calls == [error]
    assert calls == []


def test_close_without_exception_does_not_call_error_callbacks():
    @click.command()
    def cli():
        pass

    events = []
    ctx = click.Context(cli)
    ctx.call_on_error(lambda exc: events.append("error"))
    ctx.call_on_close(lambda: events.append("close"))
    ctx.close()
    assert events == ["close"]

</tests>

Reply with JSON only:
{"fair": true or false,
  "unspecified_assertions": ["test name: what it asserts that the instruction does not state"],
  "notes": "one or two sentences"}

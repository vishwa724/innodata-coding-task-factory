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

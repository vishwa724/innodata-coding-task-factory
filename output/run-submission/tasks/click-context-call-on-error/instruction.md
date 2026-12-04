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

---

Grading note: only your changes under `src/click/` are applied before the hidden tests run. Changes to tests, test configuration or any other file are ignored.

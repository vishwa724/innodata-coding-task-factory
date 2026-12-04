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

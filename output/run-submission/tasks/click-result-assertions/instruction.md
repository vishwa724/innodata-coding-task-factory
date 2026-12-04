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

---

Grading note: only your changes under `src/click/` are applied before the hidden tests run. Changes to tests, test configuration or any other file are ignored.

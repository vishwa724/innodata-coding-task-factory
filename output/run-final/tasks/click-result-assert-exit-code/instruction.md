## Add `Result.assert_exit_code` to `click.testing`

Tests for Click commands often use `assert result.exit_code == 0, result.output`. That hides the exception when a command crashes, and it does not scale to commands with several acceptable exit codes. Add a helper on `click.testing.Result` that asserts on the exit code and, on failure, reports everything needed to debug.

### Required behaviour

Add a method `Result.assert_exit_code(self, expected=0)`.

1. **Signature and default.** `expected` is either an `int` or a collection of ints (for example a list, tuple, set or frozenset). It defaults to `0`, so `result.assert_exit_code()` is the same as `result.assert_exit_code(0)`.

2. **Success.** If `result.exit_code` equals `expected` (or is a member of the collection), return the `Result` object itself, not `None` or a bool. This allows chaining, e.g. `result.assert_exit_code(0).output`. A matching exit code returns normally even if `result.exception` is set, as with a `SystemExit` raised with code 0.

3. **Failure.** If the exit code does not match, raise `AssertionError`. The message is built by joining these lines with `"\n"`:
   - First line: `Expected exit code {expected}, got {actual}`, where `{actual}` is `result.exit_code`.
   - Second line: `Output:`
   - Third element: the combined `result.output` text, inserted as is. It may contain newlines and may be empty.
   - Only if the exception condition in item 4 holds, a final line: `Exception: {exc!r}`.

   For example, a command that echoes `hello` and exits with code 3, checked with `assert_exit_code(0)`, gives the message `"Expected exit code 0, got 3\nOutput:\nhello\n"`.

4. **Exception line.** Include the `Exception: ` line, with the `repr` of `result.exception`, only when `result.exception` is not `None` and is not an instance of `SystemExit`. If the exception is `None` or a `SystemExit`, the message must not contain `Exception:` at all.

5. **Empty output.** If the invocation produced no output, the message still contains the `Output:` line followed by an empty section. For a failing command with no output and no exception, the message is exactly `"Expected exit code 0, got 1\nOutput:\n"`.

6. **Collection of expected codes.** If `expected` is not an `int`, any member of the collection matches. On a mismatch, `{expected}` in the first line is replaced by `one of ` followed by the repr of the sorted list of the distinct codes. For example, `expected=(2, 0, 2)` with actual code 1 gives the first line `Expected exit code one of [0, 2], got 1`. The remaining lines are the same as in items 3 to 5.

### Constraints

- Only add the new method (with a docstring and type hints, in the project's style). Do not change existing `Result` or `CliRunner` behaviour, attributes, or reprs.

## Add `assert_success()` and `assert_failure()` to `click.testing.Result`

When a CLI test fails on a bare `assert result.exit_code == 0`, you see only `assert 1 == 0` and have to go digging for the output and exception. `Result` should offer two chainable assertion helpers that fail with a message containing everything needed to debug the invocation.

Add these two public methods to `click.testing.Result`.

### Required behaviour

1. **`Result.assert_success(self) -> Result`**
   - It succeeds if `exit_code == 0` and `exception` is either `None` or a `SystemExit` whose `code` is `0` or `None`. On success it returns the `Result` itself (`return self`), so calls can be chained.
   - Otherwise it raises `AssertionError`. This includes the case where `exit_code` is non-zero, and the case where `exit_code` is 0 but `exception` is some other exception.

2. **Failure message format.** The `AssertionError` message from `assert_success()` must start with this first line, where `N` is the actual `exit_code`:

   `Expected a successful invocation (exit code 0) but got exit code N.`

   It must then contain, on following lines:
   - a line `Output:` followed by the captured `result.output`;
   - if `result.exception` is not `None`, a line `Exception: ` followed by `repr(result.exception)`.

3. **`Result.assert_failure(self, exit_code: int | None = None) -> Result`**
   - With no argument, it succeeds for any non-zero `exit_code` and returns the `Result` itself (chainable).
   - If `exit_code` is 0, it raises `AssertionError`. The first line of the message is:

     `Expected a failing invocation (non-zero exit code) but got exit code 0.`

   - With an explicit `exit_code`, it succeeds only if `result.exit_code == exit_code` exactly, and returns the `Result` itself. Otherwise it raises `AssertionError` whose first line is, for example with expected 2 and actual 1:

     `Expected exit code 2 but got exit code 1.`

   - Every `assert_failure()` `AssertionError` message also contains the `Output:` line and the optional `Exception: ` line described in behaviour 2.
   - Negative integers are accepted as the expected `exit_code`.

4. **Argument validation in `assert_failure`.** Validation happens before the result is inspected, so it applies even when the result would otherwise pass.
   - If `exit_code` is not `None` and not an `int`, raise `TypeError`. `bool` counts as a non-integer here, so `True` raises `TypeError`, as do `"2"` and `2.0`.
   - If `exit_code` is the integer `0`, raise `ValueError`, since 0 is not a failure.

5. **Exception chaining.** Whenever either method raises `AssertionError` and `result.exception` is not `None`, the exception is chained as the assertion's `__cause__` (`raise AssertionError(...) from result.exception`). For example, a command that raises `ValueError("boom")` with `catch_exceptions=True` has exit code 1. Calling `assert_success()` on it raises an `AssertionError` whose message contains `ValueError` and `boom` (via the `repr`) and whose `__cause__` is that same `ValueError` instance. If there is no exception, `__cause__` is `None`.

6. **No side effects.** Neither method modifies the `Result`, and calling them repeatedly on the same result gives the same outcome and, for failures, the same message.

### Constraints

- Only add the two methods, and any private helper needed for formatting, to `Result`. Do not change existing behaviour, attributes, `__repr__`, or the other classes in `click.testing`.
- Keep type hints and a docstring with a `versionadded` note in the project's style.

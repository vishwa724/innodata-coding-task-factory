Looking at the feature request, I need to implement `Context.call_on_error` - a new lifecycle hook that runs callbacks only when a context exits with an error. Let me implement this in `src/click/core.py`.

Here's my plan:
1. Add `_error_callbacks` list to `Context.__init__`
2. Add `call_on_error` method to `Context`
3. Modify `__exit__` to invoke error callbacks when the context exits with an error (but not on `Exit(0)`)

Let me make the changes:

<<<<<<< SEARCH src/click/core.py
self._close_callbacks = []
		self._depth = 0
=======
self._close_callbacks = []
	self._error_callbacks: list[t.Callable[[BaseException], None]] = []
	self._depth = 0
>>>>>>> REPLACE
<<<<<<< SEARCH src/click/core.py
	def call_on_close(self, f: t.Callable[..., t.Any]) -> t.Callable[..., t.Any]:
		\"\"\"Register a function to be called when the context tears down.

		This can be used to close resources opened during the script
		execution. Resources that support Python's context manager
		protocol which would be used in a ``with`` statement should be
		registered with :meth:`with_resource` instead.

		:param f: The function to execute on teardown.
		\"\"\"
		return self._exit_stack.callback(f)
>>>>>>> REPLACE
<<<<<<< SEARCH src/click/core.py
	def call_on_error(self, f: t.Callable[[BaseException], t.Any]) -> t.Callable[[BaseException], t.Any]:
		\"\"\"Register a function to be called when the context exits with an error.

		This can be used to roll back a transaction or delete a partial output
		file when a command fails. The function will be called with the exception
		object as its only argument. If the context exits successfully, the
		function is never called.

		:param f: The function to execute on error teardown.
		:return: The same function, so it can be used as a decorator.

		.. versionadded:: 8.5.1
		\"\"\"
		self._error_callbacks.append(f)
		return f
>>>>>>> REPLACE
<<<<<<< SEARCH src/click/core.py
	def __exit__(
		self,
		exc_type: type[BaseException] | None,
		exc_value: BaseException | None,
		tb: TracebackType | None,
	) -> bool | None:
		self._depth -= 1
		exit_result: bool | None = None
		if self._depth == 0:
			exit_result = self._close_with_exception_info(exc_type, exc_value, tb)
		pop_context()
		return exit_result
>>>>>>> REPLACE
<<<<<<< SEARCH src/click/core.py
		if exc_type is not None and not (
			exc_type is Exit and exc_value is not None and exc_value.exit_code == 0
		):
			for callback in reversed(self._error_callbacks):
				callback(exc_value)
		exit_result = self._close_with_exception_info(exc_type, exc_value, tb)
>>>>>>> REPLACE
New changes:Now let me apply all three changes:

1. Add `_error_callbacks` to `__init__`:
<<<<<<< SEARCH src/click/core.py
	self._close_callbacks = []
		self._depth = 0
=======
	self._close_callbacks = []
	self._error_callbacks: list[t.Callable[[BaseException], None]] = []
	self._depth = 0
>>>>>>> REPLACE

2. Add `call_on_error` method after `call_on_close`:
<<<<<<< SEARCH src/click/core.py
	def call_on_close(self, f: t.Callable[..., t.Any]) -> t.Callable[..., t.Any]:
		"""Register a function to be called when the context tears down.

		This can be used to close resources opened during the script
		execution. Resources that support Python's context manager
		protocol which would be used in a ``with`` statement should be
		registered with :meth:`with_resource` instead.

		:param f: The function to execute on teardown.
		"""
		return self._exit_stack.callback(f)
>>>>>>> REPLACE
<<<<<<< SEARCH src/click/core.py
	def call_on_error(self, f: t.Callable[[BaseException], t.Any]) -> t.Callable[[BaseException], t.Any]:
		"""Register a function to be called when the context exits with an error.

		This can be used to roll back a transaction or delete a partial output
		file when a command fails. The function will be called with the exception
		object as its only argument. If the context exits successfully, the
		function is never called.

		:param f: The function to execute on error teardown.
		:return: The same function, so it can be used as a decorator.

		.. versionadded:: 8.5.1
		"""
		self._error_callbacks.append(f)
		return f
>>>>>>> REPLACE

3. Modify `__exit__` to invoke error callbacks when there's an error (but not on `Exit(0)`):
<<<<<<< SEARCH src/click/core.py
	def __exit__(
		self,
		exc_type: type[BaseException] | None,
		exc_value: BaseException | None,
		tb: TracebackType | None,
	) -> bool | None:
		self._depth -= 1
		exit_result: bool | None = None
		if self._depth == 0:
			exit_result = self._close_with_exception_info(exc_type, exc_value, tb)
		pop_context()
		return exit_result
>>>>>>> REPLACE
<<<<<<< SEARCH src/click/core.py
		if exc_type is not None and not (
			exc_type is Exit and exc_value is not None and exc_value.exit_code == 0
		):
			for callback in reversed(self._error_callbacks):
				callback(exc_value)
		exit_result = self._close_with_exception_info(exc_type, exc_value, tb)
>>>>>>> REPLACE

All changes applied successfully. Let me verify the implementation is correct by reviewing the modified sections.

Let me verify the changes look right by checking the file:

The changes are:

1. **`__init__`**: Added `self._error_callbacks: list[t.Callable[[BaseException], None]] = []` after `self._close_callbacks = []`

2. **`call_on_error` method**: New method that appends the callback to `_error_callbacks` and returns `f` unchanged, enabling use as a decorator

3. **`__exit__`**: Modified to call error callbacks in reverse registration order when the context exits with an error, but skips them when the exception is `Exit` with exit code 0 (success)

The logic in `__exit__`:
- If `_depth == 0` (outermost context exit):
  - If there's an exception AND it's not `Exit(0)`: call error callbacks in reverse order
  - Then call `_close_with_exception_info` for normal teardown ( `call_on_close` + `with_resource`)
- If `_depth != 0` (nested context): skip entirely

This correctly handles:
- `Exit(0)` → success, no error callbacks
- `Exit(nonzero)` → error, error callbacks run
- `Abort`, `UsageError`, other exceptions → error, error callbacks run
- Success exit → no error callbacks
- `ctx.close()` directly → no error callbacks
- Nested `with ctx:` → error callbacks only on outermost exit
- Callbacks run before normal teardown, in reverse registration order
<<<<<<< SEARCH src/click/core.py
        self._close_callbacks = []
=======
        self._close_callbacks = []
        self._error_callbacks: list[t.Callable[[BaseException], None]] = []
>>>>>>> REPLACE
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
    def call_on_close(self, f: t.Callable[..., t.Any]) -> t.Callable[..., t.Any]:
        """Register a function to be called when the context tears down.

        This can be used to close resources opened during the script
        execution. Resources that support Python's context manager
        protocol which would be used in a ``with`` statement should be
        registered with :meth:`with_resource` instead.

        :param f: The function to execute on teardown.
        """
        return self._exit_stack.callback(f)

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
    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        tb: TracebackType | None,
    ) -> bool | None:
        self._depth -= 1
        exit_result: bool | None = None
        if self._depth == 0:
            if exc_type is not None and not (
                exc_type is Exit and exc_value is not None and exc_value.exit_code == 0
            ):
                for callback in reversed(self._error_callbacks):
                    callback(exc_value)
            exit_result = self._close_with_exception_info(exc_type, exc_value, tb)
        pop_context()
        return exit_result
>>>>>>> REPLACE
```
<edits>
<<<<<<< SEARCH src/click/core.py
    _close_callbacks: list[t.Callable[[], t.Any]]
    _depth: int
=======
    _close_callbacks: list[t.Callable[[], t.Any]]
    _error_callbacks: list[t.Callable[[BaseException], t.Any]]
    _depth: int
>>>>>>> REPLACE
<<<<<<< SEARCH src/click/core.py
        self._close_callbacks = []
        self._depth = 0
=======
        self._close_callbacks = []
        self._error_callbacks = []
        self._depth = 0
>>>>>>> REPLACE
<<<<<<< SEARCH src/click/core.py
        self._depth -= 1
        exit_result: bool | None = None
        if self._depth == 0:
            exit_result = self._close_with_exception_info(exc_type, exc_value, tb)
        pop_context()

        return exit_result
=======
        self._depth -= 1
        exit_result: bool | None = None
        try:
            if self._depth == 0:
                try:
                    if self._is_error_exit(exc_value):
                        assert exc_value is not None
                        self._call_error_callbacks(exc_value)
                finally:
                    exit_result = self._close_with_exception_info(
                        exc_type, exc_value, tb
                    )
        finally:
            pop_context()

        return exit_result

    @staticmethod
    def _is_error_exit(exc_value: BaseException | None) -> bool:
        \"\"\"Whether the exception leaving a context counts as an error.
        ``Exit`` with code 0 is a success.
        \"\"\"
        if exc_value is None:
            return False
        if isinstance(exc_value, Exit) and exc_value.exit_code == 0:
            return False
        return True

    def _call_error_callbacks(self, exc: BaseException) -> None:
        \"\"\"Run and consume the registered error callbacks, last registered
        first. Every callback runs; if some raise, the first exception raised
        is re-raised afterwards. Return values are ignored.
        \"\"\"
        first: BaseException | None = None

        while self._error_callbacks:
            f = self._error_callbacks.pop()
            try:
                f(exc)
            except BaseException as e:
                if first is None:
                    first = e

        if first is not None:
            raise first
>>>>>>> REPLACE
<<<<<<< SEARCH src/click/core.py
        return self._exit_stack.callback(f)

    def close(self) -> None:
=======
        return self._exit_stack.callback(f)

    def call_on_error(
        self, f: t.Callable[[BaseException], t.Any]
    ) -> t.Callable[[BaseException], t.Any]:
        \"\"\"Register a function to be called only if the context exits
        with an error.

        Unlike :meth:`call_on_close`, which runs on teardown whether or
        not the command succeeded, error callbacks run only when an
        exception leaves the outermost ``with ctx`` block (or when
        :meth:`exit` is called with a non-zero code). They are called
        with the exception as their only argument, last registered
        first, each at most once, and before the callbacks registered
        with :meth:`call_on_close` and the resources registered with
        :meth:`with_resource` are torn down.

        ``Exit`` with code ``0`` is a success. ``Exit`` with a non-zero
        code, :exc:`Abort`, :exc:`UsageError` and any other exception
        are errors. Calling :meth:`close` directly never runs error
        callbacks. The callbacks cannot suppress the exception, which
        keeps propagating after they run.

        Can be used as a decorator.

        :param f: The function to call with the exception.
        :return: ``f`` unchanged.

        .. versionadded:: 8.6
        \"\"\"
        self._error_callbacks.append(f)
        return f

    def close(self) -> None:
>>>>>>> REPLACE
<<<<<<< SEARCH src/click/core.py
            and :meth:`with_resource` are closed before exiting.
        \"\"\"
        self.close()
        raise Exit(code)
=======
            and :meth:`with_resource` are closed before exiting.

        .. versionchanged:: 8.6
            With a non-zero ``code``, callbacks registered with
            :meth:`call_on_error` run first, before closing.
        \"\"\"
        exc = Exit(code)
        try:
            if self._is_error_exit(exc):
                self._call_error_callbacks(exc)
        finally:
            self.close()
        raise exc
>>>>>>> REPLACE
</edits>
<edits>
<<<<<<< SEARCH src/click/core.py
def batch(iterable: cabc.Iterable[V], batch_size: int) -> list[tuple[V, ...]]:
    return list(zip(*repeat(iter(iterable), batch_size), strict=False))
=======
def batch(iterable: cabc.Iterable[V], batch_size: int) -> list[tuple[V, ...]]:
    return list(zip(*repeat(iter(iterable), batch_size), strict=False))


def _is_error_exit(exc: BaseException) -> bool:
    """Return ``True`` if ``exc`` should count as a failure for
    :meth:`Context.call_on_error`. ``Exit`` with code ``0`` is success.
    """
    if isinstance(exc, Exit):
        return exc.exit_code != 0
    return True
>>>>>>> REPLACE
<<<<<<< SEARCH
    _close_callbacks: list[t.Callable[[], t.Any]]
    _depth: int
=======
    _close_callbacks: list[t.Callable[[], t.Any]]
    _error_callbacks: list[t.Callable[[BaseException], t.Any]]
    _depth: int
>>>>>>> REPLACE
<<<<<<< SEARCH
        self._close_callbacks = []
        self._depth = 0
=======
        self._close_callbacks = []
        self._error_callbacks = []
        self._depth = 0
>>>>>>> REPLACE
<<<<<<< SEARCH
        self._depth -= 1
        exit_result: bool | None = None
        if self._depth == 0:
            exit_result = self._close_with_exception_info(exc_type, exc_value, tb)
        pop_context()
=======
        self._depth -= 1
        exit_result: bool | None = None
        if self._depth == 0:
            try:
                if exc_value is not None and _is_error_exit(exc_value):
                    self._run_error_callbacks(exc_value)
            finally:
                self._error_callbacks = []
                exit_result = self._close_with_exception_info(exc_type, exc_value, tb)
        pop_context()
>>>>>>> REPLACE
<<<<<<< SEARCH
    def close(self) -> None:
=======
    def call_on_error(self, f: t.Callable[[BaseException], t.Any]) -> t.Callable[[BaseException], t.Any]:
        """Register a function to be called when the context exits with an
        error. The function receives the exception as its only argument.

        Unlike :meth:`call_on_close`, which runs on every teardown, this runs
        only when the code inside the context raised an exception (for
        example a failing command, :class:`~click.Abort`,
        :class:`~click.UsageError`, or ``Exit`` with a non-zero code). It is
        called when the outermost ``with`` block of the context closes, before
        the :meth:`call_on_close` callbacks and :meth:`with_resource` cleanup.
        Error callbacks run in reverse registration order, each at most once.
        They cannot suppress the exception.

        Can be used as a decorator.

        :param f: The function to call with the exception on error.
        """
        self._error_callbacks.append(f)
        return f

    def _run_error_callbacks(self, exc: BaseException) -> None:
        """Run and clear the registered error callbacks, last registered first.

        :meta private:
        """
        callbacks = self._error_callbacks
        self._error_callbacks = []
        while callbacks:
            callbacks.pop()(exc)

    def close(self) -> None:
>>>>>>> REPLACE
<<<<<<< SEARCH
        .. versionchanged:: 8.2
            Callbacks and context managers registered with :meth:`call_on_close`
            and :meth:`with_resource` are closed before exiting.
        """
        self.close()
        raise Exit(code)
=======
        .. versionchanged:: 8.2
            Callbacks and context managers registered with :meth:`call_on_close`
            and :meth:`with_resource` are closed before exiting.
        """
        exc = Exit(code)

        if code != 0:
            self._run_error_callbacks(exc)

        self.close()
        raise exc
>>>>>>> REPLACE
</edits>
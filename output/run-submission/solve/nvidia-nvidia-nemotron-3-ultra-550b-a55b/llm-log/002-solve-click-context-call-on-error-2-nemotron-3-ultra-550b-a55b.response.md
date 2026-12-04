
<<<<<<< SEARCH src/click/core.py
        self._close_callbacks = []
        self._depth = 0
        self._parameter_source = {}
        # Tracks whether the option that currently owns each parameter slot in
        # :attr:`params` had its ``default`` set explicitly by the user. Used to
        # tie-break feature-switch groups where multiple options share a parameter name
        # and both fall back to their default value.
        self._param_default_explicit = {}
        self._exit_stack = ExitStack()
=======
        self._close_callbacks = []
        self._error_callbacks: list[t.Callable[[BaseException], t.Any]] = []
        self._depth = 0
        self._parameter_source = {}
        # Tracks whether the option that currently owns each parameter slot in
        # :attr:`params` had its ``default`` set explicitly by the user. Used to
        # tie-break feature-switch groups where multiple options share a parameter name
        # and both fall back to their default value.
        self._param_default_explicit = {}
        self._exit_stack = ExitStack()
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
=======
    def call_on_close(self, f: t.Callable[..., t.Any]) -> t.Callable[..., t.Any]:
        """Register a function to be called when the context tears down.

        This can be used to close resources opened during the script
        execution. Resources that support Python's context manager
        protocol which would be used in a ``with`` statement should be
        registered with :meth:`with_resource` instead.

        :param f: The function to execute on teardown.
        """
        return self._exit_stack.callback(f)

    def call_on_error(
        self, f: t.Callable[[BaseException], t.Any]
    ) -> t.Callable[[BaseException], t.Any]:
        """Register a function to be called when the context tears down due to an error.

        Unlike :meth:`call_on_close`, this callback is only invoked when the context
        exits with an exception. The callback receives the exception as its only
        argument.

        The callback runs when the outermost ``with ctx:`` block exits with an error.
        Error callbacks run in reverse registration order (last registered first),
        before any callbacks registered with :meth:`call_on_close` or resources
        registered with :meth:`with_resource`.

        An error is any exception except :class:`click.exceptions.Exit` with exit
        code ``0``. This includes ``Exit`` with a non-zero code, ``Abort``,
        ``UsageError``, and any other exception.

        Error callbacks cannot suppress the exception; the original exception
        always propagates after they run.

        :param f: The function to execute on error teardown. It must accept a
            single argument, the exception instance.
        """
        self._error_callbacks.append(f)
        return f
>>>>>>> REPLACE
<<<<<<< SEARCH src/click/core.py
    def _close_with_exception_info(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        tb: TracebackType | None,
    ) -> bool | None:
        """Unwind the exit stack by calling its :meth:`__exit__` providing the exception
        information to allow for exception handling by the various resources registered
        using :meth:`with_resource`

        :return: Whatever ``exit_stack.__exit__()`` returns.
        """
        exit_result = self._exit_stack.__exit__(exc_type, exc_value, tb)
        # In case the context is reused, create a new exit stack.
        self._exit_stack = ExitStack()

        return exit_result
=======
    def _close_with_exception_info(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        tb: TracebackType | None,
    ) -> bool | None:
        """Unwind the exit stack by calling its :meth:`__exit__` providing the exception
        information to allow for exception handling by the various resources registered
        using :meth:`with_resource`.

        If an exception is being handled (and it is not a successful ``Exit(0)``),
        error callbacks registered with :meth:`call_on_error` are invoked first,
        in reverse registration order.

        :return: Whatever ``exit_stack.__exit__()`` returns.
        """
        # Run error callbacks if there was an exception (and it's not Exit(0))
        if exc_type is not None and exc_value is not None:
            is_success_exit = exc_type is Exit and getattr(exc_value, "exit_code", 1) == 0
            if not is_success_exit:
                # Run error callbacks in reverse order (last registered first)
                for callback in reversed(self._error_callbacks):
                    try:
                        callback(exc_value)
                    except Exception:
                        # Error callbacks cannot suppress the original exception.
                        # Any exception raised by an error callback is ignored.
                        pass
                # Clear error callbacks so they only run once
                self._error_callbacks.clear()

        exit_result = self._exit_stack.__exit__(exc_type, exc_value, tb)
        # In case the context is reused, create a new exit stack.
        self._exit_stack = ExitStack()

        return exit_result
>>>>>>> REPLACE
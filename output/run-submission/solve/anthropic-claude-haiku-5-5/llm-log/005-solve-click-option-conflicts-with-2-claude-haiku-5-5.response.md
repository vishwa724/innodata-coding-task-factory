<edits>
<<<<<<< SEARCH src/click/core.py
        for param in iter_params_for_processing(param_order, self.get_params(ctx)):
            _, args = param.handle_parse_result(ctx, opts, args)
=======
        for param in iter_params_for_processing(param_order, self.get_params(ctx)):
            _, args = param.handle_parse_result(ctx, opts, args)

        self._check_conflicts_with(ctx)
>>>>>>> REPLACE
<<<<<<< SEARCH src/click/core.py
    def invoke(self, ctx: Context) -> t.Any:
        """Given a context, this invokes the attached callback (if it exists)
=======
    def _check_conflicts_with(self, ctx: Context) -> None:
        """Validate the ``conflicts_with`` declarations of this command's options.

        Runs once all parameters have been processed. Only values supplied
        explicitly on the command line or through an environment variable count.

        :meta private:
        """
        if ctx.resilient_parsing:
            return

        params = self.get_params(ctx)
        names = {param.name for param in params}
        explicit = (ParameterSource.COMMANDLINE, ParameterSource.ENVIRONMENT)

        for param in params:
            if not isinstance(param, Option):
                continue

            for other_name in param.conflicts_with:
                if other_name not in names:
                    raise RuntimeError(
                        f"The option {param.name!r} declares a conflict with"
                        f" {other_name!r}, which is not a parameter of this"
                        " command."
                    )

        for param in params:
            if not isinstance(param, Option) or not param.conflicts_with:
                continue

            if ctx.get_parameter_source(param.name) not in explicit:
                continue

            for other_name in param.conflicts_with:
                if ctx.get_parameter_source(other_name) not in explicit:
                    continue

                other = next(p for p in params if p.name == other_name)
                first = param.opts[0] if param.opts else param.human_readable_name
                second = other.opts[0] if other.opts else other.human_readable_name
                raise UsageError(
                    _(
                        "Option '{option}' cannot be used together with '{conflict}'."
                    ).format(option=first, conflict=second),
                    ctx,
                )

    def invoke(self, ctx: Context) -> t.Any:
        """Given a context, this invokes the attached callback (if it exists)
>>>>>>> REPLACE
<<<<<<< SEARCH src/click/core.py
    count: bool
    allow_from_autoenv: bool
=======
    count: bool
    allow_from_autoenv: bool
    conflicts_with: tuple[str, ...]
>>>>>>> REPLACE
<<<<<<< SEARCH src/click/core.py
        deprecated: bool | str = False,
        **attrs: t.Any,
    ) -> None:
        super().__init__(
            param_decls,
            type=type,
            multiple=multiple,
=======
        deprecated: bool | str = False,
        conflicts_with: str | cabc.Sequence[str] | None = None,
        **attrs: t.Any,
    ) -> None:
        super().__init__(
            param_decls,
            type=type,
            multiple=multiple,
>>>>>>> REPLACE
<<<<<<< SEARCH src/click/core.py
        self.allow_from_autoenv = allow_from_autoenv
        self.show_default = show_default
=======
        self.allow_from_autoenv = allow_from_autoenv
        if conflicts_with is None:
            self.conflicts_with = ()
        elif isinstance(conflicts_with, str):
            self.conflicts_with = (conflicts_with,)
        else:
            self.conflicts_with = tuple(conflicts_with)
        self.show_default = show_default
>>>>>>> REPLACE
<<<<<<< SEARCH src/click/core.py
            count=self.count,
            hidden=self.hidden,
        )
        return info_dict
=======
            count=self.count,
            hidden=self.hidden,
        )
        if self.conflicts_with:
            info_dict["conflicts_with"] = list(self.conflicts_with)
        return info_dict
>>>>>>> REPLACE
<<<<<<< SEARCH src/click/core.py
    :param attrs: Other command arguments described in :class:`Parameter`.
=======
    :param conflicts_with: Name(s) of other parameters on the same command
        that this option cannot be combined with. A usage error is raised
        when both are supplied explicitly.
    :param attrs: Other command arguments described in :class:`Parameter`.
>>>>>>> REPLACE
</edits>
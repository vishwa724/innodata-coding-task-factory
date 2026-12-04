<edits>
<<<<<<< SEARCH src/click/core.py
    :param hidden: hide this option from help outputs.
    :param attrs: Other command arguments described in :class:`Parameter`.
=======
    :param hidden: hide this option from help outputs.
    :param conflicts_with: the name (or a sequence of names) of other
        parameters of the command that cannot be used together with this
        option. A usage error is raised if this option and one of them are
        both given explicitly, on the command line or through an environment
        variable.
    :param attrs: Other command arguments described in :class:`Parameter`.

    .. versionchanged:: 8.6.0
        Added the ``conflicts_with`` parameter.
>>>>>>> REPLACE
<<<<<<< SEARCH src/click/core.py
    show_envvar: bool

    def __init__(
=======
    show_envvar: bool
    conflicts_with: tuple[str, ...]

    def __init__(
>>>>>>> REPLACE
<<<<<<< SEARCH src/click/core.py
        show_envvar: bool = False,
        deprecated: bool | str = False,
        **attrs: t.Any,
=======
        show_envvar: bool = False,
        deprecated: bool | str = False,
        conflicts_with: str | cabc.Sequence[str] | None = None,
        **attrs: t.Any,
>>>>>>> REPLACE
<<<<<<< SEARCH src/click/core.py
        self.show_envvar = show_envvar

        # Phase 5: validate.
=======
        self.show_envvar = show_envvar

        if conflicts_with is None:
            self.conflicts_with = ()
        elif isinstance(conflicts_with, str):
            self.conflicts_with = (conflicts_with,)
        else:
            self.conflicts_with = tuple(conflicts_with)

        # Phase 5: validate.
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
    def parse_args(self, ctx: Context, args: list[str]) -> list[str]:
        if not args and self.no_args_is_help and not ctx.resilient_parsing:
            raise NoArgsIsHelpError(ctx)

        parser = self.make_parser(ctx)
=======
    def _check_conflicts(self, ctx: Context) -> None:
        """Fail if two conflicting options were both given explicitly.

        Raises :class:`RuntimeError` if a ``conflicts_with`` entry names a
        parameter that does not exist on this command. Skipped entirely
        during resilient parsing.
        """
        if ctx.resilient_parsing:
            return

        params = self.get_params(ctx)
        by_name: dict[str, Parameter] = {}

        for param in params:
            by_name.setdefault(param.name, param)

        for param in params:
            if not isinstance(param, Option):
                continue

            for name in param.conflicts_with:
                if name not in by_name:
                    raise RuntimeError(
                        f"Option {param.name!r} declares a conflict with"
                        f" {name!r}, which is not a parameter of this command."
                    )

        explicit = (ParameterSource.COMMANDLINE, ParameterSource.ENVIRONMENT)

        for param in params:
            if not isinstance(param, Option) or not param.conflicts_with:
                continue

            if ctx.get_parameter_source(param.name) not in explicit:
                continue

            for name in param.conflicts_with:
                if ctx.get_parameter_source(name) not in explicit:
                    continue

                other = by_name[name]
                first = param.opts[0] if param.opts else param.human_readable_name
                second = other.opts[0] if other.opts else other.human_readable_name
                raise UsageError(
                    _("Option '{first}' cannot be used together with '{second}'.").format(
                        first=first, second=second
                    ),
                    ctx,
                )

    def parse_args(self, ctx: Context, args: list[str]) -> list[str]:
        if not args and self.no_args_is_help and not ctx.resilient_parsing:
            raise NoArgsIsHelpError(ctx)

        parser = self.make_parser(ctx)
>>>>>>> REPLACE
<<<<<<< SEARCH src/click/core.py
            _, args = param.handle_parse_result(ctx, opts, args)

=======
            _, args = param.handle_parse_result(ctx, opts, args)

        self._check_conflicts(ctx)

>>>>>>> REPLACE
</edits>
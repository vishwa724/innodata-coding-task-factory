<edits>
<<<<<<< SEARCH src/click/core.py
    def format_options(self, ctx: Context, formatter: HelpFormatter) -> None:
        """Writes all the options into the formatter if they exist."""
        opts = []
        for param in self.get_params(ctx):
            rv = param.get_help_record(ctx)
            if rv is not None and not isinstance(param, Argument):
                opts.append(rv)

        if opts:
            with formatter.section(_("Options")):
                formatter.write_dl(opts)
=======
    def format_options(self, ctx: Context, formatter: HelpFormatter) -> None:
        """Writes all the options into the formatter if they exist.

        Options without a :attr:`Option.help_group` are listed in the
        ``Options`` section. Options sharing a ``help_group`` are listed in
        their own section, headed by the group name, in order of first use.
        """
        opts: list[tuple[str, str]] = []
        groups: dict[str, list[tuple[str, str]]] = {}

        for param in self.get_params(ctx):
            rv = param.get_help_record(ctx)

            if rv is None or isinstance(param, Argument):
                continue

            group: str | None = getattr(param, "help_group", None)

            if group is None:
                opts.append(rv)
            else:
                groups.setdefault(group, []).append(rv)

        if opts:
            with formatter.section(_("Options")):
                formatter.write_dl(opts)

        for group_name, group_rows in groups.items():
            with formatter.section(group_name):
                formatter.write_dl(group_rows)
>>>>>>> REPLACE
<<<<<<< SEARCH src/click/core.py
    :param hidden: hide this option from help outputs.
    :param attrs: Other command arguments described in :class:`Parameter`.
=======
    :param hidden: hide this option from help outputs.
    :param help_group: render this option in its own section of the help
        page, headed by this string exactly as given (followed by a
        ``:``). Options sharing the same group are listed together, in
        declaration order. ``None`` keeps the option in the ``Options``
        section.
    :param attrs: Other command arguments described in :class:`Parameter`.
>>>>>>> REPLACE
<<<<<<< SEARCH src/click/core.py
    count: bool
    allow_from_autoenv: bool
=======
    count: bool
    help_group: str | None
    allow_from_autoenv: bool
>>>>>>> REPLACE
<<<<<<< SEARCH src/click/core.py
        show_envvar: bool = False,
        deprecated: bool | str = False,
        **attrs: t.Any,
    ) -> None:
        super().__init__(
            param_decls,
            type=type,
=======
        show_envvar: bool = False,
        deprecated: bool | str = False,
        help_group: str | None = None,
        **attrs: t.Any,
    ) -> None:
        super().__init__(
            param_decls,
            type=type,
>>>>>>> REPLACE
<<<<<<< SEARCH src/click/core.py
        self.show_envvar = show_envvar

        # Phase 5: validate.
=======
        self.show_envvar = show_envvar
        self.help_group = help_group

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
        if self.help_group is not None:
            info_dict["help_group"] = self.help_group
        return info_dict
>>>>>>> REPLACE
</edits>
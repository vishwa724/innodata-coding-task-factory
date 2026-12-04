<edits>
<<<<<<< SEARCH src/click/core.py
        opts = []
        for param in self.get_params(ctx):
            rv = param.get_help_record(ctx)
            if rv is not None and not isinstance(param, Argument):
                opts.append(rv)

        if opts:
            with formatter.section(_("Options")):
                formatter.write_dl(opts)
=======
        opts = []
        grouped: dict[str, list[tuple[str, str]]] = {}
        help_option = self.get_help_option(ctx)

        for param in self.get_params(ctx):
            if isinstance(param, Argument):
                continue

            rv = param.get_help_record(ctx)

            if rv is None:
                continue

            group = (
                getattr(param, "help_group", None)
                if isinstance(param, Option) and param is not help_option
                else None
            )

            if group is None:
                opts.append(rv)
            else:
                grouped.setdefault(group, []).append(rv)

        if opts:
            with formatter.section(_("Options")):
                formatter.write_dl(opts)

        for group_name, group_opts in grouped.items():
            with formatter.section(group_name):
                formatter.write_dl(group_opts)
>>>>>>> REPLACE
<<<<<<< SEARCH src/click/core.py
    :param hidden: hide this option from help outputs.
    :param attrs: Other command arguments described in :class:`Parameter`.

    .. versionchanged:: 8.4.0
        Non-basic ``flag_value`` types
=======
    :param hidden: hide this option from help outputs.
    :param help_group: list this option under a section with this heading in
        the help output, instead of the default ``Options`` section. Options
        sharing the same value are listed together, after the ``Options``
        section, in order of first use. The automatic help option is never
        grouped.
    :param attrs: Other command arguments described in :class:`Parameter`.

    .. versionchanged:: 8.6.0
        Added the ``help_group`` parameter.

    .. versionchanged:: 8.4.0
        Non-basic ``flag_value`` types
>>>>>>> REPLACE
<<<<<<< SEARCH src/click/core.py
    hide_input: bool
    hidden: bool

    _flag_needs_value: bool
=======
    hide_input: bool
    hidden: bool
    help_group: str | None

    _flag_needs_value: bool
>>>>>>> REPLACE
<<<<<<< SEARCH src/click/core.py
        hidden: bool = False,
        show_choices: bool = True,
        show_envvar: bool = False,
        deprecated: bool | str = False,
        **attrs: t.Any,
    ) -> None:
=======
        hidden: bool = False,
        show_choices: bool = True,
        show_envvar: bool = False,
        deprecated: bool | str = False,
        help_group: str | None = None,
        **attrs: t.Any,
    ) -> None:
>>>>>>> REPLACE
<<<<<<< SEARCH src/click/core.py
        self.prompt_required = prompt_required
        self.hide_input = hide_input
        self.hidden = hidden

        # Phase 2: flag-kind inference.
=======
        self.prompt_required = prompt_required
        self.hide_input = hide_input
        self.hidden = hidden
        self.help_group = help_group

        # Phase 2: flag-kind inference.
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
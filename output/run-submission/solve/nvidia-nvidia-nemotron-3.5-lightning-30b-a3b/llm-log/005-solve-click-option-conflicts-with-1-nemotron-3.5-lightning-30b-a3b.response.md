<<<<<<< SEARCH src/click/core.py
    def __init__(
        self,
        param_decls: cabc.Sequence[str] | None = None,
        show_default: bool | str | None = None,
        prompt: bool | str = False,
        confirmation_prompt: bool | str = False,
        prompt_required: bool = True,
        hide_input: bool = False,
        is_flag: bool | None = None,
        flag_value: t.Any = UNSET,
        multiple: bool = False,
        count: bool = False,
        allow_from_autoenv: bool = True,
        type: types.ParamType[t.Any] | t.Any | None = None,
        help: str | None = None,
        hidden: bool = False,
        show_choices: bool = True,
        show_envvar: bool = False,
        deprecated: bool | str = False,
        **attrs: t.Any,
    ) -> None:
=======
    def __init__(
        self,
        param_decls: cabc.Sequence[str] | None = None,
        show_default: bool | str | None = None,
        prompt: bool | str = False,
        confirmation_prompt: bool | str = False,
        prompt_required: bool = True,
        hide_input: bool = False,
        is_flag: bool | None = None,
        flag_value: t.Any = UNSET,
        multiple: bool = False,
        count: bool = False,
        allow_from_autoenv: bool = True,
        type: types.ParamType[t.Any] | t.Any | None = None,
        help: str | None = None,
        hidden: bool = False,
        show_choices: bool = True,
        show_envvar: bool = False,
        deprecated: bool | str = False,
        conflicts_with: str | cabc.Sequence[str] | None = None,
        **attrs: t.Any,
    ) -> None:
        super().__init__(
            param_decls,
            type=type,
            multiple=multiple,
            deprecated=deprecated,
            help=help,
            **attrs,
        )

        # Phase 1: prompt-related attributes. ``_infer_flag_kind`` reads ``self.prompt``
        # and ``self.prompt_required`` so this must run first.
        if prompt is True:
            if not self.name:
                raise TypeError('name' is required with 'prompt=True'.)

            prompt_text = self.name.replace("_", " ").capitalize()
        elif prompt is False:
            prompt_text = None
        else:
            prompt_text = prompt

        self.prompt = prompt_text
        self.confirmation_prompt = confirmation_prompt
        self.prompt_required = prompt_required
        self.hide_input = hide_input
        self.hidden = hidden

        # Phase 2: flag-kind inference.
        self.is_flag, self._flag_needs_value = self._infer_flag_kind(
            is_flag, flag_value
        )

        # Phase 3: type inference. Override the type set by :meth:`Parameter.__init__`
        # when this option is a flag or a count.
        self.type = self._pick_type(type, flag_value, count, self.is_flag)

        # Phase 4: store the raw ``flag_value`` and ``count`` settings.
        # ``self.flag_value`` and ``self.default`` deliberately keep the :data:`UNSET`
        # sentinel when the user didn't pass them. Auto-derived values are resolved
        # lazily in :meth:`_resolve_lazy_default` and :meth:`to_info_dict` (the introspection path)
        # so the two views cannot drift apart. Keeping the raw values means ``is UNSET`` reliably
        # answers "did the user pass this?", and any future feature needing the same distinction can
        # reuse it without reintroducing parallel "was it explicit?" tracking.
        self.flag_value = flag_value
        self.count = count
        if count and self.default is UNSET:
            self.default = 0

        self.allow_from_autoenv = allow_from_autoenv
        self.show_default = show_default
        self.show_choices = show_choices
        self.show_envvar = show_envvar

        # Store conflicts_with
        if conflicts_with is None:
            self.conflicts_with = ()
        elif isinstance(conflicts_with, str):
            self.conflicts_with = (conflicts_with,)
        else:
            self.conflicts_with = tuple(conflicts_with)

        # Phase 5: validate.
        self._validate(prompt, deprecated)
=======
<<<<<<< SEARCH src/click/core.py
        self.show_envvar = show_envvar

        # Phase 5: validate.
        self._validate(prompt, deprecated)
=======
        self.show_envvar = show_envvar

        # Store conflicts_with
        if conflicts_with is None:
            self.conflicts_with = ()
        elif isinstance(conflicts_with, str):
            self.conflicts_with = (conflicts_with,)
        else:
            self.conflicts_with = tuple(conflicts_with)

        # Phase 5: validate.
        self._validate(prompt, deprecated)
=======
<<<<<<< SEARCH src/click/core.py
    def to_info_dict(self) -> dict[str, t.Any]:
        info_dict = super().to_info_dict()
        info_dict.update(
            default=self._hide_unset(self._resolve_lazy_default(self.default)),
            prompt=self.prompt,
            is_flag=self.is_flag,
            flag_value=self.flag_activation_value,
            count=self.count,
            hidden=self.hidden,
        )
        return info_dict
=======
    def to_info_dict(self) -> dict[str, t.Any]:
        info_dict = super().to_info_dict()
        info_dict.update(
            default=self._hide_unset(self._resolve_lazy_default(self.default)),
            prompt=self.prompt,
            is_flag=self.is_flag,
            flag_value=self.flag_activation_value,
            count=self.count,
            hidden=self.hidden,
        )
        if self.conflicts_with:
            info_dict["conflicts_with"] = list(self.conflicts_with)
        return info_dict
=======
<<<<<<< SEARCH src/click/core.py
    def add_to_parser(self, parser: _OptionParser, ctx: Context) -> None:
        parser.add_argument(dest=self.name, nargs=self.nargs, obj=self)


def __getattr__(name: str) -> object:
=======
    def add_to_parser(self, parser: _OptionParser, ctx: Context) -> None:
        parser.add_argument(dest=self.name, nargs=self.nargs, obj=self)


def _check_conflicts(ctx: Context) -> None:
    """Check for mutually exclusive options."""
    if ctx.resilient_parsing:
        return

    params = ctx.command.get_params(ctx)
    name_to_param = {param.name: param for param in params}

    # First pass: check for unknown names in conflicts_with
    for param in params:
        if isinstance(param, Option) and param.conflicts_with:
            for conflict_name in param.conflicts_with:
                if conflict_name not in name_to_param:
                    raise RuntimeError(
                        f"Unknown parameter {conflict_name!r} in conflicts_with"
                    )

    # Second pass: check for actual conflicts
    for param in params:
        if not isinstance(param, Option) or not param.conflicts_with:
            continue

        # Check if this option was explicitly supplied
        source = ctx.get_parameter_source(param.name)
        if source not in (ParameterSource.COMMANDLINE, ParameterSource.ENVIRONMENT):
            continue

        # Check each conflict name in order
        for conflict_name in param.conflicts_with:
            conflicting_param = name_to_param.get(conflict_name)
            if conflicting_param is None:
                # This shouldn't happen since we checked above, but just in case
                continue

            # Check if the conflicting parameter was explicitly supplied
            conflicting_source = ctx.get_parameter_source(conflicting_param.name)
            if conflicting_source not in (ParameterSource.COMMANDLINE, ParameterSource.ENVIRONMENT):
                continue

            # Found a conflict! Raise UsageError.
            param_name = param.opts[0] if param.opts else param.human_readable_name
            conflicting_name = (
                conflicting_param.opts[0] if conflicting_param.opts else conflicting_param.human_readable_name
            )

            raise UsageError(
                f"Option '{param_name}' cannot be used together with '{conflicting_name}'.",
                ctx,
            )


def __getattr__(name: str) -> object:
=======
<<<<<<< SEARCH src/click/core.py
    ctx.args = args
    ctx._opt_prefixes.update(parser._opt_prefixes)
    return args
=======
    _check_conflicts(ctx)

    ctx.args = args
    ctx._opt_prefixes.update(parser._opt_prefixes)
    return args
=======
<<<<<<< SEARCH src/click/core.py
    def add_to_parser(self, parser: _OptionParser, ctx: Context) -> None:
        parser.add_argument(dest=self.name, nargs=self.nargs, obj=self)


def __getattr__(name: str) -> object:
=======
    def add_to_parser(self, parser: _OptionParser, ctx: Context) -> None:
        parser.add_argument(dest=self.name, nargs=self.nargs, obj=self)


def _check_conflicts(ctx: Context) -> None:
    """Check for mutually exclusive options."""
    if ctx.resilient_parsing:
        return

    params = ctx.command.get_params(ctx)
    name_to_param = {param.name: param for param in params}

    # First pass: check for unknown names in conflicts_with
    for param in params:
        if isinstance(param, Option) and param.conflicts_with:
            for conflict_name in param.conflicts_with:
                if conflict_name not in name_to_param:
                    raise RuntimeError(
                        f"Unknown parameter {conflict_name!r} in conflicts_with"
                    )

    # Second pass: check for actual conflicts
    for param in params:
        if not isinstance(param, Option) or not param.conflicts_with:
            continue

        # Check if this option was explicitly supplied
        source = ctx.get_parameter_source(param.name)
        if source not in (ParameterSource.COMMANDLINE, ParameterSource.ENVIRONMENT):
            continue

        # Check each conflict name in order
        for conflict_name in param.conflicts_with:
            conflicting_param = name_to_param.get(conflict_name)
            if conflicting_param is None:
                # This shouldn't happen since we checked above, but just in case
                continue

            # Check if the conflicting parameter was explicitly supplied
            conflicting_source = ctx.get_parameter_source(conflicting_param.name)
            if conflicting_source not in (ParameterSource.COMMANDLINE, ParameterSource.ENVIRONMENT):
                continue

            # Found a conflict! Raise UsageError.
            param_name = param.opts[0] if param.opts else param.human_readable_name
            conflicting_name = (
                conflicting_param.opts[0] if conflicting_param.opts else conflicting_param.human_readable_name
            )

            raise UsageError(
                f"Option '{param_name}' cannot be used together with '{conflicting_name}'.",
                ctx,
            )


def __getattr__(name: str) -> object:
=======
<<<<<<< SEARCH src/click/core.py
    ctx.args = args
    ctx._opt_prefixes.update(parser._opt_prefixes)
    return args
=======
    _check_conflicts(ctx)

    ctx.args = args
    ctx._opt_prefixes.update(parser._opt_prefixes)
    return args
=======
>>>>>>> REPLACE
=======
    ctx.args = args
    ctx._opt_prefixes.update(parser._opt_prefixes)
    return args
>>>>>>> REPLACE
</edits>
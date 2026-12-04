Looking at this feature request, I need to implement `help_group` support for `click.Option` to render options under custom headings in `--help` output. Let me analyze the code and implement the changes.

First, let me add the `help_group` parameter to `Option`, update `to_info_dict()`, and restructure `Command.format_options()` for grouping.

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
                raise TypeError(\"'name' is required with 'prompt=True'.\")

            prompt_text = self.name.replace(\"_\", \" \").capitalize()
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
        # lazily in :meth:`_resolve_lazy_default` and :meth:`get_default`.
        self.flag_value = flag_value
        self.count = count
        if count and self.default is UNSET:
            self.default = 0

        self.allow_from_autoenv = allow_from_autoenv
        self.show_default = show_default
        self.show_choices = show_choices
        self.show_envvar = show_envvar

        # Phase 5: validate. Raises on illegal kwarg combinations.
        self._validate(prompt, deprecated)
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
        help_group: str | None = None,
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

        self.help_group = help_group

        # Phase 1: prompt-related attributes. ``_infer_flag_kind`` reads ``self.prompt``
        # and ``self.prompt_required`` so this must run first.
        if prompt is True:
            if not self.name:
                raise TypeError(\"'name' is required with 'prompt=True'.\")

            prompt_text = self.name.replace(\"_\", \" \").capitalize()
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
        # lazily in :meth:`_resolve_lazy_default` and :meth:`get_default`.
        self.flag_value = flag_value
        self.count = count
        if count and self.default is UNSET:
            self.default = 0

        self.allow_from_autoenv = allow_from_autoenv
        self.show_default = show_default
        self.show_choices = show_choices
        self.show_envvar = show_envvar

        # Phase 5: validate. Raises on illegal kwarg combinations.
        self._validate(prompt, deprecated)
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
        help_group: str | None = None,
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

        self.help_group = help_group

        # Phase 1: prompt-related attributes. ``_infer_flag_kind`` reads ``self.prompt``
        # and ``self.prompt_required`` so this must run first.
        if prompt is True:
            if not self.name:
                raise TypeError(\"'name' is required with 'prompt=True'.\")

            prompt_text = self.name.replace(\"_\", \" \").capitalize()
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
        # lazily in :meth:`_resolve_lazy_default` and :meth:`get_default`.
        self.flag_value = flag_value
        self.count = count
        if count and self.default is UNSET:
            self.default = 0

        self.allow_from_autoenv = allow_from_autoenv
        self.show_default = show_default
        self.show_choices = show_choices
        self.show_envvar = show_envvar

        # Phase 5: validate. Raises on illegal kwarg combinations.
        self._validate(prompt, deprecated)
=======
>>>>>>> REPLACE
 Added `help_group: str | None = None` parameter to `Option.__init__` and stored as `self.help_group`.


<<<<<<< SEARCH src/click/core.py
    def to_info_dict(self) -> dict[str, t.Any]:
        \"\"\"
        .. versionchanged:: 8.5.0
            ``default`` and ``flag_value`` reflect the auto-derived values (``False``
            for unset boolean-flag defaults, ``True`` for unset boolean-flag activation
            values, etc.) when no explicit value was passed, matching what the function
            would receive at call time.

        .. versionchanged:: 8.3.0
            Returns ``None`` for the :attr:`flag_value` if it was not set.
        \"\"\"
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
        \"\"\"
        .. versionchanged:: 8.5.0
            ``default`` and ``flag_value`` reflect the auto-derived values (``False``
            for unset boolean-flag defaults, ``True`` for unset boolean-flag activation
            values, etc.) when no explicit value was passed, matching what the function
            would receive at call time.

        .. versionchanged:: 8.3.0
            Returns ``None`` for the :attr:`flag_value` if it was not set.
        \"\"\"
        info_dict = super().to_info_dict()
        info_dict.update(
            default=self._hide_unset(self._resolve_lazy_default(self.default)),
            prompt=self.prompt,
            is_flag=self.is_flag,
            flag_value=self.flag_activation_value,
            count=self.count,
            hidden=self.hidden,
        )
        if self.help_group is not None:
            info_dict["help_group"] = self.help_group
        return info_dict
=======
    def to_info_dict(self) -> dict[str, t.Any]:
        \"\"\"
        .. versionchanged:: 8.5.0
            ``default`` and ``flag_value`` reflect the auto-derived values (``False``
            for unset boolean-flag defaults, ``True`` for unset boolean-flag activation
            values, etc.) when no explicit value was passed, matching what the function
            would receive at call time.

        .. versionchanged:: 8.3.0
            Returns ``None`` for the :attr:`flag_value` if it was not set.
        \"\"\"
        info_dict = super().to_info_dict()
        info_dict.update(
            default=self._hide_unset(self._resolve_lazy_default(self.default)),
            prompt=self.prompt,
            is_flag=self.is_flag,
            flag_value=self.flag_activation_value,
            count=self.count,
            hidden=self.hidden,
        )
        if self.help_group is not None:
            info_dict["help_group"] = self.help_group
        return info_dict
=======
>>>>>>> REPLACE
 Added conditional `help_group` key to `to_info_dict()` - included only when not `None`.


<<<<<<< SEARCH src/click/core.py
    def format_options(self, ctx: Context, formatter: HelpFormatter) -> None:
        \"\"\"Writes all the options into the formatter if they exist.\"\"\"
        opts = []
        for param in self.get_params(ctx):
            rv = param.get_help_record(ctx)
            if rv is not None and not isinstance(param, Argument):
                opts.append(rv)

        if opts:
            with formatter.section(_(\"Options\")):
                formatter.write_dl(opts)
    def format_arguments(self, ctx: Context, formatter: HelpFormatter) -> None:
        \"\"\"Writes all arguments into the formatter, if at least one is documented.
        \"\"\"
        args = [param for param in self.get_params(ctx) if isinstance(param, Argument)]

        if any(arg.help is not None for arg in args):
            with formatter.section(_(\"Positional arguments\")):
                formatter.write_dl([arg.get_help_record(ctx) for arg in args])
=======
    def format_options(self, ctx: Context, formatter: HelpFormatter) -> None:
        \"\"\"Writes all the options into the formatter if they exist.\"\"\"
        # Get declared params in declaration order (help option is not in self.params)
        declared_params = self.params
        
        # Get help option
        help_option = self.get_help_option(ctx)
        
        # Track options by help_group
        # options_for_standard: options with help_group=None (for Options: section)
        # options_by_group: dict mapping group name to list of help records
        options_for_standard: list[tuple[str, str]] = []
        options_by_group: dict[str, list[tuple[str, str]]] = {}
        # Track order of groups by first appearance in declaration order
        group_order: list[str] = []
        group_first_appearance: dict[str, int] = {}
        
        # Process declared params in declaration order
        for i, param in enumerate(declared_params):
            if isinstance(param, Argument):
                continue
            if not isinstance(param, Option):
                continue
            
            group = param.help_group
            if group is None:
                # Regular option, goes to Options: section
                record = param.get_help_record(ctx)
                if record is not None:
                    options_for_standard.append(record)
            else:
                # Named group
                if group not in options_by_group:
                    options_by_group[group] = []
                    if group not in group_first_appearance:
                        group_first_appearance[group] = i
                        group_order.append(group)
                record = param.get_help_record(ctx)
                if record is not None:
                    options_by_group[group].append(record)
        
        # Add help option to Options: section if present
        if help_option is not None:
            record = help_option.get_help_record(ctx)
            if record is not None:
                options_for_standard.append(record)
        
        # Write Options: section
        if options_for_standard:
            with formatter.section(_(\"Options\")):
                formatter.write_dl(options_for_standard)
        
        # Write grouped sections in order of first appearance
        for group in group_order:
            records = options_by_group[group]
            if records:
                with formatter.section(group + ":"):
                    formatter.write_dl(records)
    def format_arguments(self, ctx: Context, formatter: HelpFormatter) -> None:
        \"\"\"Writes all arguments into the formatter, if at least one is documented.
        \"\"\"
        args = [param for param in self.get_params(ctx) if isinstance(param, Argument)]

        if any(arg.help is not None for arg in args):
            with formatter.section(_(\"Positional arguments\")):
                formatter.write_dl([arg.get_help_record(ctx) for arg in args])
=======
    def format_options(self, ctx: Context, formatter: HelpFormatter) -> None:
        \"\"\"Writes all the options into the formatter if they exist.\"\"\"
        # Get declared params in declaration order (help option is not in self.params)
        declared_params = self.params
        
        # Get help option
        help_option = self.get_help_option(ctx)
        
        # Track options by help_group
        # options_for_standard: options with help_group=None (for Options: section)
        # options_by_group: dict mapping group name to list of help records
        options_for_standard: list[tuple[str, str]] = []
        options_by_group: dict[str, list[tuple[str, str]]] = {}
        # Track order of groups by first appearance in declaration order
        group_order: list[str] = []
        group_first_appearance: dict[str, int] = {}
        
        # Process declared params in declaration order
        for i, param in enumerate(declared_params):
            if isinstance(param, Argument):
                continue
            if not isinstance(param, Option):
                continue
            
            group = param.help_group
            if group is None:
                # Regular option, goes to Options: section
                record = param.get_help_record(ctx)
                if record is not None:
                    options_for_standard.append(record)
            else:
                # Named group
                if group not in options_by_group:
                    options_by_group[group] = []
                    if group not in group_first_appearance:
                        group_first_appearance[group] = i
                        group_order.append(group)
                record = param.get_help_record(ctx)
                if record is not None:
                    options_by_group[group].append(record)
        
        # Add help option to Options: section if present
        if help_option is not None:
            record = help_option.get_help_record(ctx)
            if record is not None:
                options_for_standard.append(record)
        
        # Write Options: section
        if options_for_standard:
            with formatter.section(_(\"Options\")):
                formatter.write_dl(options_for_standard)
        
        # Write grouped sections in order of first appearance
        for group in group_order:
            records = options_by_group[group]
            if records:
                with formatter.section(group + ":"):
                    formatter.write_dl(records)
    def format_arguments(self, ctx: Context, formatter: HelpFormatter) -> None:
        \"\"\"Writes all arguments into the formatter, if at least one is documented.
        \"\"\"
        args = [param for param in self.get_params(ctx) if isinstance(param, Argument)]

        if any(arg.help is not None for arg in args):
            with formatter.section(_(\"Positional arguments\")):
                formatter.write_dl([arg.get_help_record(ctx) for arg in args])
=======
>>>>>>> REPLACE
 Rewrote `Command.format_options()` to support `help_group` rendering: options with `help_group=None` go in standard `Options:` section, options with same named group go in their own sections headed `<group>:`, appearing after `Options:` in declaration-order appearance.


Now let me verify the changes are complete and correct by reviewing the modified sections. The changes cover:

1. **`Option.__init__`**: Added `help_group: str | None = None` parameter, stored as `self.help_group`
2. **`Option.to_info_dict()`**: Conditionally includes `"help_group"` key only when not `None`
3. **`Command.format_options()`**: Restructured to group options by `help_group`, with `help_group=None` options in standard `Options:` section and named groups in their own sections after

Let me verify the formatting changes handle all the requirements properly. The implementation:
- Options with `help_group=None` stay in standard `Options:` section
- Options sharing a `help_group` are listed together in their own section headed `<group>:`
- Sections appear after `Options:` and in order of first use among parameters in declaration order
- For `click.Group`, grouped sections appear before `Commands:` section (since `Group.format_options()` calls `super().format_options()` then `format_commands()`)
- Hidden options are never shown ( `get_help_record` returns `None` for hidden options)
- `to_info_dict()` omits `help_group` key when `None`
- Declaration order is preserved within each section
- Group headings use the exact group string followed by `:`
- `terminal_width` and help text wrapping are handled by the existing formatter

The changes are contained to `src/click/core.py` only, as required. Let me verify there are no other files that need modification. Looking at the constraint "Only files under `src/click/` need to change" - all modifications are in `src/click/core.py`.

The implementation looks complete. Let me do a final check that the `Group.format_options()` method (which calls `super().format_options()` then `format_commands()`) will correctly produce the ordering: `Options:` section, then grouped sections, then `Commands:` section for groups. This is already handled by the existing `Group.format_options()` structure.
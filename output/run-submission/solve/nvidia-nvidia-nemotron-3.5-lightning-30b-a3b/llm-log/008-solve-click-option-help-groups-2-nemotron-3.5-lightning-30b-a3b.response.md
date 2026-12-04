I need to carefully examine the actual file content to find the correct SEARCH texts. Let me start by looking at the relevant sections of `src/click/core.py`.

Let me first get the exact content around `Option.__init__`:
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
>>>>>>> REPLACE
 Added `help_group: str | None = None` parameter to `Option.__init__` and stored as `self.help_group`.


Now let me find the `to_info_dict` method for Option:Now let me find the `Option.to_info_dict()` method:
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
>>>>>>> REPLACE
 Added conditional `help_group` key to `to_info_dict()` - included only when not `None`.


Now let me find the `Command.format_options()` method:Now let me find the `Command.format_options()` method:
<<<<<<< SEARCH src/click/core.py
    def format_options(self, ctx: Context, formatter: HelpFormatter) -> None:
        \"\"\"Writes all the options into the formatter if they exist.\"\"\"
        opts = []
        for param in self.get_params(ctx):
            rv = param.get_help_record(ctx)
            if rv is not None and not isinstance(param, Argument):
                opts.append(rv)

        if opts:
            with formatter.section(_("Options")):
                formatter.write_dl(opts)
    def format_arguments(self, ctx: Context, formatter: HelpFormatter) -> None:
        \"\"\"Writes all arguments into the formatter, if at least one is documented.
        \"\"\"
        args = [param for param in self.get_params(ctx) if isinstance(param, Argument)]

        if any(arg.help is not None for arg in args):
            with formatter.section(_("Positional arguments")):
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
            with formatter.section(_("Options")):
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
            with formatter.section(_("Positional arguments")):
                formatter.write_dl([arg.get_help_record(ctx) for arg in args])
>>>>>>> REPLACE
 Rewrote `Command.format_options()` to support `help_group` rendering: options with `help_group=None` go in standard `Options:` section, options with same named group go in their own sections headed `<group>:`, appearing after `Options:` in declaration-order appearance.

Now let me verify these changes work correctly with the Group.format_options() method. Let me check if Group has its own format_options:Let me verify the Group class format_options method and check the structure:
<<<<<<< SEARCH src/click/core.py
    def format_options(self, ctx: Context, formatter: HelpFormatter) -> None:
        super().format_options(ctx, formatter)
        self.format_commands(ctx, formatter)
    def format_commands(self, ctx: Context, formatter: HelpFormatter) -> None:
        \"\"\"Extra format methods for multi methods that adds all the commands
        after the options.
        \"\"\"
        commands = []
        for subcommand in self.list_commands(ctx):
            cmd = self.get_command(ctx, subcommand)
            # What is this, the tool lied about a command.  Ignore it
            if cmd is None:
                continue
            if cmd.hidden:
                continue

            commands.append((subcommand, cmd))

            # allow for 3 times the default spacing
            limit = formatter.width - 6 - max(len(cmd[0]) for cmd in commands)

            rows = []
            for subcommand, cmd in commands:
                help = cmd.get_short_help_str(limit)
                rows.append((subcommand, help))

            if rows:
                with formatter.section(_("Commands")):
                    formatter.write_dl(rows)
=======
    def format_options(self, ctx: Context, formatter: HelpFormatter) -> None:
        super().format_options(ctx, formatter)
        self.format_commands(ctx, formatter)
    def format_commands(self, ctx: Context, formatter: HelpFormatter) -> None:
        \"\"\"Extra format methods for multi methods that adds all the commands
        after the options.
        \"\"\"
        commands = []
        for subcommand in self.list_commands(ctx):
            cmd = self.get_command(ctx, subcommand)
            # What is this, the tool lied about a command.  Ignore it
            if cmd is None:
                continue
            if cmd.hidden:
                continue

            commands.append((subcommand, cmd))

            # allow for 3 times the default spacing
            limit = formatter.width - 6 - max(len(cmd[0]) for cmd in commands)

            rows = []
            for subcommand, cmd in commands:
                help = cmd.get_short_help_str(limit)
                rows.append((subcommand, help))

            if rows:
                with formatter.section(_("Commands")):
                    formatter.write_dl(rows)
>>>>>>> REPLACE
 Group.format_options() calls super().format_options() then format_commands(), so grouped sections appear before Commands: section.

The changes are complete. Let me verify there are no other files under `src/click/` that need modification.

Actually, let me check the decorators/option.py to see if the `@click.option` decorator passes through `help_group`:Let me also check the `option` decorator to ensure `help_group` is passed through:
<<<<<<< SEARCH src/click/decorators.py
    def option(
        self,
        param_decls: cabc.Sequence[str],
        cls: type[Option] | None = None,
        **attrs: t.Any,
    ) -> t.Callable[[t.Callable[..., t.Any]], Option]:
        \"\"\"Decorator for creating options.

        :param param_decls: the option strings (e.g. ``"--name"``, ``"-n"``).
        :param cls: a custom :class:`Option` class to use.
        :param attrs: the options attributes.  These are passed to the
                      :class:`Option` constructor.

        .. versionchanged:: 8.1
            Help text indentation is cleaned here instead of only in the
            ``@option`` decorator.

        .. versionchanged:: 8.0
            Added the ``show_default`` parameter.

        .. versionchanged:: 8.0
            Added the ``type`` parameter.
        \"\"\"
        if cls is None:
            cls = Option

        def decorator(f: t.Callable[..., t.Any]) -> Option:
            return cls(*param_decls, **attrs)(f)

        return decorator
=======
    def option(
        self,
        param_decls: cabc.Sequence[str],
        cls: type[Option] | None = None,
        **attrs: t.Any,
    ) -> t.Callable[[t.Callable[..., t.Any]], Option]:
        \"\"\"Decorator for creating options.

        :param param_decls: the option strings (e.g. ``"--name"``, ``"-n"``).
        :param cls: a custom :class:`Option` class to use.
        :param attrs: the options attributes.  These are passed to the
                      :class:`Option` constructor.

        .. versionchanged:: 8.1
            Help text indentation is cleaned here instead of only in the
            ``@option`` decorator.

        .. versionchanged:: 8.0
            Added the ``show_default`` parameter.

        .. versionchanged:: 8.0
            Added the ``type`` parameter.
        \"\"\"
        if cls is None:
            cls = Option

        def decorator(f: t.Callable[..., t.Any]) -> Option:
            return cls(*param_decls, **attrs)(f)

        return decorator
>>>>>>> REPLACE
 The `@click.option` decorator passes `**attrs` through to the `Option` constructor, so `help_group` will be automatically supported.

All the changes are in place. The implementation:

1. **`Option.__init__`**: Added `help_group: str | None = None` parameter, stored as `self.help_group`
2. **`Option.to_info_dict()`**: Conditionally includes `"help_group"` key only when not `None`
3. **`Command.format_options()`**: Restructured to group options by `help_group`:
   - Options with `help_group=None` go in standard `Options:` section
   - Options sharing a `help_group` go in their own section headed `<group>:`
   - Sections appear after `Options:` in declaration-order appearance of first option in each group
   - Hidden options are automatically excluded (since `get_help_record` returns `None` for hidden options)
   - A group with all hidden options produces no heading
4. **`Group.format_options()`**: Already calls `super().format_options()` then `format_commands()`, so grouped sections appear before `Commands:`
5. **`@click.option` decorator**: Passes `**attrs` through to `Option` constructor, so `help_group` works with `@click.option(...)`

The changes are only in `src/click/core.py` as required. Let me now apply all three edits.All the necessary changes are identified. Now let me apply them as three separate edit blocks:

**1. Add `help_group` parameter to `Option.__init__`:**
<<<<<<< SEARCH src/click/core.py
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
=======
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
=======
>>>>>>> REPLACE

**2. Update `Option.to_info_dict()` to conditionally include `help_group`:**
<<<<<<< SEARCH src/click/core.py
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
>>>>>>> REPLACE

**3. Rewrite `Command.format_options()` to support `help_group` grouping:**
<<<<<<< SEARCH src/click/core.py
    def format_options(self, ctx: Context, formatter: HelpFormatter) -> None:
        \"\"\"Writes all the options into the formatter if they exist.\"\"\"
        opts = []
        for param in self.get_params(ctx):
            rv = param.get_help_record(ctx)
            if rv is not None and not isinstance(param, Argument):
                opts.append(rv)

        if opts:
            with formatter.section(_("Options")):
                formatter.write_dl(opts)
    def format_arguments(self, ctx: Context, formatter: HelpFormatter) -> None:
        \"\"\"Writes all arguments into the formatter, if at least one is documented.
        \"\"\"
        args = [param for param in self.get_params(ctx) if isinstance(param, Argument)]

        if any(arg.help is not None for arg in args):
            with formatter.section(_("Positional arguments")):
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
            with formatter.section(_("Options")):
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
            with formatter.section(_("Positional arguments")):
                formatter.write_dl([arg.get_help_record(ctx) for arg in args])
>>>>>>> REPLACE

These three changes implement the `help_group` feature:

1. **`Option.__init__`**: Adds `help_group: str | None = None` parameter stored as `self.help_group`
2. **`Option.to_info_dict()`**: Conditionally includes `"help_group"` key only when not `None`
3. **`Command.format_options()`**: Restructured to group options by `help_group` — `None` options go in standard `Options:` section, named groups get their own `<group>:` sections after `Options:` in declaration-order appearance

The `@click.option` decorator automatically passes `**attrs` through to `Option`, so `help_group` works with `@click.option(..., help_group="Network")`. `Group.format_options()` calls `super().format_options()` then `format_commands()`, so grouped sections appear before `Commands:`.

Hidden options are automatically excluded since `Option.get_help_record()` returns `None` when `hidden=True`. A group with all hidden options produces no heading since the records list will be empty.
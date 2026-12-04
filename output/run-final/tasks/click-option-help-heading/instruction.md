## Group options under custom headings in `--help`

Commands with many options produce one long `Options:` block. Add a `help_heading` keyword to `click.Option` so an option can be placed in a named section of the help page, such as "Network options" or "Output options".

### Required behaviours

1. `click.Option` (and therefore `@click.option(...)`) accepts a new keyword argument `help_heading: str | None = None`. It is stored on the option as the attribute `help_heading`. It is keyword-only in practice: put it after `deprecated` in the signature, and do not change the position of existing parameters.

2. Options with `help_heading=None` (the default) are rendered under the standard `Options:` section exactly as before. Help output for commands that do not use the feature must be byte-for-byte unchanged. Passing `help_heading=None` explicitly is the same as omitting it.

3. Options that share the same `help_heading` string are rendered together in their own section titled `"<heading>:"`. The heading text is used verbatim, so the heading `"Network options"` produces a section line `Network options:`. These sections are written after the plain `Options:` section. Each section is laid out like the `Options:` section.

4. Heading sections appear in order of first appearance among the command's parameters, in the order of `Command.get_params(ctx)`. Options inside a section keep their declaration order. Options with the same heading are grouped even when other options sit between them.

5. Hidden options (`hidden=True`) are omitted from their section. A heading section whose options are all hidden is not printed at all.

6. If no visible option is left without a heading, the plain `Options:` section is not printed. The automatically added `--help` option never has a heading, so it stays in `Options:`. The plain section therefore disappears only when the help option is absent, for example with `add_help_option=False`.

7. Arguments are unaffected. The `Positional arguments:` section is built as before. `Group.format_options` still writes the `Commands:` section after all option sections, including the heading sections.

8. Passing a `help_heading` that is neither `None` nor a `str` (for example `5`, `["x"]`, `True` or `b"x"`) raises `TypeError` when the option is constructed. The message is exactly `"'help_heading' must be a string or None, got <type name>."`, where `<type name>` is the name of the value's class. For example, `help_heading=5` gives `'help_heading' must be a string or None, got int.`. The error also applies when the option is created through `@click.option(...)`. Note that `Option.__init__` has a parameter named `type` that shadows the builtin, so the class name must be obtained without calling the builtin `type`.

### Constraints

- Only the behaviour above may change. Existing help text, reprs, error messages, parsing behaviour and the results of `to_info_dict()` (for options, commands and contexts) must not change; in particular, do not add a `help_heading` key to any info dict.
- Do not add `help_heading` to `Argument`, `Parameter` or `Command`.
- Keep type hints and docstrings in the project's style.

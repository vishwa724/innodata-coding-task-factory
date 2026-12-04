## Add `help_group` to `click.Option` so `--help` can render options under custom headings

Large commands often have dozens of options, and a single flat `Options:` list is hard to scan. Options should be able to declare a group label, and `--help` should render each group as its own titled section.

### Required behaviour

1. **New parameter.** `click.Option.__init__` (and therefore `@click.option(...)`) accepts a new keyword-only-by-convention argument `help_group: str | None = None`. It is stored on the instance as the attribute `Option.help_group`, which is `None` when not given. Passing `help_group` must not change parsing, defaults, callbacks or anything else besides help rendering and introspection.

2. **Grouped options get their own section.** `@click.option("--host", help_group="Network")` makes `--help` contain a section headed `Network:`. The heading is formatted exactly like the existing `Options:` heading: the label, a colon, then the rows indented below. The `--host` row appears in that section and no longer appears under `Options:`. Grouped sections are rendered after the main `Options:` section. For a `click.Group`, they are rendered before the `Commands:` section.

3. **Ordering.** Groups appear in order of first appearance among the command's parameters, in the order returned by `Command.get_params()`. Options inside a group keep their declaration order.

4. **Ungrouped options stay in `Options:`.** Options with no `help_group` stay in the default `Options:` section. This includes the automatic `--help` option, which always stays there, so `Options:` is always present for a command with the automatic help option. Arguments are unaffected.

5. **Hidden options.** Options with `hidden=True` are omitted from the help output, including when they have a `help_group`. A group whose options are all hidden produces no heading at all.

6. **Shared labels.** Several options using the same label are collected into one section with a single heading, even if other options with different labels are declared between them.

7. **Alignment and wrapping.** Each section is written with its own `HelpFormatter.write_dl` call, so the first column width is computed independently for each section. Existing wrapping behaviour is unchanged: wrapped help lines inside a group are indented to that section's second column.

8. **Introspection.** `Option.to_info_dict()` contains the key `"help_group"` with the label when a group is set. To keep the output of existing commands identical, the key is only present when `help_group` is not `None`. When no group is set the key is absent, so `info.get("help_group")` is `None`.

9. **Backwards compatibility.** A command whose options define no groups produces byte-for-byte the same help output as before, and its options' `to_info_dict()` results are unchanged. An empty-string label is treated like `None` (the option stays in the default section).

### Constraints

- Only help rendering and `Option` introspection change. Do not change existing help text, reprs, error messages or the keys of any existing `to_info_dict()` result for options without a group.
- Keep the existing project style, type hints and docstrings.

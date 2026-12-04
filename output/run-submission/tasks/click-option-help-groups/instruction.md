## Add `help_group` to `Option` to render options under custom headings in `--help`

Commands with many options produce one long, flat `Options:` list. Let an option name a `help_group`, so related options are listed together under their own heading on the help page.

### Required behaviour

1. `click.Option` (and therefore `@click.option(...)`) accepts a new keyword argument `help_group: str | None = None`.
   - The value is stored on the instance as `option.help_group`, which is `None` when not given.
   - `Argument` and `Parameter` do not change.

2. In `--help` output, options with `help_group=None` stay in the standard `Options:` section.
   - The automatic `--help` option is always listed in that section, even if every other option has a group.
   - If every non-help option has a group, `Options:` still appears and contains only the help option.

3. Options that share a `help_group` value are listed together in their own section.
   - The section is headed `<group>:`: the group string exactly as given (no case change, no translation, no stripping), followed by a single `:`. For example `"Network & Auth"` gives `Network & Auth:`, and `"Net:"` gives `Net::`.
   - These sections appear after the `Options:` section.
   - They appear in order of first use among the command's parameters in declaration order, as returned by `Command.get_params`. A group is placed where its first option appears, not where its last one does.
   - For a `click.Group`, the grouped sections appear before the `Commands:` section.

4. Within each section, options keep declaration order. Each section uses the same two-column formatting as `Options:`, including the `[env var: ...; default: ...]` style extras, the `required` marker and range extras. Each section is formatted as its own definition list, so its first column width is computed from that section's rows only.

5. Hidden options (`hidden=True`) are never shown. A group whose options are all hidden produces no heading at all. A group with both hidden and visible options shows only the visible ones.

6. `Option.to_info_dict()` reports the group under the key `"help_group"` whenever the option has one (for example `"help_group": "Network"`).
   - **When `help_group` is `None` the key is omitted**, so the dictionaries of options that do not use the feature stay exactly as before.

7. Group headings follow the same width rules as `Options:`. Sections honour `terminal_width` from the context settings, and help text in a grouped section is wrapped to that width like in the `Options:` section.

8. Parsing and option behaviour are unaffected: a grouped option parses and is passed to the callback exactly like an ungrouped one.

### Constraints

- Commands that do not use `help_group` must produce byte-identical help text to before.
- Do not change existing `to_info_dict()` output, reprs or error messages for options that do not set `help_group`.
- Keep the project's style, type hints and docstrings. Document the new parameter in the `Option` docstring.
- Only files under `src/click/` need to change.

---

Grading note: only your changes under `src/click/` are applied before the hidden tests run. Changes to tests, test configuration or any other file are ignored.

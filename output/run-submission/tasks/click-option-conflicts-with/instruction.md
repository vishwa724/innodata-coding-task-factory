## Add `conflicts_with` to `click.Option` for mutually exclusive options

Mutually exclusive options currently need hand-written checks in the command callback. Let an option declare which other parameters it cannot be combined with, and have Click fail with a normal usage error when two conflicting options are both given explicitly.

### Required behaviour

1. **New argument.** `click.Option` (and therefore `@click.option(...)`) accepts a new keyword argument `conflicts_with`, defaulting to `None`. It is a single string or a sequence of strings. Each string is the *name* of another parameter on the same command, i.e. the `Parameter.name` (for `--yaml` declared as `@click.option('--yaml', 'as_yaml', ...)` the name is `"as_yaml"`).
   - It is stored on the option as `option.conflicts_with`, always as a `tuple` of strings.
   - `None` gives `()`.
   - A single string `"x"` gives `("x",)`.
   - A list or tuple of strings gives a tuple with the same elements in the same order.

2. **Each option alone is fine.** With `@click.option('--json', 'as_json', is_flag=True, conflicts_with=['as_yaml'])` and `@click.option('--yaml', 'as_yaml', is_flag=True)`, using either one on its own, or neither, runs normally.

3. **Conflict error.** If the user explicitly supplies an option that declares `conflicts_with` and also explicitly supplies one of the parameters it names, parsing fails with a `click.UsageError`, so the exit code is 2 under `CliRunner`/`main`. The message is exactly:

   `Option '--json' cannot be used together with '--yaml'.`

   - The first quoted name is the option that declares `conflicts_with`.
   - The second quoted name is the conflicting parameter.
   - Each name is the first entry of that parameter's `opts` (for example `--json`). If the parameter has no `opts`, use its `human_readable_name`.
   - The printed output therefore contains the line `Error: Option '--json' cannot be used together with '--yaml'.`
   - Which of the two options appears first on the command line must not matter, and the message stays the same.
   - If several declared conflicts apply, report the first one found, going through the command's parameters in declaration order and, within an option, its `conflicts_with` names in order.
   - The raised `UsageError` carries the context (`exc.ctx` is not `None`), and `exc.message` is the message above.

4. **Only explicit values count.** A parameter counts as "supplied" only if `ctx.get_parameter_source(name)` is `ParameterSource.COMMANDLINE` or `ParameterSource.ENVIRONMENT`. Values that come from the option's `default`, from `default_map`, or from a prompt (`ParameterSource.PROMPT`) never trigger a conflict. For example, a flag with `default=True` that conflicts with `--json` does not cause an error when only `--json` is passed. A conflicting option set through its environment variable does cause an error when the declaring option is given on the command line.

5. **Checked after all parameters are processed.** The check runs once every parameter of the command has been processed, so declaration order and invocation order do not matter. It runs as part of the command's argument parsing, so it also happens in `Command.make_context`.

6. **Unknown names.** If any option's `conflicts_with` names a parameter that does not exist on the command (looked up by `Parameter.name` among the command's parameters), parsing the command's parameters raises `RuntimeError`. The message contains the unknown name. This is checked for every option that declares `conflicts_with`, whether or not it was supplied, so it is never silently ignored.

7. **Introspection.** `Option.to_info_dict()` includes a `"conflicts_with"` key whose value is a `list` of the names, but only when the option declares at least one. For options without `conflicts_with`, the info dict must stay exactly as it is today (no new key). `Context.to_info_dict()` of existing commands must not change.

8. **Resilient parsing.** When `ctx.resilient_parsing` is true (shell completion), the whole check is skipped, including the unknown-name check. No error is raised.

### Constraints

- Default behaviour must stay byte-for-byte unchanged for options that do not use `conflicts_with`: help output, reprs, error messages and `to_info_dict()` results.
- Only `click.Option` gets the new argument. `Argument` is not required to support it.
- Keep the project's style, type hints and docstrings.

---

Grading note: only your changes under `src/click/` are applied before the hidden tests run. Changes to tests, test configuration or any other file are ignored.

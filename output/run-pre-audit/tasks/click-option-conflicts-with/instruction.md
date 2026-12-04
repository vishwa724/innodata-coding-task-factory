# Add a `conflicts_with` argument to `click.Option` for mutually exclusive options

Some options cannot be meaningfully combined (for example `--json` and `--yaml`). Today every command has to write its own check in the callback. Please let an option declare the parameters it cannot be combined with, and have Click raise a standard usage error when a user passes both on the command line.

## Required behaviour

1. **New keyword argument.** `click.Option` (and therefore `@click.option(...)`) accepts `conflicts_with`, either a single string or a sequence of strings. Each string is the *parameter name* (`param.name`, e.g. `as_yaml`), not the flag spelling. The default is `None`, meaning no conflicts.

   ```python
   @click.command()
   @click.option("--json", "as_json", is_flag=True, conflicts_with=["as_yaml"])
   @click.option("--yaml", "as_yaml", is_flag=True)
   def cli(as_json, as_yaml): ...
   ```

2. **Stored attribute.** The value is stored on the option as `Option.conflicts_with`, always a `tuple[str, ...]`. A single string `"x"` becomes `("x",)`, a list or other sequence becomes a tuple of the same items in the same order, and an unset value becomes `()`.

3. **Usage error on conflict.** If an option that declares `conflicts_with` and one of the parameters it names are *both* supplied explicitly on the command line, parsing fails with a `click.UsageError` (CLI exit code 2, shown as `Error: ...` after the usage line). The message is exactly:

   ```
   Option '--json' cannot be used together with '--yaml'.
   ```

   The first name is the first spelling in `opts` of the option that declares `conflicts_with`; the second is the first spelling in `opts` of the other parameter (if the other parameter has no option spellings, use its `human_readable_name`). If two options declare conflicts with each other, the one earlier in the command's parameter declaration order (`Command.get_params`) is reported first. Passing only one of the two options works normally.

4. **Symmetric.** The conflict is detected regardless of the order of the options on the command line. It is enough for only one of the two options to declare `conflicts_with`; the other does not need to mention it back.

5. **Only command-line values count.** A parameter counts as "supplied" only if `ctx.get_parameter_source(name)` is `ParameterSource.COMMANDLINE`. Values that come from `envvar`, `default_map`, or `default` never trigger a conflict, on either side of the pair. A value coming from a prompt does not count either.

6. **Unknown names.** If a name in `conflicts_with` does not match the `name` of any parameter of the command, parsing raises a `RuntimeError` (not a silent pass) whose message contains the unknown name. This is raised while the context is created / arguments are parsed (for example from `Command.make_context`), not at decoration time.

7. **Introspection.** When an option has a non-empty `conflicts_with`, `Option.to_info_dict()` contains a `"conflicts_with"` key whose value is a `list` of the names, in order, e.g. `["as_yaml"]`. When `conflicts_with` is empty, the key must **not** be present at all, so the existing `to_info_dict()` output stays unchanged for every option that does not use the feature.

8. **Resilient parsing.** With `resilient_parsing=True` on the context (used for shell completion) the conflict check is skipped and no error is raised, even if both options are passed.

## Constraints

- Only the default-off behaviour matters for existing code: for options that do not use `conflicts_with`, help output, reprs, error messages, `to_info_dict()` results and parsing behaviour must remain exactly as before.
- Do not emit extra warnings when parsing (for example do not make additional calls that trigger duplicate-parameter warnings in a way that changes the number of warnings).
- Keep the project's style: type hints and docstrings, and document the new argument in the `Option` docstring.

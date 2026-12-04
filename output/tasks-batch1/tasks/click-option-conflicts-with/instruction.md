## Add a `conflicts_with` argument to `click.Option`

Applications often have options that cannot be combined, such as `--json` and `--yaml`. Today every app has to check this by hand inside the command callback. Add a `conflicts_with` argument to `click.Option` (and therefore `@click.option`) so Click rejects the combination itself with a normal usage error.

### Required behaviour

1. **New argument.** `click.Option.__init__` accepts a new keyword argument `conflicts_with: str | Sequence[str] | None = None`. Each entry is the *name* of another parameter on the same command, i.e. the `Parameter.name` that becomes the callback keyword. For example, `--yaml` with an explicit name `as_yaml` is referenced as `"as_yaml"`. A single string is treated as a one-element list, and `None` or an empty sequence means no conflicts. `@click.option(..., conflicts_with=[...])` must work through the decorator. The value is stored on the option as the tuple attribute `conflicts_with`, in the order given (`()` when unset).

2. **Conflict detection.** Suppose two parameters conflict and both received an explicit value while the command's arguments were being parsed. Parsing must then fail with a `click.UsageError`, so the CLI exit code is `2` and the usage error output is shown. For example, `--json` declared with `conflicts_with=["as_yaml"]` together with `--yaml` (name `as_yaml`) fails when both `--json` and `--yaml` are given. The check runs in `Command.parse_args` after all parameters have been processed. It must not run when the command exits early, for instance through `--help`.

3. **Symmetry.** The conflict is symmetric. It is enough for either of the two parameters to declare the other in `conflicts_with`, and the order of the options on the command line does not matter.

4. **Error message.** The message is exactly `Option {first} cannot be used together with {second}.`, where `{first}` and `{second}` are the parameters' `get_error_hint(ctx)` strings. With default settings these are the quoted option names, for example:
   `Option '--json' cannot be used together with '--yaml'.`
   `{first}` is the parameter that comes first in the command's parameter order (`Command.params`, i.e. top-to-bottom decorator order). It does not depend on which parameter declared `conflicts_with` or on the command-line order. Only the first conflicting pair found is reported. The error is raised with the current context attached (`ctx.fail`), so it is rendered like other usage errors (`Error: ...` after the usage line).

5. **What counts as explicit.** A parameter counts as explicitly supplied only if `ctx.get_parameter_source(param.name)` is `ParameterSource.COMMANDLINE` or `ParameterSource.ENVIRONMENT`. A value that comes from `DEFAULT`, from `DEFAULT_MAP`, or from a prompt never causes a conflict. For example, a flag whose `default=True` does not conflict with another option that is given on the command line, and neither does a value supplied through `context_settings={"default_map": {...}}`. A value from an environment variable does count, so `--json` together with `APP_YAML=1` (for a `--yaml` option with `envvar="APP_YAML"`) is a conflict.

6. **No conflict.** If only one of two conflicting options is supplied, or neither, the command runs normally.

7. **Unknown names.** If a `conflicts_with` entry does not match the `name` of any parameter of the command, `ValueError` is raised when the command's arguments are parsed, for example from `Command.make_context(...)` or `CliRunner.invoke(...)`. The message must contain the unknown name. This validation happens at the start of parsing, before any option values are processed, and it applies even when `ctx.resilient_parsing` is true. Naming a parameter's own name is simply ignored.

8. **Introspection.** When `conflicts_with` was declared with at least one name, `Option.to_info_dict()` gains a `"conflicts_with"` key. Its value is a sorted `list` of the declared names, de-duplicated. When `conflicts_with` is `None` or empty, the key is omitted entirely, so the introspection output of options that do not use the feature is exactly what it was before (existing introspection tests must keep passing unchanged).

9. **Resilient parsing.** When `ctx.resilient_parsing` is `True` (as used by shell completion), the conflict error is never raised, even if both conflicting options were supplied.

### Constraints

- Options that do not use `conflicts_with` must behave exactly as before, including their `to_info_dict()` output, and no existing public signature may change other than adding the keyword argument above.
- Document the new parameter in the `Option` docstring.

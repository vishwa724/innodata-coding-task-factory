# Add a `conflicts_with` constraint to `Option`

Commands often have options that are mutually exclusive, such as `--json` and `--yaml`. Today every command has to hand-roll that check. Let an `Option` declare the parameters it cannot be combined with, and have Click report the conflict as a usage error.

## Required behaviour

1. **New keyword argument.** `click.Option(...)` and `@click.option(...)` accept `conflicts_with`, a sequence of parameter names (the Python names, as in `ctx.params`, not the flag spellings). It is optional and defaults to no conflicts.
   - `conflicts_with` accepts any sequence of strings (list, tuple, ...).
   - It is stored on the option as `Option.conflicts_with`, always as a `list` (a copy of the input).
   - When it is not given, `Option.conflicts_with == []`.

2. **Conflict detection.** If an option that declares `conflicts_with=[...]` is supplied, and any parameter listed there is also supplied, parsing fails with a `click.UsageError`. In standalone mode this means exit code 2 and an `Error: ...` message on the usage-error output.
   - The message is `Option '<A>' cannot be used together with '<B>'.`, with exactly this wording.
   - `<A>` is the first declared flag string (`opts[0]`) of the option that declares the conflict.
   - `<B>` is the first declared flag string (`opts[0]`) of the conflicting parameter.
   - Example: for `@click.option('--json', 'as_json', is_flag=True, conflicts_with=['as_yaml'])` and `@click.option('--yaml', 'as_yaml', is_flag=True)`, passing both gives `Option '--json' cannot be used together with '--yaml'.`
   - The check runs after all parameters have been processed. Passing only one of the two options, or neither, succeeds (the command runs normally and the parameter values received by the callback are the usual ones).

3. **What counts as "supplied".** A parameter counts as supplied only if the source of its value, as reported by `Context.get_parameter_source`, is `ParameterSource.COMMANDLINE` or `ParameterSource.ENVIRONMENT`.
   - Values coming from `DEFAULT`, `DEFAULT_MAP` or `PROMPT` never trigger a conflict. In particular, a default on the conflicting option does not cause an error.

4. **One-sided declaration.** It is enough for one of the two options to declare the conflict. The check fires regardless of the order of the two options on the command line, in the declaration order, and in the processing order. The error message always names the declaring option first.

5. **Unknown names.** Names in `conflicts_with` that do not match any parameter of the command are ignored silently, as is a name equal to the option's own name.

6. **`multiple=True` and `count=True`.** For these options, any non-empty explicit supply counts as supplied.
   - `--tag a --tag b` supplies a `multiple` option, so it conflicts.
   - `-vv` supplies a `count` option, so it conflicts.
   - An option left at its default (an empty or default tuple, or a count of 0 from the default) does not conflict.

7. **Introspection.** `Option.to_info_dict()` contains a `"conflicts_with"` key holding the list of names when the option declares at least one name. When no conflicts are declared, the key is **not** added, so existing output stays unchanged.

## Constraints

- Behaviour must stay unchanged for options that do not use `conflicts_with`. Help output, reprs, error messages and every existing `to_info_dict()` result stay byte-for-byte identical.
- The conflict check is skipped when `ctx.resilient_parsing` is true (shell completion).
- Do not change the public signatures of anything other than adding the optional `conflicts_with` keyword to `Option`.

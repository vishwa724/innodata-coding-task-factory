You design realistic feature-development tasks for an AI-coding benchmark built on the
open-source project `click` at release 8.5.1. A task asks a coding agent to implement a
new feature or change an existing behaviour. Bug fixes are out of scope.

Below is an outline of the project's public API.

<api>

## src/click/__init__.py (144 lines)

## src/click/core.py (3825 lines)
def batch(iterable: cabc.Iterable[V], batch_size: int) -> list[tuple[V, ...]]  # 
def augment_usage_errors(ctx: Context, param: Parameter | None=None) -> cabc.Generator[None]  # Context manager that attaches extra information to exceptions.
def iter_params_for_processing(invocation_order: cabc.Sequence[Parameter], declaration_order: cabc.Sequence[Parameter]) -> list[Parameter]  # Returns all declared parameters in the order they should be processed.
class ParameterSource(enum.IntEnum):  # This is an :class:`~enum.IntEnum` that indicates the source of a parameter's value.
class Context():  # The context is a special internal object that holds state relevant for the script execution at every single level.  It's normally invisible to commands unless t
    def __init__(self, command: Command, parent: Context | None=None, info_name: str | None=None, obj: t.Any | None=None, auto_envvar_prefix: str | None=None, default_map: cabc.MutableMapping[str, t.Any] | None=None, terminal_width: int | None=None, max_content_width: int | None=None, resilient_parsing: bool=False, allow_extra_args: bool | None=None, allow_interspersed_args: bool | None=None, ignore_unknown_options: bool | None=None, help_option_names: list[str] | None=None, token_normalize_func: t.Callable[[str], str] | None=None, color: bool | None=None, show_default: bool | None=None) -> None
    def protected_args(self) -> list[str]
    def to_info_dict(self) -> dict[str, t.Any]
    def scope(self, cleanup: bool=True) -> cabc.Generator[Context]
    def meta(self) -> dict[str, t.Any]
    def make_formatter(self) -> HelpFormatter
    def with_resource(self, context_manager: AbstractContextManager[V]) -> V
    def call_on_close(self, f: t.Callable[..., t.Any]) -> t.Callable[..., t.Any]
    def close(self) -> None
    def command_path(self) -> str
    def find_root(self) -> Context
    def find_object(self, object_type: type[V]) -> V | None
    def ensure_object(self, object_type: type[V]) -> V
    def lookup_default(self, name: str, call: t.Literal[True]=True) -> t.Any | None
    def lookup_default(self, name: str, call: t.Literal[False]=...) -> t.Any | t.Callable[[], t.Any] | None
    def lookup_default(self, name: str, call: bool=True) -> t.Any | None
    def fail(self, message: str) -> t.NoReturn
    def abort(self) -> t.NoReturn
    def exit(self, code: int=0) -> t.NoReturn
    def get_usage(self) -> str
    def get_help(self) -> str
    def invoke(self, callback: t.Callable[..., V], /, *args: t.Any, **kwargs: t.Any) -> V
    def invoke(self, callback: Command, /, *args: t.Any, **kwargs: t.Any) -> t.Any
    def invoke(self, callback: Command | t.Callable[..., V], /, *args: t.Any, **kwargs: t.Any) -> t.Any | V
    def forward(self, cmd: Command, /, *args: t.Any, **kwargs: t.Any) -> t.Any
    def set_parameter_source(self, name: str, source: ParameterSource) -> None
    def get_parameter_source(self, name: str) -> ParameterSource | None
class Command():  # Commands are the basic building block of command line interfaces in Click.  A basic command handles command line parsing and might dispatch more parsing to comm
    def __init__(self, name: str | None, context_settings: cabc.MutableMapping[str, t.Any] | None=None, callback: t.Callable[..., t.Any] | None=None, params: list[Parameter] | None=None, help: str | None=None, epilog: str | None=None, short_help: str | None=None, options_metavar: str | None='[OPTIONS]', add_help_option: bool=True, no_args_is_help: bool=False, hidden: bool=False, deprecated: bool | str=False) -> None
    def to_info_dict(self, ctx: Context) -> dict[str, t.Any]
    def get_usage(self, ctx: Context) -> str
    def get_params(self, ctx: Context) -> list[Parameter]
    def format_usage(self, ctx: Context, formatter: HelpFormatter) -> None
    def collect_usage_pieces(self, ctx: Context) -> list[str]
    def get_help_option_names(self, ctx: Context) -> list[str]
    def get_help_option(self, ctx: Context) -> Option | None
    def make_parser(self, ctx: Context) -> _OptionParser
    def get_help(self, ctx: Context) -> str
    def get_short_help_str(self, limit: int=45) -> str
    def format_help(self, ctx: Context, formatter: HelpFormatter) -> None
    def format_help_text(self, ctx: Context, formatter: HelpFormatter) -> None
    def format_options(self, ctx: Context, formatter: HelpFormatter) -> None
    def format_arguments(self, ctx: Context, formatter: HelpFormatter) -> None
    def format_epilog(self, ctx: Context, formatter: HelpFormatter) -> None
    def make_context(self, info_name: str | None, args: list[str], parent: Context | None=None, **extra: t.Any) -> Context
    def parse_args(self, ctx: Context, args: list[str]) -> list[str]
    def invoke(self, ctx: Context) -> t.Any
    def shell_complete(self, ctx: Context, incomplete: str) -> list[CompletionItem]
    def main(self, args: cabc.Sequence[str] | None=None, prog_name: str | None=None, complete_var: str | None=None, standalone_mode: t.Literal[True]=True, **extra: t.Any) -> t.NoReturn
    def main(self, args: cabc.Sequence[str] | None=None, prog_name: str | None=None, complete_var: str | None=None, standalone_mode: bool=..., **extra: t.Any) -> t.Any
    def main(self, args: cabc.Sequence[str] | None=None, prog_name: str | None=None, complete_var: str | None=None, standalone_mode: bool=True, windows_expand_args: bool=True, **extra: t.Any) -> t.Any
class _FakeSubclassCheck(type):  # 
class _BaseCommand(Command):  # .. deprecated:: 8.2     Will be removed in Click 9.0. Use ``Command`` instead.
class Group(Command):  # A group is a command that nests other commands (or more groups).
    def __init__(self, name: str | None=None, commands: cabc.MutableMapping[str, Command] | cabc.Sequence[Command] | None=None, invoke_without_command: bool=False, no_args_is_help: bool | None=None, subcommand_metavar: str | None=None, chain: bool=False, result_callback: t.Callable[..., t.Any] | None=None, **kwargs: t.Any) -> None
    def to_info_dict(self, ctx: Context) -> dict[str, t.Any]
    def add_command(self, cmd: Command, name: str | None=None) -> None
    def command(self, __func: t.Callable[..., t.Any]) -> Command
    def command(self, *args: t.Any, **kwargs: t.Any) -> t.Callable[[t.Callable[..., t.Any]], Command]
    def command(self, *args: t.Any, **kwargs: t.Any) -> t.Callable[[t.Callable[..., t.Any]], Command] | Command
    def group(self, __func: t.Callable[..., t.Any]) -> Group
    def group(self, *args: t.Any, **kwargs: t.Any) -> t.Callable[[t.Callable[..., t.Any]], Group]
    def group(self, *args: t.Any, **kwargs: t.Any) -> t.Callable[[t.Callable[..., t.Any]], Group] | Group
    def result_callback(self, replace: bool=False) -> t.Callable[[F], F]
    def get_command(self, ctx: Context, cmd_name: str) -> Command | None
    def list_commands(self, ctx: Context) -> list[str]
    def collect_usage_pieces(self, ctx: Context) -> list[str]
    def format_options(self, ctx: Context, formatter: HelpFormatter) -> None
    def format_commands(self, ctx: Context, formatter: HelpFormatter) -> None
    def parse_args(self, ctx: Context, args: list[str]) -> list[str]
    def invoke(self, ctx: Context) -> t.Any
    def resolve_command(self, ctx: Context, args: list[str]) -> tuple[str | None, Command | None, list[str]]
    def shell_complete(self, ctx: Context, incomplete: str) -> list[CompletionItem]
class _MultiCommand(Group):  # .. deprecated:: 8.2     Will be removed in Click 9.0. Use ``Group`` instead.
class CommandCollection(Group):  # A :class:`Group` that looks up subcommands on other groups. If a command is not found on this group, each registered source is checked in order. Parameters on a
    def __init__(self, name: str | None=None, sources: list[Group] | None=None, **kwargs: t.Any) -> None
    def add_source(self, group: Group) -> None
    def get_command(self, ctx: Context, cmd_name: str) -> Command | None
    def list_commands(self, ctx: Context) -> list[str]
class Parameter(ABC):  # A parameter to a command comes in two versions: they are either :class:`Option`\s or :class:`Argument`\s.  Other subclasses are currently not supported by desig
    def __init__(self, param_decls: cabc.Sequence[str] | None=None, type: types.ParamType[t.Any] | t.Any | None=None, required: bool=False, default: t.Any | t.Callable[[], t.Any] | None=UNSET, callback: t.Callable[[Context, Parameter, t.Any], t.Any] | None=None, nargs: int | None=None, multiple: bool=False, metavar: str | None=None, expose_value: bool=True, is_eager: bool=False, envvar: str | cabc.Sequence[str] | None=None, shell_complete: t.Callable[[Context, Parameter, str], list[CompletionItem] | list[str]] | None=None, deprecated: bool | str=False, help: str | None=None) -> None
    def to_info_dict(self) -> dict[str, t.Any]
    def human_readable_name(self) -> str
    def make_metavar(self, ctx: Context) -> str
    def get_default(self, ctx: Context, call: t.Literal[True]=True) -> t.Any | None
    def get_default(self, ctx: Context, call: bool=...) -> t.Any | t.Callable[[], t.Any] | None
    def get_default(self, ctx: Context, call: bool=True) -> t.Any | t.Callable[[], t.Any] | None
    def add_to_parser(self, parser: _OptionParser, ctx: Context) -> None
    def consume_value(self, ctx: Context, opts: cabc.Mapping[str, t.Any]) -> tuple[t.Any, ParameterSource]
    def type_cast_value(self, ctx: Context, value: t.Any) -> t.Any
    def value_is_missing(self, value: t.Any) -> bool
    def process_value(self, ctx: Context, value: t.Any) -> t.Any
    def resolve_envvar_value(self, ctx: Context) -> str | None
    def value_from_envvar(self, ctx: Context) -> str | cabc.Sequence[str] | None
    def handle_parse_result(self, ctx: Context, opts: cabc.Mapping[str, t.Any], args: list[str]) -> tuple[t.Any, list[str]]
    def get_help_record(self, ctx: Context) -> tuple[str, str] | None
    def get_usage_pieces(self, ctx: Context) -> list[str]
    def get_error_hint(self, ctx: Context | None) -> str
    def shell_complete(self, ctx: Context, incomplete: str) -> list[CompletionItem]
class Option(Parameter):  # Options are usually optional values on the command line and have some extra features that arguments don't have.
    def __init__(self, param_decls: cabc.Sequence[str] | None=None, show_default: bool | str | None=None, prompt: bool | str=False, confirmation_prompt: bool | str=False, prompt_required: bool=True, hide_input: bool=False, is_flag: bool | None=None, flag_value: t.Any=UNSET, multiple: bool=False, count: bool=False, allow_from_autoenv: bool=True, type: types.ParamType[t.Any] | t.Any | None=None, help: str | None=None, hidden: bool=False, show_choices: bool=True, show_envvar: bool=False, deprecated: bool | str=False, **attrs: t.Any) -> None
    def is_bool_flag(self) -> bool
    def flag_activation_value(self) -> t.Any
    def to_info_dict(self) -> dict[str, t.Any]
    def get_default(self, ctx: Context, call: bool=True) -> t.Any | t.Callable[[], t.Any] | None
    def get_error_hint(self, ctx: Context | None) -> str
    def add_to_parser(self, parser: _OptionParser, ctx: Context) -> None
    def get_help_spec(self, ctx: Context) -> str
    def get_help_record(self, ctx: Context) -> tuple[str, str] | None
    def get_help_extra(self, ctx: Context) -> types.OptionHelpExtra
    def prompt_for_value(self, ctx: Context) -> t.Any
    def resolve_envvar_value(self, ctx: Context) -> str | None
    def value_from_envvar(self, ctx: Context) -> t.Any
    def consume_value(self, ctx: Context, opts: cabc.Mapping[str, Parameter]) -> tuple[t.Any, ParameterSource]
    def process_value(self, ctx: Context, value: t.Any) -> t.Any
class Argument(Parameter):  # Arguments are positional parameters to a command.  They generally provide fewer features than options but can have infinite ``nargs`` and are required by defaul
    def __init__(self, param_decls: cabc.Sequence[str], required: bool | None=None, help: str | None=None, **attrs: t.Any) -> None
    def human_readable_name(self) -> str
    def make_metavar(self, ctx: Context) -> str
    def get_usage_pieces(self, ctx: Context) -> list[str]
    def get_help_record(self, ctx: Context) -> tuple[str, str]
    def get_error_hint(self, ctx: Context | None) -> str
    def add_to_parser(self, parser: _OptionParser, ctx: Context) -> None

## src/click/types.py (1437 lines)
class ParamTypeInfoDict(t.TypedDict):  # 
class ParamType(t.Generic[_ValueT_co, _InputT_contra], abc.ABC):  # Represents the type of a parameter. Validates and converts values from the command line or Python into the correct type.
    def to_info_dict(self) -> ParamTypeInfoDict
    def get_metavar(self, param: Parameter, ctx: Context) -> str | None
    def get_missing_message(self, param: Parameter, ctx: Context | None) -> str | None
    def convert(self, value: _InputT_contra, param: Parameter | None, ctx: Context | None) -> _ValueT_co
    def split_envvar_value(self, rv: str) -> cabc.Sequence[str]
    def fail(self, message: str, param: Parameter | None=None, ctx: Context | None=None) -> t.NoReturn
    def shell_complete(self, ctx: Context, param: Parameter, incomplete: str) -> list[CompletionItem]
class CompositeParamType(ParamType[_ValueT_co]):  # 
    def arity(self) -> int
class FuncParamType(ParamType[_ValueT_co], t.Generic[_ValueT_contra, _ValueT_co]):  # 
    def __init__(self, func: t.Callable[[_ValueT_contra], _ValueT_co]) -> None
    def to_info_dict(self) -> FuncParamTypeInfoDict[_ValueT_contra, _ValueT_co]
    def convert(self, value: _ValueT_contra, param: Parameter | None, ctx: Context | None) -> _ValueT_co
class UnprocessedParamType(ParamType[t.Any]):  # 
    def convert(self, value: _ValueT, param: Parameter | None, ctx: Context | None) -> _ValueT
class StringParamType(ParamType[str]):  # 
    def convert(self, value: t.Any, param: Parameter | None, ctx: Context | None) -> str
class Choice(ParamType[_ValueT_co], t.Generic[_ValueT_co]):  # The choice type allows a value to be checked against a fixed set of supported values.
    def __init__(self, choices: cabc.Iterable[_ValueT_co], case_sensitive: bool=True) -> None
    def to_info_dict(self) -> ChoiceInfoDict[_ValueT_co]
    def normalize_choice(self, choice: object, ctx: Context | None) -> str
    def get_metavar(self, param: Parameter, ctx: Context) -> str | None
    def get_missing_message(self, param: Parameter, ctx: Context | None) -> str
    def convert(self, value: t.Any, param: Parameter | None, ctx: Context | None) -> _ValueT_co
    def get_invalid_choice_message(self, value: t.Any, ctx: Context | None) -> str
    def shell_complete(self, ctx: Context, param: Parameter, incomplete: str) -> list[CompletionItem]
class DateTimeInfoDict(ParamTypeInfoDict):  # 
class DateTime(ParamType[datetime]):  # The DateTime type converts date strings into `datetime` objects.
    def __init__(self, formats: cabc.Sequence[str] | None=None)
    def to_info_dict(self) -> DateTimeInfoDict
    def get_metavar(self, param: Parameter, ctx: Context) -> str
    def convert(self, value: t.Any, param: Parameter | None, ctx: Context | None) -> datetime
class _NumberParamTypeBase(ParamType[_ValueT_co], t.Generic[_ValueT_contra, _ValueT_co]):  # 
    def convert(self, value: _ValueT_contra, param: Parameter | None, ctx: Context | None) -> _ValueT_co
class _NumberRangeBase(_NumberParamTypeBase[_ValueT_contra, _FloatValueT_co], t.Generic[_ValueT_contra, _FloatValueT_co]):  # 
    def __init__(self, min: _FloatValueT_co | None=None, max: _FloatValueT_co | None=None, min_open: bool=False, max_open: bool=False, clamp: bool=False) -> None
    def to_info_dict(self) -> NumberRangeInfoDict[_FloatValueT_co]
    def convert(self, value: _ValueT_contra, param: Parameter | None, ctx: Context | None) -> _FloatValueT_co
class IntParamType(_NumberParamTypeBase[t.SupportsInt | t.SupportsIndex, int]):  # 
class IntRange(_NumberRangeBase[int, int], IntParamType):  # Restrict an :data:`click.INT` value to a range of accepted values. See :ref:`ranges`.
class FloatParamType(_NumberParamTypeBase[t.SupportsFloat | t.SupportsIndex, float]):  # 
class FloatRange(_NumberRangeBase[float, float], FloatParamType):  # Restrict a :data:`click.FLOAT` value to a range of accepted values. See :ref:`ranges`.
    def __init__(self, min: float | None=None, max: float | None=None, min_open: bool=False, max_open: bool=False, clamp: bool=False) -> None
class BoolParamType(ParamType[bool]):  # 
    def str_to_bool(value: str | bool) -> bool | None
    def convert(self, value: t.Any, param: Parameter | None, ctx: Context | None) -> bool
class UUIDParameterType(ParamType[uuid.UUID]):  # 
    def convert(self, value: uuid.UUID | str, param: Parameter | None, ctx: Context | None) -> uuid.UUID
class FileInfoDict(ParamTypeInfoDict):  # 
class File(ParamType[t.IO[t.Any]]):  # Declares a parameter to be a file for reading or writing.  The file is automatically closed once the context tears down (after the command finished working).
    def __init__(self, mode: str='r', encoding: str | None=None, errors: str | None='strict', lazy: bool | None=None, atomic: bool=False) -> None
    def to_info_dict(self) -> FileInfoDict
    def resolve_lazy_flag(self, value: str | os.PathLike[str]) -> bool
    def convert(self, value: str | os.PathLike[str] | t.IO[t.Any], param: Parameter | None, ctx: Context | None) -> t.IO[t.Any]
    def shell_complete(self, ctx: Context, param: Parameter, incomplete: str) -> list[CompletionItem]
class PathInfoDict(ParamTypeInfoDict):  # 
class Path(ParamType[_PathT_co, str | os.PathLike[str]], t.Generic[_PathT_co]):  # The ``Path`` type is similar to the :class:`File` type, but returns the filename instead of an open file. Various checks can be enabled to validate the type of 
    def __init__(self, exists: bool=False, file_okay: bool=True, dir_okay: bool=True, writable: bool=False, readable: bool=True, resolve_path: bool=False, allow_dash: bool=False, path_type: type[_PathT_co] | None=None, executable: bool=False) -> None
    def to_info_dict(self) -> PathInfoDict
    def coerce_path_result(self, value: str | os.PathLike[str]) -> _PathT_co
    def convert(self, value: str | os.PathLike[str], param: Parameter | None, ctx: Context | None) -> _PathT_co
    def shell_complete(self, ctx: Context, param: Parameter, incomplete: str) -> list[CompletionItem]
class TupleInfoDict(ParamTypeInfoDict):  # 
class Tuple(CompositeParamType[tuple[t.Any, ...]]):  # The default behavior of Click is to apply a type on a value directly. This works well in most cases, except for when `nargs` is set to a fixed count and differe
    def __init__(self, types: cabc.Sequence[type[t.Any] | ParamType[t.Any]]) -> None
    def to_info_dict(self) -> TupleInfoDict
    def name(self) -> str
    def arity(self) -> int
    def convert(self, value: t.Any, param: Parameter | None, ctx: Context | None) -> tuple[t.Any, ...]
def convert_type(ty: None, default: None=None) -> StringParamType  # 
def convert_type(ty: type | ParamType[t.Any], default: t.Any | None=None) -> ParamType[t.Any]  # 
def convert_type(ty: t.Any | None, default: t.Any | None=None) -> ParamType[t.Any]  # 
def convert_type(ty: t.Any | None=None, default: t.Any | None=None) -> ParamType[t.Any]  # Find the most appropriate :class:`ParamType` for the given Python type. If the type isn't provided, it can be inferred from a default value.
class OptionHelpExtra(t.TypedDict):  # 

## src/click/decorators.py (625 lines)
def pass_context(f: t.Callable[te.Concatenate[Context, P], R]) -> t.Callable[P, R]  # Marks a callback as wanting to receive the current context object as first argument.
def pass_obj(f: t.Callable[te.Concatenate[T, P], R]) -> t.Callable[P, R]  # Similar to :func:`pass_context`, but only pass the object on the context onwards (:attr:`Context.obj`).  This is useful if that object represents the state of a
def make_pass_decorator(object_type: type[T], ensure: bool=False) -> t.Callable[[t.Callable[te.Concatenate[T, P], R]], t.Callable[P, R]]  # Given an object type this creates a decorator that will work similar to :func:`pass_obj` but instead of passing the object of the current context, it will find 
def pass_meta_key(key: str, *, doc_description: str | None=None) -> t.Callable[[t.Callable[te.Concatenate[T, P], R]], t.Callable[P, R]]  # Create a decorator that passes a key from :attr:`click.Context.meta` as the first argument to the decorated function.
def command(name: _AnyCallable) -> Command  # 
def command(name: str | None, cls: type[CmdType], **attrs: t.Any) -> t.Callable[[_AnyCallable], CmdType]  # 
def command(name: None=None, *, cls: type[CmdType], **attrs: t.Any) -> t.Callable[[_AnyCallable], CmdType]  # 
def command(name: str | None=..., cls: None=None, **attrs: t.Any) -> t.Callable[[_AnyCallable], Command]  # 
def command(name: str | _AnyCallable | None=None, cls: type[CmdType] | None=None, **attrs: t.Any) -> Command | t.Callable[[_AnyCallable], Command | CmdType]  # Creates a new :class:`Command` and uses the decorated function as callback.  This will also automatically attach all decorated :func:`option`\s and :func:`argum
def group(name: _AnyCallable) -> Group  # 
def group(name: str | None, cls: type[GrpType], **attrs: t.Any) -> t.Callable[[_AnyCallable], GrpType]  # 
def group(name: None=None, *, cls: type[GrpType], **attrs: t.Any) -> t.Callable[[_AnyCallable], GrpType]  # 
def group(name: str | None=..., cls: None=None, **attrs: t.Any) -> t.Callable[[_AnyCallable], Group]  # 
def group(name: str | _AnyCallable | None=None, cls: type[GrpType] | None=None, **attrs: t.Any) -> Group | t.Callable[[_AnyCallable], Group | GrpType]  # Creates a new :class:`Group` with a function as callback.  This works otherwise the same as :func:`command` just that the `cls` parameter is set to :class:`Grou
def argument(*param_decls: str, cls: type[Argument] | None=None, **attrs: t.Any) -> t.Callable[[FC], FC]  # Attaches an argument to the command.  All positional arguments are passed as parameter declarations to :class:`Argument`; all keyword arguments are forwarded un
def option(*param_decls: str, cls: type[Option] | None=None, **attrs: t.Any) -> t.Callable[[FC], FC]  # Attaches an option to the command.  All positional arguments are passed as parameter declarations to :class:`Option`; all keyword arguments are forwarded unchan
def confirmation_option(*param_decls: str, **kwargs: t.Any) -> t.Callable[[FC], FC]  # Add a ``--yes`` option which shows a prompt before continuing if not passed. If the prompt is declined, the program will exit.
def password_option(*param_decls: str, **kwargs: t.Any) -> t.Callable[[FC], FC]  # Add a ``--password`` option which prompts for a password, hiding input and asking to enter the value again for confirmation.
def version_option(version: str | None=None, *param_decls: str, package_name: str | None=None, prog_name: str | None=None, message: str | None=None, **kwargs: t.Any) -> t.Callable[[FC], FC]  # Add a ``--version`` option which immediately prints the version number and exits the program.
def custom_version_option(callback: t.Callable[[Context], str], *param_decls: str, **kwargs: t.Any) -> t.Callable[[FC], FC]  # Add a ``--version`` option whose output is produced by ``callback``.
def help_option(*param_decls: str, **kwargs: t.Any) -> t.Callable[[FC], FC]  # Pre-configured ``--help`` option which immediately prints the help page and exits the program.

## src/click/termui.py (1024 lines)
def hidden_prompt_func(prompt: str) -> str  # 
def prompt(text: str, default: str | None=None, hide_input: bool=False, confirmation_prompt: bool | str=False, type: None=None, value_proc: None=None, prompt_suffix: str=': ', show_default: bool | str=True, err: bool=False, show_choices: bool=True) -> str  # 
def prompt(text: str, default: V | str | None=None, hide_input: bool=False, confirmation_prompt: bool | str=False, type: ParamType[V, str] | type[V] | None=None, value_proc: t.Callable[[str], V] | None=None, prompt_suffix: str=': ', show_default: bool | str=True, err: bool=False, show_choices: bool=True) -> V  # 
def prompt(text: str, default: V | str | None=None, hide_input: bool=False, confirmation_prompt: bool | str=False, type: ParamType[V, str] | type[V] | None=None, value_proc: t.Callable[[str], V] | None=None, prompt_suffix: str=': ', show_default: bool | str=True, err: bool=False, show_choices: bool=True) -> V  # Prompts a user for input.  This is a convenience function that can be used to prompt a user for input later.
def confirm(text: str, default: bool | None=False, abort: bool=False, prompt_suffix: str=': ', show_default: bool=True, err: bool=False) -> bool  # Prompts for confirmation (yes/no question).
def get_pager_file(color: bool | None=None) -> t.ContextManager[t.TextIO]  # Context manager.
def echo_via_pager(text_or_generator: cabc.Iterable[str] | t.Callable[[], cabc.Iterable[str]] | str, color: bool | None=None) -> None  # This function takes a text and shows it via an environment specific pager on stdout.
def progressbar(*, length: int, label: str | None=None, hidden: bool=False, show_eta: bool=True, show_percent: bool | None=None, show_pos: bool=False, fill_char: str='#', empty_char: str='-', bar_template: str='%(label)s  [%(bar)s]  %(info)s', info_sep: str='  ', width: int=36, file: t.TextIO | None=None, color: bool | None=None, update_min_steps: int=1) -> ProgressBar[int]  # 
def progressbar(iterable: cabc.Iterable[V] | None=None, length: int | None=None, label: str | None=None, hidden: bool=False, show_eta: bool=True, show_percent: bool | None=None, show_pos: bool=False, item_show_func: t.Callable[[V | None], str | None] | None=None, fill_char: str='#', empty_char: str='-', bar_template: str='%(label)s  [%(bar)s]  %(info)s', info_sep: str='  ', width: int=36, file: t.TextIO | None=None, color: bool | None=None, update_min_steps: int=1) -> ProgressBar[V]  # 
def progressbar(iterable: cabc.Iterable[V] | None=None, length: int | None=None, label: str | None=None, hidden: bool=False, show_eta: bool=True, show_percent: bool | None=None, show_pos: bool=False, item_show_func: t.Callable[[V | None], str | None] | None=None, fill_char: str='#', empty_char: str='-', bar_template: str='%(label)s  [%(bar)s]  %(info)s', info_sep: str='  ', width: int=36, file: t.TextIO | None=None, color: bool | None=None, update_min_steps: int=1) -> ProgressBar[V]  # This function creates an iterable context manager that can be used to iterate over something while showing a progress bar.  It will either iterate over the `ite
def clear() -> None  # Clears the terminal screen.  This will have the effect of clearing the whole visible space of the terminal and moving the cursor to the top left.  This does not
def style(text: t.Any, fg: int | tuple[int, int, int] | str | None=None, bg: int | tuple[int, int, int] | str | None=None, bold: bool | None=None, dim: bool | None=None, underline: bool | None=None, overline: bool | None=None, italic: bool | None=None, blink: bool | None=None, reverse: bool | None=None, strikethrough: bool | None=None, reset: bool=True) -> str  # Styles a text with ANSI styles and returns the new string.  By default the styling is self contained which means that at the end of the string a reset code is i
def unstyle(text: str) -> str  # Removes ANSI styling information from a string.  Usually it's not necessary to use this function as Click's echo function will automatically remove styling if n
def secho(message: t.Any | None=None, file: t.IO[t.AnyStr] | None=None, nl: bool=True, err: bool=False, color: bool | None=None, **styles: t.Any) -> None  # This function combines :func:`echo` and :func:`style` into one call.  As such the following two calls are the same::
def edit(text: bytes | bytearray, editor: str | None=None, env: cabc.Mapping[str, str] | None=None, require_save: bool=False, extension: str='.txt') -> bytes | None  # 
def edit(text: str, editor: str | None=None, env: cabc.Mapping[str, str] | None=None, require_save: bool=True, extension: str='.txt') -> str | None  # 
def edit(text: None=None, editor: str | None=None, env: cabc.Mapping[str, str] | None=None, require_save: bool=True, extension: str='.txt', filename: str | os.PathLike[str] | cabc.Iterable[str | os.PathLike[str]] | None=None) -> None  # 
def edit(text: str | bytes | bytearray | None=None, editor: str | None=None, env: cabc.Mapping[str, str] | None=None, require_save: bool=True, extension: str='.txt', filename: str | os.PathLike[str] | cabc.Iterable[str | os.PathLike[str]] | None=None) -> str | bytes | bytearray | None  # Edits the given text in the defined editor.  If an editor is given (should be the full path to the executable but the regular operating system search path is us
def launch(url: str, wait: bool=False, locate: bool=False) -> int  # This function launches the given URL (or filename) in the default viewer application for this file type.  If this is an executable, it might launch the executab
def getchar(echo: bool=False) -> str  # Fetches a single character from the terminal and returns it.  This will always return a unicode character and under certain rare circumstances this might return
def raw_terminal() -> AbstractContextManager[int]  # 
def pause(info: str | None=None, err: bool=False) -> None  # This command stops execution and waits for the user to press any key to continue.  This is similar to the Windows batch "pause" command.  If the program is not 

## src/click/formatting.py (320 lines)
def measure_table(rows: cabc.Iterable[tuple[str, str]]) -> tuple[int, ...]  # 
def iter_rows(rows: cabc.Iterable[tuple[str, str]], col_count: int) -> cabc.Iterator[tuple[str, ...]]  # 
def wrap_text(text: str, width: int=78, initial_indent: str='', subsequent_indent: str='', preserve_paragraphs: bool=False) -> str  # A helper function that intelligently wraps text.  By default, it assumes that it operates on a single paragraph of text but if the `preserve_paragraphs` paramet
class HelpFormatter():  # This class helps with formatting text-based help pages.  It's usually just needed for very special internal cases, but it's also exposed so that developers can 
    def __init__(self, indent_increment: int=2, width: int | None=None, max_width: int | None=None) -> None
    def write(self, string: str) -> None
    def indent(self) -> None
    def dedent(self) -> None
    def write_usage(self, prog: str, args: str='', prefix: str | None=None) -> None
    def write_heading(self, heading: str) -> None
    def write_paragraph(self) -> None
    def write_text(self, text: str) -> None
    def write_dl(self, rows: cabc.Iterable[tuple[str, str]], col_max: int=30, col_spacing: int=2) -> None
    def section(self, name: str) -> cabc.Generator[None]
    def indentation(self) -> cabc.Generator[None]
    def getvalue(self) -> str
def join_options(options: cabc.Iterable[str]) -> tuple[str, bool]  # Given a list of option strings this joins them in the most appropriate way and returns them in the form ``(formatted_string, any_prefix_is_slash)`` where the se

## src/click/utils.py (676 lines)
def make_str(value: t.Any) -> str  # Converts a value into a valid string.
class _LazyFile():  # A lazy file works like a regular file but it does not fully open the file but it does perform some basic checks early to see if the filename parameter does make
    def __init__(self, filename: str | os.PathLike[str], mode: str='r', encoding: str | None=None, errors: str | None='strict', atomic: bool=False) -> None
    def open(self) -> t.IO[t.Any]
    def close(self) -> None
    def close_intelligently(self) -> None
class _KeepOpenFile():  # Proxy a file object but keep it open across a ``with`` block.
    def __init__(self, file: t.IO[t.Any]) -> None
def echo(message: object=None, file: t.IO[t.Any] | None=None, nl: bool=True, err: bool=False, color: bool | None=None) -> None  # Print a message and newline to stdout or a file. This should be used instead of :func:`print` because it provides better support for different data, files, and 
def open_file(filename: str | os.PathLike[str], mode: str='r', encoding: str | None=None, errors: str | None='strict', lazy: bool=False, atomic: bool=False) -> t.IO[t.Any]  # Open a file, with extra behavior to handle ``'-'`` to indicate a standard stream, lazy open on write, and atomic write. Similar to the behavior of the :class:`~
def format_filename(filename: str | bytes | os.PathLike[str] | os.PathLike[bytes], shorten: bool=False) -> str  # Format a filename as a string for display. Ensures the filename can be displayed by replacing any invalid bytes or surrogate escapes in the name with the replac
def get_app_dir(app_name: str, roaming: bool=True, force_posix: bool=False) -> str  # Returns the config folder for the application.  The default behavior is to return whatever is most appropriate for the operating system.
class _PacifyFlushWrapper():  # This wrapper is used to catch and suppress BrokenPipeErrors resulting from ``.flush()`` being called on broken pipe during the shutdown/final-GC of the Python i
    def __init__(self, wrapped: t.IO[t.Any]) -> None
    def flush(self) -> None

## src/click/testing.py (796 lines)
class EchoingStdin():  # 
    def __init__(self, input: t.BinaryIO, output: t.BinaryIO) -> None
    def read(self, n: int=-1) -> bytes
    def read1(self, n: int=-1) -> bytes
    def readline(self, n: int=-1) -> bytes
    def readlines(self) -> list[bytes]
class _FDCapture():  # Redirect a file descriptor to a temporary file for capture.
    def __init__(self, targetfd: int) -> None
    def start(self) -> None
    def stop(self) -> bytes
class BytesIOCopy(io.BytesIO):  # Patch ``io.BytesIO`` to let the written stream be copied to another.
    def __init__(self, copy_to: io.BytesIO) -> None
    def flush(self) -> None
    def write(self, b: ReadableBuffer) -> int
class StreamMixer():  # Mixes `<stdout>` and `<stderr>` streams.
    def __init__(self) -> None
class _NamedTextIOWrapper(io.TextIOWrapper):  # A :class:`~io.TextIOWrapper` with custom ``name`` and ``mode`` that does not close its underlying buffer.
    def __init__(self, buffer: t.BinaryIO, name: str, mode: str, **kwargs: t.Any) -> None
    def close(self) -> None
    def fileno(self) -> int
    def name(self) -> str
    def mode(self) -> str
def make_input_stream(input: str | bytes | t.IO[t.Any] | None, charset: str) -> t.BinaryIO  # 
class Result():  # Holds the captured result of an invoked CLI script.
    def __init__(self, runner: CliRunner, stdout_bytes: bytes, stderr_bytes: bytes, output_bytes: bytes, return_value: t.Any, exit_code: int, exception: BaseException | None, exc_info: ExceptionInfo | None=None) -> None
    def output(self) -> str
    def stdout(self) -> str
    def stderr(self) -> str
class CliRunner():  # The CLI runner provides functionality to invoke a Click command line script for unittesting purposes in a isolated environment.  This only works in single-threa
    def __init__(self, charset: str='utf-8', env: cabc.Mapping[str, str | None] | None=None, echo_stdin: bool=False, catch_exceptions: bool=True, capture: CaptureMode='sys') -> None
    def get_default_prog_name(self, cli: Command) -> str
    def make_env(self, overrides: cabc.Mapping[str, str | None] | None=None) -> cabc.Mapping[str, str | None]
    def isolation(self, input: str | bytes | t.IO[t.Any] | None=None, env: cabc.Mapping[str, str | None] | None=None, color: bool=False) -> cabc.Generator[tuple[io.BytesIO, io.BytesIO, io.BytesIO]]
    def invoke(self, cli: Command, args: str | cabc.Sequence[str] | None=None, input: str | bytes | t.IO[t.Any] | None=None, env: cabc.Mapping[str, str | None] | None=None, catch_exceptions: bool | None=None, color: bool=False, **extra: t.Any) -> Result
    def isolated_filesystem(self, temp_dir: str | os.PathLike[str] | None=None) -> cabc.Generator[str]

## src/click/shell_completion.py (796 lines)
def shell_complete(cli: Command, ctx_args: cabc.MutableMapping[str, t.Any], prog_name: str, complete_var: str, instruction: str) -> t.Literal[0, 1]  # Perform shell completion for the given CLI program.
class CompletionItem(t.Generic[_ValueT_co]):  # Represents a completion value and metadata about the value. The default metadata is ``type`` to indicate special shell handling, and ``help`` if a shell support
    def __init__(self, value: _ValueT_co, type: str='plain', help: str | None=None, **kwargs: t.Any) -> None
class _SourceVarsDict(t.TypedDict):  # 
class ShellComplete():  # Base class for providing shell completion support. A subclass for a given shell will override attributes and methods to implement the completion instructions (`
    def __init__(self, cli: Command, ctx_args: cabc.MutableMapping[str, t.Any], prog_name: str, complete_var: str) -> None
    def func_name(self) -> str
    def source_vars(self) -> _SourceVarsDict
    def source(self) -> str
    def get_completion_args(self) -> tuple[list[str], str]
    def get_completions(self, args: list[str], incomplete: str) -> list[CompletionItem[str]]
    def format_completion(self, item: CompletionItem[str]) -> str
    def complete(self) -> str
class BashComplete(ShellComplete):  # Shell completion for Bash.
    def source(self) -> str
    def get_completion_args(self) -> tuple[list[str], str]
    def format_completion(self, item: CompletionItem[t.Any]) -> str
class ZshComplete(ShellComplete):  # Shell completion for Zsh.
    def get_completion_args(self) -> tuple[list[str], str]
    def format_completion(self, item: CompletionItem[str]) -> str
class FishComplete(ShellComplete):  # Shell completion for Fish.
    def get_completion_args(self) -> tuple[list[str], str]
    def format_completion(self, item: CompletionItem[str]) -> str
class PowerShellComplete(ShellComplete):  # Shell completion for PowerShell (Windows PowerShell 5.1+ and pwsh 7+).
    def get_completion_args(self) -> tuple[list[str], str]
    def format_completion(self, item: CompletionItem[str]) -> str
def add_completion_class(cls: type[_ShellCompleteT], name: str | None=None) -> type[_ShellCompleteT]  # Register a :class:`ShellComplete` subclass under the given name. The name will be provided by the completion instruction environment variable during completion.
def get_completion_class(shell: t.Literal['bash']) -> type[BashComplete]  # 
def get_completion_class(shell: t.Literal['fish']) -> type[FishComplete]  # 
def get_completion_class(shell: t.Literal['zsh']) -> type[ZshComplete]  # 
def get_completion_class(shell: str) -> type[ShellComplete] | None  # 
def get_completion_class(shell: str) -> type[ShellComplete] | None  # Look up a registered :class:`ShellComplete` subclass by the name provided by the completion instruction environment variable. If the name isn't registered, retu
def split_arg_string(string: str) -> list[str]  # Split an argument string as with :func:`shlex.split`, but don't fail if the string is incomplete. Ignores a missing closing quote or incomplete escape sequence 

## src/click/exceptions.py (378 lines)
class ClickException(Exception):  # An exception that Click can handle and show to the user.
    def __init__(self, message: str) -> None
    def format_message(self) -> str
    def show(self, file: t.IO[t.Any] | None=None) -> None
class UsageError(ClickException):  # An internal exception that signals a usage error.  This typically aborts any further handling.
    def __init__(self, message: str, ctx: Context | None=None) -> None
    def show(self, file: t.IO[t.Any] | None=None) -> None
class BadParameter(UsageError):  # An exception that formats out a standardized error message for a bad parameter.  This is useful when thrown from a callback or type as Click will attach context
    def __init__(self, message: str, ctx: Context | None=None, param: Parameter | None=None, param_hint: cabc.Sequence[str] | str | None=None) -> None
    def format_message(self) -> str
class MissingParameter(BadParameter):  # Raised if click required an option or argument but it was not provided when invoking the script.
    def __init__(self, message: str | None=None, ctx: Context | None=None, param: Parameter | None=None, param_hint: cabc.Sequence[str] | str | None=None, param_type: str | None=None) -> None
    def format_message(self) -> str
class NoSuchOption(UsageError):  # Raised if Click attempted to handle an option that does not exist.
    def __init__(self, option_name: str, message: str | None=None, possibilities: cabc.Iterable[str] | None=None, ctx: Context | None=None) -> None
    def format_message(self) -> str
class NoSuchCommand(UsageError):  # Raised if Click attempted to handle a command that does not exist.
    def __init__(self, command_name: str, message: str | None=None, possibilities: cabc.Iterable[str] | None=None, ctx: Context | None=None) -> None
    def format_message(self) -> str
class BadOptionUsage(UsageError):  # Raised if an option is generally supplied but the use of the option was incorrect.  This is for instance raised if the number of arguments for an option is not 
    def __init__(self, option_name: str, message: str, ctx: Context | None=None) -> None
class BadArgumentUsage(UsageError):  # Raised if an argument is generally supplied but the use of the argument was incorrect.  This is for instance raised if the number of values for an argument is n
class NoArgsIsHelpError(UsageError):  # 
    def __init__(self, ctx: Context) -> None
    def show(self, file: t.IO[t.Any] | None=None) -> None
class FileError(ClickException):  # Raised if a file cannot be opened.
    def __init__(self, filename: str, hint: str | None=None) -> None
    def format_message(self) -> str
class Abort(RuntimeError):  # An internal signalling exception that signals Click to abort.
class Exit(RuntimeError):  # An exception that indicates that the application should exit with some status code.
    def __init__(self, code: int=0) -> None
</api>

Propose 8 feature ideas, one for each of these variation axes, in this order:
- parameter-types: new or extended ParamType behaviour (conversion, validation, ranges, choices)
- option-semantics: how options/arguments are declared, defaulted, combined or constrained
- help-output: help text, usage lines, formatting and documentation output
- invocation-context: Context, command/group dispatch, chaining, callbacks and lifecycle
- testing-utilities: click.testing CliRunner and Result features for testing CLIs
- shell-completion: shell completion items, sources and behaviour
- terminal-ui: termui helpers: prompts, confirmation, progress, styling, echo
- errors-and-exit: exception types, error messages, exit codes and their reporting

Requirements for every idea:
- It is a plausible feature request a maintainer could accept: useful, small-to-medium
  (roughly 20-150 changed lines of source), and consistent with the existing design.
- It does NOT already exist in the project and is not a bug fix.
- Its behaviour is fully specifiable and testable with plain pytest and click.testing,
  without network access, real terminals, timing, randomness or external programs.
- It must not change the documented behaviour that existing tests rely on: the new
  behaviour is opt-in (new parameter, new method, new class) or clearly additive.
- Ideas must be substantively different from each other: different behaviour and
  different code paths, not the same mechanism applied to different names.
- No security exploits, network calls or credential handling.

Reply with a JSON array only. Each element:
{
  "slug": "short-kebab-case-id",
  "title": "imperative one-line title",
  "category": "<axis key exactly as given>",
  "summary": "two or three sentences describing the feature from the user's side",
  "touches": ["src/... files expected to change"],
  "new_api_names": ["new public identifiers or keyword arguments this introduces"],
  "behaviours": ["5 to 8 concrete, testable behaviours, including edge cases and errors"]
}

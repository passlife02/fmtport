"""CLI 共享基类与 mixin：被 ui 与各 formats 插件复用。"""

from __future__ import annotations

import io
import sys
from typing import TYPE_CHECKING, ClassVar, cast

if TYPE_CHECKING:
    from typing import Any, Callable, Sequence, Type

    from cattrs import Converter
    from plumbum import LocalPath

    from .types import Schema, TypedData

from plumbum.cli import Application, ExistingFile, Flag, Range, SwitchAttr
from plumbum.colors import (
    blue,  # pyright: ignore [reportAttributeAccessIssue]
    green,  # pyright: ignore [reportAttributeAccessIssue]
    magenta,  # pyright: ignore [reportAttributeAccessIssue]
    yellow,  # pyright: ignore [reportAttributeAccessIssue]
)

from . import __version__
from .dumpers import dump_from_nestedtext, dump_to_nestedtext, dump_to_schema
from .exceptions import FmtError
from .formats import nestedtext


class Command(Application):
    """Base class for all commands."""

    PROGNAME = green
    VERSION = __version__ | blue
    COLOR_USAGE = green
    COLOR_GROUPS: ClassVar = {'Meta-switches': magenta, 'Switches': yellow, 'Subcommands': blue}
    SUBCOMMAND_HELPMSG = False


class Subcommand(Command):
    """Base class for all subcommands."""

    ALLOW_ABBREV = True  # incompatible with --help-all
    # TODO: plumbum issue about that, maybe


Subcommand.unbind_switches('help-all')


class SupportsNull:
    """Mixin for SubcommandOfPortOut+SupportsTypes commands which support null."""

    null_paths = SwitchAttr(
        ('null', 'n'),
        list=True,
        argname='YAMLPATH',
        help="把匹配该 YAML Path 的空字符串转换为 null",
    )


class SupportsDate:
    """Mixin for SubcommandOfPortOut+SupportsTypes commands which support dates."""

    date_paths = SwitchAttr(
        ('date', 'd'),
        list=True,
        argname='YAMLPATH',
        help="把匹配该 YAML Path 的值按 ISO 8601 转换为日期或时间",
    )


class SubcommandOfPortOut(Subcommand):
    """PortOut（NestedText → 其他格式）子命令基类。"""

    OTHER_FORMAT = "some other format"
    DOCSTRING_TMPL = "读取 NestedText，输出为 {other_format}。"
    DESCRIPTION_MORE_TMPL = """
示例：
    fmtport {subcommand} config.nt
    cat config.nt | fmtport {subcommand}
"""

    def dump(
        self,
        *,
        input_files: LocalPath,
        dump_stdout: Callable[[TypedData], None],
        dump_str: Callable[[TypedData], str],
        fmt: str,
        converter: Converter,
        fix_data: Callable[[TypedData], TypedData] | None = None,
    ):
        r"""
        Read NestedText from stdin or ``input_files``, and send another format to stdout.

        Args:
            input_files: ``LocalPath``\ s with NestedText content.
            dump_stdout: A function to dump the data to stdout, plainly.
            dump_str: A function to dump the data to a string, also plain,
                for potential colorizing.
            fmt: The format to use for dumping (e.g., 'toml').
            converter: A ``Converter`` used to ``unstructure`` the result
                to match specific type support.
            fix_data: A function to fix the data, post-uptyping, if necessary.
        """
        dump_from_nestedtext(
            input_files=input_files,
            dump_stdout=dump_stdout,
            dump_str=dump_str,
            fmt=fmt,
            converter=converter,
            fix_data=fix_data,
        )


class PortInBase(Command):
    """所有“转为 NestedText”命令的基类。"""

    inline_width = SwitchAttr(
        ('inline-width', 'i'),
        argtype=Range(0, 120),  # type: ignore
        default=0,
        argname='WIDTH',
        help="行内字典/列表的最大宽度（0 表示始终展开）",
    )
    to_schema = Flag(('to-schema', 's'), help="不转换数据，而是生成类型 schema")

    def dump(
        self,
        *,
        load_stdin: Callable[[], TypedData],
        load_file: Callable[[LocalPath], TypedData],
        input_files: Sequence[LocalPath],
    ):
        r"""
        Convert inputs to NestedText or NestedText schema and dump to stdout.

        Args:
            input_files: ``LocalPath``\ s with typed data content.
            load_stdin: A function to load typed data from stdin.
            load_file: A function to load typed data from a ``LocalPath``.
        """
        kwargs = {'load_stdin': load_stdin, 'load_file': load_file, 'input_files': input_files}
        if not self.to_schema:
            dump_to_nestedtext(**kwargs, inline_width=cast(int, self.inline_width))
        else:
            dump_to_schema(**kwargs)


class SubcommandOfPortIn(PortInBase, Subcommand):
    """PortIn（其他格式 → NestedText）子命令基类。"""

    OTHER_FORMAT = "some other format"
    DOCSTRING_TMPL = "读取 {other_format}，输出为 NestedText。"

    DESCRIPTION_MORE_TMPL = """
示例：
    fmtback {subcommand} config.{extension}
    fmtback {subcommand} config.{extension} --to-schema > config.types.nt
    cat config.{extension} | fmtback {subcommand}
"""


class SupportsTypes:
    """支持显式类型转换的输出格式子命令 mixin。"""

    DESCRIPTION_MORE_TMPL = """
默认情况下，生成的 {other_format} 只包含字符串、数组和映射。
用 YAML Path 选中节点后，可以显式转换为 {types} 等类型。

开关可以写在文件名之前或之后。

示例：
    fmtport {subcommand} config.nt
    fmtport {subcommand} config.nt --number font.size --boolean font.bold
    fmtport {subcommand} config.nt --schema config.types.nt
    cat config.nt | fmtport {subcommand}
"""

    schema_files: list[LocalPath] = SwitchAttr(
        ('schema', 's'),
        argtype=ExistingFile,  # type: ignore
        list=True,
        argname='SCHEMA_FILE',
        help=(
            "从 NestedText schema 文件读取类型规则：顶层键是类型名"
            "（null / boolean / number / date 的子集），值为对应的 YAML Path 列表。可重复指定"
        ),
    )
    bool_paths: list[str] = SwitchAttr(  # pyright: ignore [reportAssignmentType]
        ('boolean', 'b'),
        list=True,
        argname='YAMLPATH',
        help="把匹配该 YAML Path 的值转换为布尔值",
    )
    num_paths: list[str] = SwitchAttr(  # pyright: ignore [reportAssignmentType]
        ('number', 'int', 'float', 'i', 'f'),
        list=True,
        argname='YAMLPATH',
        help="把匹配该 YAML Path 的值转换为数字",
    )

    def _yamlpaths(self) -> dict[str, list[str]]:
        # How risky is this, with unexpected *_paths attributes?
        return {attr: getattr(self, attr) for attr in dir(self) if attr.endswith('_paths')}

    def _absorb_schema_files(self):
        for schema_file in self.schema_files:
            schema = cast('Schema', nestedtext.load(schema_file))
            self.bool_paths = [*schema.get('boolean', ()), *self.bool_paths]
            self.num_paths = [*schema.get('number', ()), *self.num_paths]
            if isinstance(self, SupportsNull):
                self.null_paths = [*schema.get('null', ()), *self.null_paths]
            if isinstance(self, SupportsDate):
                self.date_paths = [*schema.get('date', ()), *self.date_paths]

    def dump(  # noqa: D102
        self,
        *,
        input_files: LocalPath,
        dump_stdout: Callable[[TypedData], None],
        dump_str: Callable[[TypedData], str],
        fmt: str,
        converter: Converter,
        fix_data: Callable[[TypedData], TypedData] | None = None,
    ):
        self._absorb_schema_files()
        dump_from_nestedtext(
            input_files=input_files,
            dump_stdout=dump_stdout,
            dump_str=dump_str,
            fmt=fmt,
            converter=converter,
            fix_data=fix_data,
            **self._yamlpaths(),
        )

    dump.__doc__ = SubcommandOfPortOut.dump.__doc__


def description_more_for_supports_types(cls: Type[SupportsTypes]) -> Type[SupportsTypes]:  # noqa: UP006
    """
    Add DESCRIPTION_MORE to an fmtport subcommand class.

    Makes use of its ``OTHER_FORMAT`` and ``DESCRIPTION_MORE_TMPL`` attributes,
    as well as its mixin inheritance.

    Args:
        cls: A SubcommandOfPortOut class which supports types.

    Returns:
        The same cls, with ``DESCRIPTION_MORE`` added.
    """
    type_names = ['boolean', 'number']
    if issubclass(cls, SupportsNull):  # pyright: ignore [reportArgumentType]
        type_names.append('null')
    if issubclass(cls, SupportsDate):
        type_names.append('date')
    types = f"{', '.join(type_names[:-1])} or {type_names[-1]}"

    name = cast('SubcommandOfPortOut', cls).OTHER_FORMAT.lower()
    cls.DESCRIPTION_MORE = cls.DESCRIPTION_MORE_TMPL.format(  # pyright: ignore [reportAttributeAccessIssue]
        other_format=cls.OTHER_FORMAT,  # pyright: ignore [reportAttributeAccessIssue]
        subcommand=name,  # pyright: ignore [reportAttributeAccessIssue]
        types=types,
    )

    cls.DESCRIPTION_MORE += f"\n调用方式：fmtport {name} [选项] 文件...\n"

    return cls


def description_more_for_fmtback_subcommand(
    cls: Type[SubcommandOfPortIn],  # noqa: UP006
) -> Type[SubcommandOfPortIn]:  # noqa: UP006
    """
    Add DESCRIPTION_MORE to a fmtback subcommand class.

    Makes use of its ``OTHER_FORMAT`` and ``DESCRIPTION_MORE_TMPL`` attributes.

    Args:
        cls: A SubcommandOfPortIn class.

    Returns:
        The same cls, with ``DESCRIPTION_MORE`` added.
    """
    name = cls.OTHER_FORMAT.lower()

    cls.DESCRIPTION_MORE = cls.DESCRIPTION_MORE_TMPL.format(  # pyright: ignore [reportAttributeAccessIssue]
        subcommand=name, extension={'yaml': 'yml'}.get(name, name)
    )

    if name in ('xml',):
        cls.DESCRIPTION_MORE = (  # pyright: ignore [reportAttributeAccessIssue]
            '\n'.join(
                line
                for line in cls.DESCRIPTION_MORE.splitlines()  # pyright: ignore [reportAttributeAccessIssue]
                if '--to-schema' not in line
            )
            + '\n'
        )

    cls.DESCRIPTION_MORE += f"\n调用方式：fmtback {name} [选项] 文件...\n"

    return cls


def description_more_for_subcommand(
    cls: Type[SupportsTypes] | Type[SubcommandOfPortIn],  # noqa: UP006
) -> Type[SupportsTypes] | Type[SubcommandOfPortIn]:  # noqa: UP006
    """
    Add DESCRIPTION_MORE to a subcommand class.

    Dispatches to description_more_for_supports_types and description_more_for_fmtback_subcommand.

    Args:
        cls: A SupportsTypes (and SubcommandOfPortOut) or SubcommandOfPortIn class.

    Returns:
        The same cls, with ``DESCRIPTION_MORE`` added.
    """
    if issubclass(cls, SupportsTypes):
        return description_more_for_supports_types(cls)
    if issubclass(cls, SubcommandOfPortIn):
        return description_more_for_fmtback_subcommand(cls)
    if issubclass(cls, SubcommandOfPortOut):
        return description_more_for_supports_types(cls)  # works for now
    return cls


def docstring_for_subcommand(
    cls: Type[SubcommandOfPortOut | SubcommandOfPortIn],  # noqa: UP006
) -> Type[SubcommandOfPortOut | SubcommandOfPortIn]:  # noqa: UP006
    """
    Add a docstring to a subcommand class, using its ``DOCSTRING_TMPL`` and ``OTHER_FORMAT``.

    Args:
        cls: A SubcommandOfPortOut or SubcommandOfPortIn class.

    Returns:
        The same cls, with a docstring added.
    """
    cls.__doc__ = cls.DOCSTRING_TMPL.format(other_format=cls.OTHER_FORMAT)
    return cls


def invoke_command(
    command: Command, error_kwargs: dict[str, Any], *args: Any, **kwargs: Any
):
    """
    Invoke the command with the given arguments.

    Args:
        command: The command to invoke.
        error_kwargs: The keyword arguments to pass to the FmtError constructor.
        args: The positional arguments to pass to the command.
        kwargs: The keyword arguments to pass to the command.

    Raises:
        FmtError: If the command fails.
    """
    _, ret = command.invoke(*args, **kwargs)
    if ret:
        raise FmtError(**error_kwargs)


def get_command_stdout(
    command: Command, error_kwargs: dict[str, Any], *args: Any, **kwargs: Any
) -> str:
    """
    Return the stdout content from the given command invocation.

    Args:
        command: The command to invoke.
        error_kwargs: The keyword arguments to pass to the FmtError constructor.
        args: The positional arguments to pass to the command.
        kwargs: The keyword arguments to pass to the command.

    Returns:
        The stdout content from the given command invocation.

    Raises:
        FmtError: If the command fails.
        Exception: If the command raises a very unexpected exception.
    """
    sys_stdout = sys.stdout
    fake_stdout = io.StringIO()
    try:
        sys.stdout = fake_stdout
        _, ret = command.invoke(*args, **kwargs)
    except Exception:
        raise
    else:
        content = fake_stdout.getvalue()
    finally:
        sys.stdout = sys_stdout
        fake_stdout.close()
    if ret:
        raise FmtError(**error_kwargs)
    return content


def propagate_options_to_subcommand(root: Command, option_cli_names: Sequence[str]):
    """
    Add user-supplied opts from the root to its nested command, unless supplied there, too.

    Args:
        root: The root (parent) Command.
        option_cli_names:
            The names of the options to propagate as they appear on the command line,
            but without the leading dashes. For example, ['inline-width'].

    Raises:
        FmtError: If no subcommand is detected.
    """
    if not root.nested_command:
        raise FmtError(
            title="No subcommand detected",
            summary="Tried to propagate options to a subcommand, but none detected.",
        )
    subcommand_args = set(root.nested_command[1][1:])
    for name in option_cli_names:
        opt = getattr(root.__class__, name.replace('-', '_'))
        default = opt._default_value  # noqa: SLF001
        val = getattr(root, name.replace('-', '_'))
        opt_strings = [
            (f"--{s}" if len(s) > 1 else f"-{s}")
            for s in root._switches_by_name[name].names  # noqa: SLF001
        ]

        # TODO: better than comparing to default would be to detect if it's in the passed args,
        #       in case subcommand has a different default
        if val != default and not subcommand_args.intersection(opt_strings):
            if isinstance(opt, Flag):
                root.nested_command[1].append(opt_strings[0])
            else:
                root.nested_command[1].extend((opt_strings[0], str(val)))

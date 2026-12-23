"""fmtport 命令行入口：解析参数并调度各个格式转换器。"""

from __future__ import annotations

import sys
from importlib import import_module, resources
from typing import TYPE_CHECKING, cast

from plumbum import local
from plumbum.cli import ExistingFile, Set, SwitchAttr

from .commands import (
    Command,
    PortInBase,
    SubcommandOfPortIn,
    SupportsTypes,
    get_command_stdout,
    invoke_command,
    propagate_options_to_subcommand,
)
from .exceptions import FmtError, friendly_exceptions

if TYPE_CHECKING:
    from plumbum import LocalPath

# 扫描 formats 包，自动装载各格式插件
FORMATS = [
    import_module(f"fmtport.formats.{fmt.split('.', 1)[0]}")
    for fmt in resources.contents('fmtport.formats')
    if (fmt not in 'nestedtext.py' and not fmt.startswith('__'))
]

IN_SUBCOMMANDS: dict[str, type] = {}
OUT_SUBCOMMANDS: dict[str, type] = {}
_out_names: set[str] = set()
for fmt in FORMATS:
    _out_names.update(fmt.SUBCOMMANDS['fmtport']['names'])
    for ext in fmt.EXTENSIONS:
        IN_SUBCOMMANDS[ext] = fmt.SUBCOMMANDS['fmtback']['app']
        OUT_SUBCOMMANDS[ext] = fmt.SUBCOMMANDS['fmtport']['app']
OUT_FORMAT_NAMES = sorted(_out_names)


class WithFromSwitch:
    """输入格式开关 -f / --from。"""

    from_format = SwitchAttr(
        ('from', 'f'),
        argtype=Set(*IN_SUBCOMMANDS.keys(), case_sensitive=False),  # pyright: ignore [reportArgumentType]
        argname='FROM_FORMAT',
        help="输入数据的格式（从标准输入读取时必填）",
    )


def _determine_in_subcommand(
    from_format: str | None, data_file: LocalPath | None = None
) -> SubcommandOfPortIn:
    """根据 -f 参数或文件扩展名，选出对应的反向转换子命令。"""
    subcommand = (from_format and IN_SUBCOMMANDS.get(from_format.lower())) or (
        data_file and IN_SUBCOMMANDS.get(data_file.suffix.lower().lstrip('.'))
    )
    if not subcommand:
        raise FmtError(
            title="无法识别输入格式",
            file=str(data_file or "<stdin>"),
            suggestion="请用 -f/--from 明确指定，例如 '-f json'；或先进入 json / yaml / toml 子命令",
            summary="标准输入没有扩展名，无法自动判断格式" if not data_file else None,
        )
    return cast('SubcommandOfPortIn', subcommand)


class PortIn(PortInBase, WithFromSwitch):
    """把 JSON / YAML / TOML / XML 等格式转换为 NestedText。"""

    DESCRIPTION_MORE = """
示例：
    fmtback config.json                     # 按扩展名识别输入
    fmtback config.json --to-schema         # 顺便生成类型标注 schema
    cat config.json | fmtback --from json   # 从管道读取
    fmtback yaml                            # 显式指定 yaml 子命令
"""

    @friendly_exceptions
    def main(self, *DATA_FILE: ExistingFile) -> int | None:  # noqa: N803
        if self.nested_command:
            propagate_options_to_subcommand(self, ('inline-width', 'to-schema'))
            return None

        propagated_kwargs: dict[str, object] = {'inline_width': self.inline_width}
        if self.to_schema:
            propagated_kwargs['to_schema'] = self.to_schema

        error_kwargs = {
            'title': "转换为 NestedText 时出错",
            'suggestion': "确认输入格式，并用 -f/--from json 这样的参数指定，或直接使用 json / toml / yaml 子命令",
        }

        if not DATA_FILE and not sys.stdin.isatty():
            subcommand = _determine_in_subcommand(cast(str | None, self.from_format))
            invoke_command(subcommand, error_kwargs, **propagated_kwargs)
            return None
        for data_file in DATA_FILE:
            subcommand = _determine_in_subcommand(cast(str | None, self.from_format), data_file)
            error_kwargs['file'] = str(data_file)
            invoke_command(subcommand, error_kwargs, data_file, **propagated_kwargs)
        return None


class PortOut(Command):
    """把 NestedText 转换为 JSON / YAML / TOML / XML 等其他格式。"""

    DESCRIPTION_MORE = """
示例：
    fmtport json config.nt                            # 全部值保持字符串
    fmtport json config.nt --number font.size         # 按路径转成数字
    fmtport yaml config.nt --schema config.types.nt   # 读取 schema 并套用
    cat config.nt | fmtport json                      # 从管道读取
"""


for fmt in FORMATS:
    for name in fmt.SUBCOMMANDS['fmtport']['names']:
        PortOut.subcommand(name, fmt.SUBCOMMANDS['fmtport']['app'])
    for name in fmt.SUBCOMMANDS['fmtback']['names']:
        PortIn.subcommand(name, fmt.SUBCOMMANDS['fmtback']['app'])


def _convert_stdin_via_nestedtext(from_format: str | None, to_format: str):
    """标准输入场景：先落成临时文件，再直接调用中介转换。"""
    _determine_in_subcommand(from_format)
    input_content = sys.stdin.read()
    with local.tempdir() as tmpdir:
        input_file = tmpdir / f"input.{from_format}"
        input_file.write(input_content)
        invoke_command(
            cast('Command', PortAcross),
            {'title': "借助 NestedText 中转时出错", 'file': "<stdin>"},
            to_format,
            input_file,
            from_format=from_format,
        )


class PortAcross(Command, WithFromSwitch):
    """任意两种已支持格式互转：内部先转成 NestedText，再转成目标格式。"""

    DESCRIPTION_MORE = """
示例：
    fmtx json pyproject.toml                  # TOML → JSON，类型自动保留
    cat pyproject.toml | fmtx json --from toml
"""

    USAGE = "    fmtx [SWITCHES] TO_FORMAT:{{" + ', '.join(OUT_FORMAT_NAMES) + "}} DATA_FILE...\n"

    @friendly_exceptions
    def main(  # noqa: N803
        self,
        TO_FORMAT: Set(*OUT_FORMAT_NAMES, case_sensitive=False),  # type: ignore
        *DATA_FILE: ExistingFile,
    ) -> int | None:
        if not DATA_FILE and not sys.stdin.isatty():
            _convert_stdin_via_nestedtext(cast(str | None, self.from_format), TO_FORMAT)
            return None

        subcommand_out = OUT_SUBCOMMANDS[TO_FORMAT]
        provide_schema = issubclass(subcommand_out, SupportsTypes)

        for data_file in DATA_FILE:
            subcommand_in = _determine_in_subcommand(cast(str | None, self.from_format), data_file)
            nt_content = get_command_stdout(
                subcommand_in,
                {
                    'title': "转换为 NestedText 时出错",
                    'file': str(data_file),
                    'suggestion': "确认输入格式，并用 -f/--from 指定，例如 '-f json'",
                },
                data_file,
            )
            if provide_schema:
                schema_content = get_command_stdout(
                    subcommand_in,
                    {
                        'title': "推断 NestedText 类型 schema 时出错",
                        'file': str(data_file),
                        'suggestion': "请保留原始文件并到仓库 Issues 反馈",
                    },
                    data_file,
                    to_schema=True,
                )

            with local.tempdir() as tmpdir:
                nt_file = tmpdir / 'data.nt'
                nt_file.write(nt_content)

                out_kwargs: dict[str, object] = {}
                if provide_schema:
                    schema_file = tmpdir / 'schema.nt'
                    schema_file.write(schema_content)  # pyright: ignore [reportPossiblyUnboundVariable]
                    out_kwargs['schema_files'] = [schema_file]

                invoke_command(
                    subcommand_out,
                    {
                        'title': "从 NestedText 转出时出错",
                        'suggestion': "请保留原始文件并到仓库 Issues 反馈",
                    },
                    nt_file,
                    **out_kwargs,
                )
        return None


PortAcross.unbind_switches('help-all')

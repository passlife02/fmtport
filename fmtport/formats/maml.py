"""Support for MAML."""

from __future__ import annotations

import sys

from plumbum.cli import ExistingFile  # noqa: TC002

from fmtport.commands import (
    SubcommandOfPortOut,
    SubcommandOfPortIn,
    SupportsNull,
    SupportsTypes,
    description_more_for_subcommand,
    docstring_for_subcommand,
)
from fmtport.converters import mk_json_types_converter
from fmtport.exceptions import friendly_exceptions, mk_require_support

try:
    from maml import dump as maml_dump, dumps as maml_dumps, load as maml_load
except ImportError:
    MAML_SUPPORT = False
else:
    MAML_SUPPORT = True


if MAML_SUPPORT:
    from maml import MAMLSyntaxError

    from fmtport.exceptions import FmtError, FmtError_from, docstring_for_FmtError_from

    @FmtError_from.register
    @docstring_for_FmtError_from
    def FmtError_from_MAMLSyntaxError(exc: MAMLSyntaxError) -> FmtError:  # noqa: N802, D103
        title = "MAML"
        summary = "This MAML couldn't be parsed"
        src = f"{exc.line}:{exc.column}"
        content = (exc.message,)
        suggestion = "See https://maml.dev/ and https://gitlab.com/matdevdug/maml-py/-/issues"
        return FmtError(
            title=title, summary=summary, file=src, content=content, suggestion=suggestion
        )


require_support = mk_require_support(
    format_name='MAML', supported=MAML_SUPPORT, extras_name='maml'
)


@description_more_for_subcommand  # pyright: ignore [reportArgumentType]
@docstring_for_subcommand  # pyright: ignore [reportArgumentType]
class PortOutMAML(SupportsTypes, SupportsNull, SubcommandOfPortOut):  # noqa: D101
    OTHER_FORMAT = "MAML"

    @friendly_exceptions
    @require_support
    def main(self, *NESTED_TEXT_FILE: ExistingFile) -> int | None:  # type: ignore  # noqa: D102,N803
        self.dump(
            input_files=NESTED_TEXT_FILE,  # pyright: ignore [reportArgumentType]
            dump_stdout=lambda data: maml_dump(data, sys.stdout),  # pyright: ignore [reportPossiblyUnboundVariable]
            dump_str=maml_dumps,  # pyright: ignore [reportPossiblyUnboundVariable]
            fmt='maml',
            converter=mk_json_types_converter(),
        )


@description_more_for_subcommand  # pyright: ignore [reportArgumentType]
@docstring_for_subcommand  # pyright: ignore [reportArgumentType]
class MAMLPortIn(SubcommandOfPortIn):  # noqa: D101
    OTHER_FORMAT = "MAML"

    @friendly_exceptions
    @require_support
    def main(self, *MAML_FILE: ExistingFile) -> int | None:  # type: ignore  # noqa: D102,N803
        self.dump(
            load_stdin=lambda: maml_load(sys.stdin),  # pyright: ignore [reportPossiblyUnboundVariable]
            load_file=lambda input_file: maml_load(input_file),  # pyright: ignore [reportPossiblyUnboundVariable, reportArgumentType]
            input_files=MAML_FILE,
        )


SUBCOMMANDS = {
    'fmtport': {'app': PortOutMAML, 'names': ('maml',)},
    'fmtback': {'app': MAMLPortIn, 'names': ('maml',)},
}

EXTENSIONS = ('maml',)

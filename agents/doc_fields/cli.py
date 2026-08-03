from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .documents import (
    DEFAULT_DOCUMENT_OID,
    DEFAULT_REVISION_OID,
    DOCUMENTS_DIR,
    DocumentNotFoundError,
    resolve_document,
)
from .extractor import FieldNotFoundError, body_fields, header_fields
from .workbook import WorkbookError, load_xpath_fields

DEFAULT_SOURCE = DOCUMENTS_DIR / DEFAULT_DOCUMENT_OID / f"{DEFAULT_REVISION_OID}.xlsx"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="doc-fields",
        description="Получить JSON-описание полей из XPath-документации СЭМД.",
    )
    source = parser.add_mutually_exclusive_group()
    source.add_argument(
        "--source",
        type=Path,
        help="явный путь к XLSX с листом Xpath",
    )
    source.add_argument(
        "--oid",
        help=f"OID документа или редакции (по умолчанию {DEFAULT_DOCUMENT_OID})",
    )
    commands = parser.add_subparsers(dest="command", required=True)

    header = commands.add_parser(
        "header",
        help="получить поля заголовка по верхнеуровневому XML-тегу",
    )
    header.add_argument("name", help="тег, например recordTarget или author")

    body = commands.add_parser(
        "body",
        help="получить поля тела по коду секции",
    )
    body.add_argument("name", help="код секции, например CONSILIUM или DOCINFO")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        requested_oid = args.oid or DEFAULT_DOCUMENT_OID
        source = (
            args.source.expanduser().resolve()
            if args.source is not None
            else resolve_document(requested_oid)
        )
        fields = load_xpath_fields(source)
        result = (
            header_fields(fields, args.name)
            if args.command == "header"
            else body_fields(fields, args.name)
        )
    except (DocumentNotFoundError, WorkbookError, FieldNotFoundError) as error:
        print(f"Ошибка: {error}", file=sys.stderr)
        return 2

    if args.source is None:
        result["oid"] = requested_oid
        result["revision_oid"] = source.stem
    result["source"] = str(source)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0

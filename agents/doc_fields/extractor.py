from __future__ import annotations

import re

BODY_ROOT = "ClinicalDocument/component/structuredBody"
SECTION_CODE = re.compile(r"section/code/@code\s*=\s*(['\"])([^'\"]+)\1")


class FieldNotFoundError(ValueError):
    """Raised when a requested header tag or body section is absent."""


def header_fields(fields: list[dict[str, object]], tag: str) -> dict[str, object]:
    requested = tag.strip()
    if not requested or "/" in requested:
        raise FieldNotFoundError("Тег заголовка должен быть одним XML-именем")

    selected = []
    canonical_tag = None
    for field in fields:
        xpath = str(field["xpath"])
        if _is_body_xpath(xpath) or not xpath.startswith("ClinicalDocument/"):
            continue
        first_segment = xpath.removeprefix("ClinicalDocument/").split("/", 1)[0]
        first_segment = first_segment.split("[", 1)[0]
        if first_segment.casefold() == requested.casefold():
            canonical_tag = first_segment
            selected.append(field)

    if not selected:
        available = sorted(_header_tags(fields), key=str.casefold)
        raise FieldNotFoundError(
            f"Тег заголовка {requested!r} не найден. Доступны: {', '.join(available)}"
        )
    return {"part": "header", "name": canonical_tag, "fields": selected}


def body_fields(fields: list[dict[str, object]], section: str) -> dict[str, object]:
    requested = section.strip().upper()
    if not requested:
        raise FieldNotFoundError("Не указан код секции тела")

    selected = []
    for field in fields:
        xpath = str(field["xpath"])
        codes = {match.group(2).upper() for match in SECTION_CODE.finditer(xpath)}
        if requested in codes:
            selected.append(field)

    if not selected:
        available = sorted(_body_sections(fields))
        raise FieldNotFoundError(
            f"Секция тела {requested!r} не найдена. Доступны: {', '.join(available)}"
        )
    return {"part": "body", "name": requested, "fields": selected}


def _header_tags(fields: list[dict[str, object]]) -> set[str]:
    tags = set()
    for field in fields:
        xpath = str(field["xpath"])
        if _is_body_xpath(xpath) or not xpath.startswith("ClinicalDocument/"):
            continue
        segment = xpath.removeprefix("ClinicalDocument/").split("/", 1)[0]
        tags.add(segment.split("[", 1)[0])
    return tags


def _body_sections(fields: list[dict[str, object]]) -> set[str]:
    return {
        match.group(2).upper()
        for field in fields
        for match in SECTION_CODE.finditer(str(field["xpath"]))
    }


def _is_body_xpath(xpath: str) -> bool:
    return xpath == BODY_ROOT or xpath.startswith(f"{BODY_ROOT}/")

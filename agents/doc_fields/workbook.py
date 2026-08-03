from __future__ import annotations

import re
import posixpath
import zipfile
from pathlib import Path
from xml.etree import ElementTree

MAIN_NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
REL_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PACKAGE_REL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"
NS = {"m": MAIN_NS, "r": REL_NS, "pr": PACKAGE_REL_NS}
CELL_REFERENCE = re.compile(r"([A-Z]+)")


class WorkbookError(ValueError):
    """Raised when an XLSX file does not contain the expected worksheet."""


def load_xpath_fields(path: Path) -> list[dict[str, object]]:
    """Load field descriptions from the Xpath worksheet of an XLSX file."""
    try:
        with zipfile.ZipFile(path) as archive:
            shared_strings = _read_shared_strings(archive)
            sheet_path = _worksheet_path(archive, "Xpath")
            sheet = ElementTree.fromstring(archive.read(sheet_path))
    except FileNotFoundError:
        raise WorkbookError(f"Файл не найден: {path}") from None
    except (zipfile.BadZipFile, KeyError, ElementTree.ParseError) as error:
        raise WorkbookError(f"Не удалось прочитать XLSX {path}: {error}") from error

    fields = []
    for row in sheet.findall(".//m:sheetData/m:row", NS):
        values = _row_values(row, shared_strings)
        if values.get("A") == "Номер требования":
            continue

        requirement = values.get("A", "").strip()
        xpath = values.get("J", "").strip()
        cardinality = values.get("K", "").strip()
        descriptions = [values[column].strip() for column in "BCDEFGHI" if values.get(column, "").strip()]
        if not requirement or not xpath or not descriptions:
            continue

        description_column = next(
            column for column in reversed("BCDEFGHI") if values.get(column, "").strip()
        )
        fields.append(
            {
                "requirement": requirement,
                "level": ord(description_column) - ord("B") + 1,
                "description": descriptions[-1],
                "xpath": xpath,
                "cardinality": _parse_cardinality(cardinality),
            }
        )
    return fields


def _read_shared_strings(archive: zipfile.ZipFile) -> list[str]:
    try:
        root = ElementTree.fromstring(archive.read("xl/sharedStrings.xml"))
    except KeyError:
        return []
    return ["".join(item.itertext()) for item in root.findall("m:si", NS)]


def _worksheet_path(archive: zipfile.ZipFile, sheet_name: str) -> str:
    workbook = ElementTree.fromstring(archive.read("xl/workbook.xml"))
    relationship_id = None
    for sheet in workbook.findall("m:sheets/m:sheet", NS):
        if sheet.get("name") == sheet_name:
            relationship_id = sheet.get(f"{{{REL_NS}}}id")
            break
    if relationship_id is None:
        raise WorkbookError(f"В XLSX отсутствует лист {sheet_name!r}")

    relationships = ElementTree.fromstring(archive.read("xl/_rels/workbook.xml.rels"))
    for relationship in relationships.findall("pr:Relationship", NS):
        if relationship.get("Id") == relationship_id:
            target = relationship.get("Target", "")
            return _relationship_path(target)
    raise WorkbookError(f"Не удалось найти данные листа {sheet_name!r}")


def _relationship_path(target: str) -> str:
    if target.startswith("/"):
        path = posixpath.normpath(target.lstrip("/"))
    else:
        path = posixpath.normpath(posixpath.join("xl", target))
    if path in ("", ".", "..") or path.startswith("../"):
        raise WorkbookError(f"Некорректный путь к листу: {target!r}")
    return path


def _row_values(row: ElementTree.Element, shared_strings: list[str]) -> dict[str, str]:
    values = {}
    for cell in row.findall("m:c", NS):
        reference = cell.get("r", "")
        match = CELL_REFERENCE.match(reference)
        if not match:
            continue
        values[match.group(1)] = _cell_value(cell, shared_strings)
    return values


def _cell_value(cell: ElementTree.Element, shared_strings: list[str]) -> str:
    if cell.get("t") == "inlineStr":
        inline = cell.find("m:is", NS)
        return "" if inline is None else "".join(inline.itertext())

    value = cell.find("m:v", NS)
    if value is None or value.text is None:
        return ""
    if cell.get("t") == "s":
        try:
            index = int(value.text)
            if index < 0:
                raise IndexError
            return shared_strings[index]
        except (IndexError, ValueError):
            raise WorkbookError(
                f"Некорректная ссылка на общую строку в ячейке {cell.get('r', '?')}"
            ) from None
    return value.text


def _parse_cardinality(raw: str) -> dict[str, object]:
    match = re.search(r"\[(\d+)\.\.(\d+|\*)\]", raw)
    minimum = int(match.group(1)) if match else None
    maximum_text = match.group(2) if match else None
    maximum = None if maximum_text in (None, "*") else int(maximum_text)
    return {
        "raw": raw,
        "min": minimum,
        "max": maximum,
        "unbounded": maximum_text == "*",
        "value_required": raw.lstrip().startswith("R"),
    }

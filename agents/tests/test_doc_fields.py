from __future__ import annotations

from pathlib import Path
from xml.etree import ElementTree

import pytest

from doc_fields.cli import DEFAULT_SOURCE
from doc_fields.documents import (
    DEFAULT_DOCUMENT_OID,
    DEFAULT_REVISION_OID,
    DocumentNotFoundError,
    available_oids,
    resolve_document,
)
from doc_fields.extractor import FieldNotFoundError, body_fields, header_fields
from doc_fields.workbook import (
    MAIN_NS,
    WorkbookError,
    _cell_value,
    _relationship_path,
    load_xpath_fields,
)


@pytest.fixture(scope="module")
def fields() -> list[dict[str, object]]:
    return load_xpath_fields(DEFAULT_SOURCE)


def test_workbook_rows_are_loaded(fields: list[dict[str, object]]) -> None:
    assert len(fields) > 390
    assert fields[0]["requirement"] == "У1-1"


@pytest.mark.parametrize("oid", [DEFAULT_DOCUMENT_OID, DEFAULT_REVISION_OID])
def test_document_is_resolved_by_oid(oid: str) -> None:
    assert resolve_document(oid) == DEFAULT_SOURCE.resolve()


def test_available_oids_include_document_and_revision() -> None:
    assert DEFAULT_DOCUMENT_OID in available_oids()
    assert DEFAULT_REVISION_OID in available_oids()


@pytest.mark.parametrize("oid", ["unknown", "1.2.3.999"])
def test_invalid_or_unknown_oid_reports_error(oid: str) -> None:
    with pytest.raises(DocumentNotFoundError):
        resolve_document(oid)


def test_document_symlink_cannot_escape_storage(tmp_path: Path) -> None:
    documents_dir = tmp_path / "documents"
    documents_dir.mkdir()
    outside = tmp_path / "outside.xlsx"
    outside.write_bytes(b"not a workbook")
    (documents_dir / "1.2.3.xlsx").symlink_to(outside)

    with pytest.raises(DocumentNotFoundError, match="вне хранилища"):
        resolve_document("1.2.3", documents_dir)


def test_header_is_selected_by_top_level_tag(fields: list[dict[str, object]]) -> None:
    result = header_fields(fields, "recordtarget")

    assert result["name"] == "recordTarget"
    assert len(result["fields"]) > 20
    assert all(
        field["xpath"].startswith("ClinicalDocument/recordTarget")
        for field in result["fields"]
    )


def test_body_is_selected_by_uppercase_section_code(
    fields: list[dict[str, object]],
) -> None:
    result = body_fields(fields, "consilium")

    assert result["name"] == "CONSILIUM"
    assert result["fields"][0]["description"] == 'Секция: "Консилиум"'
    assert len(result["fields"]) > 20


def test_cardinality_is_structured(fields: list[dict[str, object]]) -> None:
    result = body_fields(fields, "CONSILIUM")
    cardinality = result["fields"][0]["cardinality"]

    assert cardinality["min"] == 1
    assert cardinality["max"] == 1
    assert cardinality["value_required"] is True


def test_unknown_section_reports_error(fields: list[dict[str, object]]) -> None:
    with pytest.raises(FieldNotFoundError):
        body_fields(fields, "DOCINFO")


def test_structured_body_root_is_not_a_header_component() -> None:
    fields = [
        {
            "xpath": "ClinicalDocument/component/structuredBody",
            "description": "Тело документа",
        }
    ]

    with pytest.raises(FieldNotFoundError):
        header_fields(fields, "component")


@pytest.mark.parametrize(
    ("target", "expected"),
    [
        ("worksheets/sheet2.xml", "xl/worksheets/sheet2.xml"),
        ("/xl/worksheets/sheet2.xml", "xl/worksheets/sheet2.xml"),
    ],
)
def test_worksheet_relationship_paths_are_normalized(
    target: str,
    expected: str,
) -> None:
    assert _relationship_path(target) == expected


@pytest.mark.parametrize("index", ["5", "-1", "not-a-number"])
def test_invalid_shared_string_reference_is_reported(index: str) -> None:
    cell = ElementTree.fromstring(
        f'<c xmlns="{MAIN_NS}" r="A1" t="s"><v>{index}</v></c>'
    )

    with pytest.raises(WorkbookError):
        _cell_value(cell, ["only item"])

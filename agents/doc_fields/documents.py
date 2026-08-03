from __future__ import annotations

import re
from pathlib import Path

DOCUMENTS_DIR = Path(__file__).resolve().parent / "documents"
DEFAULT_DOCUMENT_OID = "1.2.643.5.1.13.13.15.148"
DEFAULT_REVISION_OID = "1.2.643.5.1.13.13.15.148.1"
OID_PATTERN = re.compile(r"\d+(?:\.\d+)+")


class DocumentNotFoundError(ValueError):
    """Raised when an OID cannot be resolved to one workbook."""


def resolve_document(oid: str, documents_dir: Path = DOCUMENTS_DIR) -> Path:
    """Resolve a document or revision OID to an XLSX workbook."""
    normalized = oid.strip()
    if not OID_PATTERN.fullmatch(normalized):
        raise DocumentNotFoundError(f"Некорректный OID: {oid!r}")

    document_directory = documents_dir / normalized
    if document_directory.is_dir():
        candidates = sorted(document_directory.glob("*.xlsx"))
    else:
        candidates = sorted(
            path for path in documents_dir.rglob(f"{normalized}.xlsx") if path.is_file()
        )

    if not candidates:
        available = ", ".join(available_oids(documents_dir)) or "нет документов"
        raise DocumentNotFoundError(
            f"Документ с OID {normalized!r} не найден. Доступны: {available}"
        )
    if len(candidates) > 1:
        revisions = ", ".join(path.stem for path in candidates)
        raise DocumentNotFoundError(
            f"Для OID {normalized!r} найдено несколько редакций: {revisions}. "
            "Укажите OID редакции."
        )

    documents_root = documents_dir.resolve()
    candidate = candidates[0].resolve()
    if not candidate.is_relative_to(documents_root):
        raise DocumentNotFoundError(
            f"Документ с OID {normalized!r} находится вне хранилища"
        )
    return candidate


def available_oids(documents_dir: Path = DOCUMENTS_DIR) -> list[str]:
    if not documents_dir.is_dir():
        return []
    document_oids = {
        path.name
        for path in documents_dir.iterdir()
        if path.is_dir() and OID_PATTERN.fullmatch(path.name)
    }
    revision_oids = {
        path.stem
        for path in documents_dir.rglob("*.xlsx")
        if OID_PATTERN.fullmatch(path.stem)
    }
    return sorted(document_oids | revision_oids, key=_oid_sort_key)


def _oid_sort_key(oid: str) -> tuple[int, ...]:
    return tuple(int(part) for part in oid.split("."))

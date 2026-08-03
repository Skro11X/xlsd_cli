"""Extract field descriptions from CDA XPath workbooks."""

from .documents import resolve_document
from .extractor import body_fields, header_fields
from .workbook import load_xpath_fields

__all__ = ["body_fields", "header_fields", "load_xpath_fields", "resolve_document"]

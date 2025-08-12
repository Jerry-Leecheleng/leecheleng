import os
from typing import Callable

from pdfminer.high_level import extract_text as pdf_extract_text
from docx import Document

from .utils import read_text_file_with_encoding


def extract_text_from_pdf(file_path: str) -> str:
    try:
        text = pdf_extract_text(file_path) or ""
        return text
    except Exception as exc:
        return f"[PDF_EXTRACT_ERROR] {exc}"


def extract_text_from_docx(file_path: str) -> str:
    try:
        doc = Document(file_path)
        parts = []
        for para in doc.paragraphs:
            parts.append(para.text)
        # Tables
        for table in doc.tables:
            for row in table.rows:
                parts.append("\t".join(cell.text for cell in row.cells))
        return "\n".join(parts)
    except Exception as exc:
        return f"[DOCX_EXTRACT_ERROR] {exc}"


def extract_text_from_txt(file_path: str) -> str:
    try:
        return read_text_file_with_encoding(file_path)
    except Exception as exc:
        return f"[TXT_EXTRACT_ERROR] {exc}"


_SUFFIX_TO_EXTRACTOR: dict[str, Callable[[str], str]] = {
    ".pdf": extract_text_from_pdf,
    ".docx": extract_text_from_docx,
    ".txt": extract_text_from_txt,
    ".md": extract_text_from_txt,
}


def extract_text(file_path: str) -> str:
    _, ext = os.path.splitext(file_path)
    ext = ext.lower()
    extractor = _SUFFIX_TO_EXTRACTOR.get(ext)
    if extractor is None:
        return ""
    return extractor(file_path)
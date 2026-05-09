from io import BytesIO
from pathlib import Path

from fastapi import UploadFile


class DocumentLoadError(ValueError):
    pass


async def extract_text_from_upload(file: UploadFile, max_bytes: int) -> tuple[str, bytes]:
    content = await file.read()
    if not content:
        raise DocumentLoadError("Uploaded file is empty.")
    if len(content) > max_bytes:
        raise DocumentLoadError(f"Uploaded file exceeds the {max_bytes} byte limit.")

    extension = Path(file.filename or "").suffix.lower()

    if extension in {".txt", ".md", ".markdown", ".csv", ".log", ".json"}:
        return _decode_text(content), content
    if extension == ".pdf":
        return _extract_pdf(content), content
    if extension == ".docx":
        return _extract_docx(content), content

    content_type = (file.content_type or "").lower()
    if content_type.startswith("text/"):
        return _decode_text(content), content

    raise DocumentLoadError(
        "Unsupported file type. Upload .txt, .md, .csv, .json, .pdf, or .docx files."
    )


def _decode_text(content: bytes) -> str:
    for encoding in ("utf-8", "utf-8-sig", "latin-1"):
        try:
            text = content.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    else:
        raise DocumentLoadError("Could not decode text content.")

    return _clean_text(text)


def _extract_pdf(content: bytes) -> str:
    try:
        from pypdf import PdfReader
    except ImportError as exc:
        raise DocumentLoadError("PDF support is not installed.") from exc

    reader = PdfReader(BytesIO(content))
    pages = [page.extract_text() or "" for page in reader.pages]
    text = "\n\n".join(page for page in pages if page.strip())
    if not text.strip():
        raise DocumentLoadError("No selectable text found in PDF.")
    return _clean_text(text)


def _extract_docx(content: bytes) -> str:
    try:
        from docx import Document
    except ImportError as exc:
        raise DocumentLoadError("DOCX support is not installed.") from exc

    document = Document(BytesIO(content))
    paragraphs = [paragraph.text for paragraph in document.paragraphs if paragraph.text.strip()]
    text = "\n\n".join(paragraphs)
    if not text.strip():
        raise DocumentLoadError("No text found in DOCX file.")
    return _clean_text(text)


def _clean_text(text: str) -> str:
    lines = [line.strip() for line in text.replace("\r\n", "\n").replace("\r", "\n").split("\n")]
    cleaned: list[str] = []
    previous_blank = False

    for line in lines:
        is_blank = not line
        if is_blank and previous_blank:
            continue
        cleaned.append(line)
        previous_blank = is_blank

    return "\n".join(cleaned).strip()

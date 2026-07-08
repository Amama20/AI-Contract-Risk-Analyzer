"""
Document Processing service.
Handles secure file validation and text extraction from PDF, DOCX, and TXT files.
"""
import os
import uuid
from pathlib import Path

from fastapi import UploadFile, HTTPException

from app.config import settings


class DocumentProcessingError(Exception):
    pass


def validate_upload(file: UploadFile, content: bytes) -> str:
    """Validate file extension and size. Returns the normalized extension."""
    ext = Path(file.filename).suffix.lower()
    if ext not in settings.ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{ext}'. Allowed: {settings.ALLOWED_EXTENSIONS}",
        )

    size_mb = len(content) / (1024 * 1024)
    if size_mb > settings.MAX_FILE_SIZE_MB:
        raise HTTPException(
            status_code=400,
            detail=f"File too large ({size_mb:.1f} MB). Max allowed is {settings.MAX_FILE_SIZE_MB} MB.",
        )

    if len(content) == 0:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    return ext


def save_upload(file: UploadFile, content: bytes, ext: str) -> str:
    """Persist uploaded file to disk with a safe, unique name. Returns stored path."""
    safe_name = f"{uuid.uuid4().hex}{ext}"
    dest = os.path.join(settings.UPLOAD_DIR, safe_name)
    with open(dest, "wb") as f:
        f.write(content)
    return dest


def extract_text(stored_path: str, ext: str) -> str:
    """Extract raw text from a stored document based on its extension."""
    try:
        if ext == ".txt":
            with open(stored_path, "r", encoding="utf-8", errors="ignore") as f:
                return f.read()

        if ext == ".docx":
            import docx
            document = docx.Document(stored_path)
            parts = [p.text for p in document.paragraphs]
            for table in document.tables:
                for row in table.rows:
                    parts.append(" | ".join(cell.text for cell in row.cells))
            return "\n".join(parts)

        if ext == ".pdf":
            from pypdf import PdfReader
            reader = PdfReader(stored_path)
            text_parts = []
            for page in reader.pages:
                text_parts.append(page.extract_text() or "")
            text = "\n".join(text_parts)
            if not text.strip():
                raise DocumentProcessingError(
                    "No extractable text found. This may be a scanned/image-based PDF "
                    "that requires OCR (see bonus feature: OCR for Scanned Documents)."
                )
            return text

    except DocumentProcessingError:
        raise
    except Exception as e:
        raise DocumentProcessingError(f"Failed to extract text from document: {e}")

    raise DocumentProcessingError(f"Unsupported extension: {ext}")


def chunk_text(text: str, chunk_size: int = 800, overlap: int = 150):
    """Split text into overlapping chunks for embedding/vector search."""
    words = text.split()
    if not words:
        return []
    chunks = []
    start = 0
    while start < len(words):
        end = min(start + chunk_size, len(words))
        chunks.append(" ".join(words[start:end]))
        if end == len(words):
            break
        start = end - overlap
    return chunks

"""Server-side OCR (Tesseract) and PDF text extraction for uploaded files."""
import io

from PIL import Image


def text_from_image(file_storage) -> str:
    try:
        import pytesseract
    except ImportError as exc:  # pragma: no cover
        raise RuntimeError("pytesseract is not installed") from exc
    img = Image.open(io.BytesIO(file_storage.read()))
    try:
        return pytesseract.image_to_string(img)
    except pytesseract.TesseractNotFoundError as exc:
        raise RuntimeError(
            "Tesseract OCR engine not found. Install it (see README) or paste the text instead."
        ) from exc


def text_from_pdf(file_storage, max_pages: int = 5) -> str:
    try:
        from pypdf import PdfReader
    except ImportError:  # older environments
        from PyPDF2 import PdfReader  # type: ignore
    reader = PdfReader(io.BytesIO(file_storage.read()))
    parts = []
    for page in reader.pages[:max_pages]:
        parts.append(page.extract_text() or "")
    return "\n".join(parts).strip()

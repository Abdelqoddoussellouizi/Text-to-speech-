from pathlib import Path
import re

try:
    from docx import Document
except Exception:
    Document = None

try:
    from pypdf import PdfReader
except Exception:
    PdfReader = None


def estimate_reading_time(text: str, words_per_minute: int = 150) -> int:
    words = len(re.findall(r"\w+", text))
    return max(1, round(words / words_per_minute))


def load_text_from_file(path: Path | str) -> str:
    path = Path(path)
    suffix = path.suffix.lower()
    if suffix == ".txt":
        return path.read_text(encoding="utf-8")
    if suffix == ".docx":
        if Document is None:
            raise RuntimeError("python-docx is not installed. Install it to load .docx files.")
        document = Document(path)
        return "\n".join(paragraph.text for paragraph in document.paragraphs if paragraph.text)
    if suffix == ".pdf":
        if PdfReader is None:
            raise RuntimeError("pypdf is not installed. Install it to load .pdf files.")
        reader = PdfReader(str(path))
        return "\n".join(page.extract_text() or "" for page in reader.pages)

    raise ValueError(f"Unsupported file type: {path.suffix}")

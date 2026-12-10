import io
from pathlib import Path
from pypdf import PdfReader
from docx import Document


def extract_text_from_file(file_input) -> str:
    """
    Extracts plain text from a PDF, DOCX, or TXT file.
    Supports both file paths (Gradio) and file-like objects (Streamlit).
    """
    if file_input is None:
        return ""

    # Determine filename and raw bytes
    if isinstance(file_input, (str, Path)):
        path = Path(file_input)
        filename = path.name.lower()
        raw_bytes = path.read_bytes()
    else:
        filename = getattr(file_input, "name", "").lower()
        raw_bytes = file_input.read()

    if filename.endswith(".pdf"):
        reader = PdfReader(io.BytesIO(raw_bytes))
        return "\n".join(page.extract_text() or "" for page in reader.pages).strip()

    elif filename.endswith(".docx"):
        doc = Document(io.BytesIO(raw_bytes))
        paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
        return "\n".join(paragraphs).strip()

    elif filename.endswith(".txt"):
        return raw_bytes.decode("utf-8", errors="ignore").strip()

    else:
        raise ValueError("Unsupported file format. Please upload a PDF, DOCX, or TXT file.")
import io
import re
import tempfile
from docx import Document
from docx.shared import Pt


def _add_formatted_runs(paragraph, text: str):
    """Handles inline **bold** formatting inside a Word paragraph."""
    parts = re.split(r"(\*\*.*?\*\*)", text)
    for part in parts:
        if part.startswith("**") and part.endswith("**"):
            run = paragraph.add_run(part[2:-2])
            run.bold = True
        else:
            paragraph.add_run(part)


def markdown_to_docx_bytes(md_text: str) -> bytes:
    """Converts Markdown resume text into in-memory .docx bytes (for Streamlit)."""
    doc = Document()

    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(10.5)

    for raw_line in md_text.splitlines():
        line = raw_line.strip()
        if not line:
            continue

        if line.startswith("# "):
            doc.add_heading(line[2:].strip(), level=0)
        elif line.startswith("## "):
            doc.add_heading(line[3:].strip(), level=1)
        elif line.startswith("### "):
            doc.add_heading(line[4:].strip(), level=2)
        elif line.startswith(("- ", "* ")):
            p = doc.add_paragraph(style="List Bullet")
            _add_formatted_runs(p, line[2:].strip())
        else:
            p = doc.add_paragraph()
            _add_formatted_runs(p, line)

    buffer = io.BytesIO()
    doc.save(buffer)
    buffer.seek(0)
    return buffer.getvalue()


def markdown_to_docx_file(md_text: str) -> str:
    """Saves the .docx to a temporary file and returns its path (for Gradio)."""
    docx_bytes = markdown_to_docx_bytes(md_text)
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".docx", prefix="tailored_resume_")
    tmp.write(docx_bytes)
    tmp.close()
    return tmp.name
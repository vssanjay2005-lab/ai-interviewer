import re
from io import BytesIO
from typing import BinaryIO


def clean_resume_text(text: str) -> str:
    text = re.sub(r"\x00", "", text)
    text = re.sub(r"[^\S\r\n]+", " ", text)
    text = re.sub(r"\n\s*\n+", "\n\n", text)
    return text.strip()


def extract_text_from_pdf(uploaded_file: BinaryIO, max_pages: int = 100) -> str:
    data = uploaded_file.read()
    if not data:
        raise ValueError("The uploaded PDF is empty.")

    try:
        from pypdf import PdfReader

        reader = PdfReader(BytesIO(data))
        pages = [page.extract_text() or "" for page in reader.pages[:max_pages]]
        text = clean_resume_text("\n".join(pages))
    except Exception:
        try:
            import fitz

            document = fitz.open(stream=data, filetype="pdf")
            pages = [page.get_text() for page in document[:max_pages]]
            text = clean_resume_text("\n".join(pages))
        except Exception as exc:
            raise ValueError("We couldn't read this PDF. It may be scanned or password protected.") from exc

    if len(text) < 40:
        raise ValueError("No readable text was found. Please upload a text-based PDF.")
    return text

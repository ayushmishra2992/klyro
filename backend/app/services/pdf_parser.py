import fitz  # type: ignore


def extract_text_from_pdf(file_path):
    with fitz.open(file_path) as pdf:
        return "".join(page.get_text() for page in pdf)


def extract_text_from_pdf_bytes(content: bytes) -> str:
    """Extract text from an in-memory PDF (no temporary file on disk)."""
    with fitz.open(stream=content, filetype="pdf") as pdf:
        return "".join(page.get_text() for page in pdf)

import fitz  # PyMuPDF
from pptx import Presentation


def extract_text_from_pdf(file_path: str) -> list[dict]:
    doc = fitz.open(file_path)
    slides = []
    for i, page in enumerate(doc, start=1):
        text = page.get_text().strip()
        if text:
            slides.append({"slide": i, "text": text})
    return slides


def extract_text_from_pptx(file_path: str) -> list[dict]:
    prs = Presentation(file_path)
    slides = []
    for i, slide in enumerate(prs.slides, start=1):
        text = "\n".join(
            shape.text.strip()
            for shape in slide.shapes
            if hasattr(shape, "text") and shape.text.strip()
        )
        if text:
            slides.append({"slide": i, "text": text})
    return slides


def extract_slides(file_path: str) -> list[dict]:
    if file_path.endswith(".pdf"):
        return extract_text_from_pdf(file_path)
    elif file_path.endswith(".pptx"):
        return extract_text_from_pptx(file_path)
    else:
        raise ValueError("Unsupported file type. Use PDF or PPTX.")
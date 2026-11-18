from pathlib import Path


def extract_text(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        from pypdf import PdfReader
        reader = PdfReader(str(path))
        return "\n".join((p.extract_text() or "") for p in reader.pages).strip()
    if suffix == ".docx":
        from docx import Document
        doc = Document(str(path))
        return "\n".join(p.text for p in doc.paragraphs).strip()
    if suffix in (".txt", ".md"):
        return path.read_text(encoding="utf-8", errors="ignore").strip()
    raise ValueError("仅支持 PDF / DOCX / TXT 简历")

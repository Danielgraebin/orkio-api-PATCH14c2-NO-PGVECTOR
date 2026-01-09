from __future__ import annotations

from typing import Tuple, List
from io import BytesIO
from pypdf import PdfReader
from docx import Document as DocxDocument

def extract_text(filename: str, mime: str, data: bytes) -> str:
    name = (filename or "").lower()
    if mime == "application/pdf" or name.endswith(".pdf"):
        r = PdfReader(BytesIO(data))
        parts = []
        for i, page in enumerate(r.pages):
            t = page.extract_text() or ""
            if t.strip():
                parts.append(t)
        return "\n\n".join(parts)

    if mime in ("application/vnd.openxmlformats-officedocument.wordprocessingml.document",) or name.endswith(".docx"):
        doc = DocxDocument(BytesIO(data))
        return "\n".join([p.text for p in doc.paragraphs if p.text])

    # txt/md fallback
    try:
        return data.decode("utf-8", errors="ignore")
    except Exception:
        return ""

def chunk_text(text: str, chunk_size: int = 1200, overlap: int = 200) -> List[str]:
    text = (text or "").strip()
    if not text:
        return []
    chunks = []
    i = 0
    n = len(text)
    while i < n:
        end = min(n, i + chunk_size)
        chunks.append(text[i:end])
        if end >= n:
            break
        i = max(0, end - overlap)
    return chunks

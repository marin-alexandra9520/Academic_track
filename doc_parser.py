import io
import re
import zipfile
import xml.etree.ElementTree as ET
from typing import Dict, List

CHAPTER_PATTERNS = [
    re.compile(r"^(capitolul|cap\.?|chapter)\s+[0-9ivxlcdm]+", re.IGNORECASE),
    re.compile(r"^(introducere|cuprins|concluzii|bibliografie|anexe|abstract|rezumat|metodologie)\b", re.IGNORECASE),
    re.compile(r"^\d+\.\s+[A-ZĂÂÎȘȚ]", re.UNICODE),
]

WORD_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"


def _is_chapter_heading(text: str) -> bool:
    t = text.strip()
    if not t or len(t) > 140 or len(t) < 3:
        return False
    return any(p.search(t) for p in CHAPTER_PATTERNS)


def _estimate_progress(word_count: int, chapters: List[str], target_words: int = 8000) -> int:
    if word_count <= 0 and not chapters:
        return 0
    word_score = min(1.0, word_count / max(1, target_words))
    lower_ch = " ".join(c.lower() for c in chapters)
    key_hits = sum(
        1 for kw in ["introducere", "capitol", "concluzi", "bibliograf"]
        if kw in lower_ch
    )
    struct_score = min(1.0, key_hits / 4.0)
    pct = int(round((0.7 * word_score + 0.3 * struct_score) * 100))
    return max(5, min(100, pct))


def _extract_metadata(lines: List[str]) -> Dict[str, str]:
    title = ""
    faculty = ""
    specialization = ""

    for line in lines:
        clean = line.strip()
        if not clean:
            continue
        low = clean.lower()

        if not title:
            m = re.match(r"^(?:titlu(?:l)?(?:\s+lucr[aă]rii)?|tema)\s*[:\-]\s*(.+)$", clean, re.IGNORECASE)
            if m:
                title = m.group(1).strip()

        if not faculty:
            m = re.match(r"^(?:facultate(?:a)?|departament(?:ul)?|universitate(?:a)?)\s*[:\-]\s*(.+)$", clean, re.IGNORECASE)
            if m:
                faculty = m.group(1).strip()
            elif "facultatea" in low and len(clean) < 120:
                faculty = clean

        if not specialization:
            m = re.match(r"^(?:specializare(?:a)?|program(?:ul)?\s+de\s+studii|profil(?:ul)?|domeniul?)\s*[:\-]\s*(.+)$", clean, re.IGNORECASE)
            if m:
                specialization = m.group(1).strip()

    if not title:
        for line in lines[:10]:
            clean = line.strip()
            if (
                5 <= len(clean) <= 160
                and not _is_chapter_heading(clean)
                and "facultatea" not in clean.lower()
                and "universitatea" not in clean.lower()
                and "specializar" not in clean.lower()
            ):
                title = clean
                break

    return {
        "title": title,
        "faculty": faculty,
        "specialization": specialization,
    }


def _parse_docx_stream_xml(file_bytes: bytes, chapters: List[str], full_text_parts: List[str]) -> None:
    """Fallback rezilient pentru .docx mari (ex. imagini/XML cu atribute lungi) folosind iterparse."""
    with zipfile.ZipFile(io.BytesIO(file_bytes)) as zf:
        if "word/document.xml" not in zf.namelist():
            raise ValueError("Arhiva .docx nu conține word/document.xml.")
        with zf.open("word/document.xml") as xml_file:
            p_tag = f"{{{WORD_NS}}}p"
            t_tag = f"{{{WORD_NS}}}t"
            pstyle_tag = f"{{{WORD_NS}}}pStyle"
            val_attr = f"{{{WORD_NS}}}val"

            context = ET.iterparse(xml_file, events=("start", "end"))
            in_p = False
            p_texts: List[str] = []
            p_style = ""

            for event, elem in context:
                if event == "start" and elem.tag == p_tag:
                    in_p = True
                    p_texts = []
                    p_style = ""
                elif event == "start" and in_p and elem.tag == pstyle_tag:
                    p_style = (elem.attrib.get(val_attr) or "").lower()
                elif event == "end" and in_p and elem.tag == t_tag:
                    if elem.text:
                        p_texts.append(elem.text)
                elif event == "end" and elem.tag == p_tag:
                    txt = "".join(p_texts).strip()
                    if txt:
                        full_text_parts.append(txt)
                        if "heading1" in p_style or "heading2" in p_style or _is_chapter_heading(txt):
                            if txt not in chapters:
                                chapters.append(txt)
                    in_p = False
                    elem.clear()


def parse_uploaded_document(file_bytes: bytes, filename: str, target_words: int = 8000) -> Dict:
    ext = filename.lower().split(".")[-1] if "." in filename else ""
    chapters: List[str] = []
    full_text_parts: List[str] = []
    used_fallback = False

    if ext == "docx":
        try:
            from docx import Document

            doc = Document(io.BytesIO(file_bytes))
            for para in doc.paragraphs:
                txt = para.text.strip()
                if not txt:
                    continue
                full_text_parts.append(txt)
                style_name = (para.style.name or "").lower() if para.style else ""
                if "heading 1" in style_name or "heading 2" in style_name or _is_chapter_heading(txt):
                    if txt not in chapters:
                        chapters.append(txt)
        except Exception:
            chapters.clear()
            full_text_parts.clear()
            _parse_docx_stream_xml(file_bytes, chapters, full_text_parts)
            used_fallback = True

    elif ext == "pdf":
        from pypdf import PdfReader

        reader = PdfReader(io.BytesIO(file_bytes))
        for page in reader.pages:
            page_text = page.extract_text() or ""
            for line in page_text.splitlines():
                clean = line.strip()
                if not clean:
                    continue
                full_text_parts.append(clean)
                if _is_chapter_heading(clean) and clean not in chapters:
                    chapters.append(clean)

    elif ext == "txt":
        text = file_bytes.decode("utf-8", errors="ignore")
        for line in text.splitlines():
            clean = line.strip()
            if not clean:
                continue
            full_text_parts.append(clean)
            if _is_chapter_heading(clean) and clean not in chapters:
                chapters.append(clean)
    else:
        raise ValueError("Format nesuportat. Încarcă un fișier .docx, .pdf sau .txt.")

    meta = _extract_metadata(full_text_parts[:60])
    full_text = "\n".join(full_text_parts)
    word_count = len(re.findall(r"\w+", full_text, flags=re.UNICODE))
    chapters = chapters[:25]
    estimated_progress = _estimate_progress(word_count, chapters, target_words=target_words)

    return {
        "filename": filename,
        "title": meta["title"],
        "faculty": meta["faculty"],
        "specialization": meta["specialization"],
        "word_count": word_count,
        "chapters": chapters,
        "estimated_progress": estimated_progress,
        "used_fallback": used_fallback,
    }

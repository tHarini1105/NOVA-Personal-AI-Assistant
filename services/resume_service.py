def extract_pdf(data):
    try:
        import pymupdf as fitz
    except ImportError:
        return None
    try:
        with fitz.open(stream=data,filetype="pdf") as doc:
            if len(doc)>30: return ""
            return "\n".join(page.get_text() for page in doc).strip()
    except Exception:
        return ""

import os
import shutil
from pathlib import Path
import fitz
from docx import Document
from vectorstore.store import get_collection, load_index_state, save_index_state, index_document

UPLOAD_DIR = "data/uploaded_resumes"

def save_uploaded_files(uploaded_files):
    if os.path.exists(UPLOAD_DIR):
        shutil.rmtree(UPLOAD_DIR)
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    for uploaded_file in uploaded_files:
        file_path = os.path.join(UPLOAD_DIR, uploaded_file.name)
        with open(file_path, "wb") as f:
            f.write(uploaded_file.getbuffer())

def clear_uploads():
    if os.path.exists(UPLOAD_DIR):
        shutil.rmtree(UPLOAD_DIR)

def extract_text_from_pdf(path: str) -> str:
    try:
        doc = fitz.open(path)
        return "\n".join(page.get_text() for page in doc).strip()
    except:
        return ""

def extract_text_from_docx(path: str) -> str:
    try:
        doc = Document(path)
        return "\n".join(p.text for p in doc.paragraphs if p.text.strip()).strip()
    except:
        return ""

def extract_text(path: str) -> str:
    ext = Path(path).suffix.lower()
    if ext == ".pdf":
        return extract_text_from_pdf(path)
    elif ext in [".docx", ".doc"]:
        return extract_text_from_docx(path)
    return ""

def index_uploaded_files(uploaded_files) -> dict:
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    collection = get_collection()
    state = load_index_state()
    total, new_count, skipped = 0, 0, 0
    for uploaded_file in uploaded_files:
        file_path = os.path.join(UPLOAD_DIR, uploaded_file.name)
        with open(file_path, "wb") as f:
            f.write(uploaded_file.getbuffer())
        text = extract_text(file_path)
        if not text:
            skipped += 1
            continue
        indexed = index_document(text, uploaded_file.name, file_path, collection, state)
        new_count += int(indexed)
        skipped += int(not indexed)
        total += 1
    save_index_state(state)
    return {"total": total, "new": new_count, "skipped": skipped}

def index_folder(folder_path: str) -> dict:
    folder = Path(folder_path)
    if not folder.exists() or not folder.is_dir():
        return {"total": 0, "new": 0, "skipped": 0, "error": "Folder not found"}
    files = list(folder.glob("*.pdf")) + list(folder.glob("*.docx")) + list(folder.glob("*.doc"))
    if not files:
        return {"total": 0, "new": 0, "skipped": 0, "error": "No PDF or DOCX files found"}
    collection = get_collection()
    state = load_index_state()
    total, new_count, skipped = 0, 0, 0
    for fpath in files:
        text = extract_text(str(fpath))
        if not text:
            skipped += 1
            continue
        indexed = index_document(text, fpath.name, str(fpath), collection, state)
        new_count += int(indexed)
        skipped += int(not indexed)
        total += 1
    save_index_state(state)
    return {"total": total, "new": new_count, "skipped": skipped, "error": None}

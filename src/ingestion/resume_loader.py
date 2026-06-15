import os
import fitz  # PyMuPDF
import docx


def load_pdf(file_path):
    doc = fitz.open(file_path)
    return "\n".join(page.get_text() for page in doc)


def load_docx(file_path):
    doc = docx.Document(file_path)
    return "\n".join([p.text for p in doc.paragraphs])


def load_resumes(folder_path):
    resumes = []
    print("LOADING FROM:", folder_path)
    for file in os.listdir(folder_path):
        file_path = os.path.join(folder_path, file)
        print("FOUND FILE:", file)
        if file.endswith(".pdf"):
            text = load_pdf(file_path)
        elif file.endswith(".docx"):
            text = load_docx(file_path)
        else:
            continue
        resumes.append({
            "id": file,
            "text": text
        })
    return resumes
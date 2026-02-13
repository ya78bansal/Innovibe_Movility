import os
from datetime import datetime
from pdf_generator3 import generate_pdf

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STORAGE_DIR = os.path.join(os.path.dirname(BASE_DIR), "storage", "pdfs")

os.makedirs(STORAGE_DIR, exist_ok=True)

def generate_and_save_pdf(row: dict, service_id: str):
    buffer = generate_pdf(row)

    filename = f"{service_id}.pdf"
    path = os.path.join(STORAGE_DIR, filename)

    with open(path, "wb") as f:
        f.write(buffer.getvalue())

    return path

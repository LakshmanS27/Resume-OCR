import os
from pdf2image import convert_from_path, exceptions
import pytesseract

# Linux path inside Docker
TESSERACT_CMD_PATH = "/usr/bin/tesseract"
pytesseract.pytesseract.tesseract_cmd = TESSERACT_CMD_PATH

def pdf_to_text_with_ocr(pdf_file_path):
    if not os.path.exists(pdf_file_path):
        raise RuntimeError(f"PDF not found: {pdf_file_path}")

    try:
        images = convert_from_path(pdf_file_path, dpi=300)  # poppler-utils must be installed
    except Exception as e:
        raise RuntimeError(f"PDF conversion error: {e}")

    extracted_text = ""
    for page_num, img in enumerate(images, start=1):
        text = pytesseract.image_to_string(img, lang="eng")
        extracted_text += f"\n--- Page {page_num} ---\n{text}"

    return extracted_text

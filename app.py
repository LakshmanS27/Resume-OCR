from fastapi import FastAPI, UploadFile, File, HTTPException
import os
import shutil
from pdf_ocr import pdf_to_text_with_ocr  # your OCR function

app = FastAPI()

UPLOAD_DIR = "/app/uploads"  # inside container
os.makedirs(UPLOAD_DIR, exist_ok=True)

@app.post("/extract-resume")
async def extract_resume(file: UploadFile = File(...)):
    # Only PDF allowed
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files allowed")

    file_path = os.path.join(UPLOAD_DIR, file.filename)

    # Save uploaded file inside container
    with open(file_path, "wb") as f:
        shutil.copyfileobj(file.file, f)

    # Run OCR
    try:
        extracted_text = pdf_to_text_with_ocr(file_path)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    return {"text": extracted_text}

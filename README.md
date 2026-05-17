# PDF to Text OCR Engine (PyTorch & LangChain Pre-processing)

A robust Python utility to extract text from scanned or unsearchable PDF files using Optical Character Recognition (OCR). This engine converts PDF pages into high-resolution images and extracts raw text using Tesseract OCR, optimized to run seamlessly inside Linux Docker containers.

## 🚀 Features
*   **High-Resolution Extraction:** Converts PDFs at 300 DPI for maximum OCR accuracy.
*   **Scanned PDF Support:** Extracts text from images, flattened documents, and faxed PDFs.
*   **Docker Ready:** Pre-configured to target system-level Linux paths for binary dependencies.
*   **Page-by-Page Mapping:** Formats output text with clear page number dividers.

## 📋 Prerequisites

To run this script locally or inside a container, you must install both Python libraries and system-level binaries.

### 1. System Dependencies (Linux/Docker)
The script requires `poppler-utils` (for PDF-to-image conversion) and `tesseract-ocr` (the OCR engine itself).

Add these lines to your `Dockerfile`:
```dockerfile
RUN apt-get update && apt-get install -y \
    poppler-utils \
    tesseract-ocr \
    tesseract-ocr-eng \
    && rm -rf /var/lib/apt/lists/*
```

### 2. Python Libraries
Install the required Python packages using pip:
```bash
pip install pdf2image pytesseract
```

## 🛠️ Usage

Import the function into your data ingestion pipeline or LangChain document loaders.

```python
from ocr_engine import pdf_to_text_with_ocr

# Define your file path
pdf_path = "path/to/your/scanned_document.pdf"

try:
    # Extract the text
    text_content = pdf_to_text_with_ocr(pdf_path)
    print("Extraction successful!")
    
    # Save or feed into your LangChain text splitter
    print(text_content[:500]) 
except RuntimeError as e:
    print(f"Error: {e}")
```

## ⚙️ How It Works
1. **Validation:** Checks if the target PDF file exists in the specified directory path.
2. **Rasterization:** Uses `pdf2image` to convert each PDF page into a high-quality PIL image object.
3. **OCR Processing:** Passes the images to `pytesseract` which maps the pixels to English text blocks (`lang="eng"`).
4. **Formatting:** Aggregates the text and appends standard page markers (`--- Page X ---`) for downstream chunking.

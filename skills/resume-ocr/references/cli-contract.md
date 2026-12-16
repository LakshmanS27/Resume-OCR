# Resume-OCR CLI & MCP Contract Reference

## CLI Commands

### `resume-ocr extract`

```bash
resume-ocr extract --input <pdf_path> [options]
```

| Flag | Short | Default | Description |
| --- | --- | --- | --- |
| `--input` | `-i` | (required) | Input `.pdf` file path. |
| `--output` | `-o` | `None` | Target output directory or explicit `.json`/`.txt`/`.md` file path. |
| `--dpi` | | `300` | Rasterization DPI (`72` to `600`). |
| `--lang` | `-l` | `eng` | Tesseract language code(s), e.g. `eng` or `eng+deu`. |
| `--format` | `-f` | `json` | File output format: `json`, `txt`, or `md` (`markdown`). |
| `--pages` | `-p` | `None` | 1-based page selection, e.g. `1`, `1-3`, `1-3,5`. |
| `--mode` | | `ocr` | `ocr` (always Tesseract), `auto` (digital text + OCR fallback), `text` (digital only). |
| `--rasterizer` | | `auto` | `auto`, `poppler`, or `pypdfium2`. |
| `--psm` | | `3` | Tesseract Page Segmentation Mode (`0`–`13`). |
| `--oem` | | `3` | Tesseract OCR Engine Mode (`0`–`3`). |
| `--no-preprocess` | | `false` | Disable Pillow grayscale/autocontrast/sharpen preprocessing. |
| `--overwrite` | | `false` | Overwrite existing output file. |
| `--max-size-mb` | | `25.0` | Maximum input file size in MB (`<= 200`). |
| `--max-pages` | | `50` | Maximum allowed pages (`<= 500`). |
| `--timeout` | | `30` | Per-page Tesseract timeout in seconds (`1`–`300`). |
| `--raw` | | `false` | Print raw formatted `txt`/`md` to stdout instead of JSON wrapper. |

### `resume-ocr validate`

Validates `%PDF-` magic header, size, encryption status, and page count without running OCR:

```bash
resume-ocr validate --input "./resume.pdf"
```

### `resume-ocr doctor`

Checks Tesseract binary, installed language packs, Poppler, `pypdfium2`, and optional extras:

```bash
resume-ocr doctor --lang eng
```

### `resume-ocr schema`

Outputs the JSON Schema (`schemas/extraction_result.schema.json`) describing `ExtractionResult`.

## Error Codes

| Code | Exit Code | Meaning |
| --- | --- | --- |
| `FILE_NOT_FOUND` | `2` | Input path does not exist. |
| `UNSUPPORTED_FILE_TYPE` | `2` | File extension is not `.pdf`. |
| `INVALID_PDF_HEADER` | `2` | File lacks `%PDF-` magic bytes. |
| `FILE_TOO_LARGE` | `2` | File exceeds `--max-size-mb`. |
| `PAGE_LIMIT_EXCEEDED` | `2` | Page count exceeds `--max-pages`. |
| `INVALID_PAGE_RANGE` | `2` | Malformed or out-of-bounds `--pages`. |
| `OUTPUT_EXISTS` | `2` | Target file exists without `--overwrite`. |
| `PATH_TRAVERSAL` | `2` | Output path escapes allowed directory. |
| `TESSERACT_NOT_FOUND` | `4` | `tesseract` binary not found. |
| `LANGUAGE_PACK_NOT_FOUND` | `4` | Requested Tesseract `--lang` pack missing. |
| `RASTERIZER_NOT_AVAILABLE` | `4` | Neither `pdftoppm` nor `pypdfium2` available. |
| `ENCRYPTED_PDF` | `5` | Password-protected PDF rejected. |
| `CORRUPTED_PDF` | `5` | Malformed or 0-byte PDF. |
| `EMPTY_PDF` | `5` | PDF has 0 pages. |
| `OCR_TIMEOUT` | `5` | Tesseract exceeded per-page `--timeout`. |

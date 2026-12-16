# Example Agent Prompts

## Claude Code
> "Use the `resume-ocr` skill to extract text from `./resumes/scanned_cv.pdf` and save a Markdown copy to `./output/scanned_cv.md`."

## OpenAI Codex CLI
> "Run `resume-ocr` on `./resumes/candidate.pdf` at 300 DPI (`--mode auto`) and summarize the candidate's experience, reporting any extraction errors."

## Google Antigravity
> "Extract all text from `./resumes/portfolio.pdf` using `resume-ocr`, verify every page succeeded, and write the JSON result to `./output/`."

## Cursor
> "@resume-ocr Extract page 1 of `./resumes/scanned_cv.pdf` as plain text and flag any unreadable sections."

## Gemini / Generic Agent (CLI or MCP)
> "Call `extract_pdf_text` on `./resumes/scanned_cv.pdf` with `dpi=300` and `language='eng'`. Only report text present in `extracted_text`."

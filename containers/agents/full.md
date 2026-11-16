# FULL image tools

BASE's Node.js 26, npm 12.2.2, Pi 1.5.2 and Claude Code 2.1.325, plus:

- Pandoc, MarkItDown, python-docx, openpyxl and python-pptx: document creation/extraction; not faithful Office rendering or spreadsheet recalculation.
- Poppler, qpdf, mutool, pypdf, pdfplumber, ReportLab and WeasyPrint: PDF/HTML generation, inspection and rendering.
- Tesseract eng/por/osd, OCRmyPDF and Ghostscript: OCR and searchable PDFs.
- pandas, DuckDB, csvkit, sqlite-utils and matplotlib: data and plots.
- FFmpeg/ffprobe, ImageMagick, Graphviz, librsvg, SoX and image optimizers: synthetic media, diagrams and image conversion.
- typst, htmlq and Mermaid CLI: typesetting, HTML selection and diagrams.
- `pisb-browser` and Python Playwright/Chromium: bounded headless browsing, screenshots and PDFs; TLS verification stays on.
- yq, Ruff, ast-grep, actionlint, hadolint, ShellCheck/shfmt, CMake/Ninja, GNU coding utilities: development checks.

Use `python-docs` (the image-owned Python environment) for document/data tools.
No Docker access, GitHub CLI, Paseo, LibreOffice, TeX, cloud SDKs or large speech models are included.

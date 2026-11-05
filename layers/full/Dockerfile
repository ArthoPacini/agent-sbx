# Full document/data/OCR/media core; layers/browser adds the browser for current FULL.
# No LibreOffice/TeX/cloud/ASR models.
ARG BASE_IMAGE=docker.io/local/agent-sbx-base:tools-v2
FROM rust:1.90-slim-bookworm AS htmlq-build
RUN cargo install htmlq --version 0.4.0 --locked

FROM ${BASE_IMAGE}
USER root
RUN apt-get update \
    && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
       pandoc poppler-utils qpdf xmlstarlet libxml2-utils libimage-exiftool-perl w3m \
       fonts-dejavu-core fonts-liberation fonts-noto-core \
       tesseract-ocr tesseract-ocr-eng tesseract-ocr-por tesseract-ocr-osd ocrmypdf ghostscript \
       mupdf-tools \
       ffmpeg imagemagick graphviz librsvg2-bin optipng pngquant jpegoptim sox \
       libpango-1.0-0 libpangoft2-1.0-0 libcairo2 \
    && rm -rf /var/lib/apt/lists/*
COPY requirements.lock /opt/pisb-full/requirements.lock
COPY --chmod=0755 python-docs /usr/local/bin/python-docs
COPY --chmod=0755 typst /usr/local/bin/typst
COPY --from=htmlq-build /usr/local/cargo/bin/htmlq /usr/local/bin/htmlq
RUN uv venv --python /usr/bin/python3 /opt/pisb-full/venv \
    && uv pip install --python /opt/pisb-full/venv/bin/python --require-hashes --only-binary :all: \
       -r /opt/pisb-full/requirements.lock \
    && /opt/pisb-full/venv/bin/python -c 'import docx,openpyxl,pptx,pypdf,pdfplumber,PIL,duckdb,weasyprint,markitdown' \
    && typst --version && htmlq --version && mutool -v >/dev/null \
    && fc-cache -f
ENV PATH="/opt/pisb-full/venv/bin:${PATH}"
USER agent

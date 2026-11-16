# syntax=docker/dockerfile:1
# Ordinary Docker FULL: no sbx runtime, Docker CLI/socket, or Paseo.
ARG BASE_IMAGE
ARG UV_IMAGE
FROM rust:1.90-slim-bookworm AS htmlq-build
RUN cargo install htmlq --version 0.4.0 --locked
FROM ${UV_IMAGE} AS uv-runtime
FROM ${BASE_IMAGE}
USER root
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get -y upgrade \
    && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
       pandoc poppler-utils qpdf xmlstarlet libxml2-utils libimage-exiftool-perl w3m \
       fonts-dejavu-core fonts-liberation fonts-noto-core \
       tesseract-ocr tesseract-ocr-eng tesseract-ocr-por tesseract-ocr-osd ocrmypdf ghostscript mupdf-tools \
       ffmpeg imagemagick graphviz librsvg2-bin optipng pngquant jpegoptim sox \
       libpango-1.0-0 libpangoft2-1.0-0 libcairo2 libnss3-tools \
       build-essential cmake ninja-build pkg-config python3-dev libffi-dev zlib1g-dev \
       shellcheck shfmt miller gawk gettext-base moreutils tmux time universal-ctags git-lfs bat git-delta just \
    && apt-get clean && rm -rf /var/lib/apt/lists/*
COPY --from=uv-runtime /uv /uvx /usr/local/bin/
COPY requirements.lock /opt/pisb-full/requirements.lock
COPY browser-requirements.lock /opt/pisb-browser/requirements.lock
COPY --chmod=0755 python-docs pisb-browser typst /tmp/pidc-tools/
COPY --chmod=0755 yq ruff ast-grep sg actionlint hadolint /usr/local/bin/
COPY --from=htmlq-build /usr/local/cargo/bin/htmlq /usr/local/bin/htmlq
RUN cp /tmp/pidc-tools/python-docs /tmp/pidc-tools/pisb-browser /tmp/pidc-tools/typst /usr/local/bin/ \
    && rm -rf /tmp/pidc-tools \
    && uv venv --python /usr/bin/python3 /opt/pisb-full/venv \
    && uv pip install --python /opt/pisb-full/venv/bin/python --require-hashes --only-binary :all: \
       -r /opt/pisb-full/requirements.lock -r /opt/pisb-browser/requirements.lock
ENV PLAYWRIGHT_BROWSERS_PATH=/opt/pisb-browsers PUPPETEER_SKIP_DOWNLOAD=1 \
    PUPPETEER_EXECUTABLE_PATH=/opt/pisb-browsers/chromium-current \
    NPM_CONFIG_PREFIX=/usr/local/share/npm-global \
    PATH="/opt/pisb-full/venv/bin:/usr/local/share/npm-global/bin:${PATH}"
RUN python-docs -m playwright install --with-deps chromium \
    && python-docs -c 'from playwright.sync_api import sync_playwright; from pathlib import Path; p=sync_playwright().start(); Path("/opt/pisb-browsers/chromium-current").symlink_to(p.chromium.executable_path); p.stop()' \
    && chmod -R a+rX /opt/pisb-browsers \
    && npm install -g --ignore-scripts @mermaid-js/mermaid-cli@12.2.0 \
    && mv /usr/local/share/npm-global/bin/mmdc /usr/local/share/npm-global/bin/mmdc-real \
    && fc-cache -f && apt-get clean && rm -rf /var/lib/apt/lists/*
COPY puppeteer.json /opt/pisb-browser/puppeteer.json
COPY --chmod=0755 mmdc-wrapper /usr/local/share/npm-global/bin/mmdc
RUN python-docs -c 'import ssl,hashlib,json; from pathlib import Path; Path("/opt/pisb-browser/base-ca-hashes.json").write_text(json.dumps([hashlib.sha256(x).hexdigest() for x in ssl.create_default_context().get_ca_certs(binary_form=True)]))' \
    && cp /usr/local/bin/pisb-browser "$(python-docs -c 'import site; print(site.getsitepackages()[0])')/pisb_browser.py"

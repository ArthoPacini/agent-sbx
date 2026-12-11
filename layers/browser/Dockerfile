# Incremental FULL browser upgrade; raw/base and previous full remain unchanged.
ARG FULL_IMAGE=docker.io/local/agent-sbx-full:documents-v4
FROM ${FULL_IMAGE}
USER root
ENV PLAYWRIGHT_BROWSERS_PATH=/opt/pisb-browsers \
    PUPPETEER_SKIP_DOWNLOAD=1 \
    PUPPETEER_EXECUTABLE_PATH=/opt/pisb-browsers/chromium-current \
    CHROME_PATH=/usr/bin/google-chrome-stable
COPY requirements.lock /opt/pisb-browser/requirements.lock
COPY --chmod=0644 chrome-lock.json /opt/pisb-browser/chrome-lock.json
RUN uv pip install --python /opt/pisb-full/venv/bin/python --require-hashes --only-binary :all: \
      -r /opt/pisb-browser/requirements.lock \
    && /opt/pisb-full/venv/bin/python -m playwright install --with-deps chromium \
    && /opt/pisb-full/venv/bin/python -c 'from playwright.sync_api import sync_playwright; from pathlib import Path; p=sync_playwright().start(); Path("/opt/pisb-browsers/chromium-current").symlink_to(p.chromium.executable_path); p.stop()' \
    && apt-get update \
    && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends libnss3-tools curl \
    && chrome_url="$(jq -r .url /opt/pisb-browser/chrome-lock.json)" \
    && chrome_sha="$(jq -r .sha256 /opt/pisb-browser/chrome-lock.json)" \
    && curl -fsSL --retry 3 --retry-delay 2 -o /tmp/google-chrome.deb "$chrome_url" \
    && echo "$chrome_sha  /tmp/google-chrome.deb" | sha256sum -c - \
    && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends /tmp/google-chrome.deb \
    && rm -f /tmp/google-chrome.deb \
       /etc/apt/sources.list.d/google-chrome.list /etc/apt/sources.list.d/google-chrome.list.save \
       /etc/apt/sources.list.d/google-chrome.sources /etc/cron.daily/google-chrome \
    && (sed -i 's/^repo_reenable_on_distupgrade=.*/repo_reenable_on_distupgrade="false"/' /etc/default/google-chrome || true)
# Chrome Stable is what CDP clients (pi-browser-use/chrome-devtools-mcp, Puppeteer)
# look for; Playwright keeps its own /opt/pisb-browsers Chromium. The `chromium`
# name is a convenience alias so every hard-coded candidate path resolves.
RUN ln -sf /usr/bin/google-chrome-stable /usr/bin/chromium \
    && test -x /usr/bin/google-chrome-stable && test -x /usr/bin/google-chrome && test -x /usr/bin/chromium \
    && google-chrome-stable --version \
    && rm -rf /var/lib/apt/lists/* \
    && chmod -R a+rX /opt/pisb-browsers \
    && npm install -g --ignore-scripts @mermaid-js/mermaid-cli@12.2.0 \
    && mv /usr/local/share/npm-global/bin/mmdc /usr/local/share/npm-global/bin/mmdc-real
COPY --chmod=0755 pisb-browser /usr/local/bin/pisb-browser
COPY --chmod=0644 puppeteer.json /opt/pisb-browser/puppeteer.json
COPY --chmod=0755 mmdc-wrapper /usr/local/share/npm-global/bin/mmdc
RUN /opt/pisb-full/venv/bin/python -c 'import ssl,hashlib,json; from pathlib import Path; Path("/opt/pisb-browser/base-ca-hashes.json").write_text(json.dumps([hashlib.sha256(x).hexdigest() for x in ssl.create_default_context().get_ca_certs(binary_form=True)]))' \
    && cp /usr/local/bin/pisb-browser "$(/opt/pisb-full/venv/bin/python -c 'import site; print(site.getsitepackages()[0])')/pisb_browser.py"
USER agent

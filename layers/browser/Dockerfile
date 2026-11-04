# Incremental FULL browser upgrade; raw/base and previous full remain unchanged.
ARG FULL_IMAGE=docker.io/local/agent-sbx-full:tools-v1
FROM ${FULL_IMAGE}
USER root
ENV PLAYWRIGHT_BROWSERS_PATH=/opt/pisb-browsers
COPY requirements.lock /opt/pisb-browser/requirements.lock
RUN uv pip install --python /opt/pisb-full/venv/bin/python --require-hashes --only-binary :all: \
      -r /opt/pisb-browser/requirements.lock \
    && /opt/pisb-full/venv/bin/python -m playwright install --with-deps chromium \
    && apt-get update \
    && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends libnss3-tools \
    && rm -rf /var/lib/apt/lists/* \
    && chmod -R a+rX /opt/pisb-browsers
COPY --chmod=0755 pisb-browser /usr/local/bin/pisb-browser
RUN /opt/pisb-full/venv/bin/python -c 'import ssl,hashlib,json; from pathlib import Path; Path("/opt/pisb-browser/base-ca-hashes.json").write_text(json.dumps([hashlib.sha256(x).hexdigest() for x in ssl.create_default_context().get_ca_certs(binary_form=True)]))' \
    && cp /usr/local/bin/pisb-browser "$(/opt/pisb-full/venv/bin/python -c 'import site; print(site.getsitepackages()[0])')/pisb_browser.py"
USER agent

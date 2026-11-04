# syntax=docker/dockerfile:1
# pi-tools: preserve the official Pi image/agent contract.
# The verified build supplied an exact PI_IMAGE digest; see .run/images/pi-tools-build.json.
ARG PI_IMAGE=docker.io/sbx/pi-image:latest
FROM ${PI_IMAGE}

USER root

# Deliberately mirror the legacy basic tools, not its /workspace layout,
# root user, host mounts, system-Python configuration or pip wrapper.
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        bash \
        ca-certificates \
        curl \
        fd-find \
        git \
        jq \
        less \
        nano \
        python3 \
        python3-venv \
        ripgrep \
        sqlite3 \
        tree \
        unzip \
        vim-tiny \
        wget \
    && rm -rf /var/lib/apt/lists/*

# Ubuntu packages expose fdfind and vim.tiny. Preserve upstream aliases if present.
RUN if ! command -v fd >/dev/null 2>&1; then \
        ln -s /usr/bin/fdfind /usr/local/bin/fd; \
    fi \
    && if ! command -v vim >/dev/null 2>&1; then \
        ln -s /usr/bin/vim.tiny /usr/local/bin/vim; \
    fi \
    && command -v uv >/dev/null \
    && command -v node >/dev/null \
    && command -v npm >/dev/null \
    && command -v pi >/dev/null \
    && command -v docker >/dev/null \
    && docker compose version

# Keep the upstream working directory; sbx chooses the actual project mount.
# Context files are delivered by the kit, NOT baked into this image.
USER agent

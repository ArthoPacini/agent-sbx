# Utility layer only; agents/auth/private Docker are inherited unchanged from RAW.
ARG RAW_IMAGE=docker.io/local/agent-sbx-raw:agents-v1
FROM ${RAW_IMAGE}
USER root
RUN apt-get update \
    && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
       file zip zstd pkg-config cmake ninja-build python3-dev libffi-dev zlib1g-dev \
       iproute2 netcat-openbsd git-lfs shellcheck shfmt miller \
       gawk gettext-base moreutils tmux time universal-ctags \
       bat git-delta just \
       protobuf-compiler libprotobuf-dev libpq-dev libssl-dev openssl \
    && rm -rf /var/lib/apt/lists/*
COPY --chmod=0755 yq /usr/local/bin/yq
COPY --chmod=0755 ruff /usr/local/bin/ruff
COPY --chmod=0755 ast-grep /usr/local/bin/ast-grep
COPY --chmod=0755 sg /usr/local/bin/sg
COPY --chmod=0755 actionlint /usr/local/bin/actionlint
COPY --chmod=0755 hadolint /usr/local/bin/hadolint
COPY --chmod=0755 rustup-init /usr/local/bin/rustup-init
COPY --chmod=0755 wasm-pack /usr/local/bin/wasm-pack
RUN ln -sf /usr/bin/batcat /usr/local/bin/bat
ENV PAGER=cat GIT_PAGER=cat GIT_TERMINAL_PROMPT=0 GH_PROMPT_DISABLED=1 \
    PYTHONUNBUFFERED=1 PIP_NO_INPUT=1 PIP_DISABLE_PIP_VERSION_CHECK=1 \
    NPM_CONFIG_FUND=false NPM_CONFIG_UPDATE_NOTIFIER=false LANG=C.UTF-8 \
    RUSTUP_HOME=/usr/local/rustup CARGO_HOME=/usr/local/cargo \
    PATH=/usr/local/cargo/bin:${PATH}
# Rust toolchains and CLI helpers are ordinary image content, not host mounts.
# rustup verifies each dist artifact against the channel checksum; the loader
# and wasm-pack are hash-pinned in rust-lock.json and staged by pisb-build.
RUN rustup-init -y --no-modify-path --profile minimal --default-toolchain 1.99.1 \
    && rustup component add clippy rustfmt --toolchain 1.99.1 \
    && rustup toolchain install nightly-2026-11-01 --profile minimal \
       --component clippy --component rustfmt \
    && rustc --version && cargo --version && rustup --version \
    && cargo install diesel_cli --version 2.4.0 --no-default-features --features postgres --locked \
    && diesel --version && wasm-pack --version \
    && rm -rf /usr/local/cargo/registry /usr/local/cargo/git /usr/local/cargo/.package-cache \
    && rm /usr/local/bin/rustup-init
RUN yq --version && ruff --version && shellcheck --version && shfmt --version \
    && ast-grep --version && sg --version && actionlint --version && hadolint --version \
    && delta --version && just --version && bat --version \
    && command -v file && command -v ss && command -v nc && command -v mlr \
    && command -v pkg-config && command -v cmake && command -v ninja \
    && protoc --version && pg_config --version && openssl version \
    && rustup toolchain list && cargo +nightly-2026-11-01 --version \
    && chown -R agent:agent /usr/local/rustup /usr/local/cargo
USER agent

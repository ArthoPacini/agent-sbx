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
    && rm -rf /var/lib/apt/lists/*
COPY --chmod=0755 yq /usr/local/bin/yq
COPY --chmod=0755 ruff /usr/local/bin/ruff
COPY --chmod=0755 ast-grep /usr/local/bin/ast-grep
COPY --chmod=0755 sg /usr/local/bin/sg
COPY --chmod=0755 actionlint /usr/local/bin/actionlint
COPY --chmod=0755 hadolint /usr/local/bin/hadolint
RUN ln -sf /usr/bin/batcat /usr/local/bin/bat
ENV PAGER=cat GIT_PAGER=cat GIT_TERMINAL_PROMPT=0 GH_PROMPT_DISABLED=1 \
    PYTHONUNBUFFERED=1 PIP_NO_INPUT=1 PIP_DISABLE_PIP_VERSION_CHECK=1 \
    NPM_CONFIG_FUND=false NPM_CONFIG_UPDATE_NOTIFIER=false LANG=C.UTF-8
RUN yq --version && ruff --version && shellcheck --version && shfmt --version \
    && ast-grep --version && sg --version && actionlint --version && hadolint --version \
    && delta --version && just --version && bat --version \
    && command -v file && command -v ss && command -v nc && command -v mlr \
    && command -v pkg-config && command -v cmake && command -v ninja
USER agent

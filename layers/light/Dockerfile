# syntax=docker/dockerfile:1
# EXPERIMENTAL sbx Alpine contract. Pi-only; never use for ordinary pidc mounts.
ARG NODE_IMAGE
ARG UV_IMAGE
FROM ${UV_IMAGE} AS uv-runtime
FROM ${NODE_IMAGE}
ARG PI_VERSION
ARG NPM_VERSION
USER root
RUN apk upgrade --no-cache && apk add --no-cache bash ca-certificates curl git jq ripgrep fd python3 sudo \
      openssh-client openssh-server \
    && deluser node && (delgroup node || true) \
    && addgroup -g 1000 agent \
    && adduser -D -u 1000 -G agent -h /home/agent -s /bin/bash agent \
    && printf 'agent ALL=(ALL) NOPASSWD:ALL\n' > /etc/sudoers.d/agent \
    && chmod 440 /etc/sudoers.d/agent
RUN npm install -g --ignore-scripts npm@${NPM_VERSION} @earendil-works/pi-coding-agent@${PI_VERSION} \
    && npm cache clean --force
COPY --from=uv-runtime /uv /uvx /usr/local/bin/
COPY commandcode /opt/pi-commandcode
ENV HOME=/home/agent NODE_USE_SYSTEM_CA=1 GIT_TERMINAL_PROMPT=0 GIT_ASKPASS=/bin/false \
    SSH_ASKPASS=/bin/false GCM_INTERACTIVE=never NPM_CONFIG_UPDATE_NOTIFIER=false
USER agent
WORKDIR /home/agent
RUN node --version && npm --version && pi --version && uv --version

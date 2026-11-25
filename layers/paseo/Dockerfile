# syntax=docker/dockerfile:1
# Current shared runtime: latest compatible pinned apps + distro security updates.
# Preserved tool foundations are never retagged. No host profiles or credentials.
ARG NODE_IMAGE
ARG UV_IMAGE
ARG BASE_IMAGE
FROM ${NODE_IMAGE} AS runtime-dependencies
USER root
WORKDIR /opt/pisb-paseo
COPY package.json package-lock.json ./
RUN npm ci --ignore-scripts --omit=dev --no-audit --no-fund && npm cache clean --force
FROM ${UV_IMAGE} AS uv-runtime
FROM ${BASE_IMAGE}
USER root
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get -y upgrade \
    && DEBIAN_FRONTEND=noninteractive apt-get -y autoremove \
    && apt-get clean && rm -rf /var/lib/apt/lists/*
COPY --link --from=runtime-dependencies /usr/local/bin/node /usr/local/bin/node
COPY --link --from=runtime-dependencies /opt/pisb-paseo /opt/pisb-paseo
COPY --link --from=uv-runtime /uv /uvx /usr/local/bin/
COPY --chmod=0755 claude /usr/local/bin/claude
COPY claude-LICENSE.md /usr/local/share/licenses/pisb-claude/LICENSE.md
COPY --chmod=0755 gh /usr/local/bin/gh
COPY gh-LICENSE /usr/local/share/licenses/pisb-gh/LICENSE
RUN rm -rf /opt/pi-commandcode
COPY commandcode /opt/pi-commandcode
RUN ln -sf /opt/pisb-paseo/node_modules/.bin/pi /usr/local/bin/pi \
    && ln -sf /opt/pisb-paseo/node_modules/.bin/paseo /usr/local/bin/paseo \
    && ln -sf /opt/pisb-paseo/node_modules/.bin/npm /usr/local/bin/npm \
    && ln -sf /opt/pisb-paseo/node_modules/.bin/npx /usr/local/bin/npx
ENV PATH="/usr/local/bin:${PATH}" GIT_TERMINAL_PROMPT=0 GCM_INTERACTIVE=never \
    GIT_ASKPASS=/bin/false SSH_ASKPASS=/bin/false NPM_CONFIG_UPDATE_NOTIFIER=false \
    GH_PROMPT_DISABLED=1 GH_NO_UPDATE_NOTIFIER=1
USER agent
WORKDIR /home/agent
RUN node --version && npm --version && pi --version && claude --version && paseo --version \
    && gh --version && uv --version && node -e 'require("/opt/pisb-paseo/node_modules/node-pty")'

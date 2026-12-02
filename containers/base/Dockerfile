# syntax=docker/dockerfile:1
# Ordinary Docker only. No sbx base, host auth, or Docker client/daemon.
# Paseo is installed but only started when selected.
ARG NODE_IMAGE
FROM ${NODE_IMAGE}
ARG PI_VERSION
ARG NPM_VERSION
ARG PASEO_VERSION
USER root
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get -y upgrade \
    && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      bash ca-certificates curl git jq ripgrep fd-find file unzip zip \
      python3 python3-venv procps tini gosu \
    && ln -s /usr/bin/fdfind /usr/local/bin/fd \
    && rm -rf /var/lib/apt/lists/*
RUN npm install -g --ignore-scripts npm@${NPM_VERSION} @earendil-works/pi-coding-agent@${PI_VERSION} @getpaseo/cli@${PASEO_VERSION} \
    && npm cache clean --force
COPY claude /usr/local/bin/claude
COPY claude-LICENSE.md /usr/local/share/licenses/pidc-claude/LICENSE.md
COPY gh /usr/local/bin/gh
COPY gh-LICENSE /usr/local/share/licenses/pidc-gh/LICENSE
RUN chmod 755 /usr/local/bin/claude /usr/local/bin/gh && gh --version
COPY entrypoint.sh /usr/local/lib/pidc/entrypoint.sh
COPY pi-self-update.sh /usr/local/lib/pidc/pi-self-update.sh
COPY paseo-entry.py /opt/pidc/runtime/paseo-entry.py
RUN chmod 755 /usr/local/lib/pidc/entrypoint.sh /usr/local/lib/pidc/pi-self-update.sh /opt/pidc/runtime/paseo-entry.py && mkdir -p /opt/pidc/runtime
ENV HOME=/home/agent NPM_CONFIG_UPDATE_NOTIFIER=false GH_PROMPT_DISABLED=1 GH_NO_UPDATE_NOTIFIER=1
WORKDIR /home/agent
ENTRYPOINT ["/usr/bin/tini", "--", "/usr/local/lib/pidc/entrypoint.sh"]
CMD ["pi"]

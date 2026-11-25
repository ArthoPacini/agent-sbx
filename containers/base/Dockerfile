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
RUN chmod 755 /usr/local/bin/claude
COPY entrypoint.sh /usr/local/lib/pidc/entrypoint.sh
COPY paseo-entry.py /opt/pidc/runtime/paseo-entry.py
RUN chmod 755 /usr/local/lib/pidc/entrypoint.sh /opt/pidc/runtime/paseo-entry.py && mkdir -p /opt/pidc/runtime
ENV HOME=/home/agent NPM_CONFIG_UPDATE_NOTIFIER=false
WORKDIR /home/agent
ENTRYPOINT ["/usr/bin/tini", "--", "/usr/local/lib/pidc/entrypoint.sh"]
CMD ["pi"]

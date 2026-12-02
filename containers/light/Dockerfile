# syntax=docker/dockerfile:1
# Minimal musl-based Pi image. No Claude, Python, Docker, or Paseo by default.
ARG NODE_IMAGE
FROM ${NODE_IMAGE}
ARG PI_VERSION
ARG NPM_VERSION
USER root
RUN apk upgrade --no-cache && apk add --no-cache bash ca-certificates curl git jq ripgrep fd tini su-exec
RUN npm install -g --ignore-scripts npm@${NPM_VERSION} @earendil-works/pi-coding-agent@${PI_VERSION} \
    && npm cache clean --force
COPY entrypoint.sh /usr/local/lib/pidc/entrypoint.sh
COPY pi-self-update.sh /usr/local/lib/pidc/pi-self-update.sh
RUN chmod 755 /usr/local/lib/pidc/entrypoint.sh /usr/local/lib/pidc/pi-self-update.sh && mkdir -p /opt/pidc/runtime
ENV HOME=/home/agent NPM_CONFIG_UPDATE_NOTIFIER=false
WORKDIR /home/agent
ENTRYPOINT ["/sbin/tini", "--", "/usr/local/lib/pidc/entrypoint.sh"]
CMD ["pi"]

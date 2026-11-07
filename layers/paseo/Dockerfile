# syntax=docker/dockerfile:1
# Shared runtime packaging: Paseo is present in every current tier, never autostarted.
# One dependency stage/layer is reused across RAW/BASE/FULL. No auth or model downloads.
ARG PASEO_FOUNDATION=docker.io/local/agent-sbx-raw:agents-v1
ARG BASE_IMAGE=docker.io/local/agent-sbx-base:tools-v2
FROM ${PASEO_FOUNDATION} AS paseo-dependencies
USER root
WORKDIR /opt/pisb-paseo
COPY package.json package-lock.json ./
RUN npm ci --ignore-scripts --omit=dev --no-audit --no-fund \
    && npm cache clean --force

FROM ${BASE_IMAGE}
USER root
COPY --link --from=paseo-dependencies /opt/pisb-paseo /opt/pisb-paseo
RUN ln -s /opt/pisb-paseo/node_modules/.bin/paseo /usr/local/bin/paseo
USER agent
WORKDIR /home/agent
RUN paseo --version \
    && node -e 'require("/opt/pisb-paseo/node_modules/node-pty")'

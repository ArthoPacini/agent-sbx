# syntax=docker/dockerfile:1
# Explicit opt-in layer. No auth, lifecycle scripts, model downloads, or host install.
ARG BASE_IMAGE=docker.io/local/agent-sbx-base:tools-v2
FROM ${BASE_IMAGE}
USER root
WORKDIR /opt/pisb-paseo
COPY package.json package-lock.json ./
RUN npm ci --ignore-scripts --omit=dev --no-audit --no-fund \
    && ln -s /opt/pisb-paseo/node_modules/.bin/paseo /usr/local/bin/paseo \
    && npm cache clean --force
USER agent
WORKDIR /home/agent
RUN paseo --version \
    && node -e 'require("/opt/pisb-paseo/node_modules/node-pty")'

# Shared Pi/Claude base. Candidate content was promoted after real subscription proof.
# Build context is staged from SHA-512-verified public platform artifacts.
ARG BASE_IMAGE=docker.io/local/agent-sbx-pi-commandcode:dev
FROM ${BASE_IMAGE}
USER root
COPY --chmod=0755 claude /usr/local/bin/claude
COPY LICENSE.md README.md package.json /opt/claude-code/
ENV DISABLE_AUTOUPDATER=1 DISABLE_UPDATES=1
USER agent

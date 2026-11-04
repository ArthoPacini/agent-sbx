# syntax=docker/dockerfile:1
# Optional provider layer; existing tools/vanilla images stay unchanged.
ARG TOOLS_IMAGE=docker.io/local/agent-sbx-pi-tools:dev
FROM ${TOOLS_IMAGE}

USER root
COPY vendor/pi-commandcode-provider-0.7.3.tgz /tmp/pi-commandcode-provider.tgz
RUN printf '%s  %s\n' \
      'dceeeb916c132179c888f28bc8ebb6214f6aecf4769abfcb550a8b7cdc2d37dc7daa71be4af37df2ed7b3f330c53ffb14fc4eaa0617f907cfc55acbcd12156cd' \
      '/tmp/pi-commandcode-provider.tgz' | sha512sum -c - \
    && mkdir -p /opt/pi-commandcode \
    && tar -xzf /tmp/pi-commandcode-provider.tgz \
         -C /opt/pi-commandcode --strip-components=1 --wildcards \
         'package/index.ts' 'package/package.json' 'package/LICENSE' 'package/src/*.ts' \
    && chown -R agent:agent /opt/pi-commandcode \
    && rm /tmp/pi-commandcode-provider.tgz

# Only package source/metadata/license is installed, not development auth helpers.
# Pi supplies peer packages through its extension loader. No npm scripts or keys.
USER agent

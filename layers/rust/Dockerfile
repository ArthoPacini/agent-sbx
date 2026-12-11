# syntax=docker/dockerfile:1
# Optional Rust development layer for the BASE-RUST and FULL-RUST tiers.
# Applied on top of an existing foundation (utilities-v4 for BASE-RUST,
# browser-core-v6 for FULL-RUST); the regular BASE/FULL tags never include it.
# Everything here is pinned in rust-tools-lock.json, which is staged next to this
# Dockerfile and copied into the image at /opt/pisb-rust/rust-tools-lock.json.
ARG PARENT_IMAGE=docker.io/local/agent-sbx-base:utilities-v4
FROM ${PARENT_IMAGE}
USER root
RUN apt-get update \
    && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
       xz-utils clang llvm lld lldb mold libclang-dev gdb \
    && rm -rf /var/lib/apt/lists/*
# Runtime-visible record of every pinned Rust/Zig/cargo-tool version below.
COPY --chmod=0644 rust-tools-lock.json /opt/pisb-rust/rust-tools-lock.json
ENV PATH=/opt/zig:/usr/local/cargo/bin:${PATH}
# rust-src and llvm-tools-preview are needed by cargo miri (nightly only) and
# cargo llvm-cov; neither toolchain is installed by this layer, it only extends
# the ones the BASE foundation already provides.
RUN rustup component add clippy rustfmt rust-src llvm-tools-preview --toolchain 1.99.1 \
    && rustup component add clippy rustfmt rust-src llvm-tools-preview miri \
       --toolchain nightly-2026-11-01 \
    && rustc --version && cargo --version && rustup toolchain list
# Zig is the linker/CC backend for `cargo zigbuild`; url and sha256 come from
# rust-tools-lock.json so the pin has exactly one source of truth.
RUN zig_url="$(jq -r .zig.url /opt/pisb-rust/rust-tools-lock.json)" \
    && zig_sha="$(jq -r .zig.sha256 /opt/pisb-rust/rust-tools-lock.json)" \
    && curl -fsSL --retry 3 --retry-delay 2 -o /tmp/zig.tar.xz "$zig_url" \
    && echo "$zig_sha  /tmp/zig.tar.xz" | sha256sum -c - \
    && mkdir -p "$(jq -r .zig.install /opt/pisb-rust/rust-tools-lock.json)" \
    && tar -xJf /tmp/zig.tar.xz -C "$(jq -r .zig.install /opt/pisb-rust/rust-tools-lock.json)" --strip-components=1 \
    && rm -f /tmp/zig.tar.xz \
    && zig version
# Cargo subcommands used for building, checking, testing, coverage, fuzzing,
# linting, docs and cross-compilation. Pinned per crate in rust-tools-lock.json and
# installed with --locked: the published Cargo.lock is authoritative, and
# cargo-nextest refuses to build without it. The registry and the install target
# are BuildKit cache mounts, so a retry reuses downloads/objects while the image
# itself only gains the installed binaries in /usr/local/cargo/bin.
RUN --mount=type=cache,target=/usr/local/cargo/registry,sharing=locked \
    --mount=type=cache,target=/usr/local/cargo/git,sharing=locked \
    --mount=type=cache,target=/tmp/cargo-install-target,sharing=locked \
    set -eu; \
    jq -r '.cargoTools | to_entries[] | select(.value|type=="object") | .key + "@" + .value.version' \
       /opt/pisb-rust/rust-tools-lock.json > /tmp/cargo-tools.list; \
    while IFS= read -r pin; do \
        name="${pin%@*}"; version="${pin##*@}"; \
        echo "installing ${name} ${version} (--locked)"; \
        cargo install --locked --target-dir /tmp/cargo-install-target \
            "${name}" --version "${version}"; \
    done < /tmp/cargo-tools.list; \
    rm -f /tmp/cargo-tools.list /usr/local/cargo/.package-cache
RUN set -e; \
    clang --version && llvm-config --version \
    && ld.lld --version && lldb --version \
    && mold --version && gdb --version && command -v rust-gdb && command -v rust-lldb \
    && zig version \
    && cargo nextest --version && cargo audit --version && cargo deny --version \
    && cargo outdated --version && cargo watch --version && cargo insta --version \
    && cargo expand --version && cargo llvm-cov --version && cargo fuzz --version \
    && command -v cargo-zigbuild && command -v cargo-binstall && command -v bacon \
    && command -v cross && sccache --version && flamegraph --version && mdbook --version \
    && test -x "$(rustc +nightly-2026-11-01 --print sysroot)/bin/cargo-miri" \
    && test -d "$(rustc --print sysroot)/lib/rustlib/src/rust/library" \
    && test -n "$(find "$(rustc --print sysroot)/lib/rustlib" -name llvm-cov -type f -print -quit)" \
    && chown -R agent:agent /usr/local/rustup /usr/local/cargo /opt/zig /opt/pisb-rust
USER agent

# Rust development toolchain

This BASE-RUST/FULL-RUST guest adds LLVM, Zig and the common cargo subcommands on
top of the regular tier. Prefer these over installing them per project.

- `clang`, `llvm`, `lld`, `lldb` — LLVM 21 C/C++ compiler, tools and debugger (rootfs-provided version; `lld` is only a dispatcher, use `ld.lld`). `clang` is also the FFI/`bindgen` backend; `rust-gdb`/`rust-lldb` and `gdb` are installed.
- `mold` — fast linker; select it with `-C link-arg=-fuse-ld=mold` or `RUSTFLAGS`.
- `rust-src`, `llvm-tools-preview` — std sources and LLVM tools for stable and nightly; nightly also has `miri`.
- `cargo nextest` — faster test runner with per-test output.
- `cargo insta` — review/accept `insta` snapshots; `proptest`/`criterion` are per-project crates.
- `cargo llvm-cov` — coverage using the bundled `llvm-tools-preview`.
- `cargo fuzz` — libFuzzer targets (run on the nightly toolchain).
- `cargo miri` — undefined-behaviour checks via `cargo +nightly-2026-11-01 miri test`.
- `cargo expand` — expanded macro output.
- `bacon`, `cargo watch` — background check/test loop.
- `sccache` — compile cache; set `RUSTC_WRAPPER=sccache`.
- `cargo audit`, `cargo deny`, `cargo outdated` — advisories, licenses/duplicate deps, stale crates.
- `cargo zigbuild`, `cross` — cross-compilation; `zig` 0.16.0 is on `PATH` and `cross` uses the guest's private Docker engine.
- `flamegraph` — `cargo flamegraph` profiling.
- `mdbook` — build Markdown books.
- `cargo binstall` — install prebuilt crate binaries.

Versions are pinned in `/opt/pisb-rust/rust-tools-lock.json`; `cargo-zigbuild`,
`cargo-binstall`, `bacon` and `cross` have no working `--version` flag, so check
them with `command -v` instead.

# Cumulative tiers plus the optional Rust variants and Alpine LIGHT — built and verified

| Tier | Command | Image | Logical uncompressed size |
| --- | --- | --- | --- |
| RAW | pisbr (also --tools raw) | local/agent-sbx-raw:agents-v4 | rebuilt with `gh`; 5.89 GB before it |
| BASE | pisb (default) | local/agent-sbx-base:tools-v6 | rebuilt with `gh` and Rust toolchains; 6.38 GB before either |
| FULL | pisbf (also --tools full/docs/ocr) | local/agent-sbx-full:browser-v8 | rebuilt with `gh` and Rust toolchains; 10.89 GB before either |
| BASE-RUST | pisb --tools base-rust | local/agent-sbx-base:rust-v1 | BASE plus the opt-in Rust/LLVM dev layer; re-measure |
| FULL-RUST | pisb --tools full-rust | local/agent-sbx-full:rust-v1 | FULL plus the same Rust/LLVM dev layer; re-measure |
| LIGHT | pisb --tools light | local/agent-sbx-light:alpine-v1 | Alpine/Pi terminal only |

User approved additive pisbr/raw and pisbf/full Stow functions; installed and tested from a fresh shell and real agent requests. Existing pisb/base and compatibility functions unchanged. Source ONLY ~/.config/zsh/55-pisb.zsh or open a new terminal. Repo executables bin/pisbr/bin/pisbf available too.

Both Pi and native Claude work on RAW/BASE/FULL; LIGHT is Pi terminal only, with no private Docker, Claude or Paseo. All three Pi providers remain available in /model. --agent claude, --provider, resource defaults, private Docker/credentials and UUID/--rm are independent of tool tier. Existing code/images/host stores/aliases were not removed.

## Tags are cache keys

Docker and sbx reuse whatever an existing tag points at, so a recipe edit without
a new tag silently keeps the old image (for example, an image built before the
bundled GitHub CLI was added). Therefore:

1. `layers/tiers.json` holds the current tag per tier.
2. `lib/pisb_images.py` lists each tier's recipe files and digests them.
3. `layers/recipe-lock.json` is the append-only tag -> digest ledger.

When a recipe file changes, bump the tag and register its digest. `checks/test_tiers.py`
fails on a mismatched or unregistered tag, and `pisb-build`/`pisb-update-image`
refuse to build or apt-refresh a tag whose registered content changed. Print the
value with:

```sh
python3 -c "import runpy;from pathlib import Path;R=Path('.').resolve();print(runpy.run_path(str(R/'lib/pisb_images.py'))['recipe_sha256'](R,'base'))"
```

## RAW

Current agents-v4 uses a newly pinned official Pi foundation plus the common release layer: Pi1.5.2, CC0.8.4, Claude2.1.325, Paseo0.15.4, GitHub CLI2.105.0, Node26, npm12.2.2 and uv0.13.8. Old image tags and foundation IDs are preserved. Raw is NOT a minimal Linux image: upstream Go/JDK/compiler/tools remain; removing them in a child layer cannot shrink parent bytes. A truly minimal parent rebuild is a separate task.

## BASE

Cumulative RAW content plus BASE tools; tools-v6 packages the refreshed utilities-v4 foundation and common runtime release. Adds file/zip/zstd, pkg-config/CMake/Ninja/Python headers, iproute2/nc, git-lfs, shellcheck/shfmt/Miller, gawk/envsubst/moreutils/tmux/time/universal-ctags, bat, delta, just, ast-grep, actionlint and hadolint. It also adds the Rust toolchain (stable 1.99.1 and nightly-2026-11-01, with clippy/rustfmt), wasm-pack, the Diesel CLI with PostgreSQL support, protoc/libprotobuf-dev, libpq-dev and libssl-dev for native and PostgreSQL-backed Rust builds. Public yq/Ruff/ast-grep/actionlint/hadolint/rustup/wasm-pack binaries are pinned by hash; rustup verifies its own dist artifacts. Ruff was unavailable in apt, so a verified official ARM64 wheel supplied the standalone executable.

Safe noninteractive tool defaults only; no forced CI/TERM/NO_COLOR/editor identity or PIP_BREAK_SYSTEM_PACKAGES. Native agent TUIs stay interactive. apt package manifests in .run/images/base-packages-v1.tsv, binary locks in tools-lock.json. apt repository isn't snapshot-pinned; record versions without claiming fully reproducible future apt resolution.

## FULL

Cumulative BASE content plus refreshed documents-v4 and browser-core-v6 foundations; current runtime browser-v8 includes the common release and updated Python/browser locks. Curated full document/data/OCR/media/browser stack, NOT every cloud SDK/language toolchain or huge ML download.

- Pandoc, Poppler, qpdf, XML/metadata/HTML tools and fonts.
- Hash-locked, binary-only ARM64/Python3.14-compatible image-owned venv: python-docx/openpyxl/python-pptx/pypdf/pdfplumber/Pillow, lxml/defusedxml/BeautifulSoup, ReportLab/WeasyPrint, DuckDB/pandas/matplotlib, csvkit/sqlite-utils, selected MarkItDown document extras. No cloud/LLM/audio extras. Magika/ONNX file-type dependencies bundled by MarkItDown, not speech/generative models.
- Tesseract eng/por/osd, OCRmyPDF/Ghostscript, mutool, typst, htmlq.
- FFmpeg/ffprobe, ImageMagick7, SVG/Graphviz, image compression and SoX.

No LibreOffice: no full-fidelity Office->PDF or XLSX recalculation promise. openpyxl formulas are preserved but no computed cache; verified explicitly. WeasyPrint covers HTML/CSS->PDF, not arbitrary Office rendering. Playwright1.65.2/Chromium159, Google Chrome Stable159 (`/usr/bin/google-chrome-stable`, also on `/usr/bin/google-chrome` and `/usr/bin/chromium`, `CHROME_PATH` set) and Mermaid CLI12.2 added; CDP clients such as pi-browser-use/chrome-devtools-mcp need the real Chrome install because they never look in Playwright's `/opt/pisb-browsers` cache. Guest-only strict proxy/CA handling; no TeX, cloud CLIs or large ASR/model weights. Those can be deliberately added later/on demand without expanding LIGHT or installing unrequested heavyweight suites.

Use python-docs for document Python; PATH also selects the image-owned venv. A wrapper execs the actual venv path; an outer symlink was found to bypass CPython venv detection and fixed in one bounded step. DuckDB2 relation.fetchone was removed; fixture was updated once to fetchall based on its explicit error.

## BASE-RUST and FULL-RUST

Two opt-in variants keep the Rust development toolchain out of the default
images: `--tools base-rust` and `--tools full-rust`. They are the same BASE and
FULL content plus one extra layer built from `layers/rust/Dockerfile`, with its
own tags (`agent-sbx-base:rust-v1`, `agent-sbx-full:rust-v1`) and its own recipe
digest. `layers/tiers.json` also adds `tools-rust.md` to their instruction
fragments, so only those guests are told the tools exist.

The layer adds, all pinned in `layers/rust-tools-lock.json` (kept separate from
`layers/rust-lock.json`, which pins the toolchains themselves and is shared with
BASE):

- LLVM from apt: `clang`, `llvm`/`llvm-config`, `ld.lld`, `lldb`, `libclang-dev`
  and `gdb` for the `rust-gdb`/`rust-lldb` wrappers, plus the `mold` linker.
  Note the rootfs ships LLVM 21: `/usr/bin/lld` is only a dispatcher and exits
  non-zero, so probe `ld.lld --version` instead.
- `rust-src` and `llvm-tools-preview` on both toolchains and `miri` on nightly,
  which enables `cargo miri test` and `cargo llvm-cov`.
- Zig 0.16.0 in `/opt/zig` (sha256 verified against the lock) for `cargo zigbuild`.
- Pinned cargo subcommands: `nextest`, `audit`, `deny`, `outdated`, `watch`,
  `insta`, `expand`, `llvm-cov`, `fuzz`, `zigbuild`, `binstall`, `cross`,
  `sccache`, `bacon`, `flamegraph`, `mdbook`.

Crate versions are exact and installed with `--locked` from each crate's
published `Cargo.lock`. `--locked` is mandatory (`cargo-nextest` has a
compile-time tripwire) and the registry/install target are BuildKit cache mounts,
so a retry reuses downloads and objects while the image only gains the binaries.
Every locked crate must build on the image's own stable toolchain: `cargo-binstall`
is held at 1.27.0 because 1.28+ requires rustc 1.100, and crate/toolchain move
together or not at all.

`cargo-zigbuild`, `cargo-binstall`, `bacon` and `cross` have no usable
`--version` (the first parses only `zigbuild`, the second disables clap's version
flag, `bacon` disables version and help, and `cross --version` prints and then
continues into `cargo metadata`), so the image verifies them with `command -v`.

Foundation tags: BASE-RUST builds on `utilities-v4` as `utilities-rust-v1` and
FULL-RUST builds on `browser-core-v6` as `browser-rust-v1`; the shared runtime
layer is then applied on top, exactly as for BASE/FULL.

```sh
python3 bin/pisb-build --target base-rust --yes
python3 bin/pisb-build --target full-rust --yes
```

## Alpine LIGHT

`light/Dockerfile` is a separate musl image with Pi1.5.2, Node26, npm12.2.2,
Python and uv0.13.8, but no Docker client/daemon, Claude or Paseo. Its real sbx
boot/user1000/workspace/strict-HTTPS health passed; an attempted Docker-daemon
variant failed and was not promoted. The regular `pisb --tools light` path was
also checked in a real PTY. Renderer facts use common-light.md/tools-light.md,
not the standard prompt's private-Docker claims. See ../UPDATES.md.

## Guidance and tests

layers/tiers.json is the public registry. Renderer generates 10 standard kits (2 agents x 5 tiers; LIGHT adds one Pi terminal kit) from the same agent/auth scripts:

COMMON + TOOLS-RAW + optional TOOLS-BASE + optional TOOLS-FULL. Pi and Claude receive identical environment-only text. See ../INSTRUCTIONS.md.

Pi gets AGENTS.md, native gets CLAUDE.md in the guest-only workspace parent. Project files preserved; Markdown changes need no image rebuild. Never claim a higher tier's tools in a raw guest. All tool inventory fragments live under agents/tools-*.md.

The current suite and offline validation cover sixteen kits: ten standard terminal, five Paseo and one Alpine LIGHT. See UPDATES.md for current release proofs. Earlier explicit live agent regressions (not repeated for Paseo): Pi/CC and native Claude on all tiers, OR/Codex on base, native environment+project contexts unchanged; 8 tiny real model prompts, all guests fresh10CPU/24GiB and removed. Safe reports .run/checks/tier-agents-live.json and claude-production-*-live.json.

New tool audit passed in actual BASE and FULL guests (ast-grep, bat, delta, just, actionlint, hadolint; typst, mutool, htmlq, Mermaid, tesseract OSD): `.run/checks/tools-v2-live.json`.

Full format fixtures passed BOTH mountless/network-disabled Docker and actual full sbx: Office create/read/extract, Unicode HTML->PDF, PDF merge/text/render, OCR image/searchable PDF, DuckDB, SVG/diagram and video/probe. .run/checks/full-format-smoke.json and full-format-live.json. Current BASE private Docker engine also re-proved distinct from Mac, nested project bind/write/UID, auto-removal; .run/checks/base-docker-live.json. No model calls for these format/Docker probes.

Browser-v3 archive .run/images/tiers-v2-new.tar imported separately, old full preserved. See browser/README.md and browser-lock.json for pinned revision/tests. Original archive exports the earlier shared layers with deduplication: .run/images/tiers-raw-base-full-v1.tar, imported into sbx. Image IDs/sizes .run/images/tiers-v1.json; installed apt manifests raw/base/full-packages-v1.tsv. No auth data/model credentials in builds/images/flags, no host config/socket mounts or global network/sbx upgrade. No old image deletion or pruning.

## Shared runtime: Paseo bundled, interface optional

`paseo/Dockerfile` installs Pi1.5.2, npm12.2.2 and Paseo0.15.4 with a common
transitive npm lock and `npm ci --ignore-scripts`, copies pinned Node26/uv0.13.8/
Claude2.1.325/CommandCode0.8.4/gh2.105.0 artifacts, and applies configured apt updates. `COPY --link` reuses
the large payload layer across all three public runtime images. Original tool
foundations remain intact; final runtime tags have cumulative tool content but
are not a new literal FROM chain. There is no separate Paseo runtime image.

Both agents and both interfaces resolve the same tier tag. Terminal mode does
not start a Paseo process or publish its port. Only interface selection changes
the entrypoint/port/configuration. `pisb-build --target all` includes Paseo;
`--target paseo --tier T` is now just a compatibility alias for the tier build.

All three new images passed mountless version/tool checks, unchanged default
entrypoints, closed Paseo port/inactivity, and shared-layer verification. FULL
format/browser fixtures passed. BASE's Docker Paseo proof passed hidden password,
HTTP/WebSocket auth, UI, Pi catalog/RPC and owned cleanup. No model requests were
made. Updated tags are now imported: actual BASE/FULL private-Docker checks,
FULL strict HTTPS, and BASE Paseo startup/auth/port/Ctrl-C checks passed. See [PASEO.md](../PASEO.md) for advisories and
[IMAGES.md](../IMAGES.md) for cache status/recovery.

## OS refresh / pisbl (Phase 7D)

Normal launches reuse cached images; nothing auto-updates. `pisbl` is a 6-step curses picker (tier -> agent -> interface -> session -> instruction profile -> image). Image choices come from live sbx inventory, not verification history. Deleted snapshots are not shown as cached; missing pinned images offer explicit import/build recovery in either interface. New apt refresh is offered when its pinned parent is present in sbx and Docker; it inherits Paseo automatically. `bin/pisb-update-image --tier T --dry-run` prints the public plan; a real run builds a new `os-<UTC>-<id>` image with `apt-get update && upgrade && autoremove && clean` (no `full-upgrade`, `--purge` or `sudo`), checks versions in Docker and a disposable guest, verifies private Docker and (full) strict browser, then imports and records it in `.run/updates/history.json`. Old images and the registry default stay untouched; no host/runtime/kernel update.

Verified on BASE: `1ae72671b17d4e5aa8060ee22e940ebd` then the cleanup-hardened `4c272c11b3224ad09045377bea368aca` (image `local/agent-sbx-base:os-20261104T142400Z-4c272c11`); 10 apt packages upgraded (notably Compose 5.6.1 -> 5.7.0), autoremove reported 0 removals, no retained `.deb` files or apt lists, Pi1.4.0/Claude2.1.317/CommandCode0.7.3 unchanged, guest kernel reported 7.0.14 (runtime-managed). Both refreshed caches remain selectable. Real Pi/CC and native-Claude production calls passed on the refreshed cache; both guests auto-removed. RAW/FULL refresh uses the same code path but was not executed in this phase. Reports: `.run/checks/image-update-agent-live.json`, `.run/updates/<id>/`. Clean provisioning: `python3 bin/pisb-build --dry-run --target all`, then `--target all --yes`; builds pinned public sources and imports images.

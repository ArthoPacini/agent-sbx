# Three cumulative image tiers — built and verified

| Tier | Command | Image | Logical uncompressed size |
| --- | --- | --- | --- |
| RAW | pisbr (also --tools raw) | local/agent-sbx-raw:agents-v1 | 3.59 GB |
| BASE | pisb (default) | local/agent-sbx-base:tools-v2 | 4.07 GB |
| FULL | pisbf (also --tools full/docs/ocr) | local/agent-sbx-full:browser-v3 | 8.51 GB |

User approved additive pisbr/raw and pisbf/full Stow functions; installed and tested from a fresh shell and real agent requests. Existing pisb/base and compatibility functions unchanged. Source ONLY ~/.config/zsh/55-pisb.zsh or open a new terminal. Repo executables bin/pisbr/bin/pisbf available too.

Both Pi and native Claude work on EVERY tier. All three Pi providers remain available in /model. --agent claude, --provider, resource defaults, private Docker/credentials and UUID/--rm are independent of tool tier. Existing code/images/host stores/aliases were not removed.

## RAW

Current clean-rebuild image f1cddb5968b6...; the earlier verified foundation image8fe6356de640... remains as rollback. Contains Pi1.4.0, CC0.7.3, native Claude2.1.317 and inherited baseline tools/runtimes. Raw is NOT a minimal Linux image: upstream Go/JDK/compiler/tools remain; removing them in a child layer cannot shrink parent bytes. A truly minimal parent rebuild is a separate task.

## BASE

FROM RAW. Adds file/zip/zstd, pkg-config/CMake/Ninja/Python headers, iproute2/nc, git-lfs, shellcheck/shfmt/Miller, gawk/envsubst/moreutils/tmux/time/universal-ctags, bat, delta, just, ast-grep, actionlint and hadolint. Public yq/Ruff/ast-grep/actionlint/hadolint binaries are pinned by hash. Ruff was unavailable in apt, so a verified official ARM64 wheel supplied the standalone executable.

Safe noninteractive tool defaults only; no forced CI/TERM/NO_COLOR/editor identity or PIP_BREAK_SYSTEM_PACKAGES. Native agent TUIs stay interactive. apt package manifests in .run/images/base-packages-v1.tsv, binary locks in tools-lock.json. apt repository isn't snapshot-pinned; record versions without claiming fully reproducible future apt resolution.

## FULL

FROM BASE (document core tools-v2) plus browser extension (current browser-v3). Curated full document/data/OCR/media/browser stack, NOT every cloud SDK/language toolchain or huge ML download.

- Pandoc, Poppler, qpdf, XML/metadata/HTML tools and fonts.
- Hash-locked, binary-only ARM64/Python3.14-compatible image-owned venv: python-docx/openpyxl/python-pptx/pypdf/pdfplumber/Pillow, lxml/defusedxml/BeautifulSoup, ReportLab/WeasyPrint, DuckDB/pandas/matplotlib, csvkit/sqlite-utils, selected MarkItDown document extras. No cloud/LLM/audio extras. Magika/ONNX file-type dependencies bundled by MarkItDown, not speech/generative models.
- Tesseract eng/por/osd, OCRmyPDF/Ghostscript, mutool, typst, htmlq.
- FFmpeg/ffprobe, ImageMagick7, SVG/Graphviz, image compression and SoX.

No LibreOffice: no full-fidelity Office->PDF or XLSX recalculation promise. openpyxl formulas are preserved but no computed cache; verified explicitly. WeasyPrint covers HTML/CSS->PDF, not arbitrary Office rendering. Playwright1.64.1/Chromium156 and Mermaid CLI12.2 added and verified, with guest-only strict proxy/CA handling; no TeX, cloud CLIs or large ASR/model weights. Those can be deliberately added later/on demand without inventing a fourth preset now.

Use python-docs for document Python; PATH also selects the image-owned venv. A wrapper execs the actual venv path; an outer symlink was found to bypass CPython venv detection and fixed in one bounded step. DuckDB2 relation.fetchone was removed; fixture was updated once to fetchall based on its explicit error.

## Guidance and tests

layers/tiers.json is the public registry. Renderer generates 6 kits (2 agents x 3 tiers) from same agent/auth scripts:

COMMON + TOOLS-RAW + optional TOOLS-BASE + optional TOOLS-FULL. Pi and Claude receive identical environment-only text. See ../INSTRUCTIONS.md.

Pi gets AGENTS.md, native gets CLAUDE.md in the guest-only workspace parent. Project files preserved; Markdown changes need no image rebuild. Never claim a higher tier's tools in a raw guest. All tool inventory fragments live under agents/tools-*.md.

146 unit tests and offline validation of all nine kits (six terminal plus three optional Paseo tier variants) pass. Earlier explicit live agent regressions (not repeated for Paseo): Pi/CC and native Claude on all tiers, OR/Codex on base, native environment+project contexts unchanged; 8 tiny real model prompts, all guests fresh10CPU/24GiB and removed. Safe reports .run/checks/tier-agents-live.json and claude-production-*-live.json.

New tool audit passed in actual BASE and FULL guests (ast-grep, bat, delta, just, actionlint, hadolint; typst, mutool, htmlq, Mermaid, tesseract OSD): `.run/checks/tools-v2-live.json`.

Full format fixtures passed BOTH mountless/network-disabled Docker and actual full sbx: Office create/read/extract, Unicode HTML->PDF, PDF merge/text/render, OCR image/searchable PDF, DuckDB, SVG/diagram and video/probe. .run/checks/full-format-smoke.json and full-format-live.json. Current BASE private Docker engine also re-proved distinct from Mac, nested project bind/write/UID, auto-removal; .run/checks/base-docker-live.json. No model calls for these format/Docker probes.

Browser-v3 archive .run/images/tiers-v2-new.tar imported separately, old full preserved. See browser/README.md and browser-lock.json for pinned revision/tests. Original archive exports the earlier shared layers with deduplication: .run/images/tiers-raw-base-full-v1.tar, imported into sbx. Image IDs/sizes .run/images/tiers-v1.json; installed apt manifests raw/base/full-packages-v1.tsv. No auth data/model credentials in builds/images/flags, no host config/socket mounts or global network/sbx upgrade. No old image deletion or pruning.

## Optional Paseo layer (experimental)

`paseo/Dockerfile` installs pinned `@getpaseo/cli@0.15.3` with a transitive npm lock
and `npm ci --ignore-scripts`. `pisb-build --target paseo --tier base` explicitly
builds/imports an optional child; `--target all` does not include it. The baseline
three tiers, registry, agent versions, and application defaults are unchanged.
The tested BASE child is 5.21 GB logical, about 1.13 GB extra.

Mountless Docker tests passed official hidden password setup, loopback-only
publication, HTTP/WebSocket authentication, web UI, Pi availability, guarded Pi
RPC, and owned-container removal. The BASE child is now imported into sbx 0.51.0;
a production-launcher guest passed loopback publication, authenticated host client,
rendered-instruction placement, and Ctrl-C automatic removal. No model requests
were made. Preflight checks sbx's own image cache, not Docker's separate store.
Upstream dependency advisories remain; this is not a publicly exposed service.
See [PASEO.md](../PASEO.md) for configuration, session limits, and test scope.

## OS refresh / pisbl (Phase 7D)

Normal launches reuse cached images; nothing auto-updates. `pisbl` is a 6-step curses picker (tier -> agent -> interface -> session -> instruction profile -> image). Terminal mode offers pinned/cached/new apt refresh; experimental Paseo uses an explicitly built optional child of a cached parent. `bin/pisb-update-image --tier T --dry-run` prints the public plan; a real run builds a new `os-<UTC>-<id>` image with `apt-get update && upgrade && autoremove && clean` (no `full-upgrade`, `--purge` or `sudo`), checks versions in Docker and a disposable guest, verifies private Docker and (full) strict browser, then imports and records it in `.run/updates/history.json`. Old images and the registry default stay untouched; no host/runtime/kernel update.

Verified on BASE: `1ae72671b17d4e5aa8060ee22e940ebd` then the cleanup-hardened `4c272c11b3224ad09045377bea368aca` (image `local/agent-sbx-base:os-20261104T142400Z-4c272c11`); 10 apt packages upgraded (notably Compose 5.6.1 -> 5.7.0), autoremove reported 0 removals, no retained `.deb` files or apt lists, Pi1.4.0/Claude2.1.317/CommandCode0.7.3 unchanged, guest kernel reported 7.0.14 (runtime-managed). Both refreshed caches remain selectable. Real Pi/CC and native-Claude production calls passed on the refreshed cache; both guests auto-removed. RAW/FULL refresh uses the same code path but was not executed in this phase. Reports: `.run/checks/image-update-agent-live.json`, `.run/updates/<id>/`. Clean provisioning: `python3 bin/pisb-build --dry-run --target all`, then `--target all --yes`; builds pinned public sources and imports images.

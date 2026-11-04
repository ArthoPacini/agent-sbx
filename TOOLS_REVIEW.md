# Base + document tooling review — historical Phase7A audit

**IMPLEMENTED afterward in Phase7B/7C (including full-tier Chromium/Playwright and approved pisbr/pisbf):** RAW/BASE/FULL cumulative tiers, recommended base additions and curated full document/data/OCR/media stack. LibreOffice left out by judgement under user delegation. Current usage/builds/proofs: [layers/README.md](layers/README.md). The audit/proposal below describes the pre-upgrade raw foundation; do not treat its missing-tool list as the current BASE/FULL inventory.

## Audit scope / evidence

Shared production image ID 8fe6356de640..., tag pi-1.4.0-claude-2.1.317. Inspected in network-disabled, mountless Docker containers with no credentials; no model calls or host installs. Reports:

- .run/checks/base-tool-inventory.json (command presence/package metadata/safe environment booleans)
- .run/checks/base-tool-details.json (public versions and Python document-library availability)
- .run/checks/base-docker-live.json: actual sbx private Docker29.9.2/Compose5.6.1 engine distinct from Mac; nested busybox project bind/read/write and agent-UID ownership verified. Guest 7e9397e2-ab2b-46b7-8196-4d7764e33e39, 10 CPUs/24 GiB, automatically removed. Only harmless owned canary files; no LLM request or base package installation.

Image is **3.59 GB decimal / 3.34 GiB logical uncompressed**, not a 300–500 MB minimal distro. It already inherits multiple runtimes/compiler toolchains; saved shared archive is about 934 MB. Removing inherited files in a child layer does not reclaim parent-layer bytes. A genuinely slim rebuild is a separate compatibility/rollback project, not an apt purge here.

## Already present — don't reinstall blindly

bash, standard core utilities/timeout, find/xargs, awk/sed/diff/cmp/patch, flock/column/bc; rg/fd/tree/jq/sqlite3; git/**gh**/SSH/GPG; curl/wget/OpenSSL/dig/nslookup/socat/rsync/**lsof**; tar/gzip/unzip/xz/bzip2; gcc/g++/Make/build-essential, Python/pip/venv/uv, Node/npm/corepack, **Go and a JDK**; procps/psmisc and man command; private Docker/Compose.

Important actual versions/variants:

- Ubuntu package baseline is 26.04; core utility implementations include **uutils 0.10**, not GNU coreutils. awk is mawk, not gawk.
- Python **3.14.4**, uv0.13.4, Node22.22.1, Go1.27.3, javac25.0.4.1, gh2.103.3.
- C.utf8 exists. A full locales package need not be installed just to get UTF-8.
- Corepack exists but pnpm/yarn commands are not enabled; a repository-specific runtime/package-manager version can require network/cache.
- Binary presence is not proof of credentials, manpage content, raw-socket privileges or actual supported flags.

## Recommended modest BASE upgrade (proposal)

Build a NEW versioned base, preserve current image for rollback, measure package size/dependency delta before promotion. No API auth/client upgrade needed.

| Add | Why / caveat |
| --- | --- |
| **file**, zip, zstd | File identification and common missing archive formats; unzip already exists |
| **pkg-config**, **cmake**, **ninja-build**, python3-dev, libffi-dev, zlib1g-dev | Common native-build gaps; gcc/Make/libssl-dev already exist. Don't add every -dev library speculatively |
| **iproute2**, netcat-openbsd | ip/ss/nc for dev-server/socket/TCP diagnostics; lsof/DNS tools already exist |
| **git-lfs** | Correct binary-file checkout; no automatic host credential/SSH import |
| **shellcheck**, shfmt, ruff | High-ROI shell/Python static checks; project test/format dependencies still belong in repo env/lock |
| **mikefarah yq**, **miller (mlr)** | YAML and streaming CSV/TSV/JSON; pin correct implementation/ARM64 release. Debian yq is a different tool |

Reasonable small optional follow-up, not required in the first batch: gawk, gettext-base/envsubst, moreutils, tmux, standalone time; possibly ast-grep + universal-ctags if structural refactoring is common. If adding ast-grep, avoid confusing its sg alias with the Unix group utility. No GNU parallel by default: xargs -P/Make already cover bounded concurrency, and moreutils has a conflicting name.

Do not turn the base into every project toolchain: additional autotools/Clang/Rust/Java variants, DB/cloud/K8s CLIs, grpcurl/websocat, heavy security databases and media/browser stacks should be task-specific/toolbox layers or installed in the private guest only when needed. Go/JDK already inherited are retained, not silently removed.

## Safe environment defaults / agent habits

Good candidates to verify during the base build: PAGER=cat, GIT_PAGER=cat, GIT_TERMINAL_PROMPT=0, PYTHONUNBUFFERED=1, PIP_NO_INPUT=1, PIP_DISABLE_PIP_VERSION_CHECK=1, npm noise flags, LANG=C.UTF-8. Apply DEBIAN_FRONTEND=noninteractive to build steps, not a blanket host change.

Do NOT globally force CI=true, TERM=dumb or NO_COLOR across an image whose main programs are interactive Pi/Claude TUIs. Use per-command --no-pager/--color=never/CI flags instead. Do not set EDITOR/GIT_EDITOR=true to auto-accept commit/rebase actions, and do not bake a fabricated Git author identity.

Keep PEP668 protections; use uv/venvs, never PIP_BREAK_SYSTEM_PACKAGES=1 as a general fix. Existing project .venv may be macOS-created: don't overwrite it from Linux. uvx is an alias for uv tool run, not generic `uvx tool` syntax. A globally installed pytest/prettier/type checker can use the wrong project dependencies/version; prefer repo environments.

sponge is convenient, not a backup/transaction: a failed upstream pipeline can still truncate data. Prefer validation + temporary output/atomic replacement and appropriate pipefail. expect is not a core dependency and must never be used to automate prohibited credential/login flows.

## Document layer — recommended scope, next build AFTER base choice

A derived docs image inherits BOTH agents and the same guards/resources/instructions. First practical package set:

1. **pandoc** for source/document transformations; not a general PDF reader or magic fidelity-preserving round trip.
2. **poppler-utils** for pdftotext/pdfinfo/pdfimages and page rendering; **qpdf** for structural PDF operations.
3. A pinned image-owned Python environment: **python-docx, openpyxl, python-pptx, pypdf, pdfplumber, Pillow**. Verify ARM64/Python3.14 wheels/API compatibility before locking; use a separately managed compatible interpreter if necessary, not a base-runtime downgrade.
4. **LibreOffice Writer/Calc/Impress headless + fonts** in DOCS, not base, if real Office-to-PDF rendering/preview and spreadsheet recalculation are wanted. This is a justified heavy opt-in toolset, measured during build. Use isolated temporary profiles, bounded jobs and macro/external-link safety; headless does not itself guarantee safe active content.
5. Small **xmlstarlet/xmllint** and optionally exiftool/w3m for document XML/metadata/HTML inspection.

Useful optional add-ons after dependency review: MarkItDown (selected document features, NOT automatic all/audio/LLM extras), DuckDB for analytical CSV/Parquet/JSON, WeasyPrint for HTML/CSS-PDF. Avoid simultaneously adding csvkit/qsv/Miller/DuckDB/pandas without an actual use case.

Critical format caveats: openpyxl writes formulas but doesn't evaluate/recalculate them; python-docx/python-pptx don't render final pages/slides; MarkItDown extraction flattens layout; Pandoc PDF output needs a rendering engine; fonts/Linux Office rendering can differ from original Microsoft Office. Test actual files/visual previews rather than promise fidelity.

## Keep separate / later

- **OCR:** Tesseract + selected languages/OCRmyPDF/Ghostscript, then optional heavier Docling/model-based OCR. Scanned PDFs need OCR; text tools alone aren't enough. Existing --tools ocr remains gated.
- **Browser:** Playwright + Chromium/Mermaid rendering, big downloads/runtime/cache; explicit need first.
- **Media:** FFmpeg/ImageMagick/SoX/Whisper and large model weights; separate use case.
- **TeX:** Tectonic/TeXLive only for LaTeX workflows; Tectonic may download packages on demand.
- **Infra/security:** cloud/K8s/Terraform clients, Trivy/Grype databases, redacted secret scanning; task-specific. No host auth/key import implied. Ping/traceroute/strace may be restricted or misleading in the sandbox/proxy; don't relax security to make them work.

## Instruction delivery — audit and improvements DONE without image rebuild

Current production Pi AGENTS.md and native CLAUDE.md already explain Linux microVM identity, original absolute project mount, immediate host-visible edits, disposable state, guest-private Docker/Compose, credentials/host-store isolation, no /login, and independent network policy. Their discovery was live-proved in earlier phases, including native parent + project context with project file unchanged.

They are **injected at each fresh launch, NOT baked into the image**. The renderer writes a guest-only parent profile outside the mount; it never overwrites the project's AGENTS.md/CLAUDE.md. Fresh guests receive Markdown edits without image rebuilds or token re-entry.

This audit adds one authoritative agents/tools-base.md fragment: **common environment -> verified tools/recipes/limits -> agent-specific guidance**, shared by both. Includes private Docker examples, bounded/noninteractive output, architecture/runtime caveats, missing-tool honesty, safe guest-only Python environments and untrusted document handling. Two new rendering/invariant tests pass; total **74**. Updated profiles were re-rendered/offline validated; no real model requests necessary or made for this audit.

No base/document packages were installed, image changed, host setting/credential touched, sbx upgraded, network policy reset, old alias altered or semantic integration added. Next decision: approve the modest base batch and whether DOCS should include headless LibreOffice; then build/verify new images and format fixtures in small phases.

# Agent Docker Sandboxes — RAW / BASE / FULL

Three cumulative cached images, independent of the old `~/Code/agent-sandbox` setup. Both native agents and all three Pi providers work across tiers.

**Product packaging:** this source tree is now a local Git repo (`main`, initial commit) with generated caches excluded. A user-local installer supports versioned code installation, XDG config/state/cache separation and explicit public-metadata adoption, without touching credentials or images. No remote/push yet. A clean-checkout build script now provisions the tiers locally; platform CI and public image publication remain pending. See [PRODUCT.md](PRODUCT.md). See [PRODUCT.md](PRODUCT.md).

## Install from a checkout (code only)

```sh
./install.sh --dry-run
./install.sh
```

This installs versioned code under `~/.local/share/pisb`, config under `~/.config/pisb`, state/cache under XDG paths, and shims in `~/.local/bin`. It does **not** install packages, pull images, authenticate providers or edit shell RC files. If `~/.local/bin` is not on `PATH`, it reports that; edit your shell only after approval.

Existing setups can copy only allowlisted public settings/readiness metadata (never native auth stores or cache):

```sh
./install.sh --dry-run --adopt-existing ~/Code/agent-docker-sandbox
./install.sh --adopt-existing ~/Code/agent-docker-sandbox
```

Already-installed code:

```sh
~/.local/share/pisb/current/bin/pisb-install --rollback
~/.local/share/pisb/current/bin/pisb-install --uninstall
```

Uninstall removes only installer-owned shims/current link. Full removal is explicit; complete steps and preservation rules are in [UNINSTALL.md](UNINSTALL.md):

```sh
# inspect first
~/.local/share/pisb/current/bin/pisb-install --purge --dry-run
# remove code/config/state/cache/shims only
~/.local/share/pisb/current/bin/pisb-install --purge --yes
# also remove exact generated provider secret names
~/.local/share/pisb/current/bin/pisb-install --purge --purge-secrets --yes
# also remove exact configured image tags (never prune)
~/.local/share/pisb/current/bin/pisb-install --purge --purge-images --yes
```

Purge preserves the source checkout, project-local `.pisb` sessions, unlisted secrets/images and standalone sandboxes. Use `pisbl doctor` for offline path/prerequisite metadata. First install still requires `sbx`, Docker for local image builds, and provider authentication. Provision missing tiers from a clean checkout with `python3 bin/pisb-build --dry-run --target all`, then `--target all --yes`. Run `pisb-install` with Python 3.10+ (current macOS Homebrew Python is fine).

## Provision images from a clean checkout

```sh
python3 bin/pisb-build --dry-run --target all
python3 bin/pisb-build --target all --yes
```

This is network-heavy and ARM64-only: it pulls the pinned official Pi image, downloads verified Claude/yq/Ruff/ast-grep/actionlint/hadolint/typst binaries, builds htmlq and Mermaid CLI, builds RAW/BASE/FULL, and imports the images into sbx. It does not read credentials or call models. Existing image tags are skipped unless `--force`; choose `--target base`, `full`, or `browser` to build only one layer.

## Commands

```sh
pisb                            # BASE, Pi + CommandCode GOAT / DeepSeek Flash
pisbr                           # RAW agent/sandbox foundation
pisbf                           # FULL documents/data/OCR/media/browser
pisb --tools docs               # Alias for full; ocr is also an alias
pisb --provider openrouter
pisb --provider codex            # Existing OpenAI Codex LEGACY subscription INSIDE Pi
pisb --agent claude --tools full # Native Claude subscription, same FULL image
pisb --agent claude --model opus --effort low
pisbl                            # Interactive 5-step picker (see below)
```

`pisbr`, `pisb`, `pisbf`, `pisbl` are installed in the approved Stow module. In an existing terminal run `source ~/.config/zsh/55-pisb.zsh` ONCE, or open a new terminal; don't reload full zshrc. Repo executables bin/pisbr and bin/pisbf also exist. Explicit --tools overrides their starting tier; existing compatibility functions/old aliases stay intact.

- Pi `/model` switches among configured CC/OR/legacy Codex without restart/login; --provider only selects the initial model. chatgpt/codex are the same profile.
- Native Claude is a separate binary/UI, not a Pi provider. Its /model changes Claude models.
- Agent/provider/resource/auth selection is independent of raw/base/full. `pisbr --agent claude` works via repo executable; --tools can explicitly override its raw default.
- `pisb-tools` remains an OR shortcut; `pisb-commandcode` remains GOAT. Old aliases/launcher untouched.

## Exactly three image tiers

| Tier | Image | Logical size | Scope |
| --- | --- | --- | --- |
| RAW | local/agent-sbx-raw:agents-v1 | 3.59 GB | Verified agents/auth/private Docker + inherited upstream tools |
| BASE | local/agent-sbx-base:tools-v2 | 4.07 GB | RAW + small utilities, search/diff/build/lint tools |
| FULL | local/agent-sbx-full:browser-v3 | 8.51 GB | BASE + documents/data/OCR/media + Chromium/Playwright + Mermaid |

One physical image per TIER, shared by BOTH agents; no per-provider images or rebuild per launch. New guests NEVER auto-update: they reuse these cached images. RAW is not a minimal OS: inherited Go/JDK/compiler tools remain. Deleting parent-layer files from a child wouldn't shrink it; true slim rebuild is a separate task. Old/candidate images kept for rollback.

BASE adds file/zip/zstd, pkg-config/CMake/Ninja/Python headers, ip/ss/nc, git-lfs, shellcheck/shfmt/Ruff, ast-grep, bat, delta, just, actionlint, hadolint, yq/Miller, gawk/envsubst/moreutils/tmux/time/ctags. Noninteractive tool defaults don't cripple the agent TUIs: no global CI/TERM/NO_COLOR/fake Git identity/system-pip override.

FULL adds Pandoc/Poppler/qpdf/mutool, typst, htmlq, XML/metadata/HTML tools/fonts, hash-locked Python office/PDF/data stack, WeasyPrint/MarkItDown/DuckDB/pandas, Tesseract eng/por/osd + OCRmyPDF/Ghostscript, FFmpeg/ImageMagick/Graphviz/SVG/Mermaid and image/audio tools. Use **python-docs** for the correct image-owned document venv.

**No LibreOffice**: no full-fidelity Office->PDF or spreadsheet formula recalculation. Formulas are preserved, not computed. HTML->PDF/text extraction/rendering/OCR are supported and tested. Chromium/Playwright is included; TeX/cloud SDK/large speech models stay out. Full means the curated toolkit, not literally every project ecosystem.

FULL browser works via `pisb-browser URL --screenshot page.png --text-limit 3000` or Python Playwright (python-docs). Both agents actually invoked it through Bash, read a local page title and produced screenshots. JavaScript/forms/click/PDF and strict HTTPS through sandbox proxy/guest CA trust passed. No host browser/profile/cookies, TLS bypass or dedicated MCP browser auto-registration; see agents/tools-full.md.

Details/locks/proofs: [layers/README.md](layers/README.md), [initial review](TOOLS_REVIEW.md), `layers/tiers.json`.

## Updates: cached by default, never silent

A normal launch reuses the cached tier image with `--pull never`. Nothing upgrades in the background.

| Component | Behaviour |
| --- | --- |
| Guest images | Reused exactly; old and new versions kept side by side |
| Pi / Claude / CommandCode / yq / Ruff | Explicit versions; chatgpt restrictions don't silently re-pin |
| Python libraries, Playwright/Chromium | Locked hashes / pinned browser revision |
| apt packages and runtimes | Frozen in today's image, but NOT snapshot-pinned for future rebuilds |
| MicroVM kernel | Supplied by the Sandboxes runtime, not image apt; NOT upgraded by an image refresh |

`pisbl` is a five-step arrow-key picker: **tier -> agent/provider -> session -> instruction profile -> image**.

```sh
pisbl               # interactive
pisbl --plan        # print the exact command, start nothing
```

Its final step offers the pinned cache, any verified cached OS refresh, or **build a new apt refresh**. The update path:

- shows a plan first and requires explicit confirmation;
- builds a NEW image with `apt-get update`, conservative `upgrade`, `autoremove` and `clean`; **no** `full-upgrade`, `--purge` or `sudo`;
- tests versions and (full) browser plus private Docker in a disposable guest;
- refuses the result if a pinned agent version changed;
- keeps every previous image and does **not** change the registry default or prune;
- leaves host packages, the Sandboxes runtime and the microVM kernel untouched.

This is an OS-package refresh, not "everything to latest": agent/browser re-pins, host/runtime upgrades and kernel updates stay deliberate separate actions. Verified builds are recorded in `.run/updates/history.json` (public metadata only) and selectable via `--image-version ID`; they get their own kits and `AGENTS.md`/`CLAUDE.md` note.

## Options / defaults

Our selectors BEFORE -- are consumed locally, not sbx experimental model features:

- --agent pi|claude; --tools raw|base|full (docs/ocr alias full).
- Pi: --provider commandcode|openrouter|chatgpt; --model provider/model; --thinking level.
- Claude: --model native-alias-or-ID; --effort low|medium|high|xhigh|max. Pi flags are rejected, not translated.
- --cpus/--memory override shared resources. Native agent args go AFTER -- and can override model/effort/thinking defaults.

```sh
pisb --cpus 4 --memory 8g
pisb --agent claude -- --permission-mode plan
pisb --help
```

`defaults.json` retains NINE non-secret fields: provider (CC), model (OR DeepSeek), commandcode_model, chatgpt_model (openai-codex/gpt-6.1-sol), claude_model (sonnet), claude_effort (low), thinking (off for Pi), cpus (10), memory (24g). Re-read each invocation; no image rebuild/shell reload. Tier default is base except raw shortcut.

Thinking is model-specific; GPT-6.1 Sol/Claude Sonnet5.5 can't fully turn it off. Native effort is separate. CPU0 delegates auto-sizing, memory m/g binary units, minimum512m. Host10cores/64GiB; concurrent guests contend for resources. Never add credentials/unknown fields.

Native default bypassPermissions matches isolated Docker usage but does NOT protect shared project files from destructive edits. --permission-mode plan/manual can override. Bare/auth-policy/debug/background/cloud/login/install overrides are blocked in the native subscription profile; --settings is launcher-managed for auth, normal project instructions/settings still load. No sbx upgrade or experimental feature change.

## Authentication / workspace security

Already configured; **no per-guest login or key entry**:

- GOAT/OR real keys host-proxied, guest placeholders. GOAT doesn't require a separate Provider billing plan.
- Legacy Codex inside Pi: host-only real bearer/account headers, dummy-only guest OAuth facade. [CODEX_ACCOUNT.md](CODEX_ACCOUNT.md).
- Native Claude: user privately generated official one-year setup-token, host secret manager only; exact public placeholder/mode guard before CLI/model. [CLAUDE_CODE.md](CLAUDE_CODE.md). Manual renewal; no Remote Control establishment/claude.ai connector fetch, local MCP works.

No host ~/.pi/~/.claude/.claude-docker-config/keychains/SSH/SDK/bootstrap-code/Docker-socket mount, real token/account value in image/project/flags/chat, guest /login or automatic API-key fallback. Global custom credentials protect values, not per-agent spending. Modern openai grant differs from legacy and is deferred, not a fallback.

Only one intended project shared read-write at its ORIGINAL absolute path (not /workspace). HOME/root, extra host mounts/workspaces, overlapping host auth/tool/temp storage and known symlink targets rejected. Skills/SSH forwarding off; accepted allow-all TCP policy unchanged/independent. Only guest-private Docker engine; nested project container bind/write/agent UID verified.

## Instructions and disposable state

Renderer appends environment files only: `common` + `tools-raw` + optional `tools-base` + optional `tools-full`. Raw has no knowledge of higher tiers; base does not mention full. Pi receives `AGENTS.md`; native Claude receives `CLAUDE.md`; **the text is identical**. Current custom content is 444 words (raw), 650 (base), 1,002 (full) — about 627/913/1,438 rough tokens (chars/4). Tools are listed one per line with a short description. Provider names, billing, agent-specific wording, semantic search and detailed reference files are no longer in the prompt. See [INSTRUCTIONS.md](INSTRUCTIONS.md). Instructions are generated per launch in the guest workspace parent; project instructions are not overwritten and no image rebuild is needed.

Fresh UUID, local attached --rm, cached --pull never. Project edits/host secrets/templates persist; guest config/cache/packages/Docker data don't.

**Sessions persist across guests:** each project gets `.pisb/sessions/pi` and `.pisb/sessions/claude`; `.pisb/.gitignore` excludes them. Resume with the agent's normal command:

```sh
pisb -- --continue          # Pi
pisb -- --resume            # Pi picker
pisb --agent claude -- -c   # Claude
pisb --agent claude -- -r   # Claude picker
```

This is project-local, not a host agent-config mount; removing the guest does not remove sessions, but deleting the project does. Use `--sessions off` for an ephemeral run. Session transcripts can contain sensitive prompts/tool output; they are not committed by default, but treat them as private. Crash/SIGKILL cleanup and elapsed token expiry boundaries aren't fully tested; inspect sbx ls, never bulk-prune.

Session management:

```sh
pisb sessions list
pisb sessions list --agent pi
pisb sessions rm <session-id>
pisb sessions rm <session-id> --agent claude --yes
```

`pisbl` can resume the latest session or open the session list. Use `--session resume` / `--session off` for noninteractive plans.

Instruction profiles append a selected `AGENTS.md` after the environment files. Example profiles `coding` and `review` are included; add your own under `profiles/<name>/AGENTS.md` (or `~/.config/pisb/profiles` after installation).

## Verified / next

122 unit tests, all six kit validations, real Pi+Claude replies/context on ALL tiers, OR/Codex regressions, fake-file document/PDF/OCR/diagram/media operations in FULL (Docker AND sbx), BASE private Docker/nested project writes, plus new BASE/FULL tool checks including Mermaid and typst. All owned guests10CPU/24GiB and automatically removed. No real credential read/logged by assistant. Live scripts deliberately spend real usage; unit/format tests don't authenticate.

Optional instruction profiles now work in `pisbl` or via `pisb --profile NAME`; folders live in `profiles/<name>/AGENTS.md`. Session management is available with `pisb sessions list` and `pisb sessions rm ID --yes`. Source only ~/.config/zsh/55-pisb.zsh if needed; full zshrc reload has an unrelated old pidcv collision (untouched). No semantic-search integration. [NOTES.md](NOTES.md) tracks phases. Future optional additions: exact Office rendering/LibreOffice, additional browser integrations/TeX/speech ecosystems, true slim raw, offline startup, snapshot-pinned apt rebuilds and deliberate agent/runtime upgrades. Ask before host installations, dotfile edits, deletion/global policy changes.

## License

The project code is MIT licensed. Bundled third-party tools, agent binaries, and images keep their own licenses; review them before redistribution. See [LICENSE](LICENSE).

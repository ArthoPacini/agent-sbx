# pi-tools — basic tools, fresh guest on every launch

This recipe/image remains a verified parent/rollback layer. The `pisb-tools` COMPATIBILITY shortcut now selects OpenRouter on the SAME common Pi/CommandCode/tools runtime used by bare pisb and pisb-commandcode; providers are no longer separate images in the active launcher. Each invocation prepares current guidance, generates a UUID and uses --rm. Native Claude is now verified on the same shared Pi+Claude image; raw/base/full tool tiers are now built; docs/ocr alias FULL. See ../../layers/README.md.

```zsh
source ~/.config/zsh/55-pisb.zsh
cd /path/to/project
pisb-tools
```

Default model/resources are in `~/Code/agent-docker-sandbox/defaults.json`: OpenRouter / DeepSeek V4 Flash, thinking off, 10 CPUs and 24 GiB. Change that file or override resources before `--` and Pi flags after it:

```zsh
pisb-tools --cpus 4 --memory 8g -- --thinking low
```

Do not pass a fixed sandbox name or detached mode; these launchers intentionally do not reuse persistent guests. The old persistent `pisb-tools-check` guest was removed after separate explicit user approval and an exact-ID check; no template images were deleted.

## Image and tools

Verified commands: git, tree, bash, curl, wget, sqlite3, rg, fd/fdfind, jq, less, nano, vim, unzip, Python 3, uv, Node.js/npm, Pi, Docker and Compose. Python venv creation passed. Pi is 1.4.0; Docker 29.9.2; Compose 5.6.1.

Ubuntu vim-tiny provides vim.tiny/vi, not vim; the Dockerfile now supplies the conditional vim symlink. A CLEAN guest created from corrected image `c96a7521d53c` passed all smoke checks without guest repair.

No Pandoc, spreadsheet converters, Docling, OCR, semantic search, custom Pi extensions or system-Python pip wrapper is added. Images stay cached and are NOT rebuilt per run. Guest-only package installs and nested Docker data disappear on exit; shared project files survive.

Files:

```text
agents/common.md                    Shared sandbox guidance
flavors/pi-tools/AGENTS.md          Flavour guidance
flavors/pi-tools/Dockerfile         Basic tools image recipe
flavors/pi-tools/spec.template.json V2 kit, OpenRouter, npm proxy setup
bin/pisb-prepare-kit                Instruction/descriptor renderer
bin/pisb-run                        Defaults, resources and disposable lifecycle
.run/kits/pi-tools/spec.yaml        Generated kit; do not edit directly
.run/images/pi-tools-build.json     Exact build IDs and limitations
.run/images/pi-tools.tar            Exported image, about 742 MiB
checks/pi-tools-project/            Owned smoke-test fixtures
```

## Instructions: automatic freshness, no in-place syncing

Each launch joins [common guidance](../../agents/common.md) and [flavour guidance](AGENTS.md) into `agentInstructions.content`. Docker creates the complete environment profile (including its own guidance) in the workspace's parent INSIDE the guest, outside the shared mount. Pi discovers it before the project's own AGENTS.md.

Actual Pi loader tests verified this ordering and the project file's unchanged fingerprint. Explicit copy/reload was also proven without an image rebuild, but that machinery is unnecessary for the current always-fresh lifecycle: editing Markdown and launching again generates a fresh guest/profile automatically.

The kit declares no extra host mounts, workspace file injection or persistent volumes. Its old hardcoded 2-CPU/4-GiB resources were removed so `defaults.json` plus explicit launcher overrides are the single resource source. Raw `sbx run` bypasses the helper/defaults/disposable safeguards; use `pisb-tools` for the supported workflow.

## Credentials and isolation

The kit declares ONLY proxy-managed OpenRouter credentials for `openrouter.ai`, under `OPENROUTER_API_KEY`. Real keys stay on the host. Placeholder-only environment, a user-confirmed interactive DeepSeek response, and an automated default-model response were verified. Never run `/login` or enter a real key in the guest/configuration/chat.

The guest is UID 1000 agent with sudo, has its own Docker engine, and shares only the chosen project. Shared host skills and SSH-agent forwarding remain disabled. Global allow-all TCP was not changed. The kit's three allow entries (`openrouter.ai:443`, `pi.dev:443`, `registry.npmjs.org:443`) are not a complete future restrictive-policy apt/pip/Docker allowlist.

## Checks

```sh
python3 -m unittest discover -s checks -p 'test_*.py' -v
python3 bin/pisb-prepare-kit pi-tools
sbx kit validate "$PWD/.run/kits/pi-tools" --offline
```

109 current unit tests pass. Two real disposable launches were observed at 10 CPUs / 24,576 MiB, with distinct IDs and successful cleanup; no model API calls were needed. Existing guests/project files were preserved. Report: `.run/checks/disposable-live.json`.

For the lower-level image build/import commands and historical test details, see [NOTES.md](../../NOTES.md). The tested build used an exact ARM64 base digest; Dockerfile defaults/local tags remain mutable, and apt sources are not snapshot-pinned. No images or pre-existing guests were deleted for this lifecycle change.

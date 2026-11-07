# agent-sbx

Disposable Docker Sandboxes for coding agents. One project is shared with the guest. Credentials stay on the host. Guest packages, containers, and settings disappear when the agent exits.

## What you get

| Tier | Command | Image | Use |
| --- | --- | --- | --- |
| RAW | `pisbr` | `agent-sbx-raw:agents-v1` | Agents, private Docker, baseline tools |
| BASE | `pisb` | `agent-sbx-base:tools-v2` | Raw plus small coding utilities |
| FULL | `pisbf` | `agent-sbx-full:browser-v3` | Base plus documents, OCR, media, browser |

Both agents work on every tier:

- Pi with CommandCode, OpenRouter, or the existing OpenAI Codex legacy login
- Native Claude Code with a Claude subscription

The same image is shared by both agents. Pi and Claude receive identical environment instructions; only `AGENTS.md` versus `CLAUDE.md` differs.

## Requirements

- macOS 14+ on Apple Silicon
- [Docker Sandboxes](https://docs.docker.com/ai/sandboxes/) (`sbx`), signed in
- Docker Desktop or Docker Engine for local image builds
- Python 3.10+
- `~/.local/bin` on `PATH`

Ubuntu/amd64 is not currently supported by this build lock.

## Install

```sh
git clone <repository-url> ~/agent-sbx
cd ~/agent-sbx

./install.sh --dry-run
./install.sh
```

This installs code and command shims under `~/.local/bin`. It does not install packages, pull images, authenticate providers, or edit shell files.

Build the images once:

```sh
pisb-build --dry-run --target all
pisb-build --target all --yes
```

This is network-heavy and downloads several GB. Existing cached images are skipped. `--target base`, `full`, or `browser` builds one layer only. RAW, BASE, FULL, and BROWSER build paths were tested from the pinned public sources.

If `~/.local/bin` is not on `PATH`, add it to your shell profile:

```sh
export PATH="$HOME/.local/bin:$PATH"
```

Then authenticate the providers you use. Credentials stay in the host secret store; no real key enters a guest.

```sh
pisb auth            # interactive provider status and setup
pisb auth status     # configured or missing
```

| Provider | Host setup |
| --- | --- |
| CommandCode GOAT | `sbx secret set-custom --host api.commandcode.ai --env COMMAND_CODE_API_KEY` |
| OpenRouter | `sbx secret set openrouter` |
| OpenAI Codex legacy subscription | `bin/pisb-register-codex` |
| Claude subscription | `bin/pisb-claude-setup` |

Run provider setup only on the host, in your own terminal. Read [AUTH.md](AUTH.md) for details. Never run `/login` inside a sandbox.

## Use

From a project directory:

```sh
pisb                    # BASE, Pi + CommandCode
pisbr                   # RAW
pisbf                   # FULL, with browser and document tools
pisb --provider openrouter
pisb --provider codex
pisb --agent claude
pisbl                   # interactive picker
```

Common options before `--`:

```sh
pisb --cpus 4 --memory 8g
pisb --tools full
pisb --profile coding
pisb --sessions off
```

Native agent arguments go after `--`:

```sh
pisb -- --continue
pisb --agent claude -- -c
```

Each launch gets a fresh UUID name and is removed on exit. The project is mounted at its original path. Only project files and saved sessions persist.

## Optional Paseo interface (experimental)

Paseo runs **inside the guest**, with relay off and a password-protected port bound
only to your Mac's `127.0.0.1`:

```sh
pisb-build --target paseo --tier base --dry-run
pisb-build --target paseo --tier base --yes
pisbl                         # choose Interface → Paseo
# or: pisb --interface paseo
```

Selecting Paseo opens terminal questions for the host port, browser UI, and
project `.pi` trust, then an official hidden guest password prompt. Normal
terminal mode remains the default. No host npm install is required.

**Pi only initially.** Docker UI/auth/RPC proofs and actual sbx import, loopback
publishing, authenticated host access, and Ctrl-C cleanup pass. The launcher checks
sbx's separate image cache before setup prompts. Real model calls through Paseo
are not yet tested; upstream npm dependency advisories remain. See [PASEO.md](PASEO.md) for the tested scope,
explicit CLI options, lifecycle/session limits, and security details.

## Sessions

Sessions are stored in the project:

```text
<project>/.pisb/sessions/pi/
<project>/.pisb/sessions/claude/
```

They survive guest removal. `.pisb/.gitignore` prevents Git from adding them.

```sh
pisb -- --continue              # Pi: continue latest
pisb -- --resume                # Pi: picker
pisb --agent claude -- -c       # Claude: continue latest
pisb --agent claude -- -r       # Claude: picker

pisb sessions list
pisb sessions rm <id> --yes
```

`pisbl` selects tier, agent/provider, interface, session, instruction profile, and image. Terminal mode offers new, resume-last, and manage-sessions; Paseo starts a new server and can save Pi transcripts, but not its UI history. Session transcripts may contain sensitive prompts and tool output. Treat them as private.

## Instruction profiles

Profiles add workflow or style instructions after the environment text:

```sh
pisb --profile coding
pisb --profile review
```

Add your own at:

```text
profiles/<name>/AGENTS.md
```

After installation, personal profiles live in `~/.config/pisb/profiles/`. Shipped examples are `coding` and `review`.

## Uninstall

Light removal, keeping settings, sessions, images and credentials:

```sh
pisb-install --uninstall
```

Full application purge:

```sh
pisb-install --purge --dry-run
pisb-install --purge --yes
```

Optional exact-scope cleanup:

```sh
pisb-install --purge --purge-secrets --yes   # generated pisb provider secrets only
pisb-install --purge --purge-images --yes    # configured image tags only
```

Purge preserves the source checkout, project `.pisb` sessions, unlisted secrets/images and standalone sandboxes. It never runs `sbx secret rm --all`, Docker prune, or bulk sandbox removal. See [UNINSTALL.md](UNINSTALL.md) for manual steps and Stow/shell removal.

## Where things live

| Data | Location |
| --- | --- |
| Source/recipes | clone directory |
| Installed code | `~/.local/share/pisb/versions/` |
| Settings | `~/.config/pisb/defaults.json` |
| Personal profiles | `~/.config/pisb/profiles/` |
| Public auth metadata and image history | `~/.local/state/pisb/` |
| Build cache and kits | `~/.cache/pisb/` |
| Project sessions | `<project>/.pisb/sessions/` |
| Real credentials | `sbx` host secret store; never in this repo |

## Limits

- Images are cached. Guests do not auto-update. `pisbl` can build an explicit OS refresh.
- No host `~/.pi`/`~/.claude` mount, guest `/login`, Docker socket, or SSH config mount.
- No LibreOffice, Office-to-PDF rendering, spreadsheet recalculation, TeX, cloud CLIs, or large speech models.
- FULL browser uses headless Chromium/Playwright and Mermaid. TLS verification stays on.
- Project-local sessions are the current design; host-mounted XDG sessions would need a v3 kit migration.
- Extra workspaces and host mounts are rejected. Only one project is shared.

## More documentation

- [AUTH.md](AUTH.md) — provider login, credential checks, removal
- [PASEO.md](PASEO.md) — optional direct-local Paseo interface and tested limits
- [UNINSTALL.md](UNINSTALL.md) — removal and manual cleanup
- [INSTRUCTIONS.md](INSTRUCTIONS.md) — prompt files, sizes, profiles
- [layers/README.md](layers/README.md) — image recipes, tools, locks, tests
- [PRODUCT.md](PRODUCT.md) — packaging, XDG layout, installer/build design
- [COMMANDCODE.md](COMMANDCODE.md) — GOAT setup and transport
- [CODEX_ACCOUNT.md](CODEX_ACCOUNT.md) — legacy OpenAI Codex login
- [CLAUDE_CODE.md](CLAUDE_CODE.md) — native Claude subscription setup and limits
- [ARCHITECTURE.md](ARCHITECTURE.md) — design decisions and boundaries

## License

Project code is MIT licensed. Third-party tools, agent binaries, and images keep their own licenses. See [LICENSE](LICENSE).

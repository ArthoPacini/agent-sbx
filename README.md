# agent-sbx

Two explicit runtimes live in this repository:

| Command | Runtime | Credentials |
| --- | --- | --- |
| `pisb` / `pisbl` | Docker Sandboxes | host proxy; no host agent config mounts |
| `pidc` / `pidcl` | ordinary Docker containers | selected host `.pi` or `.claude` profile shared RW |

## Plain Docker: pidc

BASE (Debian slim, Pi + Claude) is default; LIGHT is Alpine/Pi-only; FULL adds
coding checks, documents/data/PDF/OCR/media/diagrams and Chromium. No Docker
access inside the container and no sbx proxy. BASE/FULL can optionally start the
bundled Paseo browser interface; LIGHT stays Pi terminal-only. A separate container-specific
instruction chain is appended without rewriting host instructions. This is a
**trusted-project mode**: real profile credentials/settings are accessible to the
agent, unlike sbx placeholders.

```sh
# From this checkout, without changing your existing alias:
python3 bin/pidc-build --image all --yes
python3 bin/pidcl /path/to/project
python3 bin/pidc /path/to/project --dry-run
```

The installer now ships `pidc`, `pidcl`, and `pidc-build`. Your old `pidc` alias
still shadows the new command until its separate activation diff is approved.
See [DOCKER.md](DOCKER.md) for mounts, authentication portability, Linux cache
isolation, image pins, tests and activation. The sections below describe **sbx**.

## Docker Sandboxes: pisb

Disposable Docker Sandboxes for coding agents. One project is shared with the guest. Credentials stay on the host. Guest packages, containers, and settings disappear when the agent exits.

## What you get

| Tier | Command | Image | Use |
| --- | --- | --- | --- |
| RAW | `pisbr` | `agent-sbx-raw:agents-v4` | Agents, private Docker, baseline tools |
| BASE | `pisb` | `agent-sbx-base:tools-v6` | Raw plus small coding utilities |
| BASE-RUST | `pisb --tools base-rust` | `agent-sbx-base:rust-v1` | BASE plus the Rust/LLVM development toolchain |
| FULL | `pisbf` | `agent-sbx-full:browser-v8` | Base plus documents, OCR, media, browser |
| FULL-RUST | `pisb --tools full-rust` | `agent-sbx-full:rust-v1` | FULL plus the Rust/LLVM development toolchain |
| LIGHT | `pisb --tools light` | `agent-sbx-light:alpine-v1` | Alpine; Pi terminal only, **no Docker/Paseo/Claude** |

Both harnesses work on every tier except LIGHT (LIGHT is Pi-only):

- Pi — providers (CommandCode, OpenRouter, direct DeepSeek API, legacy OpenAI
  Codex login) are configured inside Pi and are not separate launcher choices
- Native Claude Code with a Claude subscription

RAW/BASE/FULL (and their BASE-RUST/FULL-RUST variants) share each tier image between agents/interfaces, with Paseo installed but only started when selected. LIGHT is a smaller, separate terminal-only Alpine preset. Pi and Claude receive identical environment instructions; only `AGENTS.md` versus `CLAUDE.md` differs.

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

The first build is network-heavy and downloads several GB. Existing Docker builds are skipped, but missing sbx images are still imported. `--target raw`, `base`, `full`, `base-rust` or `full-rust` selects a complete tier; `browser` aliases FULL. RAW/BASE/FULL include pinned Paseo; LIGHT does not. No host npm install is needed. See [IMAGES.md](IMAGES.md) for cache recovery and build-only/import-only options.

If `~/.local/bin` is not on `PATH`, add it to your shell profile:

```sh
export PATH="$HOME/.local/bin:$PATH"
```

Then authenticate the providers you use. Credentials stay in the host secret store; no real key enters a guest.

```sh
pisb auth            # interactive provider status and setup
pisb auth status     # configured or missing
```

### Pi plugins

CommandCode is bundled and enabled by default in every tier. `pisbl` has a
**Pi packages / add-ons** step for the Pi harness: continue with the saved list,
toggle saved packages, or type a short name such as `pi-knowledge` (saved as
`npm:pi-knowledge`). Enabled packages are installed by Pi when the disposable
guest starts. The host list is public settings only (`addons.json` in a source
checkout, `~/.config/pisb/addons.json` when installed).

You can still manage one project with Pi's own commands:

```sh
pi install --local --approve npm:@scope/pi-package@1.2.3
pi remove --local --approve npm:@scope/pi-package
```

See [PLUGINS.md](PLUGINS.md).

| Provider | Host setup |
| --- | --- |
| CommandCode GOAT | `sbx secret set-custom --host api.commandcode.ai --env COMMAND_CODE_API_KEY` |
| OpenRouter | `sbx secret set openrouter` |
| GitHub read-only token (`gh`) | `sbx secret set github` |
| DeepSeek API | `sbx secret set-custom --host api.deepseek.com --env DEEPSEEK_API_KEY` |
| OpenAI Codex legacy subscription | `bin/pisb-register-codex` |
| Claude subscription | `bin/pisb-claude-setup` |

Run provider setup only on the host, in your own terminal. Read [AUTH.md](AUTH.md) for details. Never run `/login` inside a sandbox.

### GitHub read-only access

RAW/BASE/FULL include `gh`; ordinary-Docker BASE/FULL include it too. Configure a
fine-grained token with only read permissions (Contents, Pull requests, Metadata;
optionally Issues/Checks/Actions).

- sbx: `sbx secret set github` once on the host. The proxy supplies `GH_TOKEN`
  and rejects writes server-side if the token is read-only.
- pidcl: the **GitHub access** step saves a token in
  `~/.config/pisb/github-token` with mode 0600 and mounts it read-only into the
  container; `pidc --no-github` skips it.

Agent guidance says access is read-only, never attempt comments/reviews/merges/
pushes, and fall back to `git fetch` PR refs for code when `gh` is unavailable.
LIGHT has no `gh`. See [AUTH.md](AUTH.md) and [DOCKER.md](DOCKER.md).

## Use

From a project directory:

```sh
pisb                    # BASE, Pi + CommandCode
pisbr                   # RAW
pisbf                   # FULL, with browser and document tools
pisb --provider openrouter
pisb --provider deepseek
pisb --provider codex
pisb --agent claude
pisbl                   # interactive picker
```

Common options before `--`:

```sh
pisb --cpus 4 --memory 8g
pisb --tools full
pisb --tools light          # Alpine; no private Docker or Paseo
pisb --profile coding
pisb --sessions off
```

Native agent arguments go after `--`:

```sh
pisb -- --continue
pisb --agent claude -- -c
```

Each launch gets a fresh UUID name and is removed on exit. The project is mounted at its original path. Only project files and saved sessions persist.

On the host, the launcher enables sbx's `clipboard.textCopy` setting when it is
off so Pi/Claude copy shortcuts reach the Mac clipboard. Pi also sets
`PI_CLIPBOARD_OSC52=1` as a terminal fallback. Clipboard contents are never read
or logged by the launcher.

`pisbl` also has a **Sandbox resources** step with pre-defined profiles:

| Profile | CPUs | RAM |
| --- | --- | --- |
| Compact | 4 | 8 GB |
| Balanced | 8 | 16 GB |
| Standard (default) | 10 | 24 GB |
| Large | 16 | 32 GB |

The selection is saved in `resources.json` (source checkout) or
`~/.config/pisb/resources.json` (installed) and is passed to sbx as explicit
`--cpus`/`--memory` overrides for `pisbl` launches. Direct `pisb`/`pisbr`/`pisbf`
launches keep using `defaults.json`. `pisbl --plan --resources large` previews a
noninteractive choice.

A profile that asks for more CPUs than the host provides is reduced to the host
maximum (shown as `host max` in the picker) instead of failing with sbx's
`cpus N exceeds the number of available CPUs` error. RAM is passed unchanged.
`pisb --cpus N` is clamped the same way; `--cpus 0` keeps sbx auto-sizing.

## Updated release

Image-managed pins now include Node26, npm12.2.2, Pi1.5.2, Claude2.1.325,
CommandCode0.8.4, Paseo0.15.4, uv0.13.8 and Playwright1.65.2. OS and Python locks
were refreshed; existing images and native profiles were not rewritten. See
[UPDATES.md](UPDATES.md) for compatibility, verification and plugin-cache details.
Restart into a current pinned image to use it; running agents keep their old image.

## Image cache and recovery

`pisbl` checks **live sbx inventory**. Deleted OS refreshes no longer appear as
cached merely because they exist in saved history. At most the newest cached OS
refresh is listed. A **NEW OS refresh** action is always available for
RAW/BASE/FULL, so a fresh image can be built without relying on old cache
entries; if the pinned Docker parent is missing, it is built first. With an empty
cache, step 6 shows zero available and offers pinned import/build plus the NEW
refresh path. Both interfaces use the same current tier images.

Docker and sbx have separate image stores. Direct launchers check availability
before creating sessions/guests. No silent downloads, `--pull missing`, pruning,
or automatic history deletion. See [IMAGES.md](IMAGES.md).

## Optional Paseo interface (experimental)

Paseo is already installed in the tier image. It does **not** start in terminal
mode and needs no separate overlay:

```sh
pisbl                         # choose Interface → Paseo
# or: pisb --interface paseo

pidcl                         # BASE/FULL + Pi → Interface → Paseo
# or: pidc --interface paseo
```

Selecting Paseo asks only for the host port and project `.pi` trust, then an
official hidden guest password prompt. The browser UI is always on. The daemon
runs inside the guest/container, relay off, with a password-protected host port
bound only to `127.0.0.1`. **Pi only initially**; LIGHT and native Claude do not
offer it. Real model calls through Paseo remain untested; upstream npm dependency
advisories remain. See [PASEO.md](PASEO.md) for security, exact verification
scope, and guest-only Paseo history limits.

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

`pisbl` selects tier, harness (Pi or Claude), Pi add-ons, interface, session, instruction profile, and image. Terminal mode offers new, resume-last, and manage-sessions; Paseo starts a new server and can save Pi transcripts, but not its UI history. Session transcripts may contain sensitive prompts and tool output. Treat them as private.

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
| Pi add-ons | `~/.config/pisb/addons.json` |
| pisbl resource profile | `~/.config/pisb/resources.json` |
| Personal profiles | `~/.config/pisb/profiles/` |
| Public auth metadata and image history | `~/.local/state/pisb/` |
| Build cache and kits | `~/.cache/pisb/` |
| Project sessions | `<project>/.pisb/sessions/` |
| Real credentials | `sbx` host secret store; never in this repo |

## Limits

- Images are cached. Guests do not auto-update. `pisbl` can build an explicit OS refresh.
- No host `~/.pi`/`~/.claude` mount, guest `/login`, Docker socket, or SSH config mount.
- No LibreOffice, Office-to-PDF rendering, spreadsheet recalculation, TeX, cloud CLIs, or large speech models.
- FULL browser ships headless Google Chrome Stable and Playwright Chromium/Playwright plus Mermaid; CDP extensions such as pi-browser-use need that real Chrome. TLS verification stays on.
- Project-local sessions are the current design; host-mounted XDG sessions would need a v3 kit migration.
- Extra workspaces and host mounts are rejected. Only one project is shared.

## More documentation

- [UPDATES.md](UPDATES.md) — current release, FULL/Alpine capabilities and verified updates
- [DOCKER.md](DOCKER.md) — ordinary Docker backend, installer and legacy alias migration
- [AUTH.md](AUTH.md) — sbx provider login, credential checks, removal
- [PASEO.md](PASEO.md) — bundled Paseo, optional direct-local interface, tested limits
- [IMAGES.md](IMAGES.md) — live image availability and explicit cache recovery
- [PLUGINS.md](PLUGINS.md) — bundled CommandCode, adding/removing Pi packages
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

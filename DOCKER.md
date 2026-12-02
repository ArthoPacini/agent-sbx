# pidc — ordinary Docker, deliberately not sbx

Two explicit backends live in this repository:

| Command | Runtime | Agent configuration / credentials |
| --- | --- | --- |
| `pisb`, `pisbl` | Docker Sandboxes | host-only proxy; host agent folders not mounted |
| `pidc`, `pidcl` | ordinary Docker | selected host agent profile mounted read-write |

**Use pidc only with projects/extensions you trust.** The agent can access real
credentials and change the mounted profile, not merely sbx placeholders. There is
no secret proxy/broker, no macOS Keychain forwarding, no Docker access inside the
container, and no automatic fallback to sbx. Docker Desktop's shared Linux VM is
not the same isolation model as a dedicated sbx guest.

## Build and run from this checkout

```sh
python3 bin/pidc-build --image base --dry-run
python3 bin/pidc-build --image base --yes
python3 bin/pidcl /path/to/project
# or:
python3 bin/pidc /path/to/project
```

`BASE` is always the default. FULL is available with `--image full` and in the picker. Builds are explicit, pinned public inputs are used,
and existing images are skipped. No builds, package updates, or auth setup run
silently on every direct launch. `pidcl` labels missing images **BUILD required;
downloads**; selecting one authorizes its build before launch.

After installing code with the existing `install.sh`, the installed commands are:

```sh
pidc [PATH]                   # BASE + Pi, host profile defaults
pidc --image light [PATH]
pidc --image full [PATH]       # documents/OCR/media/diagrams/browser
pidc --agent claude [PATH]
pidcl [PATH]                  # image → agent → Pi add-ons → optional instructions
pidc build --image light --yes
pidc-build --image all --yes
pidc --dry-run [PATH]          # public JSON command plan; no Docker calls/mkdir
pidcl --plan --image light [PATH]
```

Native agent arguments go after `--`:

```sh
pidc -- --continue
pidc -- --provider openrouter --model deepseek/deepseek-v4-flash
pidc --agent claude -- --permission-mode plan
pidc --no-tty -- --version
```

Provider/model/session defaults come from the mounted **native profile**, not
`pisb`'s settings or sbx secret store. Pi is now pinned at **1.5.2** through `config/runtime-lock.json`, shared with the
updated sbx release. This is an intentional image upgrade from the old Docker
0.99.1 generation; actual host profiles were not migrated/tested. Review private
profile compatibility before using different native CLI versions concurrently. There is no injected CommandCode provider override or
fabricated Codex facade here. Existing host package declarations/extensions are
used; their compatibility is not guaranteed across OS/platforms.

The underlying native CLI may ask its normal project/permission/login questions.
The launcher does not enable Claude permission bypass automatically.

## Images

| Preset | Base | Agents | Logical size (tested ARM64 build) |
| --- | --- | --- | --- |
| BASE | pinned Node26 / Debian trixie slim | Pi1.5.2, npm12.2.2, Claude2.1.325 | ~1.91 GB |
| LIGHT | pinned Node26 / Alpine (musl) | Pi1.5.2, npm12.2.2 | ~513 MB |
| FULL | BASE + document/data/OCR/media/browser tools | Pi + Claude | ~7.33 GB |

Separate Dockerfiles are in `containers/base/`, `containers/light/` and
`containers/full/`. Image tags use `agent-sbx-docker-{base,light,full}:v1-<recipe-hash>` and live only in Docker's
store. No `sbx template load` or sbx image-cache lookup is involved.

BASE includes bash, git, jq, rg/fd, curl, archives, file, Python3/venv and process
tools. LIGHT includes bash/BusyBox, git, jq, rg/fd and curl; no Python or Claude.
BASE/FULL include GitHub CLI (`gh`) with optional read-only token support; LIGHT
omits it. Plain `git` remains available, with interactive credential prompts
disabled—no GitHub login/setup is performed. A private or unavailable Git-sourced
plugin can still fail to install; the launcher does not remove or rewrite your
package declarations to hide that failure.

FULL adds document/data/PDF/OCR/media/diagram tooling, coding checks, Playwright
and Chromium; its tool stack shares the repository's updated Python/binary locks.
BASE and FULL bundle Paseo (installed but only started when selected); LIGHT omits
it. No preset includes Docker CLI/daemon, Compose, cloud SDKs or large speech
models. BASE/LIGHT do not include the FULL document/browser stack. This BASE is
not the identical toolset as sbx BASE. The old docs image remains available through `agent pi-docs`; the new
coding-only BASE default is intentional.

External Node parents are pinned by digest. Pi's top-level npm version is fixed
with lifecycle scripts disabled; npm transitives and apt/apk repositories are not
fully snapshot-locked, so these are not byte-reproducible builds. Claude's public
Linux ARM64 artifact and extracted binary are verified against the shared runtime
SHA-512/SHA-256 lock; no host executable/profile is copied into an image.
Only Apple Silicon / linux-arm64 is tested. Alpine is Pi-only; no glibc hacks
are used to force Claude into it.

## Optional Paseo interface (experimental)

`pidcl` shows an Interface step for BASE/FULL + Pi. Select **Paseo** to start the
bundled browser UI instead of the terminal CLI. The direct command is:

```sh
pidc --interface paseo [PATH]
pidc --interface paseo --paseo-port auto --paseo-web-ui on --paseo-project-trust ignore [PATH]
```

Only Pi is enabled, and no native arguments after `--` are accepted in Paseo mode.
The host browser address is `http://127.0.0.1:<port>`; the guest asks for a
temporary Paseo connection password first. The docker container publishes only
that loopback port. Paseo config, UI history and the password hash live inside the
disposable container, not on the host. The selected host `.pi` profile is still
mounted read-write, so this remains trusted-project mode.

LIGHT does not include Python/Paseo and stays terminal-only. BASE/FULL images
must be rebuilt after upgrading because the image recipe hash changes when Paseo
is added. See [PASEO.md](PASEO.md) for limits and dependency advisories.

## Pi packages / add-ons and guest Pi refresh

`pidcl` has a **Pi packages / add-ons** step for Pi agents (same saved list as
`pisbl`). Enabled add-ons are merged into the shared host profile's
`.pi/agent/settings.json` `packages` list at launch — existing declarations are
preserved; use `pidc --no-addons` to skip the merge.

At guest startup the entrypoint probes the npm registry with a short timeout.
When the registry is reachable and a strictly newer Pi release exists, it is
installed into a guest-local prefix used for that session only; offline or on
any failure the pinned image version stays in use.

## GitHub read-only access

BASE and FULL include `gh`. `pidcl` has a **GitHub access** step; the token is
saved in `~/.config/pisb/github-token` with mode 0600 and mounted read-only at
`/run/pidc/github-token`. The entrypoint reads it into `GH_TOKEN` and configures
Git to use `gh auth git-credential`; the value never appears in `docker create`
arguments or `docker inspect` environment. Use `pidc --no-github` to skip it.

Create a fine-grained token with read-only Contents/Pull requests/Metadata
(optional Issues/Checks/Actions). The agent instructions allow `gh pr view`,
`gh pr diff`, `gh pr checkout`, `gh pr checks` and similar reads, forbid writes,
and fall back to plain Git PR refs when `gh` is unavailable. LIGHT has no `gh`.
See [AUTH.md](AUTH.md).

## Exactly what is shared

The project is bound at its **original absolute path**, not `/workspace`.

- Pi: `<config-home>/.pi` → the same path inside the container.
- Claude: `<config-home>/.claude` and `.claude.json` → those same paths.
- The entire configuration home is **not mounted**. SSH, Docker config/socket,
  Keychain, and unrelated agent profiles are not shared.
- Only missing selected profile directories/files are initialized on actual
  launch, never in dry-run. Existing files are not opened, copied, or rewritten
  by the launcher. The native agent can of course change them during use.

`HOME` inside the container is set to this profile root, preserving absolute
paths within the selected profile. For a dedicated or legacy Docker Claude home:

```sh
pidc --agent claude --config-home "$HOME/.claude-docker-config" /path/to/project
```

This mounts only that home's `.claude` and `.claude.json`, not its entire contents.
Mounted roots/cache targets cannot be symlinks. Mount paths with spaces work;
colons, commas, and control characters are rejected.

Credentials must be file-based and compatible with the Linux CLI. A macOS
Keychain-only login is not made portable by mounting `.claude`. Use an existing
Docker-compatible profile or native login privately in this Docker mode as
needed. **`pisb auth` configures sbx proxies, not pidc.** The implementation never
reads or prints real profile credentials; live tests use synthetic fixtures only.

## Linux caches and persistence

Pi's `agent/bin`, `agent/npm`, and `agent/git` paths have **anonymous Linux-only
volumes with `volume-nocopy`** over the shared profile. macOS binaries/modules do
not get copied into them, and Linux files do not pollute those host paths.
Volumes are removed with the disposable container. Package declarations remain
shared, so Pi may reinstall them in each fresh container; pin package sources if
you need stable versions. Unpinned sources can resolve newer versions. Extensions
using host-only absolute paths/native dependencies need their own portability
review; there is no blanket promise every Mac plugin works on Alpine.

Native sessions, auth refresh and normal settings changes persist in the selected
profile. Pi's previous `/workspace` sessions are not automatically migrated to
its new original-path project identity. No transcript or credential migration is
performed. Files elsewhere in the container disappear when it exits.

An init process performs limited guest-only UID preparation, then drops to the
caller's non-root UID/GID. It does not recursively chown the project or profile.
Fresh Linux cache-volume roots are prepared separately. `no-new-privileges`, a
small capability set for init, and a PID limit apply. No privileged, host-network,
host-PID, extra mount, or secret-on-command-line flags are supported.

## Different instruction chain

Container facts are **not** `agents/common.md` (which describes an sbx VM).
Instead the runner renders:

```text
containers/agents/common.md
+ containers/agents/{base,light}.md
+ optional profiles/<name>/AGENTS.md
```

The generated file is copied into the new container and appended through native
Pi/Claude prompt flags. Host preferences and project AGENTS.md/CLAUDE.md still
load normally; the runtime text explicitly supersedes host environment claims.
Host and project instruction files are not overwritten. Instructions are guidance,
not a security boundary; the writable project/profile remain exposed to the agent.

## Installer and legacy alias activation

`install.sh` ships recipes, runner, picker, build script, docs and owned shims:
`pidc`, `pidcl`, `pidc-build`. It performs no image build, profile copying, auth
migration or shell edit. Collision detection, rollback and uninstall are shared
with the existing installer. Uninstall/purge never delete your native `.pi`,
`.claude`, `.claude-docker-config`, or project data. New Docker tags are not in
the existing sbx image-purge allowlist; remove exact Docker tags manually if wanted.

**Your current `pidc` alias still points at `agent pi-docs`.** New installer shims
cannot beat a shell alias. Until the activation diff is approved, use
`python3 bin/pidcl` from this checkout (or the installed shim's absolute path).
The proposed single-line change in the Stow-managed
`~/dotfiles/zsh/.config/zsh/50-agents.zsh` is:

```diff
-alias pidc='agent pi-docs'
+alias pidc='command "$HOME/.local/bin/pidc"'
```

Apply only after the real user-local installation is approved/done. No full
`.zshrc` reload is needed; update that alias in your current terminal separately.
`pidl`, `claudedc`, vault aliases, old repo/images/volumes and all existing
uncommitted work remain untouched.

## Verification

```sh
python3 -m unittest discover -s checks -p 'test_pidc.py' -v
python3 checks/pidc-live.py
python3 checks/pidc-tui-live.py
```

Fixture live checks passed BASE/LIGHT/FULL: non-root caller UID, project and profile
write-through, host-home exclusion, no Docker CLI/socket, Linux cache isolation,
Pi RPC + profile extension discovery, unchanged host instruction files and exact
owned-container removal. Claude's BASE version passed. Network was disabled;
no actual native credentials or model prompts were used. Real file-based account
entitlement and every personal plugin remain private user-side checks, not claims
made by those fixtures.

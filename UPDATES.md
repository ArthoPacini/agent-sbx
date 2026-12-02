# Runtime update release

This release adds **pidc FULL** and **pisb Alpine LIGHT**, and updates image-managed
software. It does not upgrade software on the Mac, edit native profiles, run
provider login, prune old images, or change the host Docker/sbx/kernel.

## Managed application pins

`config/runtime-lock.json` is the common release record used by both builders:

| Component | Updated pin |
| --- | --- |
| Node | 26.13.1, digest-pinned Debian/Alpine parents |
| npm | 12.2.2 |
| Pi | 1.5.2 |
| Claude Code | 2.1.325 |
| CommandCode (sbx bundle) | 0.8.4 |
| Paseo (standard sbx tiers) | 0.15.4 |
| GitHub CLI (sbx RAW/BASE/FULL, pidc BASE/FULL) | 2.105.0 |
| uv | 0.13.8 |
| Python Playwright | 1.65.2 |
| Chromium | 159.0.8154.6, revision 1255 |
| yq | 4.54.3 |
| Ruff | 0.17.5 |
| ast-grep | 0.51.2 |

Actionlint1.7.12, Hadolint2.15.1, Typst0.15.1, Mermaid12.2.0 and htmlq0.4.0 were
checked against their published releases and were already current. Document/data
Python locks were re-resolved with hashes for a common Python3.13+ baseline.
Several explicit library pins were already current (python-docx1.2.0,
openpyxl3.1.5, python-pptx1.0.2, WeasyPrint70, DuckDB2.0, MarkItDown0.1.9).
Newly resolved packages include pypdf7.1, Pillow13, pandas3.1.1 and matplotlib3.11.2.

Configured apt/apk repository updates are applied while building new images.
These are latest-compatible managed locks and distro updates, not an assertion
that every transitive dependency in every upstream SDK is vulnerability-free or
that mutable package repositories make builds byte-reproducible. No uncontrolled
`npm audit fix` or automatic private-profile plugin update was run.

The updated combined sbx Pi/npm/Paseo tree still reports **31 affected npm
entries: 5 high, 23 moderate, 3 low, 0 critical** (including propagated findings).
Updating top-level applications does not repair every upstream pin. Those
advisories remain documented; no unreviewed override/downgrade was applied.
The report is `.run/checks/runtime-release-audit.json`, not a claim about the
separate small plugin dependency trees that print `found 0 vulnerabilities`.

CommandCode0.8.x is **Provider API only**; the old internal generate fallback was
retired upstream. GOAT/Pro/Max still require the appropriate API entitlement.
Credentials and account grants are not changed by an image upgrade. Real paid
inference is not part of these image checks.

## pidc presets

```sh
python3 bin/pidcl /path/to/project       # LIGHT, BASE or FULL
python3 bin/pidc --image full /path/to/project
python3 bin/pidc-build --image all --yes
```

BASE remains default. LIGHT is Alpine/Pi-only. FULL inherits BASE's Pi/Claude and
adds the coding checks, document/data/PDF/OCR/media/diagram stack plus Chromium.
FULL is Debian-based: it is not a giant Alpine compatibility experiment.
None of these ordinary-Docker images include a Docker CLI/daemon/socket or sbx
credential proxy. BASE/FULL include Paseo and GitHub CLI (`gh`); LIGHT omits both.

The current Pi1.5.2 is intentionally newer than the old Docker/host generation
0.99.1. Only synthetic API-key/profile fixtures were used to test migration and
extension discovery. **Native profiles are shared RW:** using a new CLI can save
new settings/auth state. Review your private profile compatibility and keep your
own backups before relying on old and new native CLIs concurrently. The builder
and installer do not inspect, back up, or rewrite actual native credentials.

## pisb presets

| Preset | Current tag | Main capabilities |
| --- | --- | --- |
| LIGHT | `agent-sbx-light:alpine-v1` | Alpine, Pi terminal only; **no Docker/Paseo/Claude** |
| RAW | `agent-sbx-raw:agents-v4` | shared agents + private Docker + optional Paseo |
| BASE | `agent-sbx-base:tools-v6` | RAW + coding utilities, default |
| FULL | `agent-sbx-full:browser-v7` | BASE + documents/OCR/media/browser |

```sh
python3 bin/pisbl /path/to/project
pisb --tools light
python3 bin/pisb-build --target all --yes
```

Alpine boots and runs Pi correctly in sbx, with strict public HTTPS, user1000,
workspace write-through and host-managed credential architecture. A Docker-daemon
candidate failed sbx's nested-engine startup, so it is **not** what ships as
LIGHT. The final LIGHT image has no Docker client/daemon and uses its own truthful
instructions. Use RAW/BASE/FULL for nested Docker, Claude or Paseo. APT OS-refresh
choices are not offered for Alpine. Its release is updated via its pinned recipe.

`pisb-build-light --verify --yes` explicitly rebuilds/imports the light image and
checks one disposable guest; it never mounts host agent folders or performs
model inference. This helper is also included in the code installer.

Choose the **current pinned image** to use the new application release. Saved
OS refreshes retain their original application versions and are not silently
retagged/rebuilt. New apt refreshes inherit the current pinned applications.
`--build-only` still prepares Docker images without altering sbx's cache;
normal builds/imports check exact cache tags and keep `--pull never` for launches.

## Tag bump for the GitHub CLI release

Adding a binary to a recipe changes the image, so the pinned tags changed with
it: RAW `agents-v3` -> `agents-v4`, BASE `tools-v4` -> `tools-v5`, FULL
`browser-v5` -> `browser-v6`. The old tags keep whatever they were built with
and are not deleted or rewritten. Reusing an old tag would have kept the
pre-`gh` image (and its cached sbx copy) forever, because tags are the cache key.

After pulling this release, the picker offers the new pinned tag as
"NOT cached; import from Docker" or "build + import"; nothing is rebuilt
silently. The preserved foundation images are reused: the build re-runs the
shared runtime layer (npm dependencies plus the pinned Claude/`gh` binaries) and,
for BASE/FULL, the cumulative tool layers above it. Building once per tier is
enough:

```sh
python3 bin/pisb-build --target all --yes
```

If an apt refresh reported `Credential-free version check failed`, that image was
an older pinned build whose tag no longer matched the recipe (it had no `gh`).
No image was deleted. Rebuild the pinned tier as above, then refresh again.
`layers/recipe-lock.json` plus `checks/test_tiers.py` now reject reusing a tag for
changed recipe content, so this cannot ship unnoticed again; `pisb-build` and the
apt-refresh updater refuse such a tag before doing any work. A failed version
probe now names the missing command instead of only saying it failed.

## Tag bump for the Rust/PostgreSQL toolchain

BASE now bakes in the native build tools needed by Rust/PostgreSQL projects:
Rust stable 1.99.1, nightly-2026-11-01, clippy/rustfmt, wasm-pack, the Diesel
CLI with PostgreSQL support, protoc/libprotobuf-dev, libpq-dev and libssl-dev.
The Rust loader and wasm-pack are hash-pinned in `layers/rust-lock.json`;
rustup verifies the toolchain artifacts against the official channel checksums.
FULL inherits the same tools.

Because this changes the BASE recipe, the pinned tags moved: BASE `tools-v5` ->
`tools-v6`, FULL `browser-v6` -> `browser-v7`, and the affected foundations moved
to BASE `utilities-v4`, FULL `documents-v4` and browser `browser-core-v5`. RAW
and LIGHT are unchanged. Old runtime and foundation tags remain in Docker and
are not retagged or deleted. The new foundation tags force `pisb-build` to
re-run the cumulative tool layers instead of silently reusing the old images.
Choose the current pinned image after rebuilding/importing; existing cached
refreshes keep their original contents.

```sh
python3 bin/pisb-build --target base --yes   # default tier only
python3 bin/pisb-build --target all --yes    # BASE + FULL; LIGHT unchanged
```


## Guest-side Pi refresh (best effort)

Images keep the pinned Pi from `config/runtime-lock.json`. At guest startup —
plain-Docker (pidc/pidcl) `entrypoint.sh` and the sbx (pisbl) kit entrypoint and
Paseo wrapper — a shared guest script (`guest/pi-self-update.sh`) probes the npm
registry with a short timeout. Only when the registry is reachable and a
strictly newer release exists does it install that release into a guest-local
prefix (`~/.local/share/pisb/pi-latest`) used for the session. Offline, blocked
by policy, or on any failure the pinned image version is used unchanged and the
prefix is removed. Nothing is written into the image or the host profile.

## Why the startup installs/clones remain

The log's `added ... packages` and `Cloning ... ponytail` are Pi restoring sources
from your mounted native profile into fresh Linux cache volumes. They are not
a GitHub CLI installation or an image OS update. This release updates npm itself
and disables its update notifier, but does not delete/rewrite your plugin list.
Pinned plugin versions remain as declared; unpinned ones may resolve newer
versions through native Pi behavior. Private/unavailable Git sources fail without
interactive credential prompts. There is no GitHub login/setup or SSH forwarding.

## Verification

Safe reports under `.run/checks/` record versions and synthetic fixture results:

- pidc BASE/LIGHT/FULL: native profile/project write-through, non-root UID,
  cache isolation, Pi RPC + profile extension, no Docker, exact owned cleanup;
  BASE/FULL add gh read-only token mounting and optional Paseo.
- Both FULL images: Office creation/extraction, PDF/OCR/data/media fixtures and
  local Chromium/diagram/browser checks.
- Standard sbx tiers: updated app versions, shared layers, no automatic Paseo
  server. Real BASE/FULL sbx checks passed private Docker; FULL passed strict HTTPS
  browsing. Real BASE Paseo passed host port/auth/UI and Ctrl-C automatic removal.
- Final sbx Alpine LIGHT: real sandbox boot, software versions, user1000, project
  write-through, strict public HTTPS, and actual production Pi CLI launch.

All model prompts and actual native credentials were excluded. Existing user
containers/sandboxes and old image tags were not removed. Existing running agents
are not upgraded in place: exit normally and start a new container/guest.

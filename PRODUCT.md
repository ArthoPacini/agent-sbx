# Productization proposal — source + installer, not a home-directory dump

Status: implemented: user-local code installer/XDG split, session management, instruction profile picker, expanded BASE/FULL tools, clean-checkout image build script, and MIT license. The source tree is a local Git repository (`main`) with generated caches excluded; there is no remote/push. No active HOME migration, RC edit, public image publication, credential access or model call was performed. Current working setup stays intact.

Implemented in this phase:

- `install.sh` + `bin/pisb-install`: versioned snapshot under data/versions, atomic current pointer, owned shims in ~/.local/bin, SHA-256 source manifests, idempotent reinstall, collision refusal, rollback and shim-only uninstall preserving config/state/cache/versions.
- `lib/pisb_paths.py`: source checkouts stay legacy-compatible; installed snapshots use XDG config/data/state/cache. Personal defaults/profiles are never overwritten.
- `--adopt-existing`: allowlisted public defaults + public placeholder IDs/readiness/history only; refuses symlink escapes, never reads native auth, unknown files or image tarballs.
- `bin/pisb-doctor` and `pisbl doctor`: offline path/prerequisite/support metadata. No real credentials inspected or login commands run.
- `pisb auth` / `pisbl auth`: provider status/setup TUI. It reads only `sbx secret ls --quiet` names and runs host-only setup commands; it never reads or displays secret values.
- Paseo0.15.3 is bundled in every current RAW/BASE/FULL runtime through a shared linked dependency layer; terminal/Paseo use the same tier image. Only selecting experimental `--interface paseo` starts the guest daemon/loopback port and private password setup. [PASEO.md](PASEO.md) distinguishes current Docker proofs from earlier sbx proofs and lists dependency/session limits.
- `lib/pisb_image_cache.py`: live sbx inventory, separate Docker availability, dynamic step-6 choices, explicit import/build recovery, launch preflight for both interfaces, and post-import verification. Saved update history never proves current availability. Builders restore missing sbx tags even when Docker builds are skipped; `--build-only` preserves an intentionally empty cache. See [IMAGES.md](IMAGES.md).
- `--purge` removes installer code/config/state/cache and owned shims; `--purge-secrets`/`--purge-images` are separate exact-name/tag opt-ins. Purge preserves source, project sessions, unlisted secrets/images and standalone sandboxes.
- Persistent sessions are project-local `.pisb/sessions/{pi,claude}`, self-ignored via `.pisb/.gitignore`. Real cross-guest resume passed for Pi and Claude without mounting host agent config. Host `sbx --mount` was rejected by v2 kits (`host-mount@1` requires v3), so project-local is the safe current design; a v3 migration can add XDG host mounts later.
- `.gitignore`: excludes .run, caches, personal defaults, NOTES and generated check outputs.
- Real subprocess install under a disposable HOME/XDG root: arbitrary paths with spaces, installed `pisb --help`, `pisbl --plan`, doctor and uninstall preservation passed.

Instruction prompts are environment-only and append-only (raw444/base650/full1002 words); Pi and Claude receive identical text. Sessions are project-local with list/remove commands and TUI resume. Profiles and local image provisioning are implemented. Still NOT done: a Git remote/push, active HOME migration/Stow removal, public OCI image publication, broker dependency vendoring, Linux/amd64 validation and v3 host-mount sessions.

## Current locations / blockers

| Item | Current location |
| --- | --- |
| Source, recipes, lean instruction fragments | ~/Code/agent-docker-sandbox |
| All generated kits/downloads/tars/logs/history/public auth readiness | repo .run (about 9 GB) |
| User model/resource settings | repo defaults.json |
| Instruction profiles | repo profiles/<name>/AGENTS.md; picker implemented |
| Current shell shortcuts | Stow-managed ~/dotfiles/zsh/.config/zsh/55-pisb.zsh, symlink under ~/.config/zsh |
| Real provider secrets | sbx OS secret store; NOT in repo/.run |
| Host Pi OAuth | managed privately by host Pi; never copied/mounted into guests |
| Isolated official Mac CLI bootstrap code | ~/.local/share/agent-sbx-bootstrap/claude/2.1.317 |

This IS a local Git repository. Source/control files are small; .run dominates size and is machine-specific and ignored. Cached IDs/readiness/history are public/non-token metadata but still local state, not portable credentials or release inputs.

Portability gaps: shortcuts hardcode ~/Code path, brokers assume /opt/homebrew + inspected SDK0.99.1, Claude host bootstrap is darwin-arm64-only, image/artifact locks currently Linux ARM64, initial build depends on staged local images/artifacts, user settings and runtime cache live in source. Existing large generated check outputs and chronological notes include machine paths and should not be shipped unreviewed.

## Recommended product layout

Product/command family: pisb (pisbl is the interactive entrypoint). Clone INTO a named folder under home, not contents spread directly through $HOME. Proposed structure:

```text
pisb/
  install.sh                    # implemented code-only installer
  pyproject.toml                # proposed package entrypoints
  src/pisb/                     # CLI/TUI, paths, renderer, images, auth orchestration
  assets/                       # core/tier instructions, guest code, builtin profiles
  images/                       # raw/base/full recipes, public artifact/dependency locks
  config/defaults.example.json
  tests/                        # unit tests + fake fixture generators, no output artifacts
  docs/
  LICENSE                       # MIT for project code; vendor licenses remain separate
  THIRD_PARTY_NOTICES
  .gitignore                    # excludes .run, caches, personal defaults and generated outputs
```

Suggested exclusions: .run/, __pycache__/, *.pyc, .DS_Store, generated screenshots/PDFs/reports, personal defaults, private machine metadata and any auth/config copy. Commit recipes, public version/hash locks, source, docs and safe fixtures—not image tarballs/browser binaries/cache. This repo has NO secrets by design, but review staged files before first commit; never print secrets while auditing.

## Installed data: XDG split

Unix defaults below; honor the corresponding XDG_* variables. These are targets, not directories already migrated.

```text
~/.local/bin/pisb, pisbr, pisbf, pisbl
    executable entrypoints/shims, no shell functions needed

~/.local/share/pisb/
    versions/<release>/         installed code/assets snapshot
    current -> versions/...     atomic upgrade pointer
    runtimes/                   reviewed/pinned private host broker dependencies

~/.config/pisb/
    defaults.json               personal models/resources; never overwritten on upgrade
    profiles/<name>/AGENTS.md    personal selectable text profiles

~/.local/state/pisb/
    auth/                       PUBLIC placeholder IDs/readiness, never real tokens
    images/history.json         verified cache catalog/OS-refresh history
    logs/                       private local operational logs

<project>/.pisb/
    sessions/pi/                persistent Pi sessions (host-visible, git-ignored)
    sessions/claude/            persistent Claude transcripts (host-visible, git-ignored)

~/.cache/pisb/
    downloads/ builds/ images/ kits/
    reproducible/disposable artifacts, never sole copy of durable IDs/settings
```

Current .run mixes durable metadata and disposable cache: migrating it requires classification, not a blind move/delete. In particular placeholder IDs must survive cache cleanup and match existing host secret names; images/history must remain usable even if export tars are removed later.

Profiles live in USER CONFIG (`~/.config/pisb/profiles/<name>/AGENTS.md` after install) or the source `profiles/` folder. Shipped examples are `coding` and `review`. One AGENTS.md text serves Pi and Claude; environment files remain a separate mandatory prefix.

## First-run experience (code installer implemented)

```sh
# Code-only install. Images still require bin/pisb-build or an existing cache.
git clone <repository-url> ~/pisb
cd ~/pisb
./install.sh --dry-run
./install.sh
pisbl
```

Installer should:

1. Check OS/architecture, Python3.10+/curses, sbx version/auth/virtualization, disk/resources and optional Docker build backend. Report exact missing prerequisites; do not silently brew/apt install, reset network or alter host groups.
2. Show a dry-run plan and install a versioned private code snapshot/entrypoints. It must work from arbitrary clone paths, be idempotent, refuse collisions and provide rollback/uninstall that preserves user config/credentials/images by default.
3. Put executable shims in ~/.local/bin. If already on PATH, ZERO RC edits. Otherwise show ONE marked, backed-up PATH block and ask before changing .zshrc/.bashrc/profile. For this user's Stow setup, update its managed module only after approval; don't append directly to the generated/symlink target blindly. Existing functions can shadow new executables and must be explicitly migrated, not silently deleted.
4. Copy default settings/examples only if absent; choose hardware-aware resource defaults on new machines, preserve this user's10CPU/24GiB choice. Never overwrite personal profiles on git pull/upgrade.
5. Explicit first-run image fetch/build: frozen artifacts, digest/revision/checksum validation, cache warming, no real model requests without consent. First download can be GBs/minutes; no honest zero-download/zero-prerequisite promise.
6. User-private provider auth wizard (only desired providers). Every fresh machine authenticates independently; NEVER sync secrets or assume a Git clone transfers entitlement. Existing credentials/bindings aren't overwritten or read/displayed by installer.
7. Run no-secret health checks, then launch. `pisbl doctor` provides offline path/prerequisite metadata; provider auth remains a private user step.

Normal release update installs a new snapshot + atomic current pointer, preserves settings/state/cache and doesn't mutate old runtime code while registered host resolvers still reference it. Host callbacks/dependencies must remain OUTSIDE writable project mounts. The editable clone can be used as a coding project; installed broker code/runtime directories must be guarded, never registered as helpers inside that clone.

## Platform honesty

Current official Docker docs: local sbx supports macOS14+ APPLE SILICON; Ubuntu24.04+ Intel/AMD64 or ARM64 with KVM/user group setup. It is not all Unix/BSD or Intel-Mac local support. Current project is actually tested on Apple Silicon only; Linux/amd64 need builds, platform-specific artifact locks, secret-store handling and smoke tests before being advertised supported.

Official sbx does NOT require host Docker Desktop/Engine just to RUN cached/published sandboxes. THIS project's local build/apt-refresh path DOES require a working Docker build backend. Separate run-only vs build mode and disable unavailable update actions rather than force Docker installation on every user.

On Linux, sbx may fall back to permission-protected credential FILES if Secret Service isn't available. For this product's stricter keychain goal, detect/warn/require explicit policy acknowledgement; do not promise every Linux install stores secrets in an OS keychain. Never commit/copy those stores.

## Distribution / product quality

- MVP: source/reproducible recipes + installer, macOS Apple Silicon tested first; Ubuntu architectures experimental until CI coverage.
- Fast path eventually: public OCI images/kits with multiarch manifests and pinned digests, so users pull shared layers rather than build/install the full stack. No image tarballs in Git.
- BEFORE distributing prebuilt images, review bundled proprietary native Claude Code terms and all third-party notices/licenses (e.g. Ghostscript and compiled tools). The public platform package explicitly says all rights reserved/use subject to legal agreements; user access to a binary isn't blanket redistribution permission. Choose a compliant local official-artifact install/build strategy if needed; don't assert rights without review.
- Required tests: arbitrary install path, spaces, clean machine, repeat install, upgrade/rollback/uninstall, preserved config/profiles/auth IDs, shells/TTY, unavailable Docker, offline cache, architecture failures, no credentials/host mounts and every agent/tier contract.
- Publish signed/checksummed releases, changelog, explicit support matrix, threat model/limits, dependency bill of materials and deliberate update policy. Do not auto-upgrade host/runtime/kernel or re-pin providers.

## Recommended sequence / status

1. [x] Agree on pisb/XDG layout; installer/dry-run/adoption/rollback implemented. License/distribution scope still open.
2. [x] Git hygiene + path abstraction + staged `--adopt-existing` for PUBLIC settings/state.
3. [x] CLI + safe idempotent install script + shims, tested under temporary HOME/XDG roots.
4. [x] Instruction profile picker, session list/remove/resume, and local `bin/pisb-build` provisioning.
5. [ ] Public release/multiarch pipeline and platform CI; only then claim full clone-and-install portability.

No active HOME migration, RC/Stow edit, credential read or public image publication was performed. See NOTES.md.

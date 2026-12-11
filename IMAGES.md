# Images, real cache status, and recovery

There are three different things:

1. **Catalog/history** — declared pinned tags and records of earlier verified OS
   refreshes. A record does not mean its image still exists.
2. **Docker image store** — build outputs visible with `docker image ls`.
3. **sbx image cache** — launchable images visible with `sbx template ls`.

Deleting sbx templates does not delete Docker images or saved history. This is
why missing images can often be restored without rebuilding/downloading them.

## Launcher behavior

Step 6 of `pisbl` reads live sbx inventory for the selected tier:

- **Pinned — cached in sbx**: launch the exact cached image.
- **Pinned — NOT cached; import from Docker**: ask permission, then export/import.
- **Pinned — NOT cached; build + import**: ask permission before a potentially
  network-heavy build/download/import.
- **OS refresh — cached in sbx**: at most the newest saved refresh is shown, and
  only while that exact tag is currently present. Older refreshes stay in the
  cache but are not repeated in the picker.
- **NEW OS refresh — apt-refresh a fresh image**: always offered for RAW/BASE/FULL (BASE-RUST/FULL-RUST are pinned-only),
  even when no refresh is cached. Selecting it is the explicit consent. If the
  pinned parent is absent from Docker, it is built first; pins and old images
  remain untouched.

With an empty sbx cache, step 6 shows **zero available**, the pinned recovery
action, and the NEW refresh path. It does not display deleted refreshes as
cached or silently repopulate the cache. Backend/login failures are reported as
unknown/error, not misrepresented as cached or empty.

RAW/BASE/FULL and their BASE-RUST/FULL-RUST variants use the same current tier images for terminal and Paseo. Paseo is
installed but only started/published when selected. Alpine LIGHT is Pi terminal
only, without Docker/Paseo/Claude, and has no APT-refresh action. Legacy refreshes without Paseo are terminal-only;
new refreshes inherit the bundled binary and record its version.

Availability is checked again immediately before launch, for **both** interfaces,
before creating session directories. If the cache changes after the picker was
shown, the launcher fails with a recovery command rather than invoking a broken
sbx run. `--pull never` stays in place; these local images are not registry
publications. `--pull missing` is not a substitute for importing them.

## Explicit build/import commands

Installed commands:

```sh
pisb-build --target base --dry-run
pisb-build --target base --yes
pisb-build --target all --yes
```

From a source/Stow checkout, use `python3 bin/pisb-build` instead.
`--target full` means the complete FULL runtime, including browser and Paseo.
`--target light` builds/imports the separate Alpine Pi-only preset; `all` includes it.
`--target browser` remains an alias for FULL. `--target paseo --tier T` is a
compatibility alias for building the shared tier, not a separate image.

Existing Docker builds are skipped, **but missing sbx images are still imported**.
This works after deleting sbx templates even when every Docker image already
exists. Only selected missing/newly rebuilt tags are imported; unrelated images
and sandboxes are not removed.

To prepare Docker images while deliberately leaving sbx unchanged:

```sh
pisb-build --target all --build-only --yes
```

To import an exact Docker image without any build:

```sh
pisb-build --import-only --tier base --yes
pisb-build --import-only --tier base --image-version <saved-refresh-id> --yes
```

A historical image missing from both stores cannot be reproduced merely from a
verification record. Restore its exact archive/image yourself, or select pinned
or a new OS refresh. The launcher never silently rebuilds today's packages and
labels them as an old verified image.

`--dry-run` performs no build/import/launch. Interactive launcher dry runs can
query local inventory; `pisbl --plan` only describes a command and does not claim
cache availability. No host software installation, provider login, pruning,
secret access, or global policy change is performed by recovery.

## Current runtime tags

| Tier | Tag | Logical size |
| --- | --- | --- |
| RAW | `docker.io/local/agent-sbx-raw:agents-v4` | last measured 5.89 GB (pre-`gh`) |
| BASE | `docker.io/local/agent-sbx-base:tools-v6` | last measured 6.38 GB (before `gh` and Rust toolchains) |
| BASE-RUST | `docker.io/local/agent-sbx-base:rust-v1` | BASE plus the Rust/LLVM dev layer; re-measure |
| FULL | `docker.io/local/agent-sbx-full:browser-v8` | last measured 10.89 GB (before `gh`, Rust toolchains and Google Chrome Stable) |
| FULL-RUST | `docker.io/local/agent-sbx-full:rust-v1` | FULL plus the same Rust/LLVM dev layer; re-measure |
| LIGHT | `docker.io/local/agent-sbx-light:alpine-v1` | Alpine/Pi terminal only |

The five runtime images share a linked Paseo dependency layer. Older foundation
images and historical tags are preserved, not overwritten or pruned. Logical
image sizes should not be summed as if every layer were physically duplicated.
See [PASEO.md](PASEO.md) for the npm lock and known dependency advisories.

Tags are cache keys in both Docker and sbx, so any recipe change ships a new tag
(`layers/recipe-lock.json` records the digest each tag was built from). The
README examples and the sizes above refer to rebuilt images; re-measure after
`pisb-build` adds the bundled GitHub CLI.

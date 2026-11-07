# Uninstall

Choose the smallest removal that meets your goal. Always inspect the dry-run plan first.

## Installed code

```sh
~/.local/share/pisb/current/bin/pisb-install --uninstall
```

This removes installer-owned `pisb`, `pisbr`, `pisbf`, `pisbl` shims and the `current` link. It preserves:

- installed version snapshots
- `~/.config/pisb` settings and profiles
- `~/.local/state/pisb` public IDs/readiness/history
- `~/.cache/pisb` kits/builds/images
- provider secrets, Docker/sbx images, and project sessions

## Full application purge

```sh
~/.local/share/pisb/current/bin/pisb-install --purge --dry-run
~/.local/share/pisb/current/bin/pisb-install --purge --yes
```

`--purge` removes installer code, config, state, cache and owned shims. It preserves:

- the source checkout
- `<project>/.pisb` sessions
- provider secrets
- Docker/sbx images
- standalone sandboxes
- shell RC files

It never edits `.zshrc` or another shell profile.

## Also remove provider secrets

These are exact generated secret names from local public metadata:

```sh
~/.local/share/pisb/current/bin/pisb-install --purge --purge-secrets --yes
```

This removes only the matching CommandCode placeholder, legacy Codex bearer/account placeholders, and Claude placeholder. It never runs `sbx secret rm --all` and never removes unrelated stored services.

If a secret removal fails, the installer keeps the app files and public IDs so you can retry. It does not print secret values.

## Also remove cached images

```sh
~/.local/share/pisb/current/bin/pisb-install --purge --purge-images --yes
```

This removes only exact image tags from `layers/tiers.json` and verified update history. It never runs Docker or sbx prune. Images used by running sandboxes may fail to remove; the failure is reported.

Current tier images include Paseo and are covered by this allowlist. Older standalone Paseo overlays and tool-foundation tags are unlisted and preserved. See [PASEO.md](PASEO.md#removal) before removing exact legacy tags manually. Removing sbx images does not delete Docker builds or saved history; the launcher checks actual availability as described in [IMAGES.md](IMAGES.md).

## Project sessions

Sessions are user data in:

```text
<project>/.pisb/sessions/pi/
<project>/.pisb/sessions/claude/
```

Purge does not delete them. Delete them manually only when you no longer need to resume:

```sh
rm -rf /path/to/project/.pisb
```

They can contain prompts, model responses, tool arguments, and command output. Treat them as private. `.pisb/.gitignore` contains `*`, so Git ignores them.

List or remove saved sessions from the project:

```sh
pisb sessions list
pisb sessions rm <session-id> --yes
```

Deleting a session is separate from uninstalling the application.

## Source checkout and development shell functions

The Git source checkout is separate from the installed application. Remove it separately if desired:

```sh
rm -rf ~/Code/agent-docker-sandbox
```

The current development setup also uses Stow-managed functions in:

```text
~/dotfiles/zsh/.config/zsh/55-pisb.zsh
```

The installer does not edit that file. Remove the `pisb`, `pisbr`, `pisbf`, `pisbl` function block manually, then re-stow or open a new shell. Do not edit generated symlinks directly.

## Manual fallback

If the installed CLI is already gone, remove only the known app directories:

```sh
rm -rf ~/.local/share/pisb ~/.config/pisb ~/.local/state/pisb ~/.cache/pisb
rm -f ~/.local/bin/pisb ~/.local/bin/pisbr ~/.local/bin/pisbf ~/.local/bin/pisbl ~/.local/bin/pisb-build ~/.local/bin/pisb-install
```

Do not remove `~/.local/bin` itself. Do not remove `~/.pi`, `~/.claude`, `~/.codex`, Docker images, or sbx guests unless you have checked them independently.

## Verify

```sh
command -v pisb pisbr pisbf pisbl
sbx ls
```

Missing commands and unchanged sandboxes are expected. Project `.pisb` sessions and the source checkout remain until you remove them explicitly.

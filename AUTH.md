# Provider login and credentials

All setup below runs **on the host**, in your own terminal. Never paste a secret into chat, a project file, a sandbox command, or an image. Never run `/login` inside a sandbox.

## Quick reference

| Provider | Host command | Used by |
| --- | --- | --- |
| CommandCode GOAT | `sbx secret set-custom --host api.commandcode.ai --env COMMAND_CODE_API_KEY` | `pisb` default |
| OpenRouter | `sbx secret set openrouter` | `pisb --provider openrouter` |
| GitHub read-only token | `sbx secret set github` | `gh` in RAW/BASE/FULL guests |
| DeepSeek API | `sbx secret set-custom --host api.deepseek.com --env DEEPSEEK_API_KEY` | `pisb --provider deepseek` |
| OpenAI Codex subscription | `bin/pisb-register-codex` | `pisb --provider codex` |
| Claude subscription | `bin/pisb-claude-setup` | `pisb --agent claude` |

Run from the clone directory. After installation, the same helpers are under `~/.local/share/pisb/current/bin/`.

The commands above prompt for hidden input where needed. They never require a secret in a flag or environment variable.

```sh
pisb auth            # interactive status/setup
pisb auth status     # names-only status
pisb auth --full     # this guide
```

`pisbl auth` opens the same interactive menu.

## CommandCode GOAT

```sh
sbx secret set-custom --host api.commandcode.ai --env COMMAND_CODE_API_KEY
```

Paste the key at the hidden prompt. sbx stores the real value on the host and gives new guests only a generated placeholder. The proxy replaces the placeholder only in headers sent to `api.commandcode.ai`.

**Re-running setup updates the existing secret in place.** `sbx secret set-custom`
generates a new random placeholder on every run and refuses a second secret with
the same env var, so the picker reuses the live placeholder automatically. Older
`pisb` versions did not, and failed with:

```text
error: custom secret env "COMMAND_CODE_API_KEY" already exists in scope "_" with placeholder "sbx-cs-..."
```

If you still see that, remove the exact old placeholder first, then re-run
`pisb auth`:

```sh
sbx secret ls --json    # find the COMMAND_CODE_API_KEY placeholder
sbx secret rm --placeholder sbx-cs-...
```

Test:

```sh
pisb
```

CommandCode is the default Pi provider. A GOAT subscription is not a separate Provider/pay-as-you-go plan.

## OpenRouter

```sh
sbx secret set openrouter
```

Paste the OpenRouter API key at the hidden prompt.

Test:

```sh
pisb --provider openrouter
```

Inside Pi, `/model` can switch between CommandCode, OpenRouter, DeepSeek, and Codex legacy models.

## DeepSeek API

```sh
sbx secret set-custom --host api.deepseek.com --env DEEPSEEK_API_KEY
```

Paste the DeepSeek API key at the hidden prompt. This is a direct DeepSeek API
credential, separate from OpenRouter or CommandCode. The host proxy replaces the
generated placeholder only in headers sent to `api.deepseek.com`.

Re-running setup updates the existing secret in place and reuses its live
placeholder, the same way as CommandCode.

Test:

```sh
pisb --provider deepseek
```

The default direct model is `deepseek/deepseek-flash` in `deepseek_model`; edit
defaults.json or pass `--model deepseek/<model-id>`. Direct DeepSeek is also
available inside Pi's `/model` picker after the credential is configured.

## GitHub read-only token (`gh`)

Create a **fine-grained personal access token** at GitHub → Settings → Developer
settings → Personal access tokens → Fine-grained tokens. Restrict it to the
repositories the agent may inspect and set repository permissions to read-only:

- Contents: Read
- Pull requests: Read
- Metadata: Read
- Optional: Issues, Checks, Commit statuses, Actions: Read

Do not use a classic PAT for private repositories: its `repo` scope is read/write.
Do not rely on a bot account's role alone; the token permissions are what block
comments, reactions, approvals and merges.

Store it on the host:

```sh
sbx secret set github
```

Paste the token at the hidden prompt. This is sbx's GitHub proxy secret: the guest
receives only a placeholder, and the host proxy substitutes it for GitHub traffic.
With a read-only token, `git push`, comments, reviews, approvals and merges are
rejected by GitHub. RAW/BASE/FULL include `gh`; LIGHT does not.

Inside a guest, use read-only commands:

```sh
gh pr list
gh pr view 123 --comments
gh pr diff 123
gh pr checkout 123
gh pr checks 123
```

If `gh` is missing or unauthenticated, fetch PR code with
`git fetch origin '+refs/pull/*/head:refs/remotes/origin/pr/*'`; descriptions,
reviews and comments live only on GitHub. Never run `gh auth login` in a guest,
print a token, or ask for one in chat.

## OpenAI Codex subscription

This profile uses the existing **legacy `openai-codex`** login. It does not use an OpenAI API key, a modern `openai` login, or a separate Codex CLI.

First, verify the host Pi login. This emits metadata only and does not refresh:

```sh
PI_CODING_AGENT_DIR="$HOME/.pi/agent" pi auth check --provider openai-codex --json --no-refresh
```

Expected:

```json
{"status":"ready","provider":"openai-codex","authType":"oauth"}
```

If it is not ready, start Pi on the host and use:

```text
/login -> OpenAI Codex (legacy)
```

Do not choose the modern `OpenAI` entry for this profile. Do not run this inside a sandbox.

Then register the host-only bridge:

```sh
bin/pisb-register-codex
```

Reply only `connected` when both sources register. The helper does not display tokens or account IDs. Re-run it after changing the host account or upgrading the host Pi SDK.

Test:

```sh
pisb --provider codex
```

## Claude subscription

This uses native Claude Code, not Pi's Anthropic provider. Run:

```sh
bin/pisb-claude-setup
```

The official Claude setup-token flow opens a browser and prints a one-year token **in your private terminal**. Copy only that token into the hidden host prompt that follows. Do not paste it into chat.

The guest receives only a known placeholder in `CLAUDE_CODE_OAUTH_TOKEN`. Real values and refresh stay on the host. No host `~/.claude` mount and no guest `/login`.

Test:

```sh
pisb --agent claude
```

The token is valid for up to one year, subject to account status. Renew manually with the same command, or use:

```sh
bin/pisb-claude-setup --store-only
```

`--store-only` stores a token you already generated privately; it does not create a new one.

## Modern OpenAI login

Modern `openai` OAuth is a different grant from legacy `openai-codex`. It is **not** the active Codex profile and is not an automatic fallback. Do not configure it merely to use the existing Codex subscription. See [OPENAI_ACCOUNT.md](OPENAI_ACCOUNT.md) only if you deliberately want to add modern support.

## Check what is configured

```sh
sbx secret ls
```

This lists service names and masked values. Do not paste the output if it contains sensitive account metadata.

```sh
pisbl doctor
```

This reports local paths, prerequisites, profile names, and readiness-file presence. It does not read real credentials.

## Remove credentials

Remove only the exact provider you intend to remove. Do not use `sbx secret rm --all`.

```sh
sbx secret rm openrouter
sbx secret rm --placeholder <generated-placeholder-for-commandcode>
# or the exact DeepSeek placeholder shown by: sbx secret ls --json
sbx secret rm --placeholder <generated-placeholder-for-deepseek>
```

For the pisb-generated CommandCode, Codex, and Claude custom secrets, the installer can remove exact generated names:

```sh
pisb-install --purge --purge-secrets --dry-run
pisb-install --purge --purge-secrets --yes
```

See [UNINSTALL.md](UNINSTALL.md) for full removal.

## Rules

- Credentials belong on the host, never in this repository.
- Ordinary-Docker `pidcl` stores a GitHub token only in `~/.config/pisb/github-token` with mode 0600; it is mounted read-only and never placed in `docker create` arguments or `docker inspect` environment.
- Do not read or print auth files. Do not copy host `~/.pi` or `~/.claude`.
- Do not run `/login` inside a sandbox.
- Do not put real values in `--value`, `--token`, environment files, project files, images, or chat.
- Custom secrets are global to new local guests by default. They protect the value, not per-agent spending.

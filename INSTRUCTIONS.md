# Lean environment instructions and optional profiles

## Current: shortened, always included

The base injected instructions were too long. Old rendered custom content: Pi BASE1999 words / native BASE1796; FULL2845/2642. The new custom profiles are roughly **460 words BASE**, **650 words FULL**, about **70–75% smaller by characters**. These counts exclude each agent's own system prompt and project instructions; chars/4 is only a rough token estimate.

Active composition:

```text
agents/common.md                    essential environment/credential/workspace facts
agents/tools-raw.md                  compact raw capabilities
+ tools-base.md                     when BASE/FULL
+ tools-full.md + tools-browser.md   when FULL
+ agent-specific short guide        Pi or native Claude
```

This is not an attempt to teach every CLI or repeat the full platform history. It retains sandbox identity, absolute project mount/not-Mac, immediate host-visible writes/destructive-risk warning, disposable lifecycle, private Docker, no host socket/auth/config/SSH mounts, host-proxied placeholders/no credential recovery/guest login, independent network policy, safe Python envs and untrusted document/web content.

Tier summaries say what is available and give essential entrypoints (`python-docs`, `pisb-browser`, private Docker). Version tables, long caveats, API examples and provenance do NOT belong in every model request.

## Detailed reference is available, not auto-expanded

The earlier detailed guides are preserved under agents/reference/ and injected as normal files in:

```text
/home/agent/.local/share/pisb/reference/
  environment.md
  tools-raw.md
  tools-base.md       # BASE/FULL only
  tools-full.md       # FULL only
  tools-browser.md    # FULL only
  pi.md or claude.md
```

Agents read the relevant file with their file tool only when needed. These are not AGENTS.md/CLAUDE.md discovery files and the active profile uses no @imports. Reference data may enlarge the kit JSON, but isn't inlined into the instruction prompt. No new image build, agent auth or host mount is needed.

Actual metadata-only owned VMs verified lean parent profile content, exact selected reference hashes, no long reference inlining, and unchanged project instruction files. 109 unit tests cover size budgets, composition/core facts, tier limits and other runtime invariants. No model/credential calls were made to shorten this text.

## Optional behaviour profiles: NEXT, not implemented yet

Proposed layout (user can write normal Markdown):

```text
profiles/
  coding/AGENTS.md
  review/AGENTS.md
  documents/AGENTS.md
  my-profile/AGENTS.md
```

One AGENTS.md works as a selected text fragment for BOTH agents; native still receives a rendered CLAUDE.md. Menu titles can use the first heading, IDs folder names. Include an Environment only / no extra profile default. Don't overwrite existing project instructions or import whole folders, hooks, credentials or native host configuration.

Proposed TUI adds a profile step: tier -> agent/provider -> instruction profile -> cached/update image. Keep direct shortcuts unchanged unless profile explicitly selected. This is a proposal; pisbl STILL has its existing three steps and no profile-selection flag yet.

Always compose essential environment facts + selected capabilities + agent facts, then optional behaviour/style text; project files remain normally discovered. Markdown rules are not a permissions/security boundary. Optional text must not be represented as disabling actual launcher/proxy/filesystem guards; review conflicting instructions.

Before wiring it: agree on folder convention/menu order, bounded UTF-8 regular files, safe IDs and symlink policy, and preview of selected content. No new behaviour/style profile is silently enabled now. See profiles/README.md and NOTES.md.

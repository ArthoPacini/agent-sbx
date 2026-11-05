# Instruction files: environment-only and append-only

The injected prompt now contains facts about the **environment only**. It does not name the agent, model provider, subscription plan, or another tool tier.

## Active files

```text
agents/common.md       always
agents/tools-raw.md    always
agents/tools-base.md   BASE and FULL
agents/tools-full.md   FULL
```

Rendered order for active profiles:

```text
raw:  common + tools-raw
base: common + tools-raw + tools-base
full: common + tools-raw + tools-base + tools-full
```

`tools-base.md` lists only extra tools. It does not mention raw or full. `tools-full.md` lists only additional capabilities. Raw output has no knowledge of higher tiers.

Pi receives `AGENTS.md`. Native Claude receives `CLAUDE.md`. **The text is identical.** Only the filename differs, because each CLI expects its own convention.

Measured custom content:

| Tier | Words | Chars | Lines | Rough tokens (chars/4) |
|---|---:|---:|---:|---:|
| raw | 444 | 2,506 | 71 | 627 |
| base | 606 | 3,399 | 100 | 850 |
| full | 861 | 4,917 | 152 | 1,229 |

The prompt covers:

- Linux microVM managed by Docker Sandboxes, separate from the host
- project mounted at its original absolute path; host-visible changes
- destructive-command warning and temporary guest state
- persistent project sessions
- non-interactive commands, bounded output, project tests/builds
- isolated Python environments
- private Docker/Compose, with `docker run --rm hello-world`
- host-proxied placeholder credentials, no `/login`, no host config/SSH mounts
- host-controlled network policy

Each tool has a one-line description. The files deliberately omit semantic search, provider billing, model aliases, legacy auth details, agent-specific wording, and instructions for tiers not selected.

The detailed `agents/reference/` files and separate browser fragment were removed. `tools-full.md` now includes the browser entrypoint. `flavors/pi-commandcode/AGENTS.md` and `flavors/claude/CLAUDE.md` were removed; the historical `pi-tools` recipe still uses its own AGENTS.md for compatibility.

## Optional profiles (not implemented)

`profiles/<name>/AGENTS.md` remains the proposed extension point for user behaviour/style profiles. The launcher picker is not implemented. When added, profile text should append after the environment files, never replace environment/security facts.

## Verification

114 unit tests pass. They check:

- Pi and Claude receive identical content for each tier
- no provider/agent names appear
- raw omits base/full additions; base omits full additions
- no reference files are injected
- size budgets and core safety rules

All six kits validate offline. No model request is needed to test prompt composition.

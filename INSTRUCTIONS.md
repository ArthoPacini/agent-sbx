# Instruction files: environment-only and append-only

The injected prompt now contains facts about the **environment only**. It does not name the agent, model provider, subscription plan, or another tool tier.

## Active files

```text
agents/common.md       RAW/BASE/FULL/BASE-RUST/FULL-RUST
agents/tools-raw.md    RAW/BASE/FULL/BASE-RUST/FULL-RUST
agents/common-light.md  Alpine LIGHT
agents/tools-light.md   Alpine LIGHT
agents/tools-base.md   BASE, FULL, BASE-RUST and FULL-RUST
agents/tools-full.md   FULL and FULL-RUST
agents/tools-rust.md   BASE-RUST and FULL-RUST (opt-in Rust/LLVM layer)
```

Rendered order for active profiles:

```text
light:     common-light + tools-light (Pi terminal only, no Docker/Paseo/Claude)
raw:       common + tools-raw
base:      common + tools-raw + tools-base
full:      common + tools-raw + tools-base + tools-full
base-rust: common + tools-raw + tools-base + tools-rust
full-rust: common + tools-raw + tools-base + tools-full + tools-rust
```

`tools-base.md` lists only extra tools. It does not mention raw or full. `tools-full.md` lists only additional capabilities. `tools-rust.md` is appended only for the opt-in Rust tiers, so a plain BASE/FULL guest is never told those tools exist. Raw output has no knowledge of higher tiers.

Pi receives `AGENTS.md`. Native Claude receives `CLAUDE.md`. **The text is identical.** Only the filename differs, because each CLI expects its own convention.

Measured custom content:

| Tier | Words | Chars | Lines | Rough tokens (chars/4) |
|---|---:|---:|---:|---:|
| raw | 509 | 2,989 | 73 | 748 |
| base | 715 | 4,151 | 108 | 1,038 |
| full | 1,067 | 6,231 | 174 | 1,558 |
| light | 293 | 1,917 | 27 | 480 |
| base-rust | 925 | 6,267 | 141 | 1,567 |
| full-rust | 1,249 | 8,491 | 208 | 2,123 |

The prompt covers:

- Linux microVM managed by Docker Sandboxes, separate from the host
- project mounted at its original absolute path; host-visible changes
- destructive-command warning and temporary guest state
- persistent project sessions
- non-interactive commands, bounded output, project tests/builds
- isolated Python environments
- GitHub read-only guidance and Git PR-ref fallback
- private Docker/Compose on standard tiers; explicit absence on Alpine LIGHT
- host-proxied placeholder credentials, no `/login`, no host config/SSH mounts
- host-controlled network policy

Each tool has a one-line description. The files deliberately omit semantic search, provider billing, model aliases, legacy auth details, agent-specific wording, and instructions for tiers not selected.

The detailed `agents/reference/` files and separate browser fragment were removed. `tools-full.md` now includes the browser entrypoint. `flavors/pi-commandcode/AGENTS.md` and `flavors/claude/CLAUDE.md` were removed; the historical `pi-tools` recipe still uses its own AGENTS.md for compatibility.

## Optional profiles (implemented)

`profiles/<name>/AGENTS.md` appends a selected behaviour/style profile after the environment files. The launcher has an Instruction profile step, and `pisb --profile NAME` works directly. `coding` and `review` are examples. Profiles never replace environment/security facts.

## Verification

198 unit tests pass, including shared-image/Paseo configuration and live-cache/recovery logic tests. Prompt tests check:

- Pi and Claude receive identical content for each tier
- no provider/agent names appear
- raw omits base/full additions; base omits full additions
- no reference files are injected
- size budgets and core safety rules

Six standard terminal kits, three Paseo kits and one Alpine LIGHT terminal kit validate offline. Paseo uses the same environment/profile text. No model request is needed to test prompt composition.

# Architecture — cumulative tool tiers (plus opt-in Rust variants), independent agents/providers

## Implemented and verified

- **Harness:** the launcher offers Pi or native Claude Code only. Native Claude is not a Pi provider. Pi-internal providers and future harnesses stay separate concerns; adding a provider does not add a launcher row.
- **Pi provider:** CommandCode GOAT, OpenRouter, direct DeepSeek API, existing OpenAI Codex LEGACY subscription; choose inside Pi (for example with /model) without restarting/logging in. Provider choice is stored in Pi's own settings/arguments, not in the harness selector.
- **Pi add-ons:** `pisbl` renders enabled `addons.json` package sources into the guest Pi settings next to the bundled CommandCode package. Disabled/absent entries install nothing; no host Pi directory is mounted.
- **GitHub read-only:** RAW/BASE/FULL sbx images and BASE/FULL ordinary-Docker images bundle pinned `gh`. sbx uses the host `github` proxy secret; pidc uses a 0600 host token mounted read-only and exported inside the container. Instructions permit PR/issue reads only and fall back to Git PR refs when access is unavailable.
- **Resources:** `pisbl` offers compact/balanced/standard/large CPU+RAM profiles (standard is the shipped 10 CPU / 24 GiB default) and persists the choice in `resources.json` as explicit sbx overrides. Every launch clamps CPUs to the host maximum (`os.cpu_count()`), so an oversized profile or `--cpus` value is reduced with a note instead of failing sbx's `cpus N exceeds the number of available CPUs` check. Direct `pisb` shortcuts still follow `defaults.json`.
- **Toolset:** RAW -> BASE -> FULL are built cumulative images. Each tier supports BOTH agents and every Pi provider. FULL includes docs/data/OCR/media, plus Playwright/Chromium, not LibreOffice/TeX/cloud/large ASR models. See layers/README.md.
- **Interface:** terminal by default, or experimental direct-local Paseo for Pi. Paseo0.15.4 is installed in sbx RAW/BASE/FULL and ordinary-Docker BASE/FULL; LIGHT is Pi terminal only. Paseo is only started/published when selected; the image is identical across interfaces.
- **Clipboard:** the host launcher enables sbx's `clipboard.textCopy` host setting when it is off, and the Pi entrypoint sets `PI_CLIPBOARD_OSC52=1` as a terminal fallback. Clipboard contents are neither read nor logged.
- **Availability:** saved verification history is not cache inventory. The picker queries sbx, hides deleted refreshes, and offers explicit confirmed import/build recovery. Every launcher rechecks before session writes. See IMAGES.md.
- Default remains **Pi + CommandCode GOAT + basic tools**.
- Every launch is new local UUID + --rm, 10 CPUs/24 GiB by default. Only intended project files shared at their original absolute path; guest state discarded.

## Ordinary Docker is a separate backend

`pidc`/`pidcl` provide Alpine LIGHT, Debian BASE (default), and Debian FULL. They
share the updated Pi/npm/Claude release pins but never inherit sbx images,
credential proxies or nested Docker. Only the selected native profile is mounted
RW. Real profiles were not tested; fixture write-through, UID, caches, extensions,
and both FULL browser/document stacks passed. See DOCKER.md and UPDATES.md.

## One physical image per tier (three standard, two optional Rust variants, plus Alpine LIGHT)

Current registry layers/tiers.json: raw local/agent-sbx-raw:agents-v4, base local/agent-sbx-base:tools-v6 (default), full local/agent-sbx-full:browser-v8, the opt-in base-rust local/agent-sbx-base:rust-v1 and full-rust local/agent-sbx-full:rust-v1, and Pi-only light local/agent-sbx-light:alpine-v1. Standard tiers share the same model/agent binaries and auth; BASE-RUST/FULL-RUST add only the Rust/LLVM development layer (`layers/rust/Dockerfile`, pinned by `layers/rust-tools-lock.json`); LIGHT omits Claude/Paseo/private Docker while keeping sbx's host-managed credential architecture. The final tags package preserved tool foundations plus one shared linked Paseo dependency layer; toolsets are cumulative in content, without rebuilding a new literal FROM chain.

Docker and sbx stores are independent. Skipping a Docker rebuild must not skip a missing sbx import. `--build-only` intentionally leaves sbx unchanged; historical snapshots are restored exactly, never reconstructed/relabelled from audit metadata. Tags are cache keys, not recipes: `lib/pisb_images.py` digests each tier's recipe files, `layers/recipe-lock.json` records which digest each tag shipped, and `checks/test_tiers.py` rejects reusing a tag after a recipe change (the bundled `gh` release bumped every runtime tag for exactly that reason). The following original shared image is historical foundation provenance:

`docker.io/local/agent-sbx-base:pi-1.4.0-claude-2.1.317`

Image content ID: `sha256:8fe6356de6404564df79d9a4a9964b4d662dc7ad32edb9c7df1b7699868d8b0b`, same as the tested candidate. Contains Pi1.4.0, CommandCode extension0.7.3, native Claude2.1.317, basic CLI tools, private Docker/Compose, non-root agent UID1000. At that original verification stage, all Pi providers and native Claude used it; current runtime tags are selected from the registry above.

```text
agent-sbx-raw (VERIFIED agents/private-Docker foundation)
    |
    +-- agent-sbx-base (VERIFIED small utility additions)
          |
          +-- agent-sbx-full (VERIFIED documents/data/OCR/media)
```

No standalone Codex CLI needed: subscription models are INSIDE Pi. Existing plain-Docker aliases/repo/images remain untouched; candidate and earlier sbx images retained for rollback. No bulk pruning/deletion authorized by successful migration.

Installed binaries belong in images; NON-secret defaults and instructions are repo-managed and re-rendered each launch. Credentials remain host-side, never image layers or a host agent-directory mount. Parent tag outside the audited build remains mutable and apt is not snapshot-pinned; full reproducibility/upgrade workflow stays backlog.

## Runtime interfaces

Current additional selectors: `pisb --tools raw`, `pisb` (base), `pisb --tools full` (docs/ocr alias), and the opt-in `pisb --tools base-rust` / `--tools full-rust` Rust development variants. Approved Stow functions pisbr/raw, pisb/base and pisbf/full are installed; repo raw/full executables available too. Tool guidance is COMMON -> RAW -> optional BASE -> optional FULL -> AGENT. Full format/OCR/media fixture and both-agent tier proofs passed.

```sh
pisb                              # Pi / CommandCode / base
pisb --provider openrouter        # Same image / other initial Pi model
pisb --provider deepseek          # Direct DeepSeek API key (DEEPSEEK_API_KEY)
pisb --provider chatgpt           # Existing legacy openai-codex OAuth
pisb --provider codex             # Same Pi profile, not another binary
pisb --agent claude               # Native CLI / Claude subscription / same base
pisb --agent claude --model opus --effort low
pisb --tools docs                 # Alias for FULL, now ready
```

These are OUR launcher options, not sbx experimental model/platform features. Native agent args after --; no experimental sbx setting enabled. Pi provider/thinking flags cannot be applied to native Claude, which has its own model/effort. Native auth-policy/bare/debug/cloud/background/login/install overrides are blocked in this disposable subscription profile.

Ten-field defaults.json holds default Pi provider, four Pi model IDs, native Claude model/effort, Pi thinking and shared resources. Agent/toolset default remains Pi/base, chosen per launch with selectors. Current GPT-6.1 Sol/Claude models cannot universally turn thinking off; capabilities matter.

Thin profiles reference the SAME image:

- Pi flavour pi-commandcode: CC extension plus optional dummy legacy OAuth bootstrap. Historical flavour name is not a provider boundary.
- Native flavour directory claude, descriptor name **native-claude**: guarded first-party subscription entrypoint. Exact built-in name claude caused command-dispatch collision and was replaced after a version-only diagnosis/proof.

## Instructions / projects

Pi profile uses AGENTS.md; native profile deliberately uses CLAUDE.md. Current Claude releases may support AGENTS.md fallback, but we do not depend on it. Common environment + selected append-only agents/tools-raw/base/full.md inventories are injected into the workspace's GUEST parent, outside the mount; Pi and Claude receive identical text under their expected filename. Provider/agent-specific prompt text is intentionally absent. Project instructions are preserved. Native no-tools production prompt proved both environment and project contexts from undisclosed verification markers, with project file hash unchanged.

Normal native project settings/instructions load; a test's --setting-sources user restriction excluded those sources and was removed. Host configuration/skills/SSH/MCP aren't imported; semantic-search integration is excluded. Fresh launches solve instruction freshness without rebuilding or syncing persistent guests.

Custom instruction profiles are environment-only and append-only: raw 444 words, base 650, full 1,002; no agent/provider-specific prompt text or guest reference injection. Optional `profiles/<name>/AGENTS.md` profiles are implemented in `pisb` and `pisbl`; core environment/tool facts remain separate. Session list/remove and TUI resume are implemented. See INSTRUCTIONS.md.

## Auth contracts

### CommandCode GOAT / OpenRouter

Host proxy secrets/placeholders verified. GOAT uses existing subscription entitlement, not a new Provider/pay-as-you-go plan. Private keys not read by assistant, copied to images or mounted. Native CC transport/tool round trip and production regressions passed.

### OpenAI subscription INSIDE Pi — existing LEGACY grant

User-private metadata established openai-codex ready/oauth, modern openai not configured. User explicitly chose legacy. Two immutable host callback strings use trusted host Pi SDK0.99.1, modelsPath:null/no settings/extensions/catalog, OAuth-only, 10m minimum validity/5m cache. Real bearer/account ID privately substituted only into chatgpt.com headers.

Guest bootstrap creates a FABRICATED OAuth facade (dummy JWT-shaped bearer/account ID, synthetic future expiry/nonfunctional refresh), satisfying native local account-ID parsing without real credentials or guest login. Host SDK owns actual refresh. Known pair verified before model startup, readiness bound to public namespace. Exact legacy /backend-api/codex/responses reply/tool/SSE HTTP200 and production calls passed. No elapsed-time expiry boundary claim.

Modern openai targets api.openai.com/v1 with a DIFFERENT issued-client/direct-scope grant. Deferred, not a fallback; friendly openai/ IDs rejected rather than silently mapped. SDK version change fails the stored resolver closed. See CODEX_ACCOUNT.md / optional OPENAI_ACCOUNT.md.

### Native Claude subscription — VERIFIED

User approved isolated official Mac bootstrap, no global PATH/dotfile/admin install, no old-store reads. User privately generated one-year setup-token and fed it directly to host hidden sbx input; assistant never executed/captured token generation. Exact api.anthropic.com custom secret gives guest CLAUDE_CODE_OAUTH_TOKEN placeholder only.

Guest guard validates namespace BEFORE CLI/model, clears higher-priority/API-key/alternate routes, requires oauth_token/firstParty, pins claudeai auth policy. No --bare because it ignores OAuth. Real tiny reply + exactly one no-I/O local MCP tool passed; actual Sonnet5.5, effort low, result success/is_error=false. Native production context/defaults and all Pi routes passed after same-image migration.

One-year token requires deliberate renewal; no long-term expiry/auto-refresh promise. Cannot establish Remote Control/fetch claude.ai connectors; local MCP works. See CLAUDE_CODE.md.

## Security / ownership

Real credentials never enter coding guests or assistant outputs. No host ~/.pi, ~/.claude, old ~/.claude-docker-config, keychain, SSH config or Docker socket mount. Workspace guard protects those stores, known auth-file symlink targets, trusted SDK/bootstrap code and host temporary root. Header substitution protects values, not per-agent spend or API endpoint access. Global custom credentials are not a flavour authorization firewall.

Shared skills and SSH forwarding off. User-accepted allow-all TCP policy unchanged and independent of images/auth. Native default bypassPermissions does not protect writable project files from destructive edits; native --permission-mode plan/manual overrides are available. Guest installs/Docker data/sessions disappear; crash cleanup and opt-in project-local session persistence remain separate questions.

## Verification / next phases

125 unit tests, fake native header checks, real account reply/tool proofs, production Native context and three Pi-provider regressions passed. All owned guests fresh 10 CPUs/24 GiB and automatically removed; safe reports under .run/checks, build metadata under .run/images. Unit tests use fake stores/public metadata only; live scripts spend real usage, never raw auth/debug logs.

Three-tier base additions and document/data/OCR/media work are now implemented/verified (Phase7B); no LibreOffice. Image refresh is explicit: pisbl's third step builds/tests a NEW apt-upgraded image, keeps old caches and never updates the host/runtime/kernel or re-pins agents. NEXT optional work: Office rendering/recalculation, additional browser integrations/TeX/ASR extras, snapshot-pinned apt rebuilds or a truly slim raw rebuild, only as separately needed. Preserve stable image for rollback. Later: offline startup, deliberate version/digest pinning/upgrades, expiry-boundary and crash tests. Do not implement excluded semantic search or alter old aliases/global network/host installs without approval.

# Native Claude Code — VERIFIED and enabled

**Current tiers:** `--tools raw|base|full`, default base; docs/ocr alias full; `--tools base-rust|full-rust` add the opt-in Rust/LLVM development layer. Each tier supports BOTH agents and identical native auth. Examples below still apply; current image registry/sizes/tools are in layers/README.md. Original shared image described in provenance is now the RAW foundation, with utilities/documents layered above.

## Use now

```sh
pisb --agent claude
pisb --agent claude --model opus --effort low
pisb --agent claude -- --permission-mode plan
```

This starts native Claude Code, NOT Pi's Anthropic provider. Bare pisb remains Pi + CommandCode GOAT; Pi's /model still switches among its three configured providers. No new shell function/reload is required.

All agents/providers use ONE versioned image:
`docker.io/local/agent-sbx-base:pi-1.4.0-claude-2.1.317`, same image content as the tested candidate (ID sha256:8fe6356de6404564df79d9a4a9964b4d662dc7ad32edb9c7df1b7699868d8b0b). Old images/tags retained. Pi1.4.0, CC0.7.3, Claude2.1.317, basic tools, private Docker/Compose.

Default native model alias **sonnet**, effort **low**; tested actual model claude-sonnet-5-5. Edit claude_model/claude_effort in defaults.json; Pi fields are separate. Native models may require thinking, so Pi --thinking off is neither passed nor promised to disable it. --provider/--thinking are Pi-only; --effort is Claude-only.

Same 10 CPUs/24 GiB, fresh UUID/--rm, intended project only. Default native permissions are bypassPermissions, like Docker's native-Claude default; this does not protect the writable project from destructive edits. Native --permission-mode after -- can override it.

## Authentication already completed

The user privately ran bin/pisb-claude-setup: official pinned Mac setup-token in isolated temporary HOME/CLAUDE_CONFIG_DIR, then hidden host sbx input. Assistant tools NEVER executed token generation, received the token, opened old auth files or printed codes/URLs. No global install/PATH/dotfile/admin change.

The one-year token is in the HOST secret manager, exact **api.anthropic.com** custom substitution. Guest CLAUDE_CODE_OAUTH_TOKEN is ONLY the public sk-ant-oat01-pisb-ID placeholder. Public seed is version/id only; verified marker binds the same namespace. No credential is baked/copied into a file/image/flag/project, and no host ~/.claude/~/.pi/.claude-docker-config mount.

The guest wrapper:

1. Rejects any value other than the reconstructed known public placeholder BEFORE native CLI/model startup.
2. Clears inherited API-key/bearer/alternate-provider/profile routes and Node debug/loader options.
3. Requires auth status oauth_token / firstParty, not api_key; this is a mode check, not token validity by itself.
4. Pins forceLoginMethod=claudeai plus host-managed provider routing; project/local auth overrides cannot silently switch to API billing. Native --settings is launcher-managed, --bare is forbidden because it ignores OAuth. Background/cloud/login/install/debug overrides are blocked; no guest login.

Actual successful model/tool tests prove the real proxy/token route; not just auth-status truthiness.

## Current verified results

- Tiny reply exactly Claude subscription sandbox OK, tools disabled, result success/is_error=false, oauth_token/firstParty, Sonnet5.5, requested effort low.
- Exactly ONE no-I/O local MCP tool mcp__pisb_probe__verify, then PISB_CLAUDE_TOOL_OK_1618. No shell/file/network/credential access in that tool. Native MCP support with setup-token proved.
- Both fresh 10-CPU/24-GiB auth guests automatically removed. Report .run/checks/claude-auth-live.json. No HTTP debug headers/body or arbitrary errors saved. Native result success is authoritative; exact HTTP request count/status was not instrumented.
- Fresh-shell PRODUCTION `pisb --agent claude` passed without explicit model/effort overrides. No tools; model returned BOTH verification markers found only in the already loaded parent environment and project CLAUDE.md, proving discovery of both. Project file hash unchanged. Report .run/checks/claude-production-live.json.
- Production CC, OR and legacy Codex reply regressions + default CC /model legacy availability passed on SAME shared image, all removed. Report .run/checks/selector-live.json.
- 114 unit tests pass: fake credential/bootstrap checks, agent-specific argument/default/readiness routing, shared-image/distinct-context rendering, workspace protections. Unit tests never authenticate.

Two production integration findings were fixed in bounded steps:

- Exact kit name claude collided with built-in command dispatch and did not run the custom guard; renamed descriptor **native-claude**, keeping directory/selector unchanged. Version-only check then proved guarded entrypoint.
- Production context probe incorrectly supplied --setting-sources user, excluding project/ancestor instruction sources; removing that TEST-only restriction proved both contexts. Normal production always keeps project instructions.

## Instructions and isolation

Thin native kit renders common + flavors/claude/CLAUDE.md outside the project mount, using CLAUDE.md by design. Existing project files are not overwritten. Current Claude versions may also support AGENTS.md fallback, but this setup does not depend on it. Parent-to-project context order was verified.

Shared skills/SSH forwarding remain off; network policy remains independent/accepted allow-all. Private Docker/Compose never use host socket. All sessions/config/cache/Docker data are private to the disposable guest; only project edits survive exit. Native background sessions cannot outlive guest removal.

Existing old Docker launcher/store stays untouched. Related on-disk claudedc maps ~/.claude-docker-config as its Docker HOME; only source/mount definitions and file-existence metadata were inspected, never contents. That store and private bootstrap code paths are excluded from new workspace mounts.

## Renewal and feature limits

- setup-token is valid up to one year, subject to account revocation/subscription validity. Manual renewal is needed; no automatic refresh/expiry-boundary success is claimed.
- For deliberate renewal, use the same USER-PRIVATE bin/pisb-claude-setup, or --store-only if you already generated the new token privately. Same public ID targets the same record; never use --value/--token/history/env files/chat. Reverify after account/SDK/config changes; no automatic deletion.
- Token supports model/coding requests, not Remote Control establishment or claude.ai connector fetching. Local MCP works. Do not use --bare to bypass this; it would require API-key billing.
- Native auto-updates are disabled in pinned image; deliberate upgrades are separate. Actual long-term expiry, websocket details, crash cleanup and interactive first-run trust/welcome screens are not exhaustively scripted.

## Artifacts / provenance

Official 2.1.317 linux-arm64/darwin-arm64 tarballs matched npm SHA-512; extracted binaries have pinned SHA-256. No npm installer/postinstall scripts executed. Public lock: flavors/base/claude-lock.json. Approved private Mac binary: ~/.local/share/agent-sbx-bootstrap/claude/2.1.317/claude; hash-checked before private use, not in PATH.

Base build/candidate/fake checks: flavors/base/README.md, .run/images/claude-base-build.json, .run/checks/claude-candidate-mock.json and claude-candidate-live.json. Fake auth status does NOT verify entitlement; real proofs above do. See NOTES.md for chronology and official docs links.

Document/data/OCR/media tooling is now available in FULL (including Chromium/Playwright; no LibreOffice/TeX/ASR); semantic-search integration remains excluded. See layers/README.md for actual format/tier tests and limits.

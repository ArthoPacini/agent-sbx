# Native Claude Code profile — verified

Now supports raw/base/full tiers (default base), shared with Pi. Runtime image and instruction overlays come from layers/tiers.json, not the historical foundation tag below. FULL includes docs/data/OCR/media, not LibreOffice. See ../../layers/README.md.

```sh
pisb --agent claude
pisb --agent claude --model opus --effort low
pisb --agent claude -- --permission-mode plan
```

Original shared foundation: `docker.io/local/agent-sbx-base:pi-1.4.0-claude-2.1.317`. Current tier images remain shared with Pi and now bundle inactive Paseo; native Claude still uses its terminal entrypoint. Live cache/recovery details: ../../IMAGES.md. Default native model sonnet/effort low; actual Sonnet5.5 reply and one harmless MCP tool round trip passed. 10 CPUs/24 GiB, fresh UUID/--rm. No native Codex CLI or per-provider image.

Descriptor NAME is native-claude (not built-in claude): using exact built-in name caused command dispatch to skip the custom guarded entrypoint. Flavour directory and user selector remain claude. Native CLAUDE.md environment + existing project instructions both proved loaded without tool reads; shared project file hash unchanged.

Guest-only node wrapper validates the known OAuth placeholder, clears competing credential routes, requires oauth_token/firstParty and pins subscription policy. No host configuration/auth mount, guest login, actual token in image/args/files, API-key billing fallback or unsafe debug output. Wrapper requires the namespace-bound readiness marker through the host launcher.

Native permission default bypassPermissions applies inside the isolated guest but does NOT protect the writable project from destructive actions; use plan/manual mode as needed. Pi provider/thinking flags are rejected; Claude uses native model/effort. Bare/background/cloud/login/install/auth-policy overrides are forbidden for this disposable subscription profile.

Auto-updates disabled, private Docker/Compose inherited. Runtime data disappears on exit; intended project files persist. The one-year token has manual renewal and cannot establish Remote Control/fetch claude.ai connectors; local MCP works. No host MCP/semantic-search config imported.

[Full auth/proofs/renewal](../../CLAUDE_CODE.md), [shared base](../base/README.md), [running notes](../../NOTES.md). 125 unit tests plus live production context and Pi-provider regressions pass. Use --tools full for docs/OCR/media; limits are in selected-tier guidance.

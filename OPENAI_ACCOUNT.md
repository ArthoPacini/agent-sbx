# Modern OpenAI OAuth — optional, NOT the active account flow

**The user's existing LEGACY Codex account is now VERIFIED and enabled.** See [CODEX_ACCOUNT.md](CODEX_ACCOUNT.md). No modern OpenAI login is needed for it.

Current working commands:

```sh
pisb                         # CommandCode GOAT
pisb --provider openrouter
pisb --provider chatgpt       # Pi + existing legacy openai-codex OAuth
pisb --provider codex         # Alias, NOT a Codex CLI
```

## Two grants, not interchangeable

- Active legacy: provider **openai-codex**, model **openai-codex/gpt-6.1-sol**, chatgpt.com/backend-api/codex/responses. Requires local account metadata; runtime uses a dummy-only guest OAuth facade and two host-only header substitutions.
- Optional modern: provider **openai**, model **openai/gpt-6.1-sol**, api.openai.com/v1. Uses issued OAuth client IDs and direct-token scopes. It is not the same grant or an automatic fallback.

The earlier modern registration failed because user-private metadata showed openai not_ready/credentials_not_configured, while openai-codex was ready/oauth. This was not evidence that the existing legacy login/token was broken. The user chose to retain legacy rather than add a modern grant.

The launcher was subsequently migrated to legacy. Friendly openai/ model prefixes are now rejected with a grant-mismatch explanation, NOT silently renamed. Native Pi arguments after -- remain advanced passthrough; that does not configure/authenticate an absent modern grant.

## Retained research utility — do not run for normal legacy use

`bin/pisb-register-chatgpt` is the earlier OPTIONAL modern-flow registration utility, despite its historical name. It is NOT needed to use current `pisb --provider chatgpt` and is not a per-guest task.

If the user later explicitly wants modern support, re-review the installed SDK/docs and this utility before using it:

- Immutable host callback imports trusted installed Node/Pi SDK, pins reviewed HOST SDK 0.99.1, modelsPath:null, no settings/extensions/discovery/catalog refresh.
- Stored openai OAuth only; no API-key fallback or guest real bearer. Token/account/errors must never be printed/read by assistant tools.
- Normal host manager requests 10m minimum validity, 5m sbx cache. Private host refresh may update the existing host OAuth store; nothing is mounted/copied to a guest.
- Exact api.openai.com custom header substitution with a guest OPENAI_API_KEY placeholder. Source-level non-sk detection was confirmed in the actual guest Pi 1.4.0 image; modern REAL inference was NOT tested.
- Fake-store tests passed. Native direct-grant entitlement, model calls and elapsed expiry/refresh remain unverified for MODERN, not legacy.

Any future modern profile needs a SEPARATE readiness marker/model-prefix contract, for example modern-openai-verified.json. Do not overwrite the active legacy chatgpt-verified.json marker or blindly swap host/client/scopes.

## Safe private diagnostics

On the HOST only, these omit credentials and disable OAuth refresh:

```sh
PI_CODING_AGENT_DIR="$HOME/.pi/agent" /opt/homebrew/bin/pi auth check --provider openai --json --no-refresh
PI_CODING_AGENT_DIR="$HOME/.pi/agent" /opt/homebrew/bin/pi auth check --provider openai-codex --json --no-refresh
```

Report only status/authType/reason. Never add --credentials/--show-error, manually print tokens, copy auth files or run /login in a sandbox. If modern is deliberately approved later, HOST Pi offers OpenAI -> Sign in with ChatGPT; keep legacy configured. No paid API key is requested by that OAuth method, but real entitlement/billing compatibility still needs proof.

Host SDK and guest Pi versions are distinct: 0.99.1 versus 1.4.0. No host upgrade/install was performed to support the existing legacy account. Both installed SDK and all executable/config dependencies of a host resolver must remain outside writable workspace mounts.

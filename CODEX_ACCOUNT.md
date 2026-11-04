# Existing legacy Codex OAuth inside Pi — VERIFIED and enabled

Current raw/base/full tiers all retain this auth. Base is the default; FULL includes document/data/OCR/media tools, no LibreOffice. Current images/guidance: layers/README.md.

## Current choice

The user prefers their already configured **openai-codex (legacy)** login rather than creating a separate modern openai login. The legacy bridge is now live-verified and enabled. No separate modern login, API-key purchase, host installation, standalone Codex CLI or image rebuild was needed. Real gpt-6.1-sol response/tool/SSE access passed; elapsed-time refresh/expiry boundaries have NOT been live-tested.

**Do not follow the earlier request to log into modern OpenAI for this path.** Keep the existing Codex login. Working bare pisb (CommandCode) and OpenRouter remain unchanged.

## Registration completed — do not repeat per guest

The user already ran this ON THE MAC. Keep it for deliberate re-registration/review after account or host SDK changes, not ordinary launches:

```sh
python3 "$HOME/Code/agent-docker-sandbox/bin/pisb-register-codex"
```

The utility registers TWO host command sources against exact **chatgpt.com**:

| Guest environment | Guest value | Host-only replacement |
| --- | --- | --- |
| PISB_CODEX_BEARER | Fabricated unsigned JWT-shaped placeholder | Current real legacy OAuth bearer |
| PISB_CODEX_ACCOUNT | Fabricated account marker | Account ID extracted privately from that real bearer |

Only sbx's private host backend consumes resolver stdout. The registration utility never captures/tees a real token/account value. Sbx may print the fabricated placeholders; they are NOT real credentials. Reply only **connected** once both registrations succeed, or say which source number failed—no token, auth-file content, callback URL or resolver output.

Do not add --show-error/--no-verify. If source 2 fails after source 1 succeeds, keep the public placeholder-ID file and retry the SAME utility after diagnosis. Existing IDs are stable, so a retry updates the same placeholders rather than deliberately generating another pair. Nothing is automatically deleted.

## Trust and refresh

- Persistent callbacks are literal command/code strings stored in sbx, NOT a helper path from this writable repo.
- Trusted installed Node and Pi SDK under /opt/homebrew; inspected host SDK **0.99.1** is pinned in both registration and callback. SDK changes fail closed until reviewed/fake-tested.
- Uses the host's native credential manager for **stored openai-codex OAuth only**, min token validity 10m, cache interval 5m. API-key records/modern grants cannot silently substitute.
- modelsPath:null, no user models/settings/extensions/discovery. Node injection/debug options and the OpenAI API-key fallback are cleared.
- Account extraction happens INSIDE the private host callback, following the same JWT claim used by Pi's legacy client. Neither the real token nor real account ID is copied to a guest/project/image/command flag by this utility.
- Normal SDK refresh may update the user's existing private HOST auth store. No host ~/.pi mount/copy or guest /login. No actual host auth store was opened/resolved by assistant tools during preparation.
- Callbacks reject guest masks if accidentally supplied as host credentials, suppress raw errors and only target exact chatgpt.com header substitution.

`.run/auth/codex-placeholder-id.json` contains ONLY version + random public ID. It cannot encode an arbitrary real bearer; placeholders are reconstructed with fixed dummy-only fields and a deliberately invalid signature. No actual account ID belongs in that file.

These custom records are GLOBAL to new local guests, as with existing custom credentials. Header substitution protects values, not per-agent spending or endpoint authorization. Keep the accepted network policy independent; no global policy was reset/changed.

The two host caches use the same native store. Normal refresh keeps account identity stable. Deliberately switching host accounts can cause a temporary bearer/account-cache mismatch; re-register/reverify the pair after such a switch rather than claiming atomic cross-source account switching.

## Why the guest facade is necessary

The actual guest Pi 1.4 legacy adapter:

1. Requires OAuth configuration; --api-key alone does not configure this provider.
2. Decodes the bearer-shaped value locally for https://api.openai.com/auth.chatgpt_account_id.
3. Sends Authorization plus chatgpt-account-id to /backend-api/codex/responses.

The runtime now creates an explicitly FABRICATED OAuth record in the fresh guest's private home: access = dummy bearer, accountId = dummy marker, refresh = nonfunctional HOST_MANAGED marker, far-future synthetic expires. This is not a copied host auth file, real token or guest login. It prevents guest refresh attempts; the HOST refreshes real credentials independently. Proxy substitution replaces BOTH headers outside the guest.

A network-disabled, mountless Docker check against the ACTUAL image verified this path using only fake metadata and a loopback HTTP mock. Native Pi accepted the dummy OAuth facade, decoded the dummy account marker and sent matching headers to the expected path using SSE. The mock deliberately returned 400; no real inference happened. Pi can exit zero even on that mock error, so upcoming real tests MUST inspect response status and assistant stopReason/result, not exit code alone.

Safe report: `.run/checks/codex-mask-image.json`. Seven fake-store broker tests cover bearer/account callbacks, OAuth-only grant selection, mask rejection, immutable sources and SDK/public-ID validation; five additional bootstrap tests cover optional absence, required-pair refusal, unexpected-value refusal, dummy-only records/mode/preservation and symlink refusal. Full suite now **114 PASS**, including native Claude agent routing/rendering/readiness and workspace guards. Both agents use the same verified Pi+Claude image; legacy Pi behaviour preserved.

## Working runtime and live results

```sh
pisb --provider chatgpt
pisb --provider codex       # same Pi profile, not a Codex binary
```

- Default model: **openai-codex/gpt-6.1-sol** in defaults.json. Shared thinking off is clamped by Pi to supported levels; this model cannot fully disable thinking. Explicit low was directly verified.
- The common kit renders guest/codex-bootstrap.mjs and SSE settings into the GUEST only. With both valid masks it prepares the dummy facade; when absent it does not block other providers. Legacy-selected launches require the pair and verify its public namespace. No new image build.
- Legacy models are available via /model even when starting with bare pisb/CommandCode: availability was checked in a fresh default session.
- Ordinary account launches require the verified chatgpt.com/openai-codex OAuth marker bound to the public placeholder ID, written only AFTER the live proof. Metadata is not an authorization/spending firewall.
- Host-only secret NAMES matched BOTH reconstructed masks. Test guests checked the pair BEFORE Pi/model requests.
- Tiny reply: Legacy Codex sandbox OK; HTTP 200 once. No tools.
- Harmless fixed tool: exactly once, no I/O; PISB_CODEX_TOOL_OK_3141; HTTP 200 twice for the round trip. Only that tool active.
- Native provider/model, low thinking and SSE /backend-api/codex/responses directly observed. Both 10-CPU/24-GiB guests removed automatically.
- Fresh-shell PRODUCTION launcher passed with NO explicit model/thinking flags: pisb --provider chatgpt -> openai-codex/gpt-6.1-sol, Selector Codex OK, auto-removal. CC/OR production regressions also passed.

Safe reports: `.run/checks/codex-auth-live.json`, `.run/checks/selector-live.json`. No raw headers, arbitrary failed body/error, real bearer/account values or credential files are saved there. Unit tests use FAKE stores only; explicit live scripts spend real account usage and are not ordinary unit tests.

CommandCode stays the default, resources 10 CPUs/24g and fresh --rm remain, old aliases/images untouched. No actual elapsed-time expiry/refresh boundary, host-crash cleanup or websocket transport success is claimed. Native Claude is now separately verified/enabled on the same image; docs/OCR/media are available in FULL, with documented Office/browser limits. Modern openai is a DIFFERENT optional grant, not a fallback; friendly openai/ model IDs are rejected rather than silently rewritten to legacy.

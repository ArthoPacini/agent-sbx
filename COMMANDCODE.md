# CommandCode integration — authenticated GOAT CLI/tool tests passed

## Status

The old persistent `pisb-tools-check` guest was removed with explicit user approval and its expected ID was checked first. sbx lists no remaining sandboxes.

The optional pinned provider is built into a SEPARATE image and imported. Pi 1.4.0 extension loading/public discovery passed, and the user then privately stored the GOAT credential. Two authenticated actual Pi CLI tests passed: tiny DeepSeek response and one harmless tool round trip, native /provider/v1/chat/completions with HTTP 200, thinking off, known generated placeholder verified BEFORE Pi started, and automatic removal of both 10-CPU/24-GiB guests. All 25 unit tests pass. No real key was read by the assistant or copied into an image/host mount. The approved pisb-commandcode shortcut and separate commandcode_model field passed a fresh-shell production-image test. Phase 5B subsequently made BARE pisb default to CommandCode as requested; OpenRouter remains available through pisb --provider openrouter and the pisb-tools compatibility shortcut. All Pi selections share this cached image; no experimental sbx model features are used. See [flavour status](flavors/pi-commandcode/README.md).

## What is installed on the host

- Package: **pi-commandcode-provider 0.7.3**.
- Source: `~/.pi/agent/npm/node_modules/pi-commandcode-provider/`.
- Entry point: `index.ts`, declared by package.json's `pi.extensions`.
- Upstream: https://github.com/patlux/pi-commandcode-provider
- MIT-licensed, unofficial/community-maintained integration, not an official Command Code integration.
- The inspected package declares Pi/Pi-AI as optional peer dependencies and no runtime dependencies; don't bundle another Pi runtime into the image.
- Installed-source fingerprints (not proof of registry-artifact identity):
  - index.ts SHA256: `a6031864e1d0693575b1526b3bda75d0e1972edc3da2ab6479525bdddddf210b`.
  - package.json SHA256: `7124a8c0dbcb1b5c89d3088647418f7ed21d04063e2edfc78c402321f6750734`.

Finding the package proves it is installed, not that an independently launched host Pi has it enabled. Host settings/auth files were not opened to determine activation.

## Provider, model and credential metadata

| Item | Confirmed from source/docs |
| --- | --- |
| Pi provider ID | `commandcode` |
| Primary environment variable | `COMMAND_CODE_API_KEY` |
| Legacy environment alias | `COMMANDCODE_API_KEY` |
| Runtime API hostname | `api.commandcode.ai` |
| Provider API base | `https://api.commandcode.ai/provider/v1` |
| Public model discovery | `GET /provider/v1/models` |
| DeepSeek Flash Pi identifier | `commandcode/deepseek/deepseek-v4-flash` |
| Models cache | `<guest-agent-dir>/commandcode-models.json` |
| Optional ZDR toggle | `CMD_ZDR=1` (legacy `COMMANDCODE_ZDR=1`) |

`src/api-key.ts` checks the primary/legacy environment variables FIRST, then falls back to auth files under ~/.commandcode, ~/.pi and ~/.omp. Those actual credential files were NOT read. Supplying the sandbox's placeholder environment before extension loading avoids needing any host auth mount or `/login`.

The source's `pickCommandCodeApiKey` rejects only literal unresolved ENVIRONMENT VARIABLE NAMES and empty values. It does NOT reject `proxy-managed` or generated custom-secret placeholders. This is source-level compatibility evidence; real proxy injection still requires an empirical sandbox test.

## Transport and subscription compatibility

The extension initially uses Pi's native OpenAI/Anthropic-compatible Provider API adapters. Its router changes to `/alpha/generate` ONLY on HTTP 403 with error code `upgrade_required`; it does not fall back for arbitrary 401/403/429/network errors.

Official current documentation says:

- GOAT, Pro, Max, Team and Provider plans can use the public Provider API, subject to their own credits/model entitlements.
- Go is the exception and receives `403 upgrade_required` on that API.
- The extension supports Go through the legacy CLI `/alpha/generate` path. That route is not documented as a public Provider API, so treat it as an unofficial/less-stable integration and explicitly test it if the user's plan is Go.

The user confirmed **GOAT**, already working through this extension on host Pi. A separate Provider/pay-as-you-go plan is NOT needed. Here, “API” describes HTTP transport, not a requirement to buy another billing tier; GOAT credits/quotas/model entitlements apply. Authenticated sandbox tests now confirm the supplied credential works on the native supported route, with no legacy fallback.

The legacy generate source sends CLI metadata, including a project slug and `x-taste-learning: true`. Header semantics/retention must not be guessed. Official ZDR documentation describes `CMD_ZDR=1`/`x-cmd-zdr: 1`; enabling it can reject unsupported models or change routing/cost. It was NOT enabled in this investigation.

## Network and secret-proxy design

All inspected inference, model discovery and quota/usage calls target the same API host:

- `/provider/v1/models`
- `/provider/v1/chat/completions` and `/provider/v1/messages`
- `/alpha/generate` for the legacy fallback
- `/alpha/whoami`, `/alpha/billing/credits`, `/alpha/billing/subscriptions`, `/alpha/usage/summary`

Minimal runtime destination: **api.commandcode.ai:443**. `commandcode.ai` is used for web/browser login; that login workflow is not needed or allowed inside these sandboxes. No domain wildcards/global policy changes are needed for the proposed integration.

Auth uses HTTP headers, which suits sbx's host-side proxy. Native OpenAI and legacy/quota paths use Bearer authorization; native Anthropic adapters can use x-api-key. Test the selected routes rather than assuming a single header injection recipe covers every model.

Two documented wiring options need choosing/testing:

1. A kit-declared service (for example `commandcode`) with `COMMAND_CODE_API_KEY`, proxyManaged true, and exact API-host/header rules. Docker recommends this normal service-based flow when applicable; it provides a private host-side `sbx secret set` prompt.
2. Experimental `sbx secret set-custom`, targeting `api.commandcode.ai` and `COMMAND_CODE_API_KEY`. Its replacement works in outbound HTTP request HEADERS, not request bodies, and can fit both Bearer/x-api-key placeholders.

The implementation selected experimental set-custom header substitution for the exact API host/env. Its private prompt was empirically verified with an UNUSED dummy hostname/env: omitted-value invocation waits for input with terminal ECHO disabled. Zero input bytes were sent; the secret-name inventory remained unchanged. One cancellation harness stalled; bounded cleanup of only its own dummy CLI fixed the probe, and diagnostics found no leftover process or new secret. No real CommandCode secret has been stored by the assistant.

The user HAS RUN `sbx secret set-custom --host api.commandcode.ai --env COMMAND_CODE_API_KEY` PRIVATELY ON THE HOST and confirmed storage. No repeat registration is needed per disposable guest. Interactive private entry was tested because public examples do not fully document it; no invented stdin flags were used. Never put a real value in --token/--value, env/defaults/image files, shell history or chat. Do not execute host credential resolver code from a writable workspace or import host auth files into a guest.

Custom secrets apply globally to new local guests by default, but replace placeholders only in HTTP headers to the exact target host. This protects the value, not per-flavour usage/spending. No global network change was made.

## Public checks performed

- Official Provider API docs fetched from the discovered link https://commandcode.ai/docs/provider (initial guessed root llms/overview URLs were 404; actual path was found through the public pricing page).
- https://api.commandcode.ai/provider/v1/models was fetched WITHOUT credentials. It returned 95 models, including `deepseek/deepseek-v4-flash`, its vision/fast variants, and v4.1 Flash variants.
- Public catalog reachability is a HOST read-only check, not proof of guest networking, authentication, subscription allowance or successful model generation.
- Initial secret-name inventory contained only openrouter. After user-side registration it includes one generated custom-secret NAME as well. Only names were inspected; no stored value was read.

Relevant references inspected completely where applicable:

- Installed extension README, package.json, index.ts; API-key selector, model discovery, runtime, transport router and quota source; relevant generate/converter sections.
- Extension CHANGELOG, CONTRIBUTING and RELEASE documentation. Development helpers/tests that authenticate or copy existing credentials were NOT executed.
- Installed Pi extension, custom-provider, provider-authentication and package docs.
- Docker credentials docs plus `sbx secret set-custom --help`.

## Implementation progress

1. GOAT confirmed; no separate Provider plan required.
2. DONE: separate pi-commandcode image based on verified tools image, pinned extension 0.7.3; public tarball SHA-512 and all 22 reviewed source-file matches verified. Only index/src/package/license extracted; no npm scripts, dev auth helpers or host auth/cache files copied.
3. DONE: helper recognizes pi-commandcode and retains resource/lifecycle behaviour. The approved new shell shortcut chooses its own commandcode_model field; model still controls OpenRouter for the original two commands. No legacy alias/function change.
4. DONE: safe prompt verification and user-private GOAT credential registration. Placeholder/name match verified before every authenticated test; no real value inspected.
5. DONE: catalogue (95 models), tiny native GOAT reply, one fixed no-IO tool call/round trip, actual Pi thinking OFF and tool selection, HTTP 200 native requests, no legacy route attempted, 10 CPUs / 24,576 MiB and cleanup. Three authenticated inference requests total, no retries; zero quota/account calls. Probe records only safe metadata. Report: .run/checks/commandcode-auth-live.json.
6. DONE after explicit approval of the displayed diff: pisb-commandcode function plus commandcode_model default. 28 unit tests, repeated module-only sourcing, fresh login-shell discovery, and a LIVE PRODUCTION shortcut call without model/thinking flags all passed. It replied CommandCode shortcut OK via commandcode/deepseek/deepseek-v4-flash at 10 CPUs/24 GiB; guest removed. Report: .run/checks/commandcode-shortcut-live.json. No image rebuild or secret re-registration needed.

First-start catalog discovery is network-dependent (bounded to 10 seconds). Disposable guests lose their catalog cache on exit. A non-secret image-bundled catalog could be considered later for offline startup, but no host cache file was read/copied and no offline feature was started here.

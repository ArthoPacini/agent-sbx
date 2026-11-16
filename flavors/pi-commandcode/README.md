# pi-commandcode — authenticated GOAT tests passed

Current images/guidance are selected via raw/base/full registry layers/tiers.json; both agents work in each tier. Base is default; FULL now includes docs/data/OCR/media. The original foundation history below remains provenance. See ../../layers/README.md.

This Pi profile uses the VERIFIED SHARED Pi+Claude base: tools, pinned CC extension, native OpenRouter/DeepSeek/OpenAI legacy providers and Claude Code binary. Bare pisb defaults to CommandCode, --provider openrouter and pisb-tools select OpenRouter, and pisb-commandcode remains a GOAT shortcut. The original shared foundation was docker.io/local/agent-sbx-base:pi-1.4.0-claude-2.1.317. Current versioned tiers bundle Paseo and use live sbx availability checks; terminal/Paseo share a tier image. See ../../IMAGES.md.

## Use now, from your project folder

```zsh
source ~/.config/zsh/55-pisb.zsh
cd /path/to/project
pisb-commandcode
```

This creates a fresh 10-CPU/24-GiB sandbox and removes it when Pi exits. Resource overrides go before `--`; Pi overrides go after it. No host ~/.pi mount or sandbox `/login`.

Edit defaults.json: provider chooses bare pisb's default; commandcode_model, model, deepseek_model and chatgpt_model hold each profile's default model. Thinking/CPU/RAM remain shared. Friendly launcher selectors and model/thinking overrides now work BEFORE --; native Pi arguments go after it. ChatGPT/codex now selects verified legacy OAuth inside Pi, and is also available with /model. The renderer injects only guest bootstrap code and SSE settings; the OAuth facade contains fabricated values only. Native Claude is verified/enabled as a separate agent; docs/ocr now alias the FULL tool tier. See [CODEX_ACCOUNT.md](../../CODEX_ACCOUNT.md).

## Verified

- Public `pi-commandcode-provider@0.7.3` artifact passed registry SHA-512 integrity verification; all 22 source files matched the reviewed host package.
- Image contains only provider index/src/package metadata/license, not credentials, host Pi configuration, development auth helpers, npm scripts or duplicate Pi runtimes.
- Built/imported `docker.io/local/agent-sbx-pi-commandcode:dev`, based on unchanged tools parent c96a7521d53c.
- At this historical verification stage, 125 unit tests passed. Pi 1.4.0 extension loading/public model discovery passed (95 models, including DeepSeek V4 Flash).
- The user privately registered the GOAT key through sbx custom-secret storage; the assistant never read it.
- Two REAL authenticated Pi CLI tests passed in separate disposable 10-CPU/24-GiB guests:
  1. Reply exactly `GOAT sandbox OK`, no tools.
  2. One fixed no-IO probe tool call, then reply `PISB_COMMANDCODE_TOOL_OK_2718`.
- Native `/provider/v1/chat/completions` was observed with HTTP 200: one generation request for the first test, two for the tool round trip. No retries or legacy `/alpha/generate` fallback.
- Pi reported provider commandcode, model deepseek/deepseek-v4-flash, thinking OFF; active tools were none or only the fixed test probe as intended.
- Guest env matched the known host-registered GENERATED PLACEHOLDER before Pi started. Unexpected values would have been withheld and blocked before a model call. No real key printed/read/copied.
- Both authenticated guests automatically removed; final sbx inventory empty. No unrelated guest, image, host dotfile or network-policy change.

Reports: `.run/checks/commandcode-auth-live.json`, `.run/checks/commandcode-catalog-live.json`, `.run/images/pi-commandcode-build.json`, plus safe per-test fixture reports. No headers, token values, payload content or account details are recorded.

The authentication probe uses a test-only kit wrapper and test-only extension to guard the placeholder, restrict tools, inspect URL paths/HTTP statuses and refuse the legacy route. It runs the actual Pi CLI and unmodified pinned provider. These probes/retry-disabled test settings are NOT installed in the production image/kit; normal usage keeps upstream behaviour and standard tools.

## Same GOAT subscription, no separate Provider plan

Provider ID: `commandcode`. Model example: `commandcode/deepseek/deepseek-v4-flash`. Your existing GOAT credential/credits/quotas apply. "API" describes the extension's HTTP transport, not a separate billing tier; no Anthropic API key is needed.

GOAT's supported native route was verified without using the unofficial Go-plan CLI fallback. Production extension fallback behaviour itself was not modified.

## Credentials — registration completed, do not repeat per guest

The user already ran this on the Mac host:

```sh
sbx secret set-custom --host api.commandcode.ai --env COMMAND_CODE_API_KEY
```

No further key entry is needed for ordinary new sandboxes. Do not put a real value in --token/--value, environment/defaults files, images, logs or chat. Never copy host auth files into a guest or run `/login` there.

Omitted-value interactive entry was empirically verified with a dummy host and terminal ECHO disabled, zero bytes entered and unchanged secret inventory. It was checked because public examples do not fully document the prompt.

The global custom-secret record makes a generated PLACEHOLDER available to new local guests. The HOST proxy replaces it only in HTTP headers addressed to EXACTLY api.commandcode.ai; it is not body replacement. It protects the value, not per-flavour spending. Do not assume one flavour cannot use another globally available API host just because the real key is hidden.

## Reproduce checks only when deliberately authorized

```sh
python3 -m unittest discover -s checks -p 'test_*.py' -v
python3 bin/pisb-prepare-kit pi-commandcode
sbx kit validate "$PWD/.run/kits/pi-commandcode" --offline
python3 checks/commandcode-catalog-live.py  # public catalog only
# The next script makes THREE real GOAT inference requests total:
python3 checks/commandcode-auth-live.py
```

The authenticated test makes small real requests against GOAT usage, not free mock calls. It disables retries/compaction/cache warming in its temporary guest-only settings, uses no shell/file tool, and never logs arbitrary failed response details. It stops before further tests if the first phase fails.

First-start catalog discovery is network-dependent (extension timeout 10 seconds), and guest-private cache/sessions/settings disappear on removal. No host cache was copied and offline startup is not claimed. Image/Pi pinning beyond recorded build metadata remains backlog.

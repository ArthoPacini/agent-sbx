# pi-commandcode flavour

This is the verified basic-tools Pi environment plus the reviewed `pi-commandcode-provider` extension pinned to version 0.7.3. The raw runtime/private Docker and agent binaries are shared. Installed extra tools depend on selected raw/base/full tier; see its capability sections. No unrelated host extensions/config are imported.

The preceding raw/base/full capability sections are the canonical selected-tier tool inventory for both agents. Do not infer the active provider from this historical flavour name; follow the actual model selected by the host/session.

## CommandCode and GOAT

- The provider is `commandcode`. The user has a GOAT subscription, NOT a separate Provider/pay-as-you-go plan. The extension's HTTP API transport can use GOAT entitlements; do not recommend buying another plan merely to use this integration.
- Credentials belong to the host proxy. `COMMAND_CODE_API_KEY` must contain only the proxy's placeholder inside the guest. Never recover real credentials from auth files, dump environment values or run `/login` here.
- Requests target `api.commandcode.ai`; no Anthropic API key is required to use models through CommandCode.
- Model availability and quota depend on the user's subscription. Do not assume a model with zero displayed estimated cost is free.
- Useful extension commands are `/commandcode-status`, `/commandcode-refresh`, and `/commandcode-quota`. Status diagnostics are redacted; quota can show account/plan/key NAME metadata, not a key value. Do not paste sensitive account details into project files or logs.
- First-start model discovery needs network access. The guest-local model cache disappears when this disposable sandbox exits. Do not solve this by mounting host ~/.pi or copying host auth/cache files.

## Defaults and tools

- This image is the shared Pi/Claude base for all configured Pi providers and the native Claude binary. The host launcher selects a provider and model; bare `pisb` now defaults to CommandCode. `pisb-tools` remains an OpenRouter compatibility shortcut, and `pisb-commandcode` remains a GOAT shortcut. Thinking and resources are shared. Follow the selected model; never try to read host credential/configuration files from an unrelated project.
- The verified `chatgpt` launcher profile (alias `codex`) uses the existing LEGACY `openai-codex` subscription provider, model `openai-codex/gpt-6.1-sol`. It is Pi, not a separate Codex CLI. A guest-only fabricated OAuth facade supplies dummy bearer/account metadata; real values and refresh remain host-proxied for chatgpt.com. Never inspect/dump auth/env values, copy host auth, run `/login` here, or request a separate API key/plan. Modern `openai/` is a DIFFERENT grant, not a fallback. All configured providers are selectable with `/model`; GPT-6.1 Sol cannot disable thinking entirely. Native legacy transport defaults to verified SSE.
- The extension is installed under `/opt/pi-commandcode/` and loaded explicitly by the kit; do not install another Pi runtime or run the extension's development authentication helpers.
- Guest sessions/settings and nested Docker data are disposable. Shared project files persist. Common and project instructions still apply normally.

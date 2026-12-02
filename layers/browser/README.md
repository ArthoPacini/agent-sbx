# FULL browser extension — verified

Current FULL: `docker.io/local/agent-sbx-full:browser-v7`, logical size8,510,493,242 bytes measured on browser-v3. Raw/base image IDs are independent; older FULL tools-v1/v2 and browser-v3..v6 kept. Still THREE presets, no fourth browser tier. `browser-lock.json` records the most recent verified browser build (browser-v5); re-measure after the `gh`/Rust tag bump rebuild.

- Pinned Playwright1.64.1 + dependencies in requirements.lock (hashes, ARM64/Python3.14 binary-only).
- Chromium156.0.8078.4 / revision1248, standard and headless-shell binaries downloaded at BUILD time under /opt/pisb-browsers; no first-use browser download. Browser revision/image metadata in browser-lock.json.
- Incremental Dockerfile FROM tested full tools-v2, apt browser dependencies + NSS tools, Chromium/Playwright, and Mermaid CLI12.2 with a guest-only no-sandbox wrapper. Existing docs/data/OCR/media stack retained.
- CLI **pisb-browser**: URL + bounded DOM text/title/status JSON, optional screenshot/PDF/wait-selector/timeout. Python API via python-docs with playwright.sync_api and pisb_browser.prepare_trust/launch_options for arbitrary navigation/form/click workflows.
- Guest-only proxy configuration (no printed proxy secrets), PUBLIC sandbox CA additions imported into GUEST NSS, strict TLS (ignore_https_errors=False). No --ignore-certificate-errors, host CA changes, policy widening or host Chrome/profile/cookie/extension/debug-socket mounts.
- Browser uses Playwright's default Chromium process flags. It remains inside coding VM, not a perfect extra boundary; writable project/untrusted page content must be treated carefully. Profiles ephemeral; no account login/side effects/download/execute unless authorized.
- No dedicated browser MCP automatically registered: both agents USE browser through their existing Bash and Python/CLI tools. Both did so in the actual live proof.

## Verified

1. Mountless network-disabled Docker local HTTP fixture: navigation/JS, form fill/click, screenshot/PDF, empty fresh cookies, CLI bounded JSON. .run/checks/browser-smoke.json.
2. Actual FULL sbx: same local fixture + example.com HTTPS status200/title/strict verification via sandbox proxy, one public CA imported into guest NSS. Guestcc3b0329-0ca5-4a05-ab77-eef92537ce33 removed,10CPU/24GiB; no model. .run/checks/browser-live.json.
3. REAL agent tools using installed **pisbf**: Pi/CC and native Claude each called only pisb-browser through Bash, obtained undisclosed local page title and saved validated PNG. Guestse44f8adc... and d6b6c4b8... removed; real model usage. .run/checks/browser-agent-live.json.
4. **pisbr** raw and **pisb** base real routing checks still pass, auto-remove. .run/checks/shortcut-routing-live.json.
5. Full DOCX/XLSX/PPTX/PDF/OCR/diagram/media fixture suite re-passed in browser-v3 sbx without model calls. .run/checks/full-format-live.json.
6. **86 unit tests** cover prior tiers plus browser-only overlay/pins, sanitized proxy options, strict/bounded TLS/profile policy and correct additive shell handlers. No browser/auth process in unit tests.

No LibreOffice, TeX, cloud CLIs or large speech/ASR models added. LibreOffice/fidelity/recalculation limits unchanged. No host auth file/value read, real key in image/flags, guest login, old alias removal, image pruning, global network/sbx upgrade or host installation this phase.

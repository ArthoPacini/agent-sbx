# FULL browser extension — verified

Current FULL: `docker.io/local/agent-sbx-full:browser-v8`, logical size8,510,493,242 bytes measured on browser-v3. Raw/base image IDs are independent; older FULL tools-v1/v2 and browser-v3..v7 kept. Still THREE presets, no fourth browser tier. `browser-lock.json` records the most recent verified browser build (browser-v5); re-measure after the `gh`/Rust/Chrome tag bumps.

- Google Chrome Stable159.0.8154.58 (arm64) pinned by versioned `dl.google.com` URL + SHA256 in `chrome-lock.json`; the build verifies the deb checksum before installing. Installed at `/usr/bin/google-chrome-stable` (also `/usr/bin/google-chrome` and the `/usr/bin/chromium` alias) with `CHROME_PATH` exported, because CDP clients such as pi-browser-use/chrome-devtools-mcp probe those paths and never look in Playwright's browser cache. The deb's apt source and daily cron file are removed so a guest `apt-get update` does not contact `dl.google.com`; the deb itself is deleted after install.
- No Firefox/Edge: pi-browser-use and chrome-devtools-mcp drive CDP only; neither browser can be used by that stack. Add them only for a separate, explicit need.
- Chrome's SUID sandbox needs a guest kernel with usable user namespaces, which the sbx VM provides (Playwright Chromium already ran there); nested Docker with a restricted seccomp profile can still need `chromeArgs: ["--no-sandbox"]` in the extension config.

- Pinned Playwright1.65.2 + dependencies in requirements.lock (hashes, ARM64/Python3.14 binary-only).
- Playwright Chromium159.0.8154.6 / revision1255, standard and headless-shell binaries downloaded at BUILD time under /opt/pisb-browsers; no first-use browser download. Browser revision/image metadata in browser-lock.json.
- Incremental Dockerfile FROM the tested documents-v4 foundation: apt browser dependencies + NSS tools, Playwright Chromium, checksum-verified Google Chrome Stable and Mermaid CLI12.2 with a guest-only no-sandbox wrapper. Existing docs/data/OCR/media stack retained.
- CLI **pisb-browser**: URL + bounded DOM text/title/status JSON, optional screenshot/PDF/wait-selector/timeout. Python API via python-docs with playwright.sync_api and pisb_browser.prepare_trust/launch_options for arbitrary navigation/form/click workflows.
- Guest-only proxy configuration (no printed proxy secrets), PUBLIC sandbox CA additions imported into GUEST NSS, strict TLS (ignore_https_errors=False). No --ignore-certificate-errors, host CA changes, policy widening or host Chrome/profile/cookie/extension/debug-socket mounts.
- Playwright uses its default Chromium process flags and pi-browser-use launches Chrome with its own documented flags. Both remain inside coding VM, not a perfect extra boundary; writable project/untrusted page content must be treated carefully. Profiles ephemeral; no account login/side effects/download/execute unless authorized.
- No dedicated browser MCP automatically registered: both agents USE browser through their existing Bash and Python/CLI tools. Both did so in the actual live proof.

## Verified

1. Mountless network-disabled Docker local HTTP fixture: navigation/JS, form fill/click, screenshot/PDF, empty fresh cookies, CLI bounded JSON. .run/checks/browser-smoke.json.
2. Actual FULL sbx: same local fixture + example.com HTTPS status200/title/strict verification via sandbox proxy, one public CA imported into guest NSS. Guestcc3b0329-0ca5-4a05-ab77-eef92537ce33 removed,10CPU/24GiB; no model. .run/checks/browser-live.json.
3. REAL agent tools using installed **pisbf**: Pi/CC and native Claude each called only pisb-browser through Bash, obtained undisclosed local page title and saved validated PNG. Guestse44f8adc... and d6b6c4b8... removed; real model usage. .run/checks/browser-agent-live.json.
4. **pisbr** raw and **pisb** base real routing checks still pass, auto-remove. .run/checks/shortcut-routing-live.json.
5. Full DOCX/XLSX/PPTX/PDF/OCR/diagram/media fixture suite re-passed in browser-v3 sbx without model calls. .run/checks/full-format-live.json.
6. **86 unit tests** cover prior tiers plus browser-only overlay/pins, sanitized proxy options, strict/bounded TLS/profile policy and correct additive shell handlers. No browser/auth process in unit tests.
7. Chrome Stable deb checksum/paths: unit tests assert the pinned `chrome-lock.json` URL/SHA256, the `sha256sum -c -` build gate, `CHROME_PATH` and the `/usr/bin/chromium` alias. The same deb and install steps were run in a disposable Ubuntu 24.04 container: `google-chrome --version` = 159.0.8154.58 and a headless instance exposed CDP on `--remote-debugging-port` with `--user-data-dir` (needed `--no-sandbox` only in that nested-Docker seccomp environment, not in the sbx VM where Playwright Chromium already launches). A live FULL `browser-v8` sbx run of pi-browser-use is still unverified in this change.

No LibreOffice, TeX, cloud CLIs or large speech/ASR models added. LibreOffice/fidelity/recalculation limits unchanged. No host auth file/value read, real key in image/flags, guest login, old alias removal, image pruning, global network/sbx upgrade or host installation this phase.

# Shared agent foundation — verified historical provenance

Current architecture is three cumulative tiers; this directory records the preserved agent/Docker foundation. Current RAW/BASE/FULL runtime tags add bundled, inactive-by-default Paseo; see ../../IMAGES.md. The historical image IDs/proofs below are not cache-availability claims. Utility BASE and document FULL recipes live under layers/. See ../../layers/README.md. Both agents/all Pi providers work in each tier.

Candidate image: `docker.io/local/agent-sbx-base:claude-2.1.317-candidate`

Contains existing Pi 1.4.0, CommandCode 0.7.3, basic tools/private Docker/Compose plus official native Claude Code 2.1.317. REAL subscription reply/tool and production context checks passed; both production agents now use the versioned alias docker.io/local/agent-sbx-base:pi-1.4.0-claude-2.1.317, identical candidate image content. No old tags were overwritten/deleted.

`claude-lock.json` pins public platform tarballs/SHA-512, extracted binary SHA-256 and the cached parent image ID. The build checked the actual parent against that ID, staged ONLY public Linux binary/license/metadata files, and used network-disabled Docker COPY steps—no npm scripts, installer, key/config file or model request.

Staged build context: `.run/builds/claude-base-2.1.317`. Dockerfile is repository-managed; binary artifacts/archive are under `.run`, not source files. Parent tag in the Dockerfile remains mutable outside the verified build; do not claim an unchecked manual rebuild is fully reproducible.

Safe build record: `.run/images/claude-base-build.json`; exported/imported archive `.run/images/agent-sbx-base-claude-2.1.317-candidate.tar` (933,785,600 bytes). Candidate image ID: `sha256:8fe6356de6404564df79d9a4a9964b4d662dc7ad32edb9c7df1b7699868d8b0b`.

Verified without credentials:

- Docker mountless/network-disabled public versions: Pi 1.4.0, Claude 2.1.317.
- Dummy auth status: oauth_token, firstParty. This does NOT prove token validity/entitlement.
- Loopback mock with FAKE token, no network/mounts: native /v1/messages headers use OAuth Bearer, no x-api-key; three controlled mock attempts, zero real inference. Report `.run/checks/claude-candidate-mock.json`.
- Actual candidate sbx VM: Pi/Claude/Compose 5.6.1 versions and FAKE-token mode, 10 CPUs/24 GiB, auto --rm; no real Claude token/model call. Report `.run/checks/claude-candidate-live.json`.

The temporary metadata parser initially failed on Claude's terminal-colored JSON; boolean-only diagnostics identified ANSI formatting, one bounded parser fix stripped colors, then passed. No auth/config workaround or secret inspection.

Native --agent claude is now enabled, sonnet/low defaults. 125 unit tests, native real subscription reply/tool, guarded production context and all three Pi-provider regressions passed on SAME image. Versioned production alias saved/imported as .run/images/agent-sbx-base-pi-1.4.0-claude-2.1.317.tar; candidate/old images kept. Full proofs/renewal/limits: [CLAUDE_CODE.md](../../CLAUDE_CODE.md).

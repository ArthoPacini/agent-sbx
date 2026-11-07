# Optional Paseo interface

**Experimental.** Docker proofs passed the pinned layer, hidden password prompt,
HTTP/WebSocket authentication, web UI, Pi detection, and guarded Pi RPC. The BASE
image is now imported into sbx 0.51.0, and a real production-launcher sbx test
passed loopback publishing, authenticated host access, rendered-instruction
placement, and Ctrl-C automatic guest removal. No model-provider credential
values were read and no model requests were made.

[Paseo](https://github.com/getpaseo/paseo) is a separate CLI/daemon, not a Pi
extension. This mode runs it **inside the disposable guest**, not on your Mac.
Terminal mode remains the default. Initially this integration supports **Pi only**;
native Claude Code keeps its existing terminal launcher.

## Build once, explicitly

Build the normal parent tier first. Then build/import the optional child image:

```sh
pisb-build --target paseo --tier base --dry-run
pisb-build --target paseo --tier base --yes
```

For source/Stow usage without installed shims, run from the checkout:

```sh
python3 bin/pisb-build --target paseo --tier base --dry-run
python3 bin/pisb-build --target paseo --tier base --yes
```

This adds pinned `@getpaseo/cli@0.15.3` with a checked-in npm dependency lock and
`npm ci --ignore-scripts`. No global host npm install, model download, provider
login, existing-tier replacement, or image pruning occurs. Images are named from
the parent reference, dependency lock, and recipe. Build/import requires Docker
and access to local sbx templates. The tested BASE child adds roughly **1.13 GB**
of logical image size (Paseo's npm/native dependencies); none of this enlarges the
normal tiers. If sbx says it is signed out, run `sbx login`
privately on the host first; this is separate from provider authentication.

Use `--tier raw` or `--tier full` for those parents. For an already verified OS
refresh, also pass its `--image-version ID` when building and launching. `--target
all` does **not** include Paseo. New OS refreshes are created through terminal mode
first; their optional Paseo child must then be built explicitly.

**Docker's image store and sbx's cache are separate.** Having the image in
`docker image ls` is not enough. The builder imports it with `sbx template load`
and verifies the exact tag afterward. The launcher checks that same sbx inventory
before asking setup questions or creating session directories. If missing, it
prints the exact build/import command; `--pull never` stays unchanged.

## Choose it in the launcher

```sh
pisbl
```

The picker is now:

**tier → agent/provider → interface → session → instruction profile → image**

Choose **Paseo** in the interface step. After leaving the arrow-key menus, the
terminal asks for:

- Host port: `auto` or an available port from 1024 to 65535.
- Whether to serve Paseo's bundled browser UI (default yes).
- Whether to load the project's executable `.pi` configuration/extensions
  (default **ignore**; `AGENTS.md` instructions still load).
- Confirmation before starting a guest.

These public choices are per launch; they are not saved over your defaults.
Host binding is deliberately **127.0.0.1 only**, relay is **off**, and password
protection is mandatory. There is no LAN/public bind, relay toggle, Tailscale,
arbitrary environment/kit override, or password flag in this initial mode.

## Launch directly

Prompt for the public settings:

```sh
pisb --interface paseo
```

Or declare them explicitly to skip that questionnaire:

```sh
pisb --interface paseo --paseo-port auto --paseo-web-ui on --paseo-project-trust ignore
```

The launcher prints a local address such as `http://127.0.0.1:61234`.
Inside the guest terminal, the official `paseo daemon set-password` command asks
for a temporary connection password twice using hidden input. Only a bcrypt hash
is saved, in **guest-private** config; the real password is not passed in host
flags, host environment variables, URLs, public settings, or build logs.
This password is for the Paseo connection, **not** a model-provider login. Set a
new one for every disposable server. Configure model credentials with host-side
`pisb auth`; do not run provider logins inside Paseo's guest terminals.

Once the server starts, open the printed address in your host browser and enter
the password. Alternatively add that address as a direct connection in an
existing Paseo client. No host Paseo installation is required for the bundled web
UI. Static UI files are public on the loopback origin so the login page can load;
the API and WebSocket require authentication. `/api/health` is an unauthenticated
liveness endpoint.

**Keep the launching terminal open.** Closing a browser/client does not stop the
server. Ctrl-C or normal server exit triggers sbx `--rm`; the guest and its port
mapping should disappear. Abrupt runtime failures can require exact-scope manual
cleanup. This path intentionally does not use background/detached sbx guests.

## How it finds Pi

Paseo normally starts `pi` from PATH and speaks Pi's JSONL RPC protocol. Here its
Pi command points at a guest-only wrapper that:

1. Runs the existing fabricated Codex-facade bootstrap, if configured.
2. Loads the pinned CommandCode extension.
3. Supplies the selected default model/thinking and explicit project-trust choice.
4. Forwards Paseo's RPC/session arguments.

The model/provider credentials still use the existing **host sbx secret proxy**.
No host `~/.pi`, `~/.claude`, SSH, Docker socket, or Paseo home is mounted. The same
rendered environment instructions and optional instruction-profile payload are
retained. The real sbx test found the rendered environment payload on Pi's
ancestor instruction-discovery path. Real model consumption of that context has
not been tested through Paseo. Paseo can override model/thinking through its UI. Other native Paseo agent
providers, Paseo plugins, usage discovery, MCP injection, browser tools, voice,
and dictation start disabled in this integration. This is not the proposed Pi
plugin manager; that remains separate future work.

## Sessions and project paths

- Pi transcripts follow the existing `--sessions persistent|off` choice. Persistent
  transcripts live under `<project>/.pisb/sessions/pi/`.
- Paseo's own UI history, agent mapping, identity, and password hash are guest-only.
  They are **not restored automatically** into the next Paseo guest. Saving a Pi
  transcript is not a promise of Paseo UI resume support.
- Select/create the project in Paseo using its **original absolute host path**,
  which is also its guest mount path. There is no assumed `/workspace`.
- Worktrees or files created elsewhere in the guest disappear with it.
- Native Pi arguments after `--` and launcher resume-last are intentionally
  rejected for Paseo; select sessions through Paseo instead.

## Network boundaries

The daemon listens on `0.0.0.0:6767` **inside the guest** so forwarding can reach
it. sbx publishes that port on an explicit `127.0.0.1:HOST_PORT` on your Mac.
The internal listener is not an instruction to expose the host to your LAN.

An available auto port is selected with a short loopback reservation. If another
process wins the subsequent bind race, startup must fail rather than falling back
to a wider interface. Only one port is published; additional sbx port/env/kit
flags are rejected in Paseo mode. Existing global outbound network policy is
unchanged. Loopback HTTP is not encrypted and is unsuitable for public exposure.

A phone cannot reach your Mac's loopback address directly. Host Tailscale or a
separately reviewed secure forwarding setup could be added later; neither is
configured here. The foreground deployment explicitly disables Paseo's relay.
As always, agents have guest OS permissions; this is deployment configuration,
not a firewall preventing guest code from starting other programs.

## Dependency advisories

The 0.15.3 dependency audit at implementation time reported **10 affected npm
entries: 5 high, 2 moderate, 3 low**, including transitive/package-propagated
findings. They include markdown-it/linkify-it resource exhaustion, MCP SDK
HTTP/OAuth issues, UUID bounds checking, and other transitive findings. These
counts are a point-in-time report, not a claim that all findings are reachable
here or that loopback/password authentication fixes them.

No automatic `npm audit fix`, package downgrade, or unreviewed override was
applied. Keep Paseo optional, isolated, password-protected, and off LAN/public
interfaces. Review upstream updates and the complete dependency tree before
broader deployment. `layers/paseo/package-lock.json` pins the audited snapshot;
updating it requires an explicit rebuild and repeat tests. Third-party licenses
remain with their packages.

## Verification

```sh
python3 -m unittest discover -s checks -p 'test_*.py' -q
python3 checks/launcher-tui-live.py
python3 checks/paseo-local-live.py
python3 checks/paseo-sbx-live.py
```

`paseo-local-live.py` creates/removes **only its own mountless Docker container** and
uses a public synthetic test password/placeholder, never real credentials. It
checks official hidden TTY input, loopback-only publication, health, unauthorized
HTTP API and WebSocket CLI rejection, authenticated access, untrusted Host rejection, bundled UI,
Paseo's Pi catalog probe, direct guarded Pi RPC, and cleanup. It makes no model
requests. Its own report does not claim to verify sbx publishing.

`paseo-sbx-live.py` exercises the actual production launcher in a fresh UUID guest,
sharing only `checks/paseo-project`. It uses a public synthetic password, checks
sbx's reported `127.0.0.1` mapping, host UI/HTTP auth, an authenticated Paseo
WebSocket client, public instruction placement, and Ctrl-C automatic `--rm`.
Only its newly owned guest may be removed. The test passes with zero model
requests; the safe report is `.run/checks/paseo-sbx-live.json`.

All nine generated kits (six terminal plus three Paseo tier variants) passed
`sbx kit validate --offline` on 0.51.0. This schema check does not prove live
port-forwarding or removal behavior.

The optional BASE image is built and imported. RAW/FULL optional images and real
provider/model calls through Paseo have not been live-tested.

## Removal

Choose **Terminal** or omit `--interface paseo` to stop using the add-on. Original
tier images and legacy launchers are unchanged. Optional images are not currently
in the installer's tier-image purge allowlist, so they are preserved. Remove an
exact optional image tag manually only after reviewing it; do not prune other
images or guests.

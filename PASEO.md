# Paseo interface

**Paseo is installed in every current RAW/BASE/FULL image.** Alpine LIGHT is the
explicit exception: Pi terminal only, no Docker/Paseo/Claude. Terminal and Paseo
use the **same image for a given tier/version**. The launcher selects the
entrypoint; installing a CLI does not start its daemon or expose a port.

Current tags: RAW `agents-v4`, BASE `tools-v6`, FULL `browser-v8`, BASE-RUST `rust-v1`, FULL-RUST `rust-v1`.
Older images and saved OS snapshots are not silently modified.

[Paseo](https://github.com/getpaseo/paseo) is a separate agent-management CLI,
not a Pi extension. Its interface is optional and experimental; initially only
Pi is enabled. Native Claude Code retains its terminal interface.

## Start it

From a project:

```sh
pisbl                     # select Interface → Paseo
# or:
pisb --interface paseo
```

The picker checks **actual sbx inventory**, not saved verification history. If
an image is missing, it offers an explicit import/build action and confirmation.
If Docker already has the tier, recovery only exports/imports it. Otherwise it
builds the tier, including Paseo, then imports it. There is no separate Paseo image
to build. See [IMAGES.md](IMAGES.md).

After selecting Paseo, only two things are asked:

- Host port: `auto` or 1024–65535.
- Whether to load the **project's own `.pi/` directory** (Pi's project-trust gate):
  settings, extensions, MCP servers, skills and hooks committed in the repo. Default
  is **no**. `AGENTS.md`/`CLAUDE.md` instructions always load either way.

That second question exists because a repository can ship executable code. In
terminal mode Pi asks the same thing interactively; Paseo cannot show Pi's prompt
inside the daemon, so the launcher asks up front and passes `--approve` or
`--no-approve` explicitly. Answering yes is reasonable only for projects you
trust; it is not required to use your normal project files.

The bundled browser UI is always on in this path, and there is no redundant
"continue?" confirmation — selecting Paseo already authorized the launch. Use
`--paseo-web-ui off` only if you deliberately want an API-only server.

Or declare the public settings explicitly:

```sh
pisb --interface paseo --paseo-port auto --paseo-web-ui on --paseo-project-trust ignore
```

Host binding is **127.0.0.1 only**. Relay is **off**. Password authentication is
mandatory. No host npm installation, LAN/public bind, Tailscale, password flag,
or arbitrary environment/kit override is part of this mode.

## Connect privately

The launcher prints an address such as `http://127.0.0.1:61234`. The official
**guest** `paseo daemon set-password` then asks for a temporary connection password
twice with hidden input. Only a bcrypt hash is saved, in guest-private config;
real passwords never enter host flags, environment variables, URLs, public
settings, or build logs through this integration.

Open the printed address in your host browser and enter the password, or add
that direct address to an existing Paseo client. The bundled web UI needs no host
Paseo installation. Static UI files are public on the loopback origin so the
login screen can load; API/WebSocket access requires authentication.
`/api/health` is an unauthenticated liveness endpoint.

This is a **Paseo connection password**, not provider login. Use host-side
`pisb auth` for model credentials. Never run provider `/login` in a guest.

Keep the launching terminal open. Closing the browser does not stop the server.
Ctrl-C or normal server exit triggers sbx `--rm`. Abrupt runtime failures may
need exact-scope manual cleanup. Detached/background sbx guests are not used.

## Pi and sessions

Paseo starts a guest-only wrapper and speaks Pi's JSONL RPC protocol. The wrapper
runs the existing fabricated Codex-facade bootstrap, loads CommandCode, preserves
selected model/thinking and project-trust settings, then forwards RPC arguments.
Real provider credentials remain in the host sbx proxy, never mounted into Pi.

- Environment instructions and instruction profiles are unchanged.
- Pi transcripts follow `--sessions persistent|off`; persistent transcripts are
  under `<project>/.pisb/sessions/pi/`.
- Paseo UI history, agent mapping, identity, and password hash are guest-only.
  They do not automatically reappear in a new guest.
- Select the project using its **original absolute path** in Paseo. No assumed
  `/workspace`. Worktrees/files elsewhere in the guest disappear on removal.
- Native Pi arguments after `--` and launcher resume-last are rejected for this
  mode. Select sessions through Paseo instead.
- Other native agent providers, Paseo plugins, usage discovery, MCP injection,
  browser tools, voice and dictation start disabled.

Current pinned images and new OS refreshes include Paseo. Legacy refreshes
without a recorded Paseo version remain terminal-only and are not offered as
Paseo launch choices. A future Pi plugin manager remains separate work.

## Ordinary Docker: pidc / pidcl

BASE and FULL ordinary-Docker images also bundle pinned Paseo. `pidcl` offers an
Interface step for BASE/FULL + Pi, and `pidc --interface paseo` starts the same
direct-local daemon. Docker publishes only `127.0.0.1:<host-port>:6767`, relay is
off, and the container-private password/home/history are removed with the
container. The selected host `.pi` profile is mounted RW, as in terminal pidc
mode. LIGHT and native Claude are terminal-only. Rebuild BASE/FULL after
upgrading to pick up the new image recipe.

## Image packaging and size

The normal tier build installs pinned `@getpaseo/cli@0.15.4` from a checked-in
transitive npm lock, using `npm ci --ignore-scripts`. A linked dependency layer is
shared across all three runtime images; original tool foundations and old tags
are preserved. No large speech models are downloaded.

Logical sizes are approximately RAW **5.89 GB**, BASE **6.38 GB**, FULL **10.89 GB**.
The common release now bundles updated Pi/npm/Paseo plus Node26/uv/Claude and
security updates; see UPDATES.md. This is not three independent physical
copies of the dependency layer. Docker and sbx still have separate stores.

`pisb-build --target all` now includes Paseo automatically. The old
`--target paseo --tier base` form is only a compatibility alias for building the
shared BASE image. It no longer creates a separate overlay.

## Security and dependency advisories

The daemon listens on `0.0.0.0:6767` **inside the guest**, while sbx publishes only
`127.0.0.1:HOST_PORT` on the Mac. Loopback HTTP is not encrypted and is unsuitable
for public exposure. Phones cannot reach that address directly. No relay/VPN or
global network-policy changes are made. A port-reservation race fails rather than
falling back to a wider bind.

The updated combined Pi/npm/Paseo runtime tree reports **31 affected npm entries:
5 high, 23 moderate, 3 low, 0 critical**, including propagated/transitive findings.
The earlier Paseo-only 0.15.3 tree had 10; these are different dependency trees,
not evidence that the interface alone introduced every additional finding.
Neither latest application pins nor isolation fixes all advisories. No automatic
`npm audit fix`, downgrade, or unreviewed override was applied. See UPDATES.md and
`.run/checks/runtime-release-audit.json` for the exact audit scope.

The binary is now installed in terminal images too, but no Paseo service starts
unless selected. Keep the interface isolated, password-protected, and off public
networks. Guest code still has guest OS permissions; deployment defaults are not
a firewall preventing it from running other programs. Third-party licenses stay
with their packages.

## Verification and limits

```sh
python3 -m unittest discover -s checks -p 'test_*.py' -q
python3 checks/launcher-tui-live.py
python3 checks/shared-images-live.py
python3 checks/paseo-local-live.py
# Only after explicitly importing the current BASE tier:
python3 checks/paseo-sbx-live.py
```

Current shared images passed mountless Docker version/tool checks on all three
tiers, unchanged default entrypoints, Paseo inactivity/closed port in terminal
mode, and a common linked dependency-layer check. FULL format and browser smoke
fixtures passed. The BASE Paseo Docker proof covers official hidden password
input, loopback HTTP/WebSocket auth, UI, Pi catalog/RPC and exact owned cleanup.

The updated shared tags are now imported. Current BASE's real sbx Paseo startup,
auth, port, instruction placement and Ctrl-C removal passed. BASE/FULL real private
Docker checks and FULL strict-HTTPS browsing passed as well.
No real provider credential values were read and no model requests were made.

## Removal

Select Terminal to avoid starting Paseo. Current tier tags are covered by normal
image purge scope. Older standalone Paseo overlays and unlisted images are
preserved; remove exact tags only after reviewing them. Never prune unrelated
images or guests to repair availability.

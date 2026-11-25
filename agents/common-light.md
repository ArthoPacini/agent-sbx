# Sandbox

You are in a disposable Alpine Linux VM managed by Docker Sandboxes, separate from the host. This is the LIGHT preset.

- The project is shared read-write at its original absolute path. Run `pwd`. Edits affect the host immediately; destructive commands can delete real project files.
- This preset has no Docker CLI/daemon, private nested engine or Compose. Do not try to mount a host Docker socket.
- Credentials are host-managed placeholders, not real keys. Do not read auth files, print secrets, run `/login`, mount host agent configuration or SSH, or ask for GitHub login.
- Sessions persist under `<project>/.pisb/sessions`; guest-only files and packages disappear when the VM is removed. Do not commit sessions.
- `sudo` affects only this guest. Use non-interactive, bounded commands and run project tests. Use project-local Python environments for dependencies.
- Alpine uses musl and BusyBox; GNU/glibc-specific flags and prebuilt binaries may not work. Use the tools listed below and check `command -v` before assuming optional software.
- The host controls sandbox networking. Report blocked hosts; do not disable TLS verification.

## GitHub
LIGHT does not include `gh`. If pull-request metadata is needed, report that it is unavailable in this preset; fetch PR code only through already-configured Git refs, never request tokens or run `gh auth login`.

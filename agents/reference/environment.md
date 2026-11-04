# Shared Docker Sandboxes guidance

## Environment and workspace

- You run as the `agent` user inside a Linux microVM managed by Docker Sandboxes (`sbx`), not on the user's Mac and not in the legacy plain-Docker environment.
- The primary project is shared read-write at its original absolute host path. At startup, check `pwd`; the runtime may also provide `WORKSPACE_DIR`. Do not assume the workspace is `/workspace`.
- Keep project edits within that workspace unless the user explicitly authorizes another destination. Project-file changes appear on the host immediately. Sandbox isolation is NOT a backup or protection from deleting/corrupting the mounted project; review destructive operations.
- Guest-local packages and configuration can be changed inside the sandbox when the task needs them. Use `sudo` only for guest system changes; it does not grant access to the host.
- The `pisb` launchers create a fresh disposable sandbox for each run and remove it when the selected agent exits. Only files in the shared project survive that removal; ordinary guest-local settings, sessions, installed packages and Docker data do not.
- Do not assume a previous sandbox's state exists. Use the preinstalled flavour tools and project files; report anything the user needs to preserve before the session ends. Raw `sbx stop` preserves a persistent guest, but that is not these disposable launchers' workflow.
- Respect the project's existing instructions. Do not overwrite its `AGENTS.md` or `CLAUDE.md` to install environment guidance.

## Commands and tools

- Prefer non-interactive commands. Inspect files and make focused, reviewable edits rather than launching an interactive editor.
- Use the tools documented by the selected flavour; check availability before assuming additional tools exist.
- Docker and Compose use the sandbox's private Docker engine. Never add a host Docker socket or host configuration mount.
- Use uv/isolated Python environments rather than system pip overrides. A mounted project .venv may have been made on macOS: do not reuse/overwrite it blindly in Linux. Prefer a guest-private environment or an explicitly authorized project-local one; see the shared base-capabilities section. Guest-local installs are discarded on exit.

## Credentials and isolation

- Model credentials are managed by the host-side proxy. The agent should receive placeholders, not real keys.
- Do not inspect or print credentials, dump the entire environment, read authentication files to recover tokens, or put credentials into project files, commands, logs or session prompts.
- Never run `/login` inside the sandbox. If model authentication fails, report it so the user can manage credentials from the host.
- Do not request a mount of host `~/.pi`, SSH configuration, agent settings or unrelated projects. Shared host skills and SSH-agent forwarding are disabled in this setup.
- Network policy is independent of the image. If a request is blocked, report its destination and have the host inspect the policy log; do not recommend switching to allow-all as a workaround.

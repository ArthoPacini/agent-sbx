# Plain Docker container

These environment facts describe this run, not the host or a Docker Sandbox VM.
Host-global instructions describing a different machine do not apply here.

- This is an ordinary disposable Linux container. There is no Docker CLI, Docker daemon, Compose, or host Docker socket available. Do not attempt Docker builds or nested containers.
- The selected project is mounted read-write at its original absolute path. Run `pwd`. Project changes immediately affect the host; this is not a backup.
- Only the selected agent's configuration directory (and its required companion file) is also shared with the host. That profile is writable: auth refresh, settings and extension edits can affect the host. Do not print, inspect, copy or log credentials. Let the native agent handle its own authentication.
- Plain git is available, but GitHub CLI/integration and interactive Git credential prompts are not. Do not ask the user to log into GitHub or run `gh auth login`. Report private/missing Git package sources as unavailable rather than trying to configure GitHub authentication.
- There is no sbx credential proxy, fabricated OAuth facade, or sbx network policy here. Network access is ordinary Docker networking. Never mount SSH, the Docker socket, or the entire host home.
- Host agent preferences and project AGENTS.md/CLAUDE.md can load normally. These appended runtime facts and the image inventory below describe the actual container environment. Do not rewrite host instruction files to change environment facts.
- The agent runs as the caller's non-root UID/GID. Do not chown the project/profile or change host permissions. Install project dependencies in the project or a guest-owned virtual environment.
- Container files outside the project/profile are disposable. Pi's Linux bin/npm/git caches are anonymous guest volumes, deliberately separate from macOS artifacts; they are removed with the container.
- Run tests and builds using available language tools, with bounded output and non-interactive tool commands. No privileged mode, host PID/network namespace, or additional host mounts are provided.

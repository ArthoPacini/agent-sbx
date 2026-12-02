#!/bin/sh
set -eu
# All root work is confined to the container filesystem and fresh anonymous
# cache-volume roots. NEVER recursively chown the workspace or profile binds.
uid=${PIDC_UID:?missing caller uid}
gid=${PIDC_GID:?missing caller gid}
case "$uid:$gid" in *[!0-9:]*|:*|*:) echo 'pidc: invalid uid/gid' >&2; exit 1;; esac
[ "$uid" -gt 0 ] || { echo 'pidc: run as a non-root host user' >&2; exit 1; }
[ "$HOME" != / ] && [ -n "$HOME" ] || exit 1
mkdir -p "$HOME"
chown "$uid:$gid" "$HOME"
if ! getent passwd "$uid" >/dev/null 2>&1; then
  printf 'pidc%s:x:%s:%s:Container user:%s:/bin/bash\n' "$uid" "$uid" "$gid" "$HOME" >> /etc/passwd
fi
if [ "${PIDC_AGENT:-pi}" = pi ]; then
  # These targets MUST be anonymous volume mounts with volume-nocopy, not binds.
  for cache in bin npm git; do
    chown "$uid:$gid" "$HOME/.pi/agent/$cache"
  done
fi
# The token is mounted read-only at a fixed guest path. Read it here (as root)
# rather than putting it in `docker create` args/inspect. Never print it.
if [ -n "${PIDC_GITHUB_TOKEN_FILE:-}" ] && [ -r "$PIDC_GITHUB_TOKEN_FILE" ]; then
  GH_TOKEN=$(cat "$PIDC_GITHUB_TOKEN_FILE")
  export GH_TOKEN GH_PROMPT_DISABLED=1
  if command -v gh >/dev/null 2>&1; then
    export GIT_CONFIG_COUNT=1
    export GIT_CONFIG_KEY_0=credential.https://github.com.helper
    export GIT_CONFIG_VALUE_0='!gh auth git-credential'
  fi
fi
# Best-effort Pi refresh before the agent starts: probe the npm registry with a
# short timeout; when reachable and a strictly newer release exists, install it
# into a container-local prefix. Offline or on any failure the pinned image
# version stays in use.
if command -v gosu >/dev/null 2>&1; then
  run_as() { gosu "$uid:$gid" "$@"; }
  exec_as() { exec gosu "$uid:$gid" "$@"; }
else
  run_as() { su-exec "$uid:$gid" "$@"; }
  exec_as() { exec su-exec "$uid:$gid" "$@"; }
fi
update_script=/usr/local/lib/pidc/pi-self-update.sh
if [ "${PIDC_AGENT:-pi}" = pi ] && [ -r "$update_script" ]; then
  run_as sh "$update_script" || true
  export PATH="$HOME/.local/share/pisb/pi-latest/bin:$PATH"
fi
exec_as "$@"

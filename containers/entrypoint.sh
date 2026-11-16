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
if command -v gosu >/dev/null 2>&1; then
  exec gosu "$uid:$gid" "$@"
else
  exec su-exec "$uid:$gid" "$@"
fi

#!/bin/sh
# Guest-only best-effort Pi refresh. Shared by the plain-Docker (pidc) and sbx
# (pisb) runtimes. Runs BEFORE the pinned `pi` starts: it probes the npm
# registry with a short timeout, and only when the registry is reachable AND a
# strictly newer release exists does it install that release into a
# guest-local prefix. Offline, blocked, or on any failure the pinned image
# version stays in use; the prefix is removed so it can never shadow `pi`.
# Callers must prepend "$HOME/.local/share/pisb/pi-latest/bin" to PATH
# themselves (the script cannot export variables to its parent).
set -u
command -v curl >/dev/null 2>&1 || exit 0
command -v jq >/dev/null 2>&1 || exit 0
command -v npm >/dev/null 2>&1 || exit 0
command -v pi >/dev/null 2>&1 || exit 0
latest=$(curl -fsS --max-time 8 'https://registry.npmjs.org/@earendil-works%2Fpi-coding-agent/latest' 2>/dev/null \
  | jq -r '.version // empty' 2>/dev/null) || latest=''
current=$(pi --version 2>/dev/null) || current=''
[ -n "$latest" ] && [ -n "$current" ] || exit 0
[ "$current" != "$latest" ] || exit 0
# Strictly newer only; never downgrade. Pre-release suffixes compare loosely.
if ! node -e 'const[c,l]=process.argv.slice(1);const p=s=>s.split(/[.+-]/).map(n=>parseInt(n,10)||0);const a=p(c),b=p(l);process.exit(b[0]>a[0]||(b[0]===a[0]&&(b[1]>a[1]||(b[1]===a[1]&&b[2]>a[2])))?0:1);' "$current" "$latest" 2>/dev/null; then
  exit 0
fi
prefix="$HOME/.local/share/pisb/pi-latest"
echo "pisb: newer Pi $latest found (image has $current); updating (best effort)..." >&2
if npm install -g --prefix "$prefix" --ignore-scripts --no-fund --no-audit --loglevel=error \
     "@earendil-works/pi-coding-agent@$latest" >/dev/null 2>&1; then
  echo "pisb: Pi updated to $latest for this session." >&2
else
  echo "pisb: Pi update failed; keeping the pinned image version." >&2
  rm -rf "$prefix" 2>/dev/null || true
fi
exit 0

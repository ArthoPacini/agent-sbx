#!/usr/bin/env bash
# Run inside the separate pi-tools check sandbox; never prints credential values.
set -eu
printf '=== Environment ===\n'
id
printf 'cwd=%s\n' "$PWD"
uname -srm
IFS= read -r marker < host-marker.txt
[ "$marker" = PISB_TOOLS_HOST_MARKER ]
printf 'PISB_TOOLS_GUEST_MARKER\n' > sandbox-marker.txt
printf 'PASS: bidirectional workspace marker\n'
for path in /Users/arthopacini/.pi /Users/arthopacini/.config/zsh /Users/arthopacini/Code/agent-sandbox; do
    if [ -e "$path" ]; then printf 'FAIL: unexpected host path visible: %s\n' "$path"; exit 1; fi
    printf 'PASS: host path not visible: %s\n' "$path"
done

printf '\n=== Required tools ===\n'
for tool in git tree bash curl wget sqlite3 rg fd fdfind jq less nano vim unzip python3 uv node npm pi docker; do
    command -v "$tool" >/dev/null 2>&1 || { printf 'FAIL: missing %s\n' "$tool"; exit 1; }
    case "$tool" in
        sqlite3) version=$(sqlite3 --version 2>&1) ;;
        unzip) version=$(unzip -v 2>&1) ;;
        *) version=$("$tool" --version 2>&1) ;;
    esac
    printf '%-8s %s\n' "$tool" "${version%%$'\n'*}"
done
docker compose version
venv=$(mktemp -d "$HOME/pisb-tools-venv.XXXXXX")
python3 -m venv "$venv"
"$venv/bin/python" -c 'import sys; assert sys.prefix != sys.base_prefix; print("PASS: Python venv and bundled pip creation")'

printf '\n=== SSH endpoint (no identities displayed) ===\n'
if [ -n "${SSH_AUTH_SOCK:-}" ] && command -v ssh-add >/dev/null 2>&1; then
    rc=0; ssh-add -l >/dev/null 2>&1 || rc=$?
    case "$rc" in
        1) printf 'PASS: SSH agent has no identities\n' ;;
        2) printf 'PASS: SSH agent unreachable\n' ;;
        *) printf 'FAIL: SSH identity check returned %s\n' "$rc"; exit 1 ;;
    esac
else
    printf 'PASS: no SSH agent endpoint/client\n'
fi

printf '\n=== OpenRouter environment (only known placeholder may be displayed) ===\n'
case "${OPENROUTER_API_KEY:-}" in
    proxy-managed) printf 'PASS: OPENROUTER_API_KEY=proxy-managed\n' ;;
    '') printf 'PENDING: OpenRouter variable absent; host credential approval may be required\n' ;;
    *) printf 'FAIL: unexpected credential value; deliberately not displayed\n'; exit 1 ;;
esac
printf '\n=== Mounts ===\n'
findmnt -rn -o TARGET,SOURCE,FSTYPE

#!/usr/bin/env bash
# Run inside the throwaway sandbox, from its primary workspace.
# Does not inspect environment/credential values or install anything.
set -eu

printf '=== Workspace ===\n'
printf 'cwd=%s\n' "$PWD"
printf 'kernel='; uname -srm
IFS= read -r marker < checks/host-marker.txt
if [ "$marker" != pisb-phase1-host-marker ]; then
    printf 'FAIL: host marker mismatch\n' >&2
    exit 1
fi
printf 'PASS: host-written marker is readable inside sandbox\n'
printf 'pisb-phase1-sandbox-marker\n' > checks/sandbox-marker.txt
printf 'PASS: wrote checks/sandbox-marker.txt from inside sandbox\n'

printf '\n=== Host configuration visibility (existence checks only) ===\n'
for path in /Users/arthopacini/.pi /Users/arthopacini/.config/zsh /Users/arthopacini/Code/agent-sandbox; do
    if [ -e "$path" ]; then
        printf 'UNEXPECTED visible host path: %s\n' "$path"
        exit 1
    fi
    printf 'PASS: not visible: %s\n' "$path"
done
if [ -n "${SSH_AUTH_SOCK:-}" ]; then
    printf 'NOTE: template provides an SSH agent endpoint; check identities without displaying them\n'
    if command -v ssh-add >/dev/null 2>&1; then
        rc=0
        ssh-add -l >/dev/null 2>&1 || rc=$?
        case "$rc" in
            1) printf 'PASS: SSH agent reports no identities\n' ;;
            2) printf 'PASS: SSH agent is unreachable\n' ;;
            *) printf 'FAIL: SSH agent identity check returned %s; investigate before proceeding\n' "$rc"; exit 1 ;;
        esac
    else
        printf 'UNVERIFIED: ssh-add unavailable\n'
    fi
else
    printf 'PASS: SSH_AUTH_SOCK is unset/empty\n'
fi

printf '\n=== Mount layout ===\n'
if command -v findmnt >/dev/null 2>&1; then
    findmnt -rn -o TARGET,SOURCE,FSTYPE
else
    printf 'findmnt unavailable; workspace marker and visibility tests still apply\n'
fi

printf '\n=== Tool versions (first line) ===\n'
# Capture the extended legacy baseline now for later comparison, not installation.
for tool in git rg fd fdfind jq curl python3 node tree sqlite3 bash wget less nano vim unzip uv pandoc; do
    if command -v "$tool" >/dev/null 2>&1; then
        case "$tool" in
            sqlite3) version=$(sqlite3 --version 2>&1) ;;
            unzip) version=$(unzip -v 2>&1) ;;
            *) version=$("$tool" --version 2>&1) ;;
        esac
        printf '%-9s PRESENT %s\n' "$tool" "${version%%$'\n'*}"
    else
        printf '%-9s MISSING\n' "$tool"
    fi
done

#!/usr/bin/env python3
"""Explicit pre-credential live test: extension load, PUBLIC catalog, --rm cleanup.

Uses a known dummy env value only. No authenticated inference/quota request,
no host auth file, no host Pi mount, no manually removed guest.
"""
import errno
import fcntl
import json
import os
from pathlib import Path
import pty
import re
import select
import signal
import struct
import subprocess
import termios
import time

ROOT = Path(__file__).resolve().parent.parent


def inventory():
    result = subprocess.run(['sbx', 'ls', '--json'], capture_output=True, text=True, timeout=15)
    if result.returncode:
        raise RuntimeError('Cannot inspect sbx inventory; diagnose before retrying')
    return json.loads(result.stdout)


def main():
    baseline = {row['name']: row['id'] for row in inventory()}
    pid, fd = pty.fork()
    if pid == 0:
        os.environ['TERM'] = 'xterm-256color'
        command = 'cd "$HOME/Code/agent-docker-sandbox/checks/commandcode-project" && python3 "$HOME/Code/agent-docker-sandbox/bin/pisb-run" pi-commandcode -e COMMAND_CODE_API_KEY=proxy-managed -- --no-session --no-extensions --list-models commandcode'
        os.execv('/bin/zsh', ['zsh', '-lic', command])
    fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack('HHHH', 35, 180, 0, 0))
    output = bytearray()
    name, observed = None, None
    deadline, next_poll = time.monotonic() + 120, 0
    finished = False
    try:
        while time.monotonic() < deadline:
            ready, _, _ = select.select([fd], [], [], 0.2)
            if ready:
                try:
                    chunk = os.read(fd, 65536)
                except OSError as exc:
                    if exc.errno == errno.EIO:
                        finished = True
                        break
                    raise
                if not chunk:
                    finished = True
                    break
                output.extend(chunk)
                match = re.search(rb'pisb: disposable (pisb-pi-commandcode-[a-f0-9]{32})', output)
                if match:
                    name = match.group(1).decode('ascii')
            if name and observed is None and time.monotonic() >= next_poll:
                observed = next((row for row in inventory() if row['name'] == name), None)
                next_poll = time.monotonic() + 0.3
        if not finished:
            os.kill(pid, signal.SIGTERM)
            raise RuntimeError(f'Catalog test timed out for {name}; inspect before any cleanup')
        _, status = os.waitpid(pid, 0)
        if os.waitstatus_to_exitcode(status):
            text = output.decode('utf-8', errors='replace')
            # No real CC credential was available; still avoid emitting arbitrary output.
            error_lines = [line for line in text.splitlines() if any(p in line for p in ['Error:', 'Failed to load extension', 'Cannot find module', 'No models'])]
            print('\n'.join(error_lines[:8]))
            raise RuntimeError(f'Catalog process failed for {name}; diagnose before fixing')
        text = re.sub(r'\x1b\[[0-?]*[ -/]*[@-~]', '', output.decode('utf-8', errors='replace'))
        models = re.findall(r'(?m)^\s*commandcode\s+(\S+)', text)
        assert 'deepseek/deepseek-v4-flash' in models, 'CommandCode extension/catalog did not expose expected model'
        assert observed and observed['cpus'] == 10 and observed['memory_mib'] == 24576
        final = {row['name']: row['id'] for row in inventory()}
        assert name not in final, 'Owned catalog guest was not removed'
        assert all(final.get(k) == v for k, v in baseline.items()), 'Pre-existing guest changed'
        report = {'result': 'PASS', 'name': name, 'id': observed['id'], 'cpus': observed['cpus'],
                  'memoryMiB': observed['memory_mib'], 'provider': 'commandcode', 'catalogedModels': len(models),
                  'deepseekFlashPresent': True, 'knownDummyOnly': True, 'authenticatedApiCalls': 0,
                  'removed': True, 'existingGuestsUnchanged': True}
        target = ROOT / '.run/checks/commandcode-catalog-live.json'
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(report, indent=2) + '\n')
        print(json.dumps(report, indent=2))
    finally:
        os.close(fd)


if __name__ == '__main__':
    main()

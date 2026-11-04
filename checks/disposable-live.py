#!/usr/bin/env python3
"""Explicit live check: two fresh Pi --version runs, resource metadata and cleanup.

Never run by unittest discovery. Creates only launcher-owned --rm sandboxes;
never manually removes or stops an existing sandbox. Makes no model API call.
"""

import errno
import fcntl
import hashlib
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
WORKSPACE = ROOT / 'checks/pi-tools-project'


def inventory():
    result = subprocess.run(['sbx', 'ls', '--json'], capture_output=True, text=True, timeout=15)
    if result.returncode:
        raise RuntimeError('sbx inventory failed; diagnose authentication/daemon before retrying')
    return json.loads(result.stdout)


def launch_once():
    pid, fd = pty.fork()
    if pid == 0:
        os.environ['TERM'] = 'xterm-256color'
        command = 'cd "$HOME/Code/agent-docker-sandbox/checks/pi-tools-project" && pisb-tools -- --version'
        os.execv('/bin/zsh', ['zsh', '-lic', command])
    fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack('HHHH', 30, 140, 0, 0))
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
                match = re.search(rb'pisb: disposable (pisb-pi-tools-[a-f0-9]{32})', output)
                if match:
                    name = match.group(1).decode('ascii')
            if name and observed is None and time.monotonic() >= next_poll:
                observed = next((row for row in inventory() if row['name'] == name), None)
                next_poll = time.monotonic() + 0.3
        if not finished:
            os.kill(pid, signal.SIGTERM)
            raise RuntimeError(f'Owned disposable run timed out: {name}; inspect state before any cleanup')
        _, status = os.waitpid(pid, 0)
        if os.waitstatus_to_exitcode(status):
            raise RuntimeError(f'Pi/sbx run failed: {name}; no raw output printed to avoid credential-prompt leakage')
        assert name, 'Launcher did not announce a fresh owned name'
        assert observed, f'Did not observe resource metadata for {name}; inspect before retrying'
        assert observed['cpus'] == 10, observed['cpus']
        assert observed['memory_mib'] == 24576, observed['memory_mib']
        assert b'1.4.0' in output, 'Expected inherited Pi version not found'
        assert name not in {row['name'] for row in inventory()}, '--rm did not remove the owned guest'
        return {'name': name, 'id': observed['id'], 'cpus': observed['cpus'],
                'memoryMiB': observed['memory_mib'], 'piVersion': '1.4.0', 'removed': True}
    finally:
        os.close(fd)


def main():
    baseline = {row['name']: row['id'] for row in inventory()}
    project_hash = hashlib.sha256((WORKSPACE / 'AGENTS.md').read_bytes()).hexdigest()
    results = [launch_once(), launch_once()]
    assert results[0]['name'] != results[1]['name']
    assert results[0]['id'] != results[1]['id']
    final = {row['name']: row['id'] for row in inventory()}
    for name, guest_id in baseline.items():
        assert final.get(name) == guest_id, f'Pre-existing guest changed: {name}'
    assert hashlib.sha256((WORKSPACE / 'AGENTS.md').read_bytes()).hexdigest() == project_hash
    assert (WORKSPACE / 'host-marker.txt').exists()
    assert not (WORKSPACE.parent / 'AGENTS.md').exists()
    report = {'result': 'PASS', 'runs': results, 'existingGuestsUnchanged': True,
              'projectFilesPreserved': True, 'modelApiCalls': 0}
    target = ROOT / '.run/checks/disposable-live.json'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()

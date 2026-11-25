#!/usr/bin/env python3
"""Drive the real pidcl picker in PTYs, dry-run only and synthetic profile roots."""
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
import sys
import tempfile
import termios
import time

ROOT = Path(__file__).resolve().parent.parent


def drive(mode, project, home):
    pid, fd = pty.fork()
    if pid == 0:
        os.environ['TERM'] = 'xterm-256color'
        os.execv(sys.executable, [sys.executable, str(ROOT / 'bin/pidcl'), str(project), '--config-home', str(home), '--dry-run', '--no-github'])
    fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack('HHHH', 30, 135, 0, 0))
    image_keys = b'\x1b' if mode == 'cancel' else (b'\x1bOB\r' if mode == 'light' else (b'\x1bOB\x1bOB\r' if mode == 'full' else b'\r'))
    sequence = [(': Image', image_keys), (': Agent', b'\x1bOB\r' if mode == 'claude' else b'\r')]
    if mode in ('base', 'full'):
        sequence.append((': Interface', b'\r'))
    if mode in ('base', 'full', 'claude'):
        sequence.append((': GitHub access', b'\r'))
    sequence.append((': Instructions', b'\x1bOB\r' if mode == 'light' else b'\r'))
    output = bytearray(); position = 0; done = False; deadline = time.monotonic() + 30
    try:
        while time.monotonic() < deadline:
            ready, _, _ = select.select([fd], [], [], 0.1)
            if ready:
                try: data = os.read(fd, 65536)
                except OSError as error:
                    if error.errno == errno.EIO: done = True; break
                    raise
                if not data: done = True; break
                output.extend(data)
            text = output.decode(errors='replace')
            if position < len(sequence) and sequence[position][0] in text:
                os.write(fd, sequence[position][1]); position += 1
        if not done:
            os.kill(pid, signal.SIGTERM); os.waitpid(pid, 0)
            (ROOT / '.run/checks/pidc-tui-timeout.txt').write_bytes(output)
            raise RuntimeError('pidcl PTY timed out; public fixture transcript saved')
        _, status = os.waitpid(pid, 0); assert os.waitstatus_to_exitcode(status) == 0
        text = re.sub(r'\x1b\[[0-?]*[ -/]*[@-~]', '', output.decode(errors='replace'))
        if mode == 'cancel': assert 'Cancelled; no Docker action.' in text
        else:
            plans = []
            for index, char in enumerate(text):
                if char != '{': continue
                try: plan, _ = json.JSONDecoder().raw_decode(text[index:])
                except ValueError: continue
                if isinstance(plan, dict) and plan.get('runtime') == 'plain-docker': plans.append(plan)
            assert plans
            plan = plans[-1]
            assert plan['preset'] == ('light' if mode == 'light' else ('full' if mode == 'full' else 'base'))
            assert plan['agent'] == ('claude' if mode == 'claude' else 'pi')
            assert plan['started'] is False
            assert 'sbx' not in plan['create']
            assert plan['workspace'] == str(project)
            assert plan['profile'] == ('coding' if mode == 'light' else 'none')
            assert plan['interface'] == 'terminal' and plan['githubTokenMounted'] is False
        assert not (home / '.pi').exists() and not (home / '.claude').exists()
        print(json.dumps({'mode': mode, 'result': 'PASS', 'realContainerStarted': False, 'profileCreated': False}))
    finally: os.close(fd)


if __name__ == '__main__':
    scratch = ROOT / '.run/checks'; scratch.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='pidcl fixture ', dir=scratch) as folder:
        root = Path(folder).resolve(); project = root / 'project'; home = root / 'home'
        project.mkdir(); home.mkdir()
        for mode in ('base', 'light', 'full', 'claude', 'cancel'): drive(mode, project, home)

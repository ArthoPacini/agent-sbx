#!/usr/bin/env python3
"""Actual production sbx path, public test password only, zero model prompts.

Owns only the new UUID guest captured from this runner's output. Never removes
other sandboxes; no provider secret values/native auth files are read.
"""
import errno
import fcntl
import json
import os
from pathlib import Path
import pty
import re
import runpy
import select
import signal
import struct
import subprocess
import sys
import termios
import time
import urllib.error

ROOT = Path(__file__).resolve().parent.parent
PASEO = runpy.run_path(str(ROOT / 'lib/pisb_paseo.py'))
CACHE = runpy.run_path(str(ROOT / 'lib/pisb_image_cache.py'))
HTTP = runpy.run_path(str(ROOT / 'checks/paseo-local-live.py'))
PASSWORD = HTTP['TEST_PASSWORD']  # public synthetic fixture, never a user's password


def run(*args, **options):
    return subprocess.run(list(args), capture_output=True, text=True, check=True, timeout=45, **options)


def exists(name):
    rows = json.loads(run('sbx', '--no-input', 'ls', '--json').stdout)
    if isinstance(rows, dict): rows = rows['sandboxes']
    return any(row.get('name') == name for row in rows)


def main():
    CACHE['require'](ROOT, 'base', interface='paseo')
    port = PASEO['host_port']('auto')
    name = None; pid = None; fd = None; reaped = False; output = bytearray()
    report = {'kind': 'production-sbx', 'result': 'FAIL', 'modelRequests': 0, 'realProviderCredentialsRead': False}
    try:
        pid, fd = pty.fork()
        if pid == 0:
            os.environ['TERM'] = 'xterm-256color'
            command = [sys.executable, str(ROOT / 'bin/pisb-run'), 'pi', str(ROOT / 'checks/paseo-project'),
                       '--interface', 'paseo', '--provider', 'commandcode', '--sessions', 'off',
                       '--paseo-port', str(port), '--paseo-web-ui', 'on', '--paseo-project-trust', 'ignore',
                       '--cpus', '2', '--memory', '4g']
            os.execv(command[0], command)
        fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack('HHHH', 40, 125, 0, 0))
        deadline = time.monotonic() + 180; stage = 0
        while time.monotonic() < deadline:
            ready, _, _ = select.select([fd], [], [], 0.1)
            if ready:
                try: chunk = os.read(fd, 65536)
                except OSError as error:
                    if error.errno == errno.EIO: break
                    raise
                if not chunk: break
                output.extend(chunk)
                text = output.decode(errors='replace')
                match = re.search(r'pisb: disposable (pisb-pi-[a-f0-9]{32}) ', text)
                if match: name = match.group(1)
                if stage == 0 and 'New daemon password' in text:
                    os.write(fd, (PASSWORD + '\r').encode()); stage = 1
                elif stage == 1 and 'Confirm daemon password' in text:
                    os.write(fd, (PASSWORD + '\r').encode()); stage = 2
            try:
                if HTTP['request'](port, '/api/health')[0] == 200: break
            except (OSError, urllib.error.URLError): pass
        else: raise RuntimeError('Timed out starting the owned Paseo sbx guest')
        assert name and stage == 2, 'Guest did not complete official password setup'
        assert PASSWORD not in output.decode(errors='replace'), 'Synthetic password was echoed'
        assert HTTP['request'](port, '/api/health')[0] == 200
        assert HTTP['request'](port, '/api/agents')[0] == 401
        assert HTTP['request'](port, '/api/agents', authorized=True)[0] != 401
        assert HTTP['request'](port, '/')[0] == 200
        ports = json.loads(run('sbx', 'ports', name, '--json').stdout)
        assert len(ports) == 1 and ports[0]['host_ip'] == '127.0.0.1'
        assert ports[0]['host_port'] == port and ports[0]['sandbox_port'] == 6767
        report['portMetadata'] = ports  # only this owned guest's public bind metadata
        cli = run('sbx', 'exec', '-e', 'PASEO_PASSWORD=' + PASSWORD, name, 'paseo',
                  '--host', '127.0.0.1:6767', 'provider', 'ls', '--json')
        providers = json.loads(cli.stdout)
        assert any(row.get('provider') == 'pi' for row in providers)
        # Read only the rendered public instruction files on Pi's discovery paths.
        expected = runpy.run_path(str(ROOT / 'bin/pisb-prepare-kit'))['render_spec'](ROOT, 'pi-commandcode')['agentInstructions']['content']
        context_script = '''from pathlib import Path
import json
expected=json.loads(%r)
cwd=Path.cwd()
paths=[Path.home()/'.pi/agent/AGENTS.md',cwd/'AGENTS.md',*[p/'AGENTS.md' for p in cwd.parents]]
found=[str(p) for p in paths if p.is_file() and expected.strip() in p.read_text().strip()]
print(json.dumps({'renderedInstructionsFound':bool(found),'paths':found}))
''' % json.dumps(expected)
        context = json.loads(run('sbx', 'exec', '-i', name, 'python3', '-', input=context_script).stdout)
        report['instructionDiscovery'] = context
        assert context['renderedInstructionsFound'], 'Rendered instruction payload not found on Pi discovery paths'
        os.write(fd, b'\x03')
        deadline = time.monotonic() + 45
        while time.monotonic() < deadline:
            ready, _, _ = select.select([fd], [], [], 0.2)
            if ready:
                try:
                    chunk = os.read(fd, 65536)
                    if not chunk: break
                    output.extend(chunk)
                except OSError as error:
                    if error.errno == errno.EIO: break
                    raise
        done, status = os.waitpid(pid, os.WNOHANG)
        if done: reaped = True
        report.update(name=name, hostPort=port, actualSbxPublishing=True,
                      officialHiddenPassword=True, apiRequiresPassword=True, authenticatedClient=True,
                      webUi=True, relayEnabled=False, autoRemoved=not exists(name))
        assert report['autoRemoved'], 'Ctrl-C did not automatically remove the owned guest'
        report['result'] = 'PASS'
    finally:
        if name and exists(name):
            run('sbx', '--no-input', 'rm', '--force', name)
            report['fallbackOwnedGuestRemoved'] = not exists(name)
        if pid and not reaped:
            try: os.kill(pid, signal.SIGTERM)
            except ProcessLookupError: pass
            os.waitpid(pid, 0)
        if fd is not None: os.close(fd)
        folder = ROOT / '.run/checks'; folder.mkdir(parents=True, exist_ok=True)
        # Normal TTY output, public test fixture only; no raw provider/auth debug logs.
        (folder / 'paseo-sbx-terminal.txt').write_bytes(output)
        (folder / 'paseo-sbx-live.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__': main()

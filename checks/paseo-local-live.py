#!/usr/bin/env python3
"""Mountless Docker proof, public synthetic password only. No sbx/provider auth or model calls.

Tests the pinned optional image, official hidden TTY password setup, direct
loopback HTTP/auth, bundled UI, Pi catalog and guarded Pi RPC. sbx publishing
is a separate live proof.
"""
import fcntl
import json
import os
import pty
import select
import struct
import termios
from pathlib import Path
import runpy
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
import uuid

ROOT = Path(__file__).resolve().parent.parent
IMAGES = runpy.run_path(str(ROOT / 'lib/pisb_images.py'))
TEST_PASSWORD = 'PISB_PUBLIC_TEST_ONLY_NOT_A_REAL_SECRET'


def run(*args, **options):
    return subprocess.run(list(args), capture_output=True, text=True, check=True, **options)


def request(port, path, authorized=False, host=None):
    headers = {'Authorization': 'Bearer ' + TEST_PASSWORD} if authorized else {}
    if host: headers['Host'] = host
    try:
        with urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:' + str(port) + path,
                                                           headers=headers), timeout=3) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as error:
        return error.code, error.read()


def main():
    image = IMAGES['resolve'](ROOT, 'base')['image']
    name = 'pisb-paseo-proof-' + uuid.uuid4().hex
    container = None
    terminal_process = None
    master = None
    report = {'kind': 'mountless-docker', 'image': image, 'realProviderAuthUsed': False,
              'modelRequests': 0, 'sbxPublishingVerified': False}
    try:
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            for source in ('paseo-entry.py', 'codex-bootstrap.mjs'):
                (folder / source).write_bytes((ROOT / 'guest' / source).read_bytes())
            spec=runpy.run_path(str(ROOT/'bin/pisb-prepare-kit'))['render_spec'](ROOT,'pi-commandcode',interface='paseo')
            settings=next(row['content'] for row in spec['setup']['files'] if row['path']=='/home/agent/.pi/agent/settings.json')
            (folder/'pi-settings.json').write_text(settings)
            # This is deliberately a public test fixture, never a user password.
            (folder / 'start.py').write_text('''import os, sys
from pathlib import Path
root=Path.home()/'.local/share/pisb'
root.mkdir(parents=True,exist_ok=True)
(root/'codex-bootstrap.mjs').write_bytes(Path('/tmp/codex-bootstrap.mjs').read_bytes())
agent=Path.home()/'.pi/agent';agent.mkdir(parents=True,exist_ok=True)
(agent/'settings.json').write_bytes(Path('/tmp/pi-settings.json').read_bytes());(agent/'settings.json').chmod(0o600)
env={**os.environ,'PI_OFFLINE':'1','COMMAND_CODE_API_KEY':'PISB_PUBLIC_TEST_ONLY_PROVIDER_PLACEHOLDER'}
os.execve(sys.executable,[sys.executable,'/tmp/paseo-entry.py','--model','commandcode/deepseek/deepseek-v4-flash','--thinking','off'],env)
''')
            container = run('docker', 'create', '--rm', '-it', '--name', name,
                            '--publish', '127.0.0.1::6767', '--entrypoint', 'python3', image, '/tmp/start.py').stdout.strip()
            run('docker', 'cp', str(folder) + '/.', container + ':/tmp/')
            master, slave = pty.openpty()
            fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack('HHHH', 40, 120, 0, 0))
            terminal_process = subprocess.Popen(['docker', 'start', '-ai', container], stdin=slave, stdout=slave,
                                                stderr=slave, env={**os.environ, 'TERM': 'xterm-256color'})
            os.close(slave)
        deadline = time.monotonic() + 20
        while time.monotonic() < deadline:
            bindings = json.loads(run('docker', 'inspect', '--format', '{{json .NetworkSettings.Ports}}', container).stdout)
            if bindings and bindings.get('6767/tcp'): break
            time.sleep(0.1)
        mapping = bindings['6767/tcp']
        assert len(mapping) == 1 and mapping[0]['HostIp'] == '127.0.0.1', mapping
        port = int(mapping[0]['HostPort'])
        terminal = bytearray(); prompt_stage = 0
        deadline = time.monotonic() + 90
        while time.monotonic() < deadline:
            ready, _, _ = select.select([master], [], [], 0.1)
            if ready:
                terminal.extend(os.read(master, 65536))
                text = terminal.decode(errors='replace')
                if prompt_stage == 0 and 'New daemon password' in text:
                    os.write(master, (TEST_PASSWORD + '\r').encode()); prompt_stage = 1
                elif prompt_stage == 1 and 'Confirm daemon password' in text:
                    os.write(master, (TEST_PASSWORD + '\r').encode()); prompt_stage = 2
            try:
                if request(port, '/api/health')[0] == 200: break
            except (OSError, urllib.error.URLError): pass
        else:
            raise RuntimeError('Paseo did not become healthy; see owned container logs')
        assert prompt_stage == 2
        assert TEST_PASSWORD not in terminal.decode(errors='replace'), 'Public test fixture was echoed in TTY'
        assert 'Paseo direct-local server starting' in terminal.decode(errors='replace')
        assert request(port, '/api/agents')[0] == 401
        status, body = request(port, '/')
        assert status == 200 and b'<html' in body.lower(), (status, body[:100])
        assert request(port, '/api/agents', authorized=True)[0] != 401
        assert request(port, '/api/agents', authorized=True, host='untrusted.invalid')[0] in (400, 403)
        # The CLI connects via WebSocket; unauthenticated access must fail too.
        denied = subprocess.run(['docker', 'exec', container, 'paseo', '--host', '127.0.0.1:6767',
                                 'provider', 'ls', '--json'], capture_output=True, text=True, timeout=30)
        assert denied.returncode != 0, 'Unauthenticated WebSocket CLI was accepted'
        # Public test-only env value, not a real password or provider credential.
        providers = json.loads(run('docker', 'exec', '-e', 'PASEO_PASSWORD=' + TEST_PASSWORD, container,
                                  'paseo', '--host', '127.0.0.1:6767', 'provider', 'ls', '--json', timeout=45).stdout)
        (ROOT / '.run/checks').mkdir(parents=True, exist_ok=True)
        (ROOT / '.run/checks/paseo-provider-fixture.json').write_text(json.dumps(providers, indent=2) + '\n')
        # Wait for Paseo's own Pi RPC catalog probe, rather than counting a loading entry.
        deadline = time.monotonic() + 45
        while True:
            rows = providers if isinstance(providers, list) else providers.get('providers', [])
            pi = next((row for row in rows if (row.get('id') or row.get('provider')) == 'pi'), {})
            if pi.get('status') not in {'loading', None}: break
            if time.monotonic() > deadline: raise RuntimeError('Pi catalog stayed in loading state')
            time.sleep(0.5)
            providers = json.loads(run('docker', 'exec', '-e', 'PASEO_PASSWORD=' + TEST_PASSWORD, container,
                                      'paseo', '--host', '127.0.0.1:6767', 'provider', 'ls', '--json', timeout=45).stdout)
        assert pi.get('status') in {'available', 'ready'}, pi
        (ROOT / '.run/checks/paseo-provider-fixture.json').write_text(json.dumps(providers, indent=2) + '\n')
        rpc_script = '''import json,os,subprocess
p=subprocess.Popen(['/home/agent/.local/share/pisb/paseo/pi-entry','--mode','rpc','--no-session'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,env={**os.environ,'PI_OFFLINE':'1'})
p.stdin.write('{"id":"proof-state","type":"get_state"}\\n');p.stdin.flush()
for line in p.stdout:
 try: record=json.loads(line)
 except ValueError: continue
 if record.get('id')=='proof-state':
  assert record.get('success'), record
  print('GUARDED_PI_RPC_OK');break
else: raise RuntimeError('No Pi RPC response')
p.stdin.close();p.wait(timeout=20)
'''
        result = run('docker', 'exec', '-i', container, 'python3', '-', input=rpc_script, timeout=45)
        assert 'GUARDED_PI_RPC_OK' in result.stdout
        # Check effective deployment invariants, never daemon identities, passwords, or auth files.
        check = '''import json
from pathlib import Path
p=Path.home()/'.local/share/pisb/paseo/config.json'
c=json.loads(p.read_text())
assert c['daemon']['relay']['enabled'] is False
assert c['daemon']['auth']['password'].startswith('$2')
assert c['features']['voiceMode']['enabled'] is False
assert p.stat().st_mode & 0o777 == 0o600
print('PRIVATE_CONFIG_OK')
'''
        assert 'PRIVATE_CONFIG_OK' in run('docker', 'exec', '-i', container, 'python3', '-', input=check, timeout=20).stdout
        report.update(result='PASS', loopbackOnly=True, health=True, apiRequiresPassword=True,
                      bundledWebUi=True, untrustedHostRejected=True, piProviderDetected=True,
                      webSocketRequiresPassword=True,
                      guardedPiRpc=True, relayEnabled=False, hostPort=port,
                      officialPasswordPrompt=True, passwordEchoed=False, piCatalogStatus=pi['status'])
    finally:
        if container:
            # Only the exact newly created proof container is owned by this test.
            subprocess.run(['docker', 'rm', '-f', container], capture_output=True)
            report['ownedContainerRemoved'] = subprocess.run(['docker', 'container', 'inspect', container],
                                                            capture_output=True).returncode != 0
        if terminal_process:
            try: terminal_process.wait(timeout=15)
            except subprocess.TimeoutExpired:
                terminal_process.terminate(); terminal_process.wait(timeout=10)
        if master is not None: os.close(master)
        folder = ROOT / '.run/checks'; folder.mkdir(parents=True, exist_ok=True)
        (folder / 'paseo-local-live.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__': main()

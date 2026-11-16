#!/usr/bin/env python3
"""Plain-Docker fixture proof. Never mounts/reads real host Pi/Claude profiles.

Exercises the actual create/copy/start command and UID drop for both presets,
RW project/profile persistence, isolated native caches, no Docker and no whole
home mount. Only public fake credentials; network disabled; zero model prompts.
"""
import hashlib
import json
import os
from pathlib import Path
import runpy
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent.parent
DC = runpy.run_path(str(ROOT / 'lib/pidc.py'))


def invoke(plan, native=None, stdin=None):
    command = list(plan['create'])
    at = command.index(plan['image'])
    command[at:at] = ['--network', 'none', '--env', 'PI_OFFLINE=1']
    if native is not None:
        at = command.index(plan['image']); command[at + 1:] = native
    container = subprocess.check_output(command, text=True, timeout=40).strip()
    try:
        with tempfile.TemporaryDirectory(prefix='pidc-public-context-') as folder:
            path = Path(folder) / 'AGENTS.md'; path.write_text(plan['instructions']); path.chmod(0o644)
            subprocess.run(['docker', 'cp', str(path), container + ':' + plan['contextDestination']], check=True, capture_output=True)
        result = subprocess.run(['docker', 'start', '-ai', container], input=stdin, capture_output=True, text=True, timeout=90)
        if result.returncode:
            raise RuntimeError('Owned fixture failed: ' + result.stderr[-2000:])
        return result.stdout
    finally:
        subprocess.run(['docker', 'rm', '--force', '--volumes', container], capture_output=True)
        assert subprocess.run(['docker', 'container', 'inspect', container], capture_output=True).returncode != 0


def main():
    report = {'runtime': 'plain-docker', 'realCredentialsUsed': False, 'modelRequests': 0, 'images': {}}
    scratch = ROOT / '.run/checks'; scratch.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='pidc fixture space ', dir=scratch) as folder:
        base = Path(folder); home = base / 'profile home'; project = base / 'project space'
        home.mkdir(); project.mkdir()
        (home / 'HOST_ONLY_UNMOUNTED').write_text('not shared')
        DC['prepare_configuration'](home, 'pi')
        profile = home / '.pi/agent'
        (profile / 'auth.json').write_text(json.dumps({'openrouter': {'type': 'api_key', 'key': 'PUBLIC_SYNTHETIC_NOT_A_CREDENTIAL'}}))
        (profile / 'auth.json').chmod(0o600)
        (profile / 'AGENTS.md').write_text('PUBLIC HOST PREFERENCE FIXTURE\n')
        host_instruction_hash = hashlib.sha256((profile / 'AGENTS.md').read_bytes()).hexdigest()
        extensions = profile / 'extensions'; extensions.mkdir()
        (extensions / 'probe.ts').write_text("export default function(pi) { pi.registerCommand('pidc-fixture', {description:'public fixture',handler:async()=>{}}); }\n")
        for cache in ('bin', 'npm', 'git'): (profile / cache / 'HOST_NATIVE_SENTINEL').write_text('macOS fixture')
        versions=DC['manifest'](ROOT)
        for image in ('base', 'light', 'full'):
            plan = DC['plan'](ROOT, project, image=image, config_home=home, tty=False, cpus=2, memory='2g')
            shell = '''set -eu
[ "$(id -u)" = "$PIDC_UID" ]
[ "$(id -u)" != 0 ]
[ ! -S /var/run/docker.sock ]
! command -v docker
[ ! -e "$HOME/HOST_ONLY_UNMOUNTED" ]
[ -r "$HOME/.pi/agent/auth.json" ]
for cache in bin npm git; do
 [ ! -e "$HOME/.pi/agent/$cache/HOST_NATIVE_SENTINEL" ]
 printf linux > "$HOME/.pi/agent/$cache/GUEST_NATIVE_ONLY"
done
printf fixture > project-write
printf profile > "$HOME/.pi/profile-write"
pi --version
npm --version
node --version
'''
            output = invoke(plan, ['bash', '-c', shell])
            assert versions['piVersion'] in output and versions['npmVersion'] in output, output
            assert 'v26.' in output, output
            assert (project / 'project-write').stat().st_uid == os.getuid()
            assert (home / '.pi/profile-write').read_text() == 'profile'
            for cache in ('bin', 'npm', 'git'):
                assert (profile / cache / 'HOST_NATIVE_SENTINEL').read_text() == 'macOS fixture'
                assert not (profile / cache / 'GUEST_NATIVE_ONLY').exists()
            # Actual Pi RPC, no prompt/tool/model calls. The extension comes from the fixture profile.
            rpc = DC['plan'](ROOT, project, image=image, config_home=home, tty=False,
                             native=['--mode', 'rpc', '--no-session'], cpus=2, memory='2g')
            output = invoke(rpc, stdin='{"id":"commands","type":"get_commands"}\n')
            records = []
            for line in output.splitlines():
                try: records.append(json.loads(line))
                except ValueError: pass
            response = next(row for row in records if row.get('id') == 'commands')
            assert response['success'] and any(c['name'] == 'pidc-fixture' for c in response['data']['commands'])
            assert hashlib.sha256((profile / 'AGENTS.md').read_bytes()).hexdigest() == host_instruction_hash
            size = int(subprocess.check_output(['docker', 'image', 'inspect', '--format', '{{.Size}}', plan['image']], text=True))
            report['images'][image] = {'image': plan['image'], 'sizeBytes': size, 'nonRootUidMatched': True,
                                      'profileSharedRw': True, 'projectWriteThrough': True, 'noDocker': True,
                                      'hostHomeNotMounted': True, 'nativeCachesIsolated': True, 'piRpcAndPlugin': True,
                                      'hostInstructionsUnmodified': True, 'ownedContainersRemoved': True}
        DC['prepare_configuration'](home, 'claude')
        for image in ('base','full'):
            claude = DC['plan'](ROOT, project, image=image, agent='claude', config_home=home, native=['--version'], tty=False)
            output = invoke(claude)
            assert versions['claudeVersion'] in output, output
            assert not any('.pi' in row.get('source', '') for row in claude['mounts'])
        report['claudeVersionCheck'] = True
        assert report['images']['light']['sizeBytes'] < report['images']['base']['sizeBytes']
    report['result'] = 'PASS'
    (scratch / 'pidc-live.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__': main()

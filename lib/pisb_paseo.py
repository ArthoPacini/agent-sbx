"""Optional guest-only Paseo deployment. Public settings only; no passwords."""
import hashlib
import json
from pathlib import Path
import shlex
import sys
import socket
import subprocess

VERSION = '0.15.3'
GUEST_PORT = 6767


def options(port='auto', web_ui='on', project_trust='ignore'):
    if not isinstance(port, str) or (port != 'auto' and (not port.isascii() or not port.isdecimal() or not 1024 <= int(port) <= 65535)):
        raise ValueError('Paseo host port must be auto or 1024..65535')
    if web_ui not in {'on', 'off'}:
        raise ValueError('Paseo web UI must be on or off')
    if project_trust not in {'ignore', 'allow'}:
        raise ValueError('Paseo project trust must be ignore or allow')
    return {'port': port, 'web_ui': web_ui, 'project_trust': project_trust}


def image(root, parent):
    # New parent tag, lock, or recipe => separate optional image; original tiers unchanged.
    layer = Path(root) / 'layers/paseo'
    identity = hashlib.sha256(parent.encode())
    for name in ('Dockerfile', 'package.json', 'package-lock.json'):
        identity.update((layer / name).read_bytes())
    return 'docker.io/local/agent-sbx-paseo:p0153-' + identity.hexdigest()[:20]


def host_port(value):
    options(value)
    port = 0 if value == 'auto' else int(value)
    # A short reservation checks availability. sbx owns the eventual binding;
    # a race fails closed rather than falling back to a wider interface.
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
        server.bind(('127.0.0.1', port))
        return server.getsockname()[1]


def configure(current):
    """Interactive public settings, before any guest exists. Password stays in guest TTY."""
    print('\nPaseo direct-local setup (experimental)')
    print('Host bind: 127.0.0.1 only. Relay: OFF. Password: required in the guest terminal.')
    port = input('Host port [auto]: ').strip() or current['port']
    web = input('Serve bundled browser UI? [Y/n]: ').strip().lower()
    if web not in {'', 'y', 'yes', 'n', 'no'}:
        raise ValueError('Answer yes or no for browser UI')
    trust = input('Allow project .pi settings/extensions to execute in this guest? [y/N]: ').strip().lower()
    if trust not in {'', 'y', 'yes', 'n', 'no'}:
        raise ValueError('Answer yes or no for project trust')
    result = options(port, 'off' if web in {'n', 'no'} else 'on', 'allow' if trust in {'y', 'yes'} else 'ignore')
    print('Paseo server state is guest-only. Existing --sessions controls Pi transcript saving, not Paseo UI history.')
    if input('Continue with these settings? [y/N]: ').strip().lower() not in {'y', 'yes'}:
        raise ValueError('Paseo launch cancelled; no sandbox started')
    return result


def require_access():
    try:
        result = subprocess.run(['sbx', '--no-input', 'template', 'ls', '--json'],
                                capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        raise RuntimeError('Cannot query sbx templates; check sbx template ls in your own terminal') from None
    if result.returncode:
        raise RuntimeError('Cannot access sbx templates. Run sbx template ls in your own terminal; '
                           'sbx 0.51 may require a private sbx login first. No guest or image build started.')
    try:
        rows = json.loads(result.stdout)
    except (ValueError, TypeError):
        raise RuntimeError('Cannot parse sbx template inventory; no guest started') from None
    if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
        raise RuntimeError('Unexpected sbx template inventory; no guest started')
    return rows


def require_image(root, parent, tier, image_version='pinned'):
    """Check the sbx cache, not Docker's separate build image store."""
    tag = image(root, parent)
    cached = {str(row.get('repository', '')).removeprefix('docker.io/') + ':' + str(row.get('tag', ''))
              for row in require_access()}
    if tag.removeprefix('docker.io/') not in cached:
        command = [sys.executable, str(Path(root) / 'bin/pisb-build'), '--target', 'paseo', '--tier', tier]
        if image_version != 'pinned': command.extend(['--image-version', image_version])
        raise RuntimeError('Paseo image is not cached in sbx: ' + tag +
                           '. Docker and sbx have separate image stores. Build/import it first:\n  ' +
                           shlex.join(command) + '\nNo configuration prompts or sandbox started.')
    return tag


def build(root, parent, cache, dry=False, force=False):
    root = Path(root)
    if not dry: require_access()
    tag = image(root, parent)
    folder = Path(cache) / 'builds/paseo' / tag.rsplit('-', 1)[-1]
    layer = root / 'layers/paseo'
    command = ['docker', 'build', '--platform', 'linux/arm64', '--pull=false',
               '--progress=plain', '--build-arg', 'BASE_IMAGE=' + parent, '-t', tag, str(layer)]
    if force: command.insert(2, '--no-cache')
    archive = folder / 'image.tar'
    commands = [command, ['docker', 'image', 'save', '-o', str(archive), tag],
                ['sbx', 'template', 'load', str(archive)]]
    print('Optional Paseo ' + VERSION + ': npm dependencies have known upstream advisories; see PASEO.md.', flush=True)
    for item in commands:
        print('+ ' + ' '.join(item), flush=True)
        if not dry:
            folder.mkdir(parents=True, exist_ok=True)
            with (folder / 'build.log').open('ab') as output:
                subprocess.run(item, check=True, stdout=output, stderr=subprocess.STDOUT)
    if not dry:
        cached = {str(row.get('repository', '')).removeprefix('docker.io/') + ':' + str(row.get('tag', ''))
                  for row in require_access()}
        if tag.removeprefix('docker.io/') not in cached:
            raise RuntimeError('Paseo import finished but the exact image is absent from the sbx cache')
    return {'image': tag, 'parent': parent, 'dryRun': dry, 'relay': False, 'hostBind': '127.0.0.1'}

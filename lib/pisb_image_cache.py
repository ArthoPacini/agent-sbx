"""Live local image availability and explicit recovery. Never reads credentials.

The verification catalog is not inventory. sbx and Docker have separate stores.
Queries are read-only; imports/builds happen only after explicit confirmation.
"""
import json
from pathlib import Path
import runpy
import shlex
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
IMAGES = runpy.run_path(str(ROOT / 'lib/pisb_images.py'))
PATHS = runpy.run_path(str(ROOT / 'lib/pisb_paths.py'))


def inventory():
    try:
        result = subprocess.run(['sbx', '--no-input', 'template', 'ls', '--json'],
                                capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        raise RuntimeError('Cannot query sbx image cache; check sbx template ls in your terminal') from None
    if result.returncode:
        raise RuntimeError('Cannot query sbx image cache; check sbx template ls (and private sbx login if needed). No guest started.')
    try: rows = json.loads(result.stdout)
    except (ValueError, TypeError):
        raise RuntimeError('Cannot parse sbx image inventory; no guest started') from None
    if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
        raise RuntimeError('Unexpected sbx image inventory; no guest started')
    return rows


def references(rows):
    return {str(row.get('repository', '')).removeprefix('docker.io/') + ':' + str(row.get('tag', '')) for row in rows}


def contains(image, rows):
    return image.removeprefix('docker.io/') in references(rows)


def docker_exists(image):
    try:
        return subprocess.run(['docker', 'image', 'inspect', '--format', '{{.Id}}', image], capture_output=True, timeout=20).returncode == 0
    except (OSError, subprocess.SubprocessError): return False


def supports_paseo(row):
    # Current pinned tiers all include Paseo. Old OS snapshots are not retrofitted.
    if 'interfaces' in row and 'paseo' not in row['interfaces']: return False
    versions = row.get('agentVersions', {})
    return row['id'] == 'pinned' or (isinstance(versions, dict) and isinstance(versions.get('paseo'), str) and bool(versions['paseo']))


def menu(root, tier, interface='terminal', rows=None, docker_check=None):
    rows = inventory() if rows is None else rows
    docker_check = docker_exists if docker_check is None else docker_check
    declared = IMAGES['choices'](root, tier)
    pinned = declared[0]
    if interface == 'paseo' and not supports_paseo(pinned):
        raise ValueError('LIGHT is terminal-only; use RAW/BASE/FULL for Paseo')
    in_sbx = contains(pinned['image'], rows)
    in_docker = docker_check(pinned['image'])
    label = 'Pinned — cached in sbx' if in_sbx else ('Pinned — NOT cached; import from Docker' if in_docker
                                                  else 'Pinned — NOT cached; build + import')
    result = [{**pinned, 'action': 'launch' if in_sbx else 'provision', 'status': 'cached' if in_sbx else 'missing',
               'recovery': None if in_sbx else ('import' if in_docker else 'build'), 'label': label}]
    # Only the newest cached OS refresh is offered; older snapshots stay untouched.
    cached_refresh = next((row for row in declared[1:]
                           if contains(row['image'], rows)
                           and (interface != 'paseo' or supports_paseo(row))), None)
    if cached_refresh:
        row = cached_refresh
        legacy = ' (terminal only)' if not supports_paseo(row) else ''
        versions=row.get('agentVersions',{})
        pi=versions.get('pi','') if isinstance(versions,dict) else ''
        if isinstance(pi,str) and pi and all(c in '0123456789.' for c in pi):legacy+=' [Pi '+pi+']'
        result.append({**row, 'action': 'launch', 'status': 'cached',
                       'label': 'OS refresh — cached in sbx ' + str(row.get('created', '')) + ' / ' + row['id'][:8] + legacy})
    if tier in {'raw','base','full'}:
        # Always offer a fresh build path; selecting it is the explicit consent.
        # BASE-RUST/FULL-RUST have no OS-refresh path yet (their extra layer is
        # part of the pinned recipe), so they stay pinned-only.
        fresh = ('build the pinned base first' if not in_docker else 'keeps application pins and old cache')
        result.append({'id': 'update', 'action': 'update', 'status': 'new',
                       'label': 'NEW OS refresh — apt-refresh a fresh image; ' + fresh})
    return result


def recovery_command(root, tier, version='pinned'):
    command = [sys.executable, str(Path(root) / 'bin/pisb-build')]
    if version == 'pinned': command += ['--target', tier]
    else: command += ['--import-only', '--tier', tier, '--image-version', version]
    return command


def require(root, tier, version='pinned', interface='terminal'):
    row = IMAGES['resolve'](root, tier, version)
    if interface == 'paseo' and not supports_paseo(row):
        raise RuntimeError('This image has no Paseo (LIGHT/legacy snapshot). Use RAW/BASE/FULL, or terminal mode.')
    if not contains(row['image'], inventory()):
        raise RuntimeError('Image is NOT cached in sbx: ' + row['image'] +
                           '. Docker and sbx have separate image stores. Import/build it first:\n  ' +
                           shlex.join(recovery_command(root, tier, version)) +
                           '\nOr use pisbl for guided recovery. No session directories or sandbox created.')
    return row['image']


def import_images(root, images, dry=False):
    images = list(dict.fromkeys(images))
    if not images: return []
    folder = PATHS['paths'](root).cache / 'builds/import'
    archive = folder / 'images.tar'
    commands = [['docker', 'image', 'save', '-o', str(archive), *images],
                ['sbx', '--no-input', 'template', 'load', str(archive)]]
    if not dry:
        missing = [image for image in images if not docker_exists(image)]
        if missing: raise RuntimeError('Selected image is absent from Docker; no import started: ' + ', '.join(missing))
        inventory()  # fail before export if backend/login is unavailable
        folder.mkdir(parents=True, exist_ok=True)
    for command in commands:
        print('+ ' + shlex.join(command), flush=True)
        if not dry:
            with (folder / 'import.log').open('ab') as output:
                subprocess.run(command, check=True, stdout=output, stderr=subprocess.STDOUT)
    if not dry:
        actual = inventory()
        if any(not contains(image, actual) for image in images):
            raise RuntimeError('Import returned but the exact selected tags are not in sbx; no launch attempted')
    return images


def provision(root, tier, version='pinned', interface='terminal', allow_build=True):
    row = IMAGES['resolve'](root, tier, version)
    if interface == 'paseo' and not supports_paseo(row):
        raise RuntimeError('This LIGHT/legacy image has no Paseo; choose RAW/BASE/FULL instead')
    if not contains(row['image'], inventory()):
        if docker_exists(row['image']): import_images(root, [row['image']])
        elif not allow_build:
            raise RuntimeError('The selected Docker image disappeared. Return to the picker to approve a build; no download started.')
        elif version == 'pinned':
            subprocess.run([*recovery_command(root, tier), '--yes'], check=True)
        else:
            raise RuntimeError('Historical image is absent from both caches. It cannot be reconstructed from verification history; choose pinned or a new refresh.')
    return require(root, tier, version, interface)

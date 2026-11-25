"""Public runtime release locks/artifact staging. No profile/auth access."""
import base64
import hashlib
import io
import json
from pathlib import Path
import runpy
import tarfile
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent.parent
PATHS = runpy.run_path(str(ROOT / 'lib/pisb_paths.py'))


def lock(root):
    return json.loads((Path(root) / 'config/runtime-lock.json').read_text())


def artifact(root, name):
    spec = lock(root)[name]
    folder = PATHS['paths'](root).cache / 'downloads/runtime-release'
    path = folder / (name + '-' + hashlib.sha256(spec['integrity'].encode()).hexdigest()[:16] + '.tgz')
    if path.is_file(): data = path.read_bytes()
    else:
        data = urlopen(Request(spec['url'], headers={'User-Agent': 'agent-sbx-release'}), timeout=180).read()
    if 'sha512-' + base64.b64encode(hashlib.sha512(data).digest()).decode() != spec['integrity']:
        raise ValueError('Public artifact integrity mismatch: ' + name)
    if not path.exists(): folder.mkdir(parents=True, exist_ok=True); path.write_bytes(data)
    return data


def _sha256_artifact(root, spec, name):
    folder = PATHS['paths'](root).cache / 'downloads/runtime-release'
    path = folder / (name + '-' + spec['sha256'][:16] + '.bin')
    data = path.read_bytes() if path.is_file() else urlopen(
        Request(spec['url'], headers={'User-Agent': 'agent-sbx-release'}), timeout=180).read()
    if hashlib.sha256(data).hexdigest() != spec['sha256']:
        raise ValueError('Public artifact sha256 mismatch: ' + name)
    if not path.exists():
        folder.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    return data


def stage_gh(root, folder):
    folder = Path(folder); folder.mkdir(parents=True, exist_ok=True)
    with tarfile.open(fileobj=io.BytesIO(_sha256_artifact(root, lock(root)['gh'], 'gh')), mode='r:gz') as archive:
        member = next(m for m in archive.getmembers() if m.isfile() and m.name.endswith('/bin/gh'))
        (folder / 'gh').write_bytes(archive.extractfile(member).read())
        (folder / 'gh').chmod(0o755)
        prefix = member.name.rsplit('/bin/gh', 1)[0]
        license_member = next((m for m in archive.getmembers() if m.isfile() and m.name == prefix + '/LICENSE'), None)
        if license_member:
            (folder / 'gh-LICENSE').write_bytes(archive.extractfile(license_member).read())
    return folder


def stage(root, folder):
    root, folder = Path(root), Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    for name in ('Dockerfile', 'package.json', 'package-lock.json'):
        (folder / name).write_bytes((root / 'layers/paseo' / name).read_bytes())
    (folder / '.dockerignore').write_text('*.log\n')
    stage_gh(root, folder)
    with tarfile.open(fileobj=io.BytesIO(artifact(root, 'claude')), mode='r:gz') as archive:
        binary = archive.extractfile('package/claude').read()
        if hashlib.sha256(binary).hexdigest() != lock(root)['claude']['binarySha256']:
            raise ValueError('Claude binary hash mismatch')
        (folder / 'claude').write_bytes(binary)
        (folder / 'claude-LICENSE.md').write_bytes(archive.extractfile('package/LICENSE.md').read())
    stage_code(root, folder)
    return folder


def stage_code(root, folder):
    folder = Path(folder); folder.mkdir(parents=True, exist_ok=True)
    code = folder / 'commandcode'; code.mkdir(exist_ok=True)
    with tarfile.open(fileobj=io.BytesIO(artifact(root, 'commandcode')), mode='r:gz') as archive:
        for member in archive.getmembers():
            parts = Path(member.name).parts
            if '..' in parts or not parts or parts[0] != 'package' or not member.isfile(): continue
            relative = Path(*parts[1:])
            if str(relative) not in {'index.ts', 'package.json', 'LICENSE'} and (not relative.parts or relative.parts[0] != 'src'): continue
            path = code / relative; path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(archive.extractfile(member).read())
    return folder

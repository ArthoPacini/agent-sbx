"""Host-side Pi package/add-on preferences. Public settings only; no credentials.

The list is rendered into the disposable guest's Pi settings at launch, so Pi
installs the declared packages on startup. Nothing is installed on the host.
"""
import json
import os
from pathlib import Path
import re
import runpy
import tempfile

PATHS = runpy.run_path(str(Path(__file__).resolve().parent / 'pisb_paths.py'))
ALLOWED_PREFIXES = ('npm:', 'git:', 'https://')


def path(root):
    return PATHS['paths'](root).config / 'addons.json'


def normalize(value):
    if not isinstance(value, str):
        raise ValueError('Package source must be text')
    value = value.strip()
    if not value or len(value) > 200 or any(ord(c) < 33 or ord(c) == 127 for c in value):
        raise ValueError('Package source must be one nonempty token without spaces')
    if value.startswith(('./', '../', '/', '~')):
        raise ValueError('Use an npm:name, git:host/repo or https:// package source')
    spec = value if value.startswith(ALLOWED_PREFIXES) else 'npm:' + value
    if not spec.startswith(ALLOWED_PREFIXES):
        raise ValueError('Use an npm:name, git:host/repo or https:// package source')
    if not re.fullmatch(r'(npm:[^\s]+|git:[^\s]+|https://[^\s]+)', spec):
        raise ValueError('Invalid package source')
    return spec


def valid(spec):
    try:
        return normalize(spec) == spec
    except ValueError:
        return False


def load(root):
    file = path(root)
    if not file.exists():
        return []
    if file.is_symlink():
        raise ValueError('Pi add-ons file cannot be a symlink')
    try:
        data = json.loads(file.read_text(encoding='utf-8'))
    except (OSError, UnicodeError, ValueError):
        raise ValueError('Pi add-ons file is not readable JSON; fix or remove ' + str(file)) from None
    if not isinstance(data, dict) or set(data) != {'version', 'packages'} or data.get('version') != 1:
        raise ValueError('Pi add-ons file needs version 1 and a packages list')
    if not isinstance(data['packages'], list):
        raise ValueError('Pi add-ons packages must be a list')
    result = []
    seen = set()
    for row in data['packages']:
        if not isinstance(row, dict) or set(row) != {'spec', 'enabled'} or not isinstance(row['enabled'], bool):
            raise ValueError('Each Pi add-on needs a spec and a boolean enabled flag')
        if not valid(row['spec']):
            raise ValueError('Invalid Pi add-on source: ' + str(row['spec']))
        if row['spec'] in seen:
            continue
        seen.add(row['spec'])
        result.append({'spec': row['spec'], 'enabled': row['enabled']})
    return result


def save(root, rows):
    file = path(root)
    if file.is_symlink():
        raise ValueError('Pi add-ons file cannot be a symlink')
    file.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    payload = json.dumps({'version': 1, 'packages': rows}, indent=2) + '\n'
    descriptor, temporary = tempfile.mkstemp(dir=file.parent, prefix='.addons-')
    try:
        with os.fdopen(descriptor, 'w', encoding='utf-8') as output:
            output.write(payload)
        os.chmod(temporary, 0o600)
        os.replace(temporary, file)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def enabled(root):
    return tuple(row['spec'] for row in load(root) if row['enabled'])


def toggle(root, spec):
    rows = load(root)
    for row in rows:
        if row['spec'] == spec:
            row['enabled'] = not row['enabled']
            save(root, rows)
            return row['enabled']
    raise ValueError('Unknown Pi add-on: ' + spec)


def add(root, value):
    spec = normalize(value)
    rows = load(root)
    for row in rows:
        if row['spec'] == spec:
            row['enabled'] = True
            save(root, rows)
            return spec
    rows.append({'spec': spec, 'enabled': True})
    save(root, rows)
    return spec


def remove(root, spec):
    rows = load(root)
    remaining = [row for row in rows if row['spec'] != spec]
    if len(remaining) == len(rows):
        raise ValueError('Unknown Pi add-on: ' + spec)
    save(root, remaining)

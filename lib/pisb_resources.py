"""Simple, pre-defined sandbox resource profiles for the pisbl picker.

The selection is public settings only and is applied as explicit sbx --cpus /
--memory overrides at launch. Direct pisb/pisbr/pisbf launches keep using
defaults.json; this file only drives pisbl.
"""
import json
import os
from pathlib import Path
import re
import runpy
import tempfile

PATHS = runpy.run_path(str(Path(__file__).resolve().parent / 'pisb_paths.py'))
DEFAULT = 'standard'
PROFILES = (
    {'id': 'compact', 'title': 'Compact', 'cpus': 4, 'memory': '8g'},
    {'id': 'balanced', 'title': 'Balanced', 'cpus': 8, 'memory': '16g'},
    {'id': 'standard', 'title': 'Standard', 'cpus': 10, 'memory': '24g'},
    {'id': 'large', 'title': 'Large', 'cpus': 16, 'memory': '32g'},
)


def path(root):
    return PATHS['paths'](root).config / 'resources.json'


def validate(row):
    if not isinstance(row, dict) or set(row) != {'id', 'title', 'cpus', 'memory'}:
        raise ValueError('Invalid sandbox resource profile')
    if not isinstance(row['cpus'], int) or isinstance(row['cpus'], bool) or not 1 <= row['cpus'] <= 256:
        raise ValueError('CPU count must be between 1 and 256')
    if not isinstance(row['memory'], str) or not re.fullmatch(r'[1-9][0-9]*[mg]', row['memory']):
        raise ValueError('Memory must use m or g units, for example 24g')
    return row


def host_cpus():
    """Logical CPUs this host can give a guest; None when unknown.

    sbx rejects a request for more CPUs than the host provides, so launches
    clamp against this instead of failing after the image is ready.
    """
    count = os.cpu_count()
    if isinstance(count, bool) or not isinstance(count, int) or count < 1:
        return None
    return count


def limit_cpus(cpus):
    """Never ask for more CPUs than the host has; 0 keeps sbx auto-sizing."""
    if isinstance(cpus, bool) or not isinstance(cpus, int) or cpus <= 0:
        return cpus
    available = host_cpus()
    return cpus if available is None else min(cpus, available)


def reduced(row):
    """True when this profile asks for more CPUs than the host provides."""
    validate(row)
    return limit_cpus(row['cpus']) < row['cpus']


def by_id(profile):
    row = next((item for item in PROFILES if item['id'] == profile), None)
    if row is None:
        raise ValueError('Unknown sandbox resource profile: ' + str(profile))
    return validate(dict(row))


def summary(row):
    amount = row['memory'][:-1] + (' GB' if row['memory'].endswith('g') else ' MB')
    return str(limit_cpus(row['cpus'])) + ' CPUs / ' + amount


def label(row):
    suffix = ' (default)' if row['id'] == DEFAULT else ''
    if reduced(row):
        suffix = ' (host max)' + suffix
    return row['title'] + ' — ' + summary(row) + suffix


def args(row):
    validate(row)
    return ['--cpus', str(limit_cpus(row['cpus'])), '--memory', row['memory']]


def load(root):
    file = path(root)
    if not file.exists():
        return by_id(DEFAULT)
    if file.is_symlink():
        raise ValueError('Sandbox resources file cannot be a symlink')
    try:
        data = json.loads(file.read_text(encoding='utf-8'))
    except (OSError, UnicodeError, ValueError):
        raise ValueError('Sandbox resources file is not readable JSON; fix or remove ' + str(file)) from None
    if not isinstance(data, dict) or set(data) != {'version', 'profile'} or data.get('version') != 1:
        raise ValueError('Sandbox resources file needs version 1 and a profile id')
    return by_id(data['profile'])


def save(root, profile):
    by_id(profile)
    file = path(root)
    if file.is_symlink():
        raise ValueError('Sandbox resources file cannot be a symlink')
    file.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    payload = json.dumps({'version': 1, 'profile': profile}, indent=2) + '\n'
    descriptor, temporary = tempfile.mkstemp(dir=file.parent, prefix='.resources-')
    try:
        with os.fdopen(descriptor, 'w', encoding='utf-8') as output:
            output.write(payload)
        os.chmod(temporary, 0o600)
        os.replace(temporary, file)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)

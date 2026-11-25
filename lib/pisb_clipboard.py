"""Host-side sbx clipboard help. Enables text copy when the host setting is off.

Inside an sbx guest, wl-copy/xclip are shims that fail until the host allows
text copy. This module only touches that one public sbx setting; it never reads
or writes clipboard contents.
"""
import json
import subprocess

SETTING = 'clipboard.textCopy'


def _value(data):
    value = data.get('value') if isinstance(data, dict) else data
    if isinstance(value, str) and value.strip().lower() in {'true', 'false'}:
        return value.strip().lower() == 'true'
    return value


def status(runner=subprocess.run):
    try:
        result = runner(['sbx', '--no-input', 'settings', 'get', '--json', SETTING],
                        capture_output=True, text=True, timeout=20)
    except (OSError, subprocess.SubprocessError):
        return None
    if result.returncode:
        return None
    try:
        return _value(json.loads(result.stdout))
    except (TypeError, ValueError):
        return None


def ensure(runner=subprocess.run, out=print):
    """Return True when text copy is on (or was enabled), False when unknown/failed."""
    current = status(runner)
    if current is True:
        return True
    if current is not False:
        return False
    try:
        result = runner(['sbx', '--no-input', 'settings', 'set', SETTING, 'true'],
                        capture_output=True, text=True, timeout=20)
    except (OSError, subprocess.SubprocessError):
        return False
    if result.returncode:
        out('pisb: clipboard text copy is disabled. Enable it on the host with: '
            'sbx settings set ' + SETTING + ' true')
        return False
    out('pisb: enabled sbx clipboard text copy on the host (setting ' + SETTING + ').')
    return True

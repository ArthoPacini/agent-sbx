"""Read-only GitHub access setup and status. Never prints or returns token values.

sbx uses the host-managed `github` secret (the proxy supplies GH_TOKEN to the
guest). Ordinary Docker stores a fine-grained token in app config with mode 0600
and mounts it read-only, so it never appears in `docker create` arguments.
"""
import getpass
import os
from pathlib import Path
import re
import runpy
import tempfile

PATHS = runpy.run_path(str(Path(__file__).resolve().parent / 'pisb_paths.py'))
AUTH = runpy.run_path(str(Path(__file__).resolve().parent / 'pisb_auth.py'))
TOKEN_PATTERN = re.compile(r'(github_pat_|gh[opsur]_)[A-Za-z0-9_]+')
TOKEN_NAME = 'github-token'


def sbx_setup_command():
    return ['sbx', 'secret', 'set', 'github']


def sbx_status():
    data = AUTH['inventory']()
    if data is None:
        return 'unknown'
    return 'configured' if 'github' in data['services'] else 'missing'


def token_path(root):
    return PATHS['paths'](root).config / TOKEN_NAME


def pidc_status(root):
    path = token_path(root)
    if not path.exists() and not path.is_symlink():
        return 'missing'
    if path.is_symlink() or not path.is_file():
        return 'invalid'
    try:
        mode = path.stat().st_mode
    except OSError:
        return 'invalid'
    if mode & 0o077:
        return 'unsafe-permissions'
    try:
        return 'configured' if path.stat().st_size > 0 else 'invalid'
    except OSError:
        return 'invalid'


def pidc_token_file(root):
    path = token_path(root)
    return path if pidc_status(root) == 'configured' else None


def validate_token(value):
    if not isinstance(value, str):
        raise ValueError('GitHub token must be text')
    value = value.strip()
    if not value or len(value) > 2048 or any(c.isspace() or ord(c) < 33 for c in value):
        raise ValueError('GitHub token must be one nonempty token without spaces')
    if not TOKEN_PATTERN.fullmatch(value):
        raise ValueError('Expected a GitHub token such as github_pat_... or ghp_...')
    return value


def pidc_configure(root, prompt=getpass.getpass):
    value = validate_token(prompt('Read-only GitHub token (input hidden): '))
    file = token_path(root)
    if file.is_symlink():
        raise ValueError('GitHub token file cannot be a symlink')
    file.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    descriptor, temporary = tempfile.mkstemp(dir=file.parent, prefix='.github-token-')
    try:
        with os.fdopen(descriptor, 'w', encoding='utf-8') as output:
            output.write(value + '\n')
        os.chmod(temporary, 0o600)
        os.replace(temporary, file)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
    return file


def pidc_remove(root):
    file = token_path(root)
    if file.is_symlink():
        raise ValueError('GitHub token file cannot be a symlink')
    if file.exists():
        file.unlink()


def summary(status):
    return {
        'configured': 'read-only GitHub token configured',
        'missing': 'GitHub token not configured',
        'unknown': 'GitHub status unknown (sbx unavailable)',
        'invalid': 'saved GitHub token is invalid',
        'unsafe-permissions': 'saved GitHub token has unsafe permissions (want 0600)',
    }.get(status, 'GitHub status unknown')

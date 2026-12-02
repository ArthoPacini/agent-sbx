#!/usr/bin/env python3
"""Guest-only Paseo startup. Password input belongs to the official guest CLI."""
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys


def config(wrapper, web_ui=True):
    providers = {name: {'enabled': False} for name in
                 ('claude', 'codex', 'copilot', 'opencode', 'omp', 'antigravity', 'muse')}
    providers['pi'] = {'enabled': True, 'command': [str(wrapper)], 'paseoTools': {'enabled': False}}
    return {
        'version': 1,
        'daemon': {'listen': '0.0.0.0:6767', 'hostnames': ['localhost', '127.0.0.1'],
                   'relay': {'enabled': False, 'requireProtectedSecurity': True},
                   'usage': {'enabled': False}, 'mcp': {'enabled': False, 'injectIntoAgents': False},
                   'browserTools': {'enabled': False}},
        'agents': {'providers': providers, 'resumeOnStartup': False, 'idleRuntimeCleanup': False,
                   'metadataGeneration': {'providers': []},
                   'skills': {'selection': {'mode': 'custom', 'skills': []}}},
        'features': {'webUi': {'enabled': web_ui}, 'dictation': {'enabled': False},
                     'voiceMode': {'enabled': False}},
        'pluginsEnabled': False,
        'log': {'console': {'level': 'warn'}, 'file': {'level': 'warn'}},
    }


def wrapper_text(arguments, trust='ignore', bootstrap=True):
    if trust not in {'ignore', 'allow'}: raise ValueError('Invalid project-trust selection')
    # Bundled providers are declared in the guest's Pi settings, so bare Pi,
    # Paseo catalog probes, and regular sessions all discover the same package.
    command = ['pi', '--approve' if trust == 'allow' else '--no-approve', *arguments]
    bootstrap_line = 'node /home/agent/.local/share/pisb/codex-bootstrap.mjs\n' if bootstrap else ''
    return ('#!/bin/sh\nset -eu\n' + bootstrap_line +
            'exec ' + shlex.join(command) + ' "$@"\n')


def write_private(path, content, mode=0o600):
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW, mode)
    with os.fdopen(descriptor, 'w') as output: output.write(content)
    path.chmod(mode)


def prepare(home, arguments, web_ui=True, trust='ignore', bootstrap=True):
    home = Path(home)
    if home.is_symlink(): raise ValueError('Guest Paseo home cannot be a symlink')
    home.mkdir(parents=True, exist_ok=True, mode=0o700)
    home.chmod(0o700)
    wrapper = home / 'pi-entry'
    write_private(wrapper, wrapper_text(arguments, trust, bootstrap), 0o700)
    write_private(home / 'config.json', json.dumps(config(wrapper, web_ui), indent=2) + '\n')
    return home


def environment(home, web_ui=True, original=None):
    env = dict(os.environ if original is None else original)
    # Never inherit an alternate daemon, relay, password, or deployment config.
    env = {key: value for key, value in env.items() if not key.startswith('PASEO_')}
    env.update(PASEO_HOME=str(home), PASEO_LISTEN='0.0.0.0:6767',
               PASEO_RELAY_ENABLED='false', PASEO_WEB_UI_ENABLED='true' if web_ui else 'false',
               PASEO_LOG_CONSOLE_LEVEL='warn', PASEO_LOG_FILE_LEVEL='warn')
    return env


def refresh_pi():
    """Best-effort Pi refresh before the daemon starts; sbx kits only."""
    script = Path('/home/agent/.local/share/pisb/pi-self-update.sh')
    if script.is_file():
        subprocess.run(['sh', str(script)])
        prefix = str(Path.home() / '.local/share/pisb/pi-latest/bin')
        if Path(prefix).is_dir():
            os.environ['PATH'] = prefix + os.pathsep + os.environ.get('PATH', '')


def main():
    if sys.platform != 'linux': raise ValueError('Paseo entrypoint is guest-only')
    if os.environ.get('PISB_PASEO_BOOTSTRAP', '1') != '0':
        refresh_pi()  # plain pidc Paseo reuses the entrypoint's own refresh
    if not sys.stdin.isatty(): raise ValueError('A terminal is required for private password setup')
    web_ui = os.environ.get('PISB_PASEO_WEB_UI', 'on') == 'on'
    trust = os.environ.get('PISB_PASEO_TRUST', 'ignore')
    bootstrap = os.environ.get('PISB_PASEO_BOOTSTRAP', '1') != '0'
    home = prepare(Path.home() / '.local/share/pisb/paseo', sys.argv[1:], web_ui, trust, bootstrap)
    env = environment(home, web_ui)
    print('Set a temporary Paseo connection password below. It is not a model-provider login.', flush=True)
    result = subprocess.run(['paseo', 'daemon', 'set-password', '--home', str(home)], env=env)
    if result.returncode: return result.returncode
    saved = json.loads((home / 'config.json').read_text())
    password_hash = saved.get('daemon', {}).get('auth', {}).get('password', '')
    if not re.fullmatch(r'\$2[aby]\$\d{2}\$[./A-Za-z0-9]{53}', password_hash):
        raise ValueError('Paseo refused: password authentication was not configured')
    (home / 'config.json').chmod(0o600)
    if bootstrap:
        print('Paseo direct-local server starting; relay OFF. Ctrl-C stops/removes this guest.\n'
              'Paseo UI history is guest-only; Pi transcripts follow --sessions.\n'
              'Use the original project path in Paseo; worktrees outside it are guest-only.', flush=True)
    else:
        print('Paseo direct-local server starting; relay OFF. Ctrl-C stops/removes this container.\n'
              'Paseo UI history and password are container-only; the shared Pi profile/sessions persist.\n'
              'Use the original project path in Paseo.', flush=True)
    os.execvpe('paseo', ['paseo', 'daemon', 'run', '--home', str(home)], env)


if __name__ == '__main__':
    try: raise SystemExit(main())
    except (OSError, ValueError) as error:
        print('Paseo guest startup refused: ' + str(error), file=sys.stderr)
        raise SystemExit(1)

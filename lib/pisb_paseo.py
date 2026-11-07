"""Paseo runtime settings. The binary is bundled in every current tier.

No image selection/install logic lives here: terminal and Paseo use the same
image cache/provisioning path. Public settings only; no passwords.
"""
import socket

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


def host_port(value):
    options(value)
    port = 0 if value == 'auto' else int(value)
    # sbx owns the eventual binding. A race fails closed, never on a wider interface.
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
        server.bind(('127.0.0.1', port))
        return server.getsockname()[1]


def configure(current):
    """Minimal prompt: only choices with a real trade-off.

    The bundled browser UI is always enabled here because Paseo access is the
    point of this mode; use explicit ``--paseo-web-ui off`` to disable it.
    Launching was already authorized by selecting Paseo, so there is no
    redundant "continue?" confirmation.
    """
    print('\nPaseo direct-local (experimental): 127.0.0.1 only, relay OFF, '
          'browser UI on, password set privately in the guest.')
    port = input('Host port [auto]: ').strip() or current['port']
    print('Load this project\'s .pi/ config? That can run executable extensions,')
    print('MCP servers, skills and hooks from the repo. AGENTS.md/CLAUDE.md always load.')
    trust = input('Load project .pi/ code in the guest? [y/N]: ').strip().lower()
    if trust not in {'', 'y', 'yes', 'n', 'no'}:
        raise ValueError('Answer yes or no for project trust')
    return options(port, 'on', 'allow' if trust in {'y', 'yes'} else 'ignore')

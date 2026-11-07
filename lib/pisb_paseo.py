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
    """Public settings only, before a guest exists; password uses the guest TTY."""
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

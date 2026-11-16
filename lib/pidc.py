"""Ordinary Docker backend. Profile paths only: never open native auth files.

No sbx modules, proxies, Docker socket, host-wide mounts or image imports.
"""
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import subprocess
import uuid

ROOT = Path(__file__).resolve().parent.parent
PROFILES = runpy.run_path(str(ROOT / 'lib/pisb_profiles.py'))
PATHS = runpy.run_path(str(ROOT / 'lib/pisb_paths.py'))
RUNTIME_CONTEXT = '/opt/pidc/runtime/AGENTS.md'


def manifest(root):
    data = json.loads((Path(root) / 'containers/images.json').read_text())
    if data.get('version') != 1 or set(data['images']) != {'base', 'light', 'full'}:
        raise ValueError('Invalid Docker image manifest')
    release = json.loads((Path(root) / data['runtimeLock']).read_text())
    for key in ('piVersion', 'claudeVersion', 'npmVersion', 'uvImage', 'mermaidVersion'):
        data[key] = release[key]
    data['images']['base']['parent'] = release['nodeDebian']
    data['images']['light']['parent'] = release['nodeAlpine']
    return data


def image_ref(root, image='base'):
    data = manifest(root)
    if image not in data['images']: raise ValueError('image must be base, light or full')
    h = hashlib.sha256()
    for path in ('containers/images.json', 'containers/' + image + '/Dockerfile', 'containers/entrypoint.sh'):
        h.update((Path(root) / path).read_bytes())
    h.update((Path(root) / 'config/runtime-lock.json').read_bytes())
    if image == 'full':
        h.update(image_ref(root, 'base').encode())
        for path in ('layers/full/requirements.lock', 'layers/browser/requirements.lock',
                     'layers/tools-lock.json', 'layers/tools-lock-v2.json', 'layers/browser/pisb-browser',
                     'layers/browser/mmdc-wrapper', 'layers/full/python-docs'):
            h.update((Path(root) / path).read_bytes())
    return 'docker.io/local/agent-sbx-docker-' + image + ':v1-' + h.hexdigest()[:12]


def ensure_engine():
    try:
        result = subprocess.run(['docker', 'info', '--format', '{{.OSType}}/{{.Architecture}}'],
                                capture_output=True, text=True, timeout=20)
    except (OSError, subprocess.SubprocessError):
        raise ValueError('Docker is unavailable; start Docker Desktop/Engine') from None
    if result.returncode or not result.stdout.strip().startswith('linux/'):
        raise ValueError('A running Linux Docker engine is required; no sbx fallback')


def image_exists(ref):
    try:
        return subprocess.run(['docker', 'image', 'inspect', '--format', '{{.Id}}', ref],
                              capture_output=True, timeout=20).returncode == 0
    except (OSError, subprocess.SubprocessError): return False


def safe_path(value):
    value = str(value)
    if any(c in value for c in ':,\n\r\x00'): raise ValueError('Mount paths cannot contain colons, commas or control characters')
    path = Path(value).expanduser()
    if not path.is_absolute(): path = Path.cwd() / path
    return path.resolve()


def configuration(home, agent):
    if agent not in {'pi', 'claude'}: raise ValueError('Unknown agent')
    home = safe_path(home)
    names = ['.pi'] if agent == 'pi' else ['.claude', '.claude.json']
    result = []
    for name in names:
        source = home / name
        if source.is_symlink(): raise ValueError('Selected profile roots cannot be symlinks: ' + str(source))
        if source.exists() and ((name == '.claude.json') != source.is_file()):
            raise ValueError('Unexpected profile path type: ' + str(source))
        result.append(source)
    if agent == 'pi':
        for cache in ('bin', 'npm', 'git'):
            if (home / '.pi/agent' / cache).is_symlink():
                raise ValueError('Pi native cache targets cannot be symlinks')
        if (home / '.pi/agent').is_symlink(): raise ValueError('Pi agent directory cannot be a symlink')
    return result


def workspace(value, config_home, agent):
    project = safe_path(value)
    home = Path.home().resolve()
    if not project.is_dir(): raise ValueError('Project directory does not exist')
    if project in {Path('/'), home, config_home}: raise ValueError('Refusing HOME or / as a project')
    protected = [*configuration(config_home, agent), home / '.pi', home / '.claude', home / '.claude.json',
                 home / '.ssh', home / '.docker', home / 'Library/Keychains']
    for path in protected:
        path = path.resolve()
        if project.is_relative_to(path) or path.is_relative_to(project):
            raise ValueError('Project overlaps private host configuration; select one separate project')
    return project


def context(root, image, profile='none'):
    parts = [(Path(root) / 'containers/agents' / name).read_text().strip() for name in ('common.md', image + '.md')]
    if profile != 'none': parts.append(PROFILES['read'](root, profile))
    return '\n\n---\n\n'.join(parts) + '\n'


def prepare_configuration(home, agent):
    """Only create missing profile paths on an actual user launch; never read keys."""
    for source in configuration(home, agent):
        if source.exists(): continue
        if source.name == '.claude.json':
            source.parent.mkdir(parents=True, exist_ok=True)
            with source.open('x') as output: output.write('{}\n')
            source.chmod(0o600)
        else: source.mkdir(parents=True, mode=0o700)
    if agent == 'pi':
        for sub in ('agent', 'agent/bin', 'agent/npm', 'agent/git'):
            (home / '.pi' / sub).mkdir(exist_ok=True, mode=0o700)


def plan(root, project, image='base', agent='pi', config_home=None, profile='none', native=(),
         cpus=None, memory=None, uid=None, gid=None, tty=True):
    data = manifest(root)
    if image not in data['images'] or agent not in data['images'][image]['agents']:
        raise ValueError('This image does not support that agent; LIGHT is Pi-only')
    home = safe_path(config_home or Path.home())
    if not home.is_dir(): raise ValueError('Configuration home does not exist')
    project = workspace(project, home, agent)
    if cpus is not None and (not isinstance(cpus, int) or cpus < 1): raise ValueError('cpus must be positive')
    if memory is not None and not re.fullmatch(r'[1-9][0-9]*[mg]', memory): raise ValueError('memory must use m/g units')
    uid, gid = os.getuid() if uid is None else uid, os.getgid() if gid is None else gid
    if type(uid) is not int or type(gid) is not int or not 1 <= uid < 2**31 or not 0 <= gid < 2**31:
        raise ValueError('Run as a non-root caller with valid UID/GID')
    for argument in native:
        if argument.partition('=')[0] in {'--api-key', '--token', '--oauth-token'}:
            raise ValueError('Use the selected profile for credentials, not command-line secret flags')
    # This data is public instructions, not credentials, and is copied to the guest before start.
    instructions = context(root, image, profile)
    name = 'pidc-' + agent + '-' + uuid.uuid4().hex
    command = ['docker', 'create', '--rm', '--interactive']
    if tty: command.append('--tty')
    command += ['--name', name, '--label', 'sh.agent-sbx.runtime=plain-docker',
                '--label', 'sh.agent-sbx.pidc=' + name, '--pull', 'never',
                '--security-opt', 'no-new-privileges:true', '--cap-drop', 'ALL']
    for cap in ('CHOWN', 'SETUID', 'SETGID', 'DAC_OVERRIDE'): command += ['--cap-add', cap]
    command += ['--pids-limit', '512', '--workdir', str(project),
                '--env', 'HOME=' + str(home), '--env', 'PIDC_UID=' + str(uid),
                '--env', 'PIDC_GID=' + str(gid), '--env', 'PIDC_AGENT=' + agent,
                '--env', 'GIT_TERMINAL_PROMPT=0', '--env', 'GCM_INTERACTIVE=never',
                '--env', 'GIT_ASKPASS=/bin/false', '--env', 'SSH_ASKPASS=/bin/false',
                '--mount', 'type=bind,source=' + str(project) + ',target=' + str(project)]
    if cpus is not None: command += ['--cpus', str(cpus)]
    if memory is not None: command += ['--memory', memory]
    mounts = [{'source': str(project), 'target': str(project), 'access': 'rw', 'kind': 'project'}]
    for source in configuration(home, agent):
        command += ['--mount', 'type=bind,source=' + str(source) + ',target=' + str(source)]
        mounts.append({'source': str(source), 'target': str(source), 'access': 'rw', 'kind': 'agent-profile'})
    if agent == 'pi':
        for cache in ('bin', 'npm', 'git'):
            target = str(home / '.pi/agent' / cache)
            command += ['--mount', 'type=volume,target=' + target + ',volume-nocopy']
            mounts.append({'target': target, 'kind': 'anonymous-linux-cache'})
    ref = image_ref(root, image)
    args = ['pi', '--append-system-prompt', RUNTIME_CONTEXT] if agent == 'pi' else ['claude', '--append-system-prompt-file', RUNTIME_CONTEXT]
    command += [ref, *args, *native]
    return {'runtime': 'plain-docker', 'image': ref, 'preset': image, 'agent': agent, 'name': name,
            'workspace': str(project), 'configHome': str(home), 'profile': profile, 'mounts': mounts, 'create': command,
            'instructions': instructions, 'contextDestination': RUNTIME_CONTEXT,
            'realProfileShared': True, 'sbxProxy': False, 'dockerSocketMounted': False, 'started': False}

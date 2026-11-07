"""Provider readiness and host-only setup commands. Never returns secret values.

`sbx secret set-custom` generates a NEW random placeholder on every run and
refuses a second custom secret with the same env var. Re-running setup must
therefore pass the placeholder that already exists, otherwise updates fail with
"custom secret env ... already exists". Real secret values are never read.
"""
from pathlib import Path
import json
import re
import runpy
import subprocess
import sys

PATHS=runpy.run_path(str(Path(__file__).resolve().parent/'pisb_paths.py'))
CODEX=runpy.run_path(str(Path(__file__).resolve().parent.parent/'bin/pisb-register-codex'))
COMMANDCODE_ENV='COMMAND_CODE_API_KEY'
COMMANDCODE_HOST='api.commandcode.ai'
PLACEHOLDER=re.compile(r'sbx-cs-[a-zA-Z0-9_-]+')


def inventory():
    """Live host inventory: service names plus custom env -> placeholder mappings."""
    try:
        result=subprocess.run(['sbx','secret','ls','--json'],capture_output=True,text=True,timeout=20)
    except (OSError,subprocess.SubprocessError):return None
    if result.returncode:return None
    try:data=json.loads(result.stdout)
    except ValueError:return None
    if not isinstance(data,dict):return None
    services={row.get('name') for row in data.get('secrets') or [] if isinstance(row,dict)}
    custom={}
    for row in data.get('custom_secrets') or []:
        if not isinstance(row,dict):continue
        env,placeholder=row.get('env'),row.get('placeholder')
        if isinstance(env,str) and isinstance(placeholder,str):
            custom.setdefault(env,placeholder)
    return {'services':services,'custom':custom}


def names():
    """Placeholder/name set, kept for callers that only need membership."""
    data=inventory()
    if data is None:return None
    return data['services']|set(data['custom'].values())


def commandcode_placeholder(data=None):
    data=inventory() if data is None else data
    value=(data or {}).get('custom',{}).get(COMMANDCODE_ENV)
    return value if isinstance(value,str) and PLACEHOLDER.fullmatch(value) else None


def commandcode_command(data=None):
    """Reuse the existing placeholder so an existing secret is updated in place."""
    command=['sbx','secret','set-custom','--host',COMMANDCODE_HOST,'--env',COMMANDCODE_ENV]
    placeholder=commandcode_placeholder(data)
    if placeholder:command.extend(['--placeholder',placeholder])
    return command


def identifier(auth,name):
    path=auth/name
    try:data=json.loads(path.read_text())
    except (OSError,ValueError):return None
    value=data.get('id') if isinstance(data,dict) else None
    return value if isinstance(value,str) and re.fullmatch(r'[a-f0-9]{32}',value) else None


def registry_placeholder(auth):
    try:data=json.loads((auth/'custom-placeholders.json').read_text())
    except (OSError,ValueError):return None
    value=data.get('commandcode',{}).get('placeholderName') if isinstance(data,dict) else None
    return value if isinstance(value,str) and PLACEHOLDER.fullmatch(value) else None


def sync_registry(root,data=None):
    """Persist the live public placeholder name. Names only; never a secret value."""
    data=inventory() if data is None else data
    if data is None:return False
    placeholder=commandcode_placeholder(data)
    if not placeholder:return False
    auth=PATHS['paths'](root).auth
    if registry_placeholder(auth)==placeholder:return False
    path=auth/'custom-placeholders.json'
    if path.is_symlink():raise ValueError('Placeholder registry cannot be a symlink')
    current={}
    if path.exists():
        existing=json.loads(path.read_text())
        if isinstance(existing,dict):current=existing
    current.setdefault('commandcode',{}).update({'host':COMMANDCODE_HOST,'env':COMMANDCODE_ENV,
                                                 'placeholderName':placeholder})
    path.parent.mkdir(parents=True,exist_ok=True)
    temporary=path.with_suffix('.tmp')
    temporary.write_text(json.dumps(current,indent=2)+'\n',encoding='utf-8')
    temporary.chmod(0o600)
    temporary.replace(path)
    return True


def providers(root,available=None,data=None):
    layout=PATHS['paths'](root);auth=layout.auth
    if available is not None:
        # Explicit inventory: never query the live store from inside a status call.
        data={'services':set(available),'custom':{}} if data is None else data
        known=set(available);unknown=False
    else:
        data=inventory() if data is None else data
        if data is None:
            known=None;unknown=True
        else:
            known=data['services']|set(data['custom'].values());unknown=False
    rows=[]
    def add(identifier_name,label,setup,expected):
        if unknown:status,detail='unknown','cannot list host secret store'
        elif expected and all(item in known for item in expected):status,detail='configured','ready'
        else:status,detail='missing','not configured'
        rows.append({'id':identifier_name,'label':label,'status':status,'detail':detail,'setup':setup})
    live=commandcode_placeholder(data)
    cc=live or registry_placeholder(auth)
    add('commandcode','CommandCode GOAT',commandcode_command(data),
        [cc] if cc else [])
    add('openrouter','OpenRouter',['sbx','secret','set','openrouter'],['openrouter'])
    codex_id=identifier(auth,'codex-placeholder-id.json')
    codex_expected=[]
    if codex_id:
        try:codex_expected=list(CODEX['placeholders'](codex_id).values())
        except (ValueError,TypeError):codex_expected=[]
    add('codex','OpenAI Codex legacy',[sys.executable,str(Path(root)/'bin/pisb-register-codex')],codex_expected)
    claude_id=identifier(auth,'claude-placeholder-id.json')
    add('claude','Claude subscription',[sys.executable,str(Path(root)/'bin/pisb-claude-setup')],
        ['sk-ant-oat01-pisb-'+claude_id] if claude_id else [])
    return rows

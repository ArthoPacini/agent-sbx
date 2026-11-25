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
DEEPSEEK_ENV='DEEPSEEK_API_KEY'
DEEPSEEK_HOST='api.deepseek.com'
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


def custom_placeholder(data,env):
    data=inventory() if data is None else data
    value=(data or {}).get('custom',{}).get(env)
    return value if isinstance(value,str) and PLACEHOLDER.fullmatch(value) else None


def custom_command(data,host,env):
    """Reuse the existing placeholder so an existing secret is updated in place."""
    command=['sbx','secret','set-custom','--host',host,'--env',env]
    placeholder=custom_placeholder(data,env)
    if placeholder:command.extend(['--placeholder',placeholder])
    return command


def commandcode_placeholder(data=None):
    return custom_placeholder(data,COMMANDCODE_ENV)


def commandcode_command(data=None):
    return custom_command(data,COMMANDCODE_HOST,COMMANDCODE_ENV)


def deepseek_placeholder(data=None):
    return custom_placeholder(data,DEEPSEEK_ENV)


def deepseek_command(data=None):
    return custom_command(data,DEEPSEEK_HOST,DEEPSEEK_ENV)


def identifier(auth,name):
    path=auth/name
    try:data=json.loads(path.read_text())
    except (OSError,ValueError):return None
    value=data.get('id') if isinstance(data,dict) else None
    return value if isinstance(value,str) and re.fullmatch(r'[a-f0-9]{32}',value) else None


def registry_placeholder(auth,provider='commandcode'):
    try:data=json.loads((auth/'custom-placeholders.json').read_text())
    except (OSError,ValueError):return None
    value=data.get(provider,{}).get('placeholderName') if isinstance(data,dict) else None
    return value if isinstance(value,str) and PLACEHOLDER.fullmatch(value) else None


def sync_registry(root,data=None):
    """Persist live public placeholder names. Names only; never a secret value."""
    data=inventory() if data is None else data
    if data is None:return False
    auth=PATHS['paths'](root).auth
    path=auth/'custom-placeholders.json'
    current={}
    if path.exists():
        if path.is_symlink():raise ValueError('Placeholder registry cannot be a symlink')
        try:
            existing=json.loads(path.read_text())
            if isinstance(existing,dict):current=existing
        except (OSError,ValueError):current={}
    changed=False
    for provider,host,env in (('commandcode',COMMANDCODE_HOST,COMMANDCODE_ENV),
                              ('deepseek',DEEPSEEK_HOST,DEEPSEEK_ENV)):
        placeholder=custom_placeholder(data,env)
        if not placeholder:continue
        desired={'host':host,'env':env,'placeholderName':placeholder}
        if current.get(provider)==desired:continue
        current.setdefault(provider,{}).update(desired)
        changed=True
    if not changed:return False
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
    add('github','GitHub read-only token',['sbx','secret','set','github'],['github'])
    ds=deepseek_placeholder(data) or registry_placeholder(auth,'deepseek')
    add('deepseek','DeepSeek API',deepseek_command(data),[ds] if ds else [])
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

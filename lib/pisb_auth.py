"""Provider readiness and host-only setup commands. Never returns secret values."""
from pathlib import Path
import json
import re
import runpy
import subprocess
import sys

PATHS=runpy.run_path(str(Path(__file__).resolve().parent/'pisb_paths.py'))
CODEX=runpy.run_path(str(Path(__file__).resolve().parent.parent/'bin/pisb-register-codex'))


def names():
    result=subprocess.run(['sbx','secret','ls','--quiet'],capture_output=True,text=True,timeout=20)
    if result.returncode:return None
    return {line.strip() for line in result.stdout.splitlines() if line.strip()}


def identifier(auth,name):
    path=auth/name
    try:data=json.loads(path.read_text())
    except (OSError,ValueError):return None
    value=data.get('id') if isinstance(data,dict) else None
    return value if isinstance(value,str) and re.fullmatch(r'[a-f0-9]{32}',value) else None


def providers(root,available=None):
    layout=PATHS['paths'](root);auth=layout.auth
    known=names() if available is None else set(available)
    unknown=known is None
    rows=[]
    def add(identifier_name,label,setup,expected):
        if unknown:status,detail='unknown','cannot list host secret store'
        elif expected and all(item in known for item in expected):status,detail='configured','ready'
        else:status,detail='missing','not configured'
        rows.append({'id':identifier_name,'label':label,'status':status,'detail':detail,'setup':setup})
    registry=auth/'custom-placeholders.json'
    try:data=json.loads(registry.read_text());cc=data.get('commandcode',{}).get('placeholderName')
    except (OSError,ValueError,AttributeError):cc=None
    add('commandcode','CommandCode GOAT',
        ['sbx','secret','set-custom','--host','api.commandcode.ai','--env','COMMAND_CODE_API_KEY'],
        [cc] if isinstance(cc,str) and re.fullmatch(r'sbx-cs-[a-zA-Z0-9_-]+',cc) else [])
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

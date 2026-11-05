"""Project-local session inventory. Lists metadata only; never prints transcript content."""
from pathlib import Path
import json
import os
import time

AGENTS=('pi','claude')

def root(workspace):
    return Path(workspace).resolve()/'.pisb'/'sessions'

def entries(workspace, agent=None):
    if agent is not None and agent not in AGENTS:raise ValueError('agent must be pi or claude')
    base=root(workspace);result=[]
    for current in (AGENTS if agent is None else (agent,)):
        folder=base/current
        if not folder.exists():continue
        if folder.is_symlink():raise ValueError('session directory cannot be a symlink')
        for directory,subdirs,files in os.walk(folder,followlinks=False):
            directory=Path(directory)
            if directory.is_symlink():raise ValueError('session directory cannot be a symlink')
            for name in files:
                if not name.endswith('.jsonl'):continue
                path=directory/name
                if path.is_symlink():raise ValueError('session file cannot be a symlink')
                if not path.resolve().is_relative_to(base.resolve()):raise ValueError('session path escaped its root')
                stem=path.stem
                identifier=stem.split('_')[-1] if current=='pi' else stem
                stat=path.stat()
                result.append({'agent':current,'id':identifier,'stem':stem,'path':str(path),
                               'relative':str(path.relative_to(base)),'size':stat.st_size,'mtime':stat.st_mtime})
    return sorted(result,key=lambda row:row['mtime'],reverse=True)

def table(rows):
    if not rows:return 'No saved sessions.'
    lines=['AGENT   ID                                    MODIFIED              SIZE']
    for row in rows:
        stamp=time.strftime('%Y-%m-%d %H:%M',time.localtime(row['mtime']))
        lines.append(f"{row['agent']:<7} {row['id']:<36} {stamp:<19} {row['size']:>8}")
    return '\n'.join(lines)

def find(workspace,identifier,agent=None):
    rows=[row for row in entries(workspace,agent) if row['id']==identifier or row['stem']==identifier]
    if not rows:raise ValueError('session not found')
    if len(rows)>1:raise ValueError('session ID is ambiguous; add --agent pi or --agent claude')
    return rows[0]

def remove(workspace,identifier,agent=None):
    row=find(workspace,identifier,agent);path=Path(row['path']);base=root(workspace)
    if path.is_symlink() or not path.is_file():raise ValueError('session is not a regular file')
    path.unlink()
    parent=path.parent
    while parent!=base and parent.is_relative_to(base):
        try:parent.rmdir()
        except OSError:break
        parent=parent.parent
    return row

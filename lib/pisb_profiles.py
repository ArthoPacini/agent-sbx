"""Selectable instruction profiles: plain AGENTS.md text from a user-owned folder."""
from pathlib import Path
import re
import runpy

PATHS=runpy.run_path(str(Path(__file__).resolve().parent/'pisb_paths.py'))
NAME=re.compile(r'[a-z0-9]+(?:-[a-z0-9]+)*')
LIMIT=64*1024

def root(app_root):
    return PATHS['paths'](app_root).profiles

def roots(app_root):
    user=root(app_root);builtin=Path(app_root).resolve()/'profiles'
    return [user] if builtin==user else [user,builtin]

def _file(base,name):
    path=base/name/'AGENTS.md'
    if path.is_symlink() or not path.is_file():return None
    if path.stat().st_size>LIMIT:raise ValueError('profile is too large')
    try:text=path.read_text(encoding='utf-8').strip()
    except UnicodeError:raise ValueError('profile must be UTF-8') from None
    if not text:raise ValueError('profile is empty')
    return text

def read(app_root,name):
    if name=='none':return ''
    if not isinstance(name,str) or not NAME.fullmatch(name):raise ValueError('profile name must use lowercase letters, digits, and hyphens')
    for base in roots(app_root):
        if base.is_symlink():raise ValueError('profile directory cannot be a symlink')
        text=_file(base,name)
        if text is not None:return text
    raise ValueError('profile not found: '+name)

def listing(app_root):
    found={}
    for base in roots(app_root):
        if not base.is_dir() or base.is_symlink():continue
        for child in sorted(base.iterdir(),key=lambda p:p.name):
            if child.is_symlink() or not child.is_dir() or not NAME.fullmatch(child.name):continue
            file=child/'AGENTS.md'
            if file.is_symlink() or not file.is_file():continue
            try:first=file.read_text(encoding='utf-8').splitlines()[0].lstrip('# ').strip()
            except (OSError,UnicodeError,IndexError):first=child.name
            found[child.name]=first or child.name
    return [{'id':name,'title':found[name]} for name in sorted(found)]

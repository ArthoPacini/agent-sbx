"""Portable application paths. Source checkouts keep legacy paths until explicit install.

Only public app settings/metadata live here; never provider token/refresh values.
"""
from dataclasses import dataclass
import os
from pathlib import Path


def absolute(value):
    path=Path(value).expanduser()
    if not path.is_absolute() or any(c in str(path) for c in '\r\n\x00'):
        raise ValueError('Application/XDG paths must be absolute and contain no control separators')
    return path


@dataclass(frozen=True)
class Paths:
    source:Path
    config:Path
    data:Path
    state:Path
    cache:Path
    installed:bool

    @property
    def defaults(self):return self.config/'defaults.json'
    @property
    def auth(self):return self.state/'auth' if self.installed else self.state/'auth'
    @property
    def history(self):return self.state/'images/history.json' if self.installed else self.state/'updates/history.json'
    @property
    def kits(self):return self.cache/'kits'
    @property
    def updates(self):return self.cache/'updates'
    @property
    def profiles(self):return self.config/'profiles' if self.installed else self.source/'profiles'


def paths(root,env=None,home=None,mode=None):
    root=Path(root).resolve();env=os.environ if env is None else env
    home=absolute(home or env.get('HOME') or Path.home())
    selected=mode or env.get('PISB_LAYOUT') or ('xdg' if (root/'install-layout.json').is_file() else 'legacy')
    if selected=='legacy':return Paths(root,root,root,root/'.run',root/'.run',False)
    if selected!='xdg':raise ValueError('PISB_LAYOUT must be legacy or xdg')
    def app(specific,xdg,default):
        if env.get(specific):return absolute(env[specific])
        return absolute(env.get(xdg) or default)/'pisb'
    return Paths(root,
      app('PISB_CONFIG_HOME','XDG_CONFIG_HOME',home/'.config'),
      app('PISB_DATA_HOME','XDG_DATA_HOME',home/'.local/share'),
      app('PISB_STATE_HOME','XDG_STATE_HOME',home/'.local/state'),
      app('PISB_CACHE_HOME','XDG_CACHE_HOME',home/'.cache'),True)

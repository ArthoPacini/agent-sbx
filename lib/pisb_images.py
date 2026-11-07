"""Declared images and saved verification history, NOT live cache inventory.

Pure catalog functions: no auth, network, subprocesses, or availability claims.
Live sbx/Docker checks live in pisb_image_cache.py.
"""
import json
from pathlib import Path
import re
import runpy
PATHS=runpy.run_path(str(Path(__file__).resolve().parent/'pisb_paths.py'))


def history(root):
    path=PATHS['paths'](root).history
    if not path.exists():return []
    data=json.loads(path.read_text())
    if not isinstance(data,dict) or data.get('version')!=1 or not isinstance(data.get('images'),list):
        raise ValueError('Invalid public update catalog')
    result=[]
    for row in data['images']:
        if (isinstance(row,dict) and row.get('tier') in {'raw','base','full'} and row.get('verified') is True
            and row.get('templateLoaded') is True and isinstance(row.get('id'),str)
            and re.fullmatch(r'[a-f0-9]{32}',row['id'])
            and isinstance(row.get('image'),str) and re.fullmatch(r'docker\.io/local/agent-sbx-'+row['tier']+r':os-[a-zA-Z0-9-]+',row['image'])
            and isinstance(row.get('imageId'),str) and re.fullmatch(r'sha256:[a-f0-9]{64}',row['imageId'])):
            result.append(row)
    return result


def resolve(root,tier,version='pinned'):
    if tier not in {'raw','base','full'}:raise ValueError('Unknown image tier')
    if version=='pinned':
        image=json.loads((Path(root)/'layers/tiers.json').read_text())[tier]['image']
        return {'id':'pinned','tier':tier,'image':image,'label':'Pinned image'}
    for row in history(root):
        if row['id']==version and row['tier']==tier:return row
    raise ValueError('Requested image version is not a verified saved build for this tier')


def choices(root,tier):
    return [resolve(root,tier)]+list(reversed([row for row in history(root) if row['tier']==tier]))


def kit_name(flavor,tier,version='pinned'):
    name=flavor if tier=='base' else flavor+'-'+tier
    if version!='pinned':
        if not isinstance(version,str) or not re.fullmatch(r'[a-f0-9]{32}',version):raise ValueError('Invalid cached version ID')
        name+='-os-'+version
    return name

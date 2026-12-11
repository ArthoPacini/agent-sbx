"""Declared images and saved verification history, NOT live cache inventory.

Pure catalog functions: no auth, network, subprocesses, or availability claims.
Live sbx/Docker checks live in pisb_image_cache.py.
"""
import hashlib
import json
from pathlib import Path
import re
import runpy
PATHS=runpy.run_path(str(Path(__file__).resolve().parent/'pisb_paths.py'))

# Recipe inputs that change the built image. Any edit here requires a NEW tag:
# layers/recipe-lock.json records the digest shipped under each tag, and
# checks/test_tiers.py rejects reusing a tag for different recipe content.
RECIPE_FILES={
    'raw':('config/runtime-lock.json','layers/raw-lock.json',
           'layers/paseo/Dockerfile','layers/paseo/package.json','layers/paseo/package-lock.json',
           'flavors/pi-tools/Dockerfile','flavors/pi-commandcode/Dockerfile',
           'flavors/base/Dockerfile','flavors/base/claude-lock.json'),
    # rust-lock.json stays a BASE input: stage_base reads it for the rustup-init
    # and wasm-pack URLs/hashes that layers/base/Dockerfile installs. The opt-in
    # Rust development layer uses rust-tools-lock.json instead, so bumping a Rust
    # dev tool never invalidates the BASE/FULL tags.
    'base':('layers/base/Dockerfile','layers/tools-lock.json','layers/tools-lock-v2.json','layers/rust-lock.json'),
    'rust':('layers/rust/Dockerfile','layers/rust-tools-lock.json'),
    'full':('layers/full/Dockerfile','layers/full/requirements.lock','layers/full/python-docs',
            'layers/browser/Dockerfile','layers/browser/requirements.lock','layers/browser/pisb-browser',
            'layers/browser/puppeteer.json','layers/browser/mmdc-wrapper','layers/browser/chrome-lock.json'),
    'light':('layers/light/Dockerfile','config/runtime-lock.json'),
}


def recipe_files(tier):
    """Cumulative recipe inputs for a tier (BASE-RUST/FULL-RUST add the Rust layer)."""
    if tier=='light':return RECIPE_FILES['light']
    if tier=='raw':return RECIPE_FILES['raw']
    if tier=='base':return RECIPE_FILES['raw']+RECIPE_FILES['base']
    if tier=='base-rust':return RECIPE_FILES['raw']+RECIPE_FILES['base']+RECIPE_FILES['rust']
    if tier=='full':return RECIPE_FILES['raw']+RECIPE_FILES['base']+RECIPE_FILES['full']
    if tier=='full-rust':return RECIPE_FILES['raw']+RECIPE_FILES['base']+RECIPE_FILES['full']+RECIPE_FILES['rust']
    raise ValueError('Unknown image tier')


def recipe_sha256(root,tier):
    """Offline digest of the declared recipe files; never claims a built image exists."""
    digest=hashlib.sha256()
    for name in recipe_files(tier):
        data=(Path(root)/name).read_bytes()
        digest.update(name.encode()+b'\0'+str(len(data)).encode()+b'\0'+data)
    return digest.hexdigest()


def recipe_ledger(root):
    """Append-only tag -> recipe digest ledger; absent in older checkouts."""
    path=Path(root)/'layers/recipe-lock.json'
    if not path.is_file():return {}
    data=json.loads(path.read_text())
    if not isinstance(data,dict) or data.get('version')!=1 or not isinstance(data.get('tags'),dict):
        raise ValueError('Invalid recipe ledger layers/recipe-lock.json')
    return data['tags']


def verify_pinned_tags(root,tiers=('raw','base','full','base-rust','full-rust','light')):
    """Refuse to build/refresh a tag whose registered recipe content changed."""
    ledger=recipe_ledger(root)
    if not ledger:return []
    registry=json.loads((Path(root)/'layers/tiers.json').read_text())
    changed=[registry[tier]['image']+' ('+tier+')' for tier in tiers
             if tier in registry and ledger.get(registry[tier]['image'])!=recipe_sha256(root,tier)]
    if changed:
        raise ValueError('Pinned image tag content changed without a new tag: '+', '.join(changed)+
                         '. Bump the tag in layers/tiers.json, register its digest in layers/recipe-lock.json '
                         'and never retag changed content.')
    return []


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
    if tier not in {'raw','base','full','base-rust','full-rust','light'}:raise ValueError('Unknown image tier')
    if version=='pinned':
        entry=json.loads((Path(root)/'layers/tiers.json').read_text())[tier]
        return {**entry,'id':'pinned','tier':tier,'label':'Pinned image'}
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

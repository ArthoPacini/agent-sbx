#!/usr/bin/env python3
"""Check shared runtime images without repopulating sbx's cache or using credentials."""
import json
from pathlib import Path
import runpy
import subprocess
import uuid

ROOT = Path(__file__).resolve().parent.parent
IMAGES = runpy.run_path(str(ROOT / 'lib/pisb_images.py'))
CACHE = runpy.run_path(str(ROOT / 'lib/pisb_image_cache.py'))
BUILD = runpy.run_path(str(ROOT / 'bin/pisb-build'))
HEALTH = '''import json,shutil,socket,subprocess
from pathlib import Path
versions={}
for name,args in [('pi',['pi','--version']),('claude',['claude','--version']),('paseo',['paseo','--version']),('gh',['gh','--version']),('node',['node','--version']),('npm',['npm','--version']),('uv',['uv','--version'])]:
 r=subprocess.run(args,capture_output=True,text=True,timeout=30);assert r.returncode==0
 versions[name]=(r.stdout+r.stderr).strip()
versions['commandcode']=json.loads(Path('/opt/pi-commandcode/package.json').read_text())['version']
expected=json.loads(%r)
for name in ('pi','claude','paseo','gh','commandcode','npm'):assert versions[name].startswith(expected[name+'Version'])
assert versions['node'].startswith('v'+str(expected['nodeMajor'])+'.')
assert expected['uvVersion'] in versions['uv']
assert shutil.which('gh')
for name in json.loads(%r):assert shutil.which(name),name
with socket.socket() as client:
 client.settimeout(1);assert client.connect_ex(('127.0.0.1',6767))!=0
processes=subprocess.check_output(['ps','-eo','args'],text=True)
assert 'paseo daemon run' not in processes
print(json.dumps({'versions':versions,'paseoInstalled':True,'githubCliInstalled':True,'paseoDaemonStarted':False,'port6767Closed':True}))
'''


def metadata(image):
    template = '{"entrypoint":{{json .Config.Entrypoint}},"cmd":{{json .Config.Cmd}},"layers":{{json .RootFS.Layers}},"size":{{.Size}}}'
    return json.loads(subprocess.check_output(['docker', 'image', 'inspect', '--format', template, image], text=True))


def main():
    try: before = CACHE['inventory']()
    except RuntimeError: before = None
    release = json.loads((ROOT/'config/runtime-lock.json').read_text())
    report = {'result': 'FAIL', 'modelRequests': 0, 'hostAuthMounted': False, 'sbxImagesImported': False, 'tiers': {}}
    payloads = []
    for tier in ('raw', 'base', 'full'):
        image = IMAGES['resolve'](ROOT, tier)['image']
        foundation = BUILD['FOUNDATIONS']['browser' if tier == 'full' else tier]
        current, old = metadata(image), metadata(foundation)
        assert current['entrypoint'] == old['entrypoint'] and current['cmd'] == old['cmd']
        payloads.append(set(current['layers']) - set(old['layers']))
        tools = ['pi', 'claude', 'paseo', 'docker']
        if tier in ('base', 'full'): tools += ['ast-grep', 'actionlint', 'cmake', 'rustc', 'cargo', 'protoc', 'diesel', 'wasm-pack',
                  'cargo-fmt']
        if tier in ('base-rust', 'full-rust'): tools += ['clang', 'llvm-config', 'ld.lld', 'lldb', 'mold', 'gdb',
                  'zig', 'sccache', 'bacon', 'cargo-nextest', 'cargo-audit', 'cargo-deny']
        if tier == 'full': tools += ['pisb-browser', 'python-docs', 'typst', 'mutool', 'mmdc']
        name = 'pisb-shared-proof-' + uuid.uuid4().hex
        container = subprocess.check_output(['docker', 'create', '--rm', '-i', '--name', name,
                                            '--network', 'none', '--cpus', '2', '--memory', '4g',
                                            '--entrypoint', 'python3', image, '-'], text=True).strip()
        try:
            result = subprocess.run(['docker', 'start', '-ai', container], input=HEALTH % (json.dumps(release), json.dumps(tools)),
                                    capture_output=True, text=True, timeout=90, check=True)
            health = json.loads(result.stdout)
            report['tiers'][tier] = {'image': image, 'size': current['size'], 'logicalAddedBytes': current['size'] - old['size'],
                                     'entrypointUnchanged': True, **health}
        finally:
            subprocess.run(['docker', 'rm', '-f', container], capture_output=True)
        assert subprocess.run(['docker', 'container', 'inspect', container], capture_output=True).returncode != 0
    shared = set.intersection(*payloads)
    assert shared, 'Expected a common linked dependency layer across the three tiers'
    report['commonRuntimeLayers'] = sorted(shared)
    if before is not None:
        after = CACHE['inventory']()
        assert CACHE['references'](before) == CACHE['references'](after), 'Verification must not change sbx cache'
    report.update(result='PASS', sbxCacheChecked=before is not None, sbxCacheUnchanged=True if before is not None else None)
    folder = ROOT / '.run/checks'; folder.mkdir(parents=True, exist_ok=True)
    (folder / 'shared-images-live.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__': main()

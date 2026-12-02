"""Three-tier routing, recipe and public-lock contracts; no containers/model calls."""
import json
from pathlib import Path
import runpy
import shutil
import tempfile
import unittest

ROOT=Path(__file__).resolve().parent.parent
RUNNER=runpy.run_path(str(ROOT/'bin/pisb-run'))
RENDERER=runpy.run_path(str(ROOT/'bin/pisb-prepare-kit'))
IMAGES=runpy.run_path(str(ROOT/'lib/pisb_images.py'))


class TierTests(unittest.TestCase):
    def test_three_additive_tiers_plus_minimal_alpine_light(self):
        tiers=json.loads((ROOT/'layers/tiers.json').read_text())
        self.assertEqual(set(tiers),{'raw','base','full','light'})
        self.assertEqual(tiers['light']['agents'], ['pi'])
        self.assertEqual(tiers['light']['interfaces'], ['terminal'])
        self.assertFalse(tiers['light']['privateDocker'])
        self.assertEqual(len({v['image'] for v in tiers.values()}),4)
        self.assertEqual(tiers['raw']['instructions'],['tools-raw.md'])
        self.assertEqual(tiers['base']['instructions'],['tools-raw.md','tools-base.md'])
        self.assertEqual(tiers['full']['instructions'],['tools-raw.md','tools-base.md','tools-full.md'])

    def test_raw_shortcut_handler_preserves_default_provider_and_overrides(self):
        defaults=RUNNER['load_defaults'](ROOT)
        raw=RUNNER['parse_selection']('pi-raw',[],defaults)
        self.assertEqual(raw['toolset'],'raw');self.assertEqual(raw['provider'],defaults['provider'])
        other=RUNNER['parse_selection']('pi-raw',['--tools','full','--agent','claude'],defaults)
        self.assertEqual(RUNNER['runtime_kit'](other),'claude-full')
        full=RUNNER['parse_selection']('pi-full',[],defaults)
        self.assertEqual(full['toolset'],'full');self.assertEqual(full['provider'],defaults['provider'])

    def test_both_agents_reference_same_image_in_each_tier(self):
        for tier in ('raw','base','full'):
            pi=RENDERER['render_spec'](ROOT,'pi-commandcode',tier)
            claude=RENDERER['render_spec'](ROOT,'claude',tier)
            self.assertEqual(pi['sandbox']['image'],claude['sandbox']['image'])
            self.assertNotIn('volumes',pi);self.assertNotIn('volumes',claude)
            self.assertEqual(pi['agentInstructions']['filename'],'AGENTS.md')
            self.assertEqual(claude['agentInstructions']['filename'],'CLAUDE.md')

    def test_base_is_utilities_not_documents_and_safe_environment(self):
        dockerfile=(ROOT/'layers/base/Dockerfile').read_text()
        for tool in ('file zip zstd','pkg-config','cmake','ninja-build','git-lfs','shellcheck','miller',
                     'bat git-delta just','ast-grep','actionlint','hadolint',
                     'protobuf-compiler libprotobuf-dev libpq-dev libssl-dev',
                     'rustup-init','nightly-2026-11-01','cargo install diesel_cli','wasm-pack --version'):
            self.assertIn(tool,dockerfile)
        for forbidden in ('CI=true','TERM=dumb','NO_COLOR=1','EDITOR=true','PIP_BREAK_SYSTEM_PACKAGES','libreoffice','pandoc'):
            self.assertNotIn(forbidden,dockerfile)
        self.assertIn('FROM ${RAW_IMAGE}',dockerfile)

    def test_full_lock_and_venv_wrapper_avoid_system_python_confusion(self):
        dockerfile=(ROOT/'layers/full/Dockerfile').read_text()
        active='\n'.join(x for x in dockerfile.splitlines() if not x.lstrip().startswith('#'))
        self.assertNotIn('libreoffice',active)
        for tool in ('mupdf-tools','typst','htmlq','tesseract-ocr-osd'):
            self.assertIn(tool,active)
        self.assertIn('--require-hashes',active)
        self.assertIn('--only-binary :all:',active)
        self.assertIn('exec /opt/pisb-full/venv/bin/python "$@"',(ROOT/'layers/full/python-docs').read_text())
        lock=(ROOT/'layers/full/requirements.lock').read_text()
        for package in ('python-docx==','openpyxl==','python-pptx==','duckdb==','markitdown==','weasyprint=='):
            self.assertIn(package,lock)
        self.assertIn('--hash=sha256:',lock)

    def test_current_tags_are_registered_with_their_recipe_digest(self):
        # A tag is a cache key in Docker AND sbx. Reusing one for changed recipe
        # content silently keeps old images (e.g. missing a newly pinned CLI),
        # so a recipe edit must always ship a new tag.
        registry=json.loads((ROOT/'layers/tiers.json').read_text())
        ledger=json.loads((ROOT/'layers/recipe-lock.json').read_text())
        self.assertEqual(ledger['version'],1)
        for tier,entry in registry.items():
            tag=entry['image']
            self.assertIn(tag,ledger['tags'],'New tag '+tag+' must be registered in layers/recipe-lock.json')
            self.assertEqual(ledger['tags'][tag],IMAGES['recipe_sha256'](ROOT,tier),
                'Recipe for '+tier+' changed without a new tag; bump '+tag+' in layers/tiers.json and register it')

    def test_recipe_digest_covers_files_that_change_the_built_image(self):
        files=set(IMAGES['recipe_files']('full'))
        for name in ('layers/paseo/Dockerfile','config/runtime-lock.json','layers/base/Dockerfile',
                     'layers/full/Dockerfile','layers/browser/Dockerfile'):
            self.assertIn(name,files)
        self.assertEqual(set(IMAGES['recipe_files']('raw')),files-{
            'layers/base/Dockerfile','layers/tools-lock.json','layers/tools-lock-v2.json','layers/rust-lock.json',
            'layers/full/Dockerfile','layers/full/requirements.lock','layers/full/python-docs',
            'layers/browser/Dockerfile','layers/browser/requirements.lock','layers/browser/pisb-browser',
            'layers/browser/puppeteer.json','layers/browser/mmdc-wrapper'})
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            for name in IMAGES['recipe_files']('full'):
                target=root/name;target.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(ROOT/name,target)
            before=IMAGES['recipe_sha256'](root,'full')
            self.assertEqual(before,IMAGES['recipe_sha256'](ROOT,'full'))
            recipe=root/'layers/browser/Dockerfile'
            recipe.write_text(recipe.read_text()+'\n# public fixture edit\n')
            self.assertNotEqual(IMAGES['recipe_sha256'](root,'full'),before,
                'Editing a browser recipe file must change the FULL digest')

    def test_changed_tag_content_is_refused_before_build_or_refresh(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);(root/'layers').mkdir()
            for name in (*IMAGES['recipe_files']('light'),'layers/tiers.json'):
                target=root/name;target.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(ROOT/name,target)
            tag=json.loads((root/'layers/tiers.json').read_text())['light']['image']
            ledger=root/'layers/recipe-lock.json'
            ledger.write_text(json.dumps({'version':1,'tags':{tag:'0'*64}}))
            with self.assertRaisesRegex(ValueError,'without a new tag'):
                IMAGES['verify_pinned_tags'](root,['light'])
            ledger.write_text(json.dumps({'version':1,'tags':{tag:IMAGES['recipe_sha256'](root,'light')}}))
            self.assertEqual(IMAGES['verify_pinned_tags'](root,['light']),[])
            ledger.unlink()
            self.assertEqual(IMAGES['verify_pinned_tags'](root,['light']),[],'older checkout without ledger stays usable')

    def test_public_binary_pins_are_hashes_not_secrets(self):
        lock=json.loads((ROOT/'layers/tools-lock.json').read_text())
        self.assertTrue(lock['rawImageId'].startswith('sha256:8fe6356'))
        self.assertEqual(len(lock['yq']['sha256']),64)
        self.assertEqual(len(lock['ruff']['wheelSha256']),64)
        self.assertEqual(len(lock['ruff']['binarySha256']),64)
        new=json.loads((ROOT/'layers/tools-lock-v2.json').read_text())
        rust=json.loads((ROOT/'layers/rust-lock.json').read_text())
        for key in ('rustup','wasm-pack'):
            self.assertEqual(len(rust[key]['sha256']),64)
        self.assertEqual(rust['rust']['stable'],'1.99.1')
        self.assertEqual(rust['rust']['nightly'],'2026-11-01')
        self.assertEqual(rust['diesel-cli']['features'],'postgres')


if __name__=='__main__':unittest.main()

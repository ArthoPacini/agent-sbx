"""Release consistency and capability contracts. No credentials, network or builds."""
import json
from pathlib import Path
import runpy
import unittest

ROOT=Path(__file__).resolve().parent.parent
LOCK=json.loads((ROOT/'config/runtime-lock.json').read_text())
DC=runpy.run_path(str(ROOT/'lib/pidc.py'))
IMAGES=runpy.run_path(str(ROOT/'lib/pisb_images.py'))
CACHE=runpy.run_path(str(ROOT/'lib/pisb_image_cache.py'))
RUNNER=runpy.run_path(str(ROOT/'bin/pisb-run'))
RENDER=runpy.run_path(str(ROOT/'bin/pisb-prepare-kit'))
LAUNCHER=runpy.run_path(str(ROOT/'bin/pisbl'))


class ReleaseTests(unittest.TestCase):
    def test_runtime_versions_are_shared_by_both_builders(self):
        dc=DC['manifest'](ROOT)
        for key in ('piVersion','npmVersion','claudeVersion','paseoVersion','ghVersion','uvImage'):
            self.assertEqual(dc[key],LOCK[key])
        self.assertTrue(LOCK['gh']['url'].startswith('https://github.com/cli/cli/releases/download/'))
        self.assertRegex(LOCK['gh']['sha256'],r'^[a-f0-9]{64}$')
        for recipe in ('layers/paseo/Dockerfile','containers/base/Dockerfile'):
            text=(ROOT/recipe).read_text()
            self.assertIn('gh',text)
        dependencies=json.loads((ROOT/'layers/paseo/package.json').read_text())['dependencies']
        self.assertEqual(dependencies['@earendil-works/pi-coding-agent'],LOCK['piVersion'])
        self.assertEqual(dependencies['npm'],LOCK['npmVersion'])
        self.assertEqual(dependencies['@getpaseo/cli'],LOCK['paseoVersion'])

    def test_npm_lock_matches_declared_runtime_versions(self):
        packages=json.loads((ROOT/'layers/paseo/package-lock.json').read_text())['packages']
        for package,key in [('@earendil-works/pi-coding-agent','piVersion'),('npm','npmVersion'),('@getpaseo/cli','paseoVersion')]:
            self.assertEqual(packages['node_modules/'+package]['version'],LOCK[key])
            self.assertTrue(packages['node_modules/'+package]['integrity'].startswith('sha512-'))

    def test_full_docker_inherits_base_and_stages_complete_tools(self):
        row=DC['manifest'](ROOT)['images']['full']
        self.assertEqual(row['parent'],'base');self.assertEqual(row['agents'],['pi','claude'])
        recipe=(ROOT/'containers/full/Dockerfile').read_text()
        for part in ('FROM ${BASE_IMAGE}','pandoc','tesseract-ocr','ffmpeg','playwright install','requirements.lock','--ignore-scripts'):
            self.assertIn(part,recipe)
        self.assertNotIn('docker-ce',recipe)
        self.assertNotIn('apt-get install gh',recipe)

    def test_light_sbx_has_separate_truthful_prompt_and_no_unsupported_choices(self):
        spec=RENDER['render_spec'](ROOT,'pi-commandcode','light')
        text=spec['agentInstructions']['content']
        self.assertIn('Alpine Linux VM',text)
        self.assertIn('no Docker CLI/daemon',text)
        self.assertNotIn('Docker and Compose use a private engine',text)
        self.assertEqual(spec['sandbox']['image'],IMAGES['resolve'](ROOT,'light')['image'])
        for kwargs in ({'flavor':'claude','interface':'terminal'},{'flavor':'pi-commandcode','interface':'paseo'}):
            with self.assertRaises(ValueError):RENDER['render_spec'](ROOT,toolset='light',**kwargs)

    def test_light_selectors_reject_claude_and_paseo_before_launch(self):
        defaults=RUNNER['load_defaults'](ROOT)
        selected=RUNNER['parse_selection']('pi',['--tools','light'],defaults)
        self.assertEqual(selected['toolset'],'light')
        for extra in (['--agent','claude'],['--interface','paseo']):
            with self.assertRaisesRegex(ValueError,'LIGHT'):
                RUNNER['parse_selection']('pi',['--tools','light',*extra],defaults)
        with self.assertRaises(ValueError):
            LAUNCHER['launch_command'](ROOT,ROOT/'checks/paseo-project','light','claude')

    def test_light_cache_does_not_offer_apt_or_paseo(self):
        row=IMAGES['resolve'](ROOT,'light')
        repo,tag=row['image'].rsplit(':',1)
        choices=CACHE['menu'](ROOT,'light',rows=[{'repository':repo,'tag':tag}],docker_check=lambda image:True)
        self.assertEqual(len(choices),1);self.assertEqual(choices[0]['action'],'launch')
        self.assertFalse(CACHE['supports_paseo'](row))
        with self.assertRaises(ValueError):CACHE['menu'](ROOT,'light','paseo',rows=[],docker_check=lambda image:True)

    def test_updates_do_not_enable_tls_bypass_or_native_profile_access_for_sbx(self):
        recipe=(ROOT/'layers/light/Dockerfile').read_text()
        self.assertIn('NODE_USE_SYSTEM_CA=1',recipe)
        self.assertNotIn('NODE_TLS_REJECT_UNAUTHORIZED',recipe)
        self.assertNotIn('docker-cli',recipe)
        for tier in ('raw','base','full','light'):
            spec=RENDER['render_spec'](ROOT,'pi-commandcode',tier)
            self.assertNotIn('volumes',spec)
            self.assertFalse(any('auth.json' in row['path'] for row in spec['setup']['files']))


if __name__=='__main__':unittest.main()

"""Launcher/catalog/update-plan tests only; NO build/network/guest/auth commands."""
import json
from pathlib import Path
import runpy
import tempfile
import unittest

ROOT=Path(__file__).resolve().parent.parent
CATALOG=runpy.run_path(str(ROOT/'lib/pisb_images.py'))
LAUNCHER=runpy.run_path(str(ROOT/'bin/pisbl'))
UPDATER=runpy.run_path(str(ROOT/'bin/pisb-update-image'))
RUNNER=runpy.run_path(str(ROOT/'bin/pisb-run'))
RENDERER=runpy.run_path(str(ROOT/'bin/pisb-prepare-kit'))


class LauncherTests(unittest.TestCase):
    def fake_root(self):
        folder=ROOT/'.run/checks';folder.mkdir(parents=True,exist_ok=True)
        temporary=tempfile.TemporaryDirectory(dir=folder);root=Path(temporary.name)
        (root/'layers').mkdir();(root/'layers/tiers.json').write_text((ROOT/'layers/tiers.json').read_text())
        return temporary,root

    def row(self,**changes):
        return {'id':'a'*32,'tier':'base','image':'docker.io/local/agent-sbx-base:os-TEST-aaaa',
          'imageId':'sha256:'+'b'*64,'verified':True,'templateLoaded':True,'created':'TEST',**changes}

    def put_history(self,root,rows):
        p=root/'.run/updates/history.json';p.parent.mkdir(parents=True);p.write_text(json.dumps({'version':1,'images':rows}))

    def test_default_cache_requires_no_update_history(self):
        temp,root=self.fake_root()
        with temp:
            choices=CATALOG['choices'](root,'base')
            self.assertEqual(len(choices),1);self.assertEqual(choices[0]['id'],'pinned')
            self.assertEqual(choices[0]['image'],'docker.io/local/agent-sbx-base:tools-v6')

    def test_only_verified_loaded_same_tier_local_versions_are_offered(self):
        temp,root=self.fake_root()
        with temp:
            self.put_history(root,[self.row(),self.row(id='c'*32,verified=False),
              self.row(id='d'*32,templateLoaded=False),self.row(id='e'*32,image='remote/untrusted:latest'),
              self.row(id='f'*32,tier='raw')])
            self.assertEqual([r['id'] for r in CATALOG['history'](root)],['a'*32])
            with self.assertRaises(ValueError):CATALOG['resolve'](root,'full','a'*32)

    def test_keeping_old_cache_is_not_registry_mutation(self):
        temp,root=self.fake_root()
        with temp:
            path=root/'layers/tiers.json';before=path.read_bytes()
            self.put_history(root,[self.row()])
            self.assertEqual(len(CATALOG['choices'](root,'base')),2)
            self.assertEqual(CATALOG['resolve'](root,'base','a'*32)['image'],self.row()['image'])
            self.assertEqual(path.read_bytes(),before)

    def test_versioned_kits_are_unique_and_cannot_escape(self):
        self.assertEqual(CATALOG['kit_name']('claude','full'),'claude-full')
        self.assertEqual(CATALOG['kit_name']('claude','full','a'*32),'claude-full-os-'+'a'*32)
        with self.assertRaises(ValueError):CATALOG['kit_name']('claude','base','../unsafe')

    def test_command_routes_harness_only_without_provider_flags(self):
        self.assertEqual([row[0] for row in LAUNCHER['AGENTS']],['pi','claude'])
        command=LAUNCHER['launch_command'](ROOT,ROOT/'checks/claude-project','full','claude')
        self.assertEqual(command[command.index('--agent')+1],'claude');self.assertNotIn('--provider',command)
        command=LAUNCHER['launch_command'](ROOT,ROOT/'checks/codex-project','raw','pi',native_args=['--no-tools'])
        self.assertEqual(command[-2:],['--','--no-tools']);self.assertNotIn('--provider',command)
        self.assertEqual(command[command.index('--agent')+1],'pi')
        command=LAUNCHER['launch_command'](ROOT,ROOT/'checks/base-audit-project','base','pi')
        self.assertNotIn('--provider',command);self.assertEqual(command[command.index('--agent')+1],'pi')

    def test_update_plan_does_not_upgrade_host_kernel_or_application_pins(self):
        plan=UPDATER['update_plan'](ROOT,'base')
        for field in ('kernelUpdated','hostPackagesOrRuntimeUpdated','pinnedApplicationsChanged','oldImagesDeleted','registryChanged'):
            self.assertFalse(plan[field])
        self.assertTrue(plan['externalNetwork']);self.assertIn('apt-get',plan['action'])
        self.assertFalse(plan['fullUpgrade']);self.assertFalse(plan['purge'])

    def test_apt_refresh_recipe_is_conservative_and_cleans_in_same_layer(self):
        recipe=UPDATER['apt_refresh_dockerfile']('local/agent-sbx-base:TEST')
        for forbidden in ('full-upgrade','dist-upgrade','--purge','sudo '):
            self.assertNotIn(forbidden,recipe)
        for expected in ('apt-get update','apt-get -y upgrade','apt-get -y autoremove','apt-get clean',
                         'rm -rf /var/lib/apt/lists/*'):
            self.assertIn(expected,recipe)
        self.assertTrue(recipe.startswith('FROM local/agent-sbx-base:TEST\nUSER root\n'))
        self.assertTrue(recipe.endswith('USER agent\n'))

    def test_unverified_cli_image_version_rejected_before_sbx(self):
        with self.assertRaisesRegex(ValueError,'not a verified'):
            RUNNER['build_command'](ROOT,'pi',['--image-version','f'*32],RUNNER['load_defaults'](ROOT))
        with self.assertRaises(ValueError):RUNNER['parse_selection']('pi',['--image-version','bad'],RUNNER['load_defaults'](ROOT))

    def test_renderer_image_update_is_same_agent_auth_with_extra_version_note(self):
        # Use a public fake history record, not an actual image or credential source.
        record=self.row(tier='full',image='docker.io/local/agent-sbx-full:os-TEST-aaaa')
        original=RENDERER['render_spec'].__globals__['IMAGES']
        stub={**original,'resolve':lambda root,tier,version:record}
        from unittest.mock import patch
        with patch.dict(RENDERER['render_spec'].__globals__,{'IMAGES':stub}):
            spec=RENDERER['render_spec'](ROOT,'claude','full','a'*32)
        self.assertEqual(spec['sandbox']['image'],record['image'])
        self.assertIn('# Selected cached OS refresh',spec['agentInstructions']['content'])
        self.assertEqual(spec['sandbox']['entrypoint'][0],'node')
        self.assertNotIn('credentials',spec);self.assertNotIn('volumes',spec)


if __name__=='__main__':unittest.main()

"""Portable paths/install lifecycle under temporary HOME/XDG roots; NO auth/image/network."""
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parent.parent
PATHS=runpy.run_path(str(ROOT/'lib/pisb_paths.py'))
INSTALL=runpy.run_path(str(ROOT/'bin/pisb-install'))
RUNNER=runpy.run_path(str(ROOT/'bin/pisb-run'))
RENDERER=runpy.run_path(str(ROOT/'bin/pisb-prepare-kit'))


class ProductTests(unittest.TestCase):
    def setUp(self):
        scratch=ROOT/'.run/checks';scratch.mkdir(parents=True,exist_ok=True)
        self.temporary=tempfile.TemporaryDirectory(prefix='product space ',dir=scratch)
        self.root=Path(self.temporary.name);self.home=self.root/'fake home';self.home.mkdir()
        self.env={**os.environ,'HOME':str(self.home),'PISB_LAYOUT':'xdg',
          'XDG_CONFIG_HOME':str(self.home/'configuration'),'XDG_DATA_HOME':str(self.home/'data'),
          'XDG_STATE_HOME':str(self.home/'state'),'XDG_CACHE_HOME':str(self.home/'cache')}
        for key in ('PISB_CONFIG_HOME','PISB_DATA_HOME','PISB_STATE_HOME','PISB_CACHE_HOME'):self.env.pop(key,None)
        self.layout=PATHS['paths'](ROOT,env=self.env,mode='xdg')
    def tearDown(self):self.temporary.cleanup()

    def install(self,**kw):return INSTALL['install'](ROOT,self.env,**kw)

    def test_sessions_are_project_local_private_and_git_ignored(self):
        workspace=self.home/'project';workspace.mkdir()
        for agent in ('pi','claude'):
            info=RUNNER['session_layout'](ROOT,workspace,agent,create=True)
            expected=workspace/'.pisb'/'sessions'/agent
            self.assertEqual(Path(info['path']),expected)
            self.assertEqual(info['guest'],str(expected))
            self.assertEqual(expected.stat().st_mode&0o777,0o700)
            self.assertEqual((workspace/'.pisb'/'.gitignore').read_text(),'*\n')
            self.assertEqual((workspace/'.pisb'/'.gitignore').stat().st_mode&0o777,0o600)
        self.assertIsNone(RUNNER['session_layout'](ROOT,workspace,'pi',enabled=False))

    def test_session_environment_is_added_for_both_agents_without_host_mounts(self):
        defaults=RUNNER['load_defaults'](ROOT);workspace=self.home/'project';workspace.mkdir()
        session={'path':str(workspace/'.pisb/sessions/pi'),'guest':str(workspace/'.pisb/sessions/pi')}
        pi=RUNNER['build_command'](ROOT,'pi',['--sessions','persistent'],defaults,session=session)
        self.assertIn('PI_CODING_AGENT_SESSION_DIR='+session['guest'],pi)
        self.assertNotIn('--mount',pi)
        claude_session={'path':str(workspace/'.pisb/sessions/claude'),'guest':str(workspace/'.pisb/sessions/claude')}
        claude=RUNNER['build_command'](ROOT,'pi',['--agent','claude'],defaults,session=claude_session)
        self.assertIn('PISB_CLAUDE_SESSION_DIR='+claude_session['guest'],claude)
        self.assertNotIn('PI_CODING_AGENT_SESSION_DIR',claude)
        self.assertNotIn('--mount',claude)
        self.assertNotIn('/home/agent/.pi',claude)
        self.assertNotIn('/home/agent/.claude',claude)
        off=RUNNER['build_command'](ROOT,'pi',['--sessions','off'],defaults)
        self.assertNotIn('PI_CODING_AGENT_SESSION_DIR',off)
        self.assertNotIn('PISB_CLAUDE_SESSION_DIR',off)

    def test_purge_plan_lists_only_exact_generated_secrets_and_tags(self):
        self.install();auth=self.layout.auth;auth.mkdir(parents=True,exist_ok=True)
        (auth/'custom-placeholders.json').write_text(json.dumps({
            'commandcode':{'host':'api.commandcode.ai','env':'COMMAND_CODE_API_KEY','placeholderName':'sbx-cs-FAKE1234'},
            'deepseek':{'host':'api.deepseek.com','env':'DEEPSEEK_API_KEY','placeholderName':'sbx-cs-FAKEDS5678'}}))
        (auth/'codex-placeholder-id.json').write_text(json.dumps({'version':1,'id':'a'*32}))
        (auth/'claude-placeholder-id.json').write_text(json.dumps({'version':1,'id':'b'*32}))
        names=INSTALL['public_secret_names'](ROOT,self.env)
        self.assertIn('sbx-cs-FAKE1234',names)
        self.assertIn('sbx-cs-FAKEDS5678',names)
        self.assertIn('sk-ant-oat01-pisb-'+'b'*32,names)
        self.assertTrue(any(n.startswith('eyJ') for n in names))
        self.assertNotIn('openrouter',names)
        plan=INSTALL['purge_plan'](ROOT,self.env)
        self.assertEqual(plan['operation'],'purge')
        self.assertIn('project-local .pisb sessions',plan['preserved'])
        self.assertFalse(plan['shellRcEdited'])

    def test_purge_removes_only_app_files_and_owned_shims(self):
        self.install();project=self.home/'unrelated';project.mkdir()
        sentinel=project/'keep.txt';sentinel.write_text('KEEP')
        (self.layout.config/'personal.txt').write_text('KEEP CONFIG')
        plan=INSTALL['purge'](ROOT,self.env,dry_run=True)
        self.assertTrue(plan['dryRun']);self.assertTrue(self.layout.config.exists())
        result=INSTALL['purge'](ROOT,self.env)
        self.assertFalse(result['secretsRemoved']);self.assertFalse(result['imagesRemoved'])
        for folder in (self.layout.config,self.layout.data,self.layout.state,self.layout.cache):
            self.assertFalse(folder.exists())
        self.assertFalse((self.home/'.local/bin/pisb').exists())
        self.assertEqual(sentinel.read_text(),'KEEP')

    def test_purge_refuses_modified_shim_and_missing_receipt(self):
        self.install();shim=self.home/'.local/bin/pisb';shim.write_text(shim.read_text()+'# USER\n')
        with self.assertRaisesRegex(ValueError,'modified'):
            INSTALL['purge'](ROOT,self.env)
        self.assertTrue(self.layout.config.exists())
        (self.layout.state/'install.json').unlink()
        with self.assertRaises((ValueError,OSError)):
            INSTALL['purge_plan'](ROOT,self.env)

    def test_source_legacy_is_unchanged_even_with_xdg_variables(self):
        env={**self.env,'PISB_LAYOUT':'legacy'}
        layout=PATHS['paths'](ROOT,env=env)
        self.assertEqual(layout.defaults,ROOT/'defaults.json')
        self.assertEqual(layout.history,ROOT/'.run/updates/history.json')

    def test_xdg_separates_state_cache_settings_and_rejects_relative_paths(self):
        self.assertEqual(self.layout.history,self.home/'state/pisb/images/history.json')
        self.assertEqual(self.layout.kits,self.home/'cache/pisb/kits')
        self.assertEqual(self.layout.profiles,self.home/'configuration/pisb/profiles')
        for bad in ('relative/path','/tmp/bad\npath'):
            with self.assertRaises(ValueError):PATHS['paths'](ROOT,env={**self.env,'XDG_CACHE_HOME':bad},mode='xdg')

    def test_dry_run_writes_nothing_and_excludes_large_source_cache(self):
        before=list(self.home.iterdir());plan=self.install(dry_run=True)
        self.assertEqual(list(self.home.iterdir()),before)
        self.assertFalse(plan['sourceRunCacheIncluded']);self.assertFalse(plan['shellRcEdited'])
        self.assertFalse(plan['networkOrAuthOrImagesChanged']);self.assertGreater(plan['runtimeFileCount'],30)

    def test_install_from_arbitrary_path_and_shims_work_with_spaces(self):
        result=self.install()
        current=self.layout.data/'current'
        self.assertTrue(current.is_symlink());self.assertTrue((current/'install-layout.json').exists())
        self.assertFalse((current/'.run').exists());self.assertFalse((current/'NOTES.md').exists())
        command=self.home/'.local/bin/pisbl'
        r=subprocess.run([str(command),str(ROOT/'checks/base-audit-project'),'--plan','--tier','full','--profile','claude'],
                          env=self.env,capture_output=True,text=True,timeout=30)
        self.assertEqual(r.returncode,0,'Temporary installed command plan failed; no native auth/image call')
        plan=json.loads(r.stdout);self.assertFalse(plan['sandboxStarted']);self.assertIn('--agent',plan['command'])
        r=subprocess.run([str(command),'doctor'],env=self.env,capture_output=True,text=True,timeout=20)
        self.assertEqual(r.returncode,0)
        doctor=json.loads(r.stdout);self.assertEqual(doctor['mode'],'installed-xdg')
        self.assertEqual(doctor['paths']['config'],str(self.layout.config))
        self.assertFalse(doctor['realCredentialsInspected'])

    def test_repeated_install_preserves_personal_config_profiles_and_release(self):
        first=self.install();data=json.loads(self.layout.defaults.read_text());data['memory']='3g'
        self.layout.defaults.write_text(json.dumps(data))
        profile=self.layout.profiles/'custom/AGENTS.md';profile.parent.mkdir();profile.write_text('PERSONAL STYLE\n')
        second=self.install()
        self.assertEqual(first['release'],second['release'])
        self.assertEqual(json.loads(self.layout.defaults.read_text())['memory'],'3g')
        self.assertEqual(profile.read_text(),'PERSONAL STYLE\n')

    def test_unknown_command_collision_changes_nothing(self):
        binpath=self.home/'.local/bin';binpath.mkdir(parents=True)
        target=binpath/'pisb';target.write_text('USER COMMAND\n')
        with self.assertRaisesRegex(ValueError,'collisions'):self.install()
        self.assertEqual(target.read_text(),'USER COMMAND\n');self.assertFalse(self.layout.data.exists())

    def test_public_adoption_does_not_copy_native_auth_or_cache(self):
        source=self.root/'legacy source';(source/'bin').mkdir(parents=True);(source/'bin/pisb-run').touch()
        (source/'defaults.json').write_text((ROOT/'defaults.json').read_text())
        auth=source/'.run/auth';auth.mkdir(parents=True)
        (auth/'codex-placeholder-id.json').write_text(json.dumps({'version':1,'id':'a'*32}))
        (auth/'UNRECOGNIZED_PRIVATE_FILE').write_text('FAKE_VALUE_DO_NOT_READ')
        (source/'.run/images').mkdir();(source/'.run/images/FAKE_LARGE_TAR').write_text('CACHE_NOT_ADOPTED')
        plan=self.install(source=source)
        self.assertTrue((self.layout.auth/'codex-placeholder-id.json').exists())
        self.assertFalse((self.layout.auth/'UNRECOGNIZED_PRIVATE_FILE').exists())
        self.assertFalse((self.layout.cache/'images/FAKE_LARGE_TAR').exists())
        self.assertTrue((source/'.run/images/FAKE_LARGE_TAR').exists())
        self.assertEqual(json.loads(self.layout.defaults.read_text())['memory'],'24g')

    def test_adoption_refuses_escaping_symlink_before_read(self):
        source=self.root/'legacy';(source/'bin').mkdir(parents=True);(source/'bin/pisb-run').touch()
        auth=source/'.run/auth';auth.mkdir(parents=True)
        other=self.root/'FAKE_NOT_NATIVE_AUTH';other.write_text('{}')
        (auth/'codex-placeholder-id.json').symlink_to(other)
        with self.assertRaisesRegex(ValueError,'outside'):INSTALL['adoption'](source)

    def test_upgrade_rollback_and_repeat_keep_history_and_user_config(self):
        # Minimal independent clone; no actual user's source modified.
        clone=self.root/'portable clone'
        for name,path in INSTALL['source_files'](ROOT).items():
            target=clone/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(path,target)
        first=INSTALL['install'](clone,self.env)
        with (clone/'agents/common.md').open('a') as output:output.write('\nPUBLIC NEXT RELEASE\n')
        second=INSTALL['install'](clone,self.env)
        self.assertNotEqual(first['release'],second['release'])
        INSTALL['install'](clone,self.env)  # Idempotence must not discard prior rollback target.
        result=INSTALL['manage'](clone,self.env,'rollback')
        self.assertEqual(result['release'],first['release'])
        self.assertEqual((self.layout.data/'current').resolve().name,first['release'])
        self.assertTrue(self.layout.defaults.exists())

    def test_uninstall_preserves_data_and_refuses_modified_shims(self):
        self.install();binpath=self.home/'.local/bin';shim=binpath/'pisbf'
        original=shim.read_text();shim.write_text(original+'# USER MODIFICATION\n')
        with self.assertRaisesRegex(ValueError,'modified'):INSTALL['manage'](ROOT,self.env,'uninstall')
        self.assertTrue((binpath/'pisb').exists())
        shim.write_text(original);INSTALL['manage'](ROOT,self.env,'uninstall')
        self.assertFalse((binpath/'pisb').exists());self.assertFalse((self.layout.data/'current').exists())
        self.assertTrue(self.layout.defaults.exists());self.assertTrue((self.layout.data/'versions').exists())

    def test_installed_renderer_writes_only_to_cache(self):
        self.install()
        with patch.dict(os.environ,self.env,clear=True):
            kit=RENDERER['prepare'](ROOT,'claude','full')
            self.assertTrue(kit.is_relative_to(self.layout.cache))
            self.assertEqual(RUNNER['load_defaults'](ROOT)['provider'],'commandcode')

    def test_installed_workspace_guard_protects_runtime_state_and_cache(self):
        self.install()
        with patch.dict(os.environ,self.env,clear=True):
            for p in (self.layout.data,self.layout.state,self.layout.cache):
                with self.assertRaisesRegex(ValueError,'overlaps'):
                    RUNNER['validate_workspace']([str(p)])


if __name__=='__main__':unittest.main()

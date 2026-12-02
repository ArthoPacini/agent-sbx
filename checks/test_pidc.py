"""Ordinary Docker backend and installer: synthetic profiles only, no real auth."""
import contextlib
import io
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parent.parent
DC = runpy.run_path(str(ROOT / 'lib/pidc.py'))
CLI = runpy.run_path(str(ROOT / 'bin/pidc'))
BUILDER = runpy.run_path(str(ROOT / 'bin/pidc-build'))
INSTALL = runpy.run_path(str(ROOT / 'bin/pisb-install'))


class PidcTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='pidc test space ')
        self.base = Path(self.temporary.name).resolve()
        self.home = self.base / 'profile home'; self.home.mkdir()
        self.project = self.base / 'project space'; self.project.mkdir()

    def tearDown(self): self.temporary.cleanup()

    def plan(self, **kwargs):
        return DC['plan'](ROOT, self.project, config_home=self.home, uid=501, gid=20, **kwargs)

    def test_base_default_separate_namespace_and_lifecycle(self):
        args, native = CLI['parse']([str(self.project)])
        self.assertEqual(args.image, 'base'); self.assertEqual(args.agent, 'pi')
        plan = self.plan(); command = plan['create']
        self.assertEqual(command[:2], ['docker', 'create'])
        self.assertIn('--rm', command); self.assertIn('--tty', command)
        self.assertEqual(command[command.index('--pull') + 1], 'never')
        self.assertEqual(command[command.index('--workdir') + 1], str(self.project.resolve()))
        self.assertTrue(plan['image'].startswith('docker.io/local/agent-sbx-docker-base:'))
        self.assertFalse(plan['sbxProxy']); self.assertFalse(plan['dockerSocketMounted'])
        self.assertNotEqual(plan['name'], self.plan()['name'])

    def test_selected_profile_only_and_no_host_home_mount(self):
        pi = self.plan(); claude = self.plan(agent='claude')
        self.assertEqual([r['source'] for r in pi['mounts'] if r.get('kind')=='agent-profile'], [str(self.home / '.pi')])
        self.assertEqual([r['source'] for r in claude['mounts'] if r.get('kind')=='agent-profile'],
                         [str(self.home / '.claude'), str(self.home / '.claude.json')])
        for plan in (pi, claude):
            self.assertFalse(any(r.get('source') == str(self.home) for r in plan['mounts']))
            self.assertNotIn('--privileged', plan['create'])
            self.assertNotIn('--use-api-socket', plan['create'])
            self.assertNotIn('docker.sock', ' '.join(plan['create']))
            self.assertNotIn('sbx', plan['create'])
            self.assertTrue(all('.ssh' not in r.get('source', '') for r in plan['mounts']))

    def test_plain_git_only_no_interactive_github_credentials(self):
        command = self.plan()['create']
        for setting in ('GIT_TERMINAL_PROMPT=0', 'GCM_INTERACTIVE=never',
                        'GIT_ASKPASS=/bin/false', 'SSH_ASKPASS=/bin/false'):
            self.assertIn(setting, command)
        for image in ('base', 'light'):
            recipe = (ROOT / 'containers' / image / 'Dockerfile').read_text()
            self.assertNotRegex(recipe, r'(?m)^.*(?:apt-get install|apk add).*\\bgh\\b')
            self.assertNotIn('cli.github.com', recipe)
        self.assertIn('Do not ask the user to log into GitHub', self.plan()['instructions'])

    def test_linux_caches_are_anonymous_and_do_not_copy_mac_artifacts(self):
        command = self.plan()['create']
        mounts = [command[i + 1] for i, argument in enumerate(command[:-1]) if argument == '--mount']
        volumes = [m for m in mounts if m.startswith('type=volume,')]
        self.assertEqual(len(volumes), 3)
        for name in ('bin', 'npm', 'git'):
            self.assertTrue(any(m.endswith('/.pi/agent/' + name + ',volume-nocopy') for m in volumes))
        self.assertFalse(any('source=' in m for m in volumes))
        self.assertFalse(any(m.startswith('type=volume,') for m in self.plan(agent='claude')['create']))

    def test_dry_plan_does_not_read_auth_or_create_anything(self):
        DC['prepare_configuration'](self.home, 'pi')
        auth = self.home / '.pi/agent/auth.json'; auth.write_text('PUBLIC_FAKE_DO_NOT_READ')
        original = Path.read_text
        def read(path, *args, **kwargs):
            if path == auth: raise AssertionError('Must not read profile credentials')
            return original(path, *args, **kwargs)
        with patch.object(Path, 'read_text', read), patch('subprocess.run', side_effect=AssertionError('No backend queries in plan')):
            plan = self.plan()
        self.assertNotIn('PUBLIC_FAKE_DO_NOT_READ', json.dumps(plan))
        self.assertFalse(plan['started'])
        self.assertFalse((self.project / '.pisb').exists())

    def test_cli_dry_run_leaves_missing_profiles_missing(self):
        with patch('subprocess.run', side_effect=AssertionError('No subprocess in dry run')), contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(CLI['main']([str(self.project), '--config-home', str(self.home), '--dry-run']), 0)
        plan = json.loads(output.getvalue())
        self.assertEqual(plan['preset'], 'base'); self.assertFalse((self.home / '.pi').exists())

    def test_light_is_pi_only_and_hash_is_stable(self):
        ref = DC['image_ref'](ROOT, 'light')
        self.assertEqual(ref, DC['image_ref'](ROOT, 'light'))
        self.assertNotEqual(ref, DC['image_ref'](ROOT, 'base'))
        self.assertEqual(self.plan(image='light')['agent'], 'pi')
        with self.assertRaisesRegex(ValueError, 'Pi-only'): self.plan(image='light', agent='claude')

    def test_workspace_guards_and_mount_delimiters(self):
        for project in (self.home, self.base, Path('/'), Path.home()):
            with self.assertRaises(ValueError):
                DC['plan'](ROOT, project, config_home=self.home)
        for path in ('/tmp/bad,path', '/tmp/bad\npath', '/tmp/bad:path'):
            with self.assertRaises(ValueError): DC['safe_path'](path)

    def test_symlink_profile_or_native_cache_is_rejected(self):
        private = self.base / 'not shared'; private.mkdir()
        (self.home / '.pi').symlink_to(private, target_is_directory=True)
        with self.assertRaises(ValueError): self.plan()
        (self.home / '.pi').unlink(); DC['prepare_configuration'](self.home, 'pi')
        cache = self.home / '.pi/agent/bin'; cache.rmdir(); cache.symlink_to(private, target_is_directory=True)
        with self.assertRaises(ValueError): self.plan()

    def test_profile_creation_is_missing_only_never_clobbers_contents(self):
        DC['prepare_configuration'](self.home, 'claude')
        path = self.home / '.claude.json'
        self.assertEqual(path.stat().st_mode & 0o777, 0o600)
        path.write_text('PUBLIC_USER_DATA')
        DC['prepare_configuration'](self.home, 'claude')
        self.assertEqual(path.read_text(), 'PUBLIC_USER_DATA')
        self.assertFalse((self.home / '.pi').exists())

    def test_no_docker_flags_or_secret_values_in_native_args(self):
        with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
            CLI['parse'](['--privileged'])
        with self.assertRaises(ValueError): self.plan(native=['--api-key', 'PUBLIC_TEST_ONLY'])
        for values in ({'uid': 0}, {'gid': -1}):
            with self.assertRaises(ValueError):
                DC['plan'](ROOT, self.project, config_home=self.home, **values)
        with self.assertRaises(ValueError): self.plan(cpus=0)
        with self.assertRaises(ValueError): self.plan(memory='999')
        plan = self.plan(cpus=2, memory='4g', native=['--version'])
        self.assertEqual(plan['create'][-1], '--version')

    def test_instructions_are_docker_specific_and_not_host_file_edits(self):
        plan = self.plan()
        self.assertIn('ordinary disposable Linux container', plan['instructions'])
        self.assertIn('no Docker CLI', plan['instructions'])
        self.assertIn('no sbx credential proxy', plan['instructions'])
        self.assertNotIn('private engine', plan['instructions'])
        self.assertIn('--append-system-prompt', plan['create'])
        self.assertIn('--append-system-prompt-file', self.plan(agent='claude')['create'])
        self.assertEqual(plan['contextDestination'], '/opt/pidc/runtime/AGENTS.md')
        self.assertFalse((self.project / 'AGENTS.md').exists())
        text = DC['context'](ROOT, 'base', 'coding')
        self.assertGreater(len(text), len(plan['instructions']))

    def test_build_dry_run_never_queries_backend_auth_or_downloads(self):
        with patch('subprocess.run', side_effect=AssertionError('No Docker call')), \
             patch.dict(BUILDER['build'].__globals__, {'urlopen': lambda *args, **kw: (_ for _ in ()).throw(AssertionError('No fetch'))}), \
             contextlib.redirect_stdout(io.StringIO()):
            result = BUILDER['build'](ROOT, 'light', dry=True)
        self.assertFalse(result['profileRead']); self.assertFalse(result['sbxTouched'])
        self.assertIn('linux/arm64', result['build'])

    def test_parent_digests_and_app_versions_are_explicit(self):
        lock = DC['manifest'](ROOT)
        for name, row in lock['images'].items():
            if name != 'full': self.assertRegex(row['parent'], r'@sha256:[a-f0-9]{64}$')
        self.assertEqual(lock['images']['full']['parent'], 'base')
        self.assertEqual(lock['piVersion'], '1.5.2')
        self.assertEqual(lock['npmVersion'], '12.2.2')
        for image in ('base', 'light'):
            recipe = (ROOT / 'containers' / image / 'Dockerfile').read_text()
            self.assertIn('--ignore-scripts', recipe)
            self.assertNotIn('docker.io/local/agent-sbx-base', recipe)
            self.assertNotIn('COPY . ', recipe)
            self.assertNotIn('docker-ce', recipe)

    def test_engine_failure_never_falls_back_to_sbx(self):
        with patch('subprocess.run', side_effect=FileNotFoundError):
            with self.assertRaisesRegex(ValueError, 'Docker'): DC['ensure_engine']()
        with patch('subprocess.run', return_value=type('Result', (), {'returncode': 1, 'stdout': ''})()):
            with self.assertRaisesRegex(ValueError, 'no sbx fallback'): DC['ensure_engine']()

    def test_installer_ships_new_commands_and_runtime_recipes(self):
        env = {**os.environ, 'HOME': str(self.home), 'PISB_LAYOUT': 'xdg',
               'PISB_DATA_HOME': str(self.home / 'data'), 'PISB_CONFIG_HOME': str(self.home / 'config'),
               'PISB_STATE_HOME': str(self.home / 'state'), 'PISB_CACHE_HOME': str(self.home / 'cache')}
        INSTALL['install'](ROOT, env)
        for name in ('pidc', 'pidcl', 'pidc-build'):
            executable = self.home / '.local/bin' / name
            self.assertTrue(executable.is_file())
        result = subprocess.run([str(self.home / '.local/bin/pidc'), str(self.project), '--config-home', str(self.home), '--dry-run'],
                                env=env, capture_output=True, text=True, timeout=20)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)['image'], DC['image_ref'](ROOT, 'base'))
        self.assertTrue((self.home / 'data/current/containers/light/Dockerfile').is_file())
        self.assertFalse((self.home / '.pi').exists())
        INSTALL['manage'](ROOT, env, 'uninstall')
        self.assertFalse((self.home / '.local/bin/pidc').exists())

    def test_missing_image_does_not_create_profile_paths(self):
        with patch.dict(CLI['DC'], {'ensure_engine': lambda: None, 'image_exists': lambda ref: False}), \
             contextlib.redirect_stderr(io.StringIO()) as output:
            self.assertEqual(CLI['main']([str(self.project), '--config-home', str(self.home)]), 1)
        self.assertFalse((self.home / '.pi').exists())
        self.assertIn('pidc-build', output.getvalue())

    def test_setup_failure_removes_only_the_exact_new_owned_id_and_volumes(self):
        owned = 'a' * 64
        result = Mock(stdout=owned)
        failure = subprocess.CalledProcessError(1, ['docker', 'cp'])
        with patch.dict(CLI['DC'], {'ensure_engine': lambda: None, 'image_exists': lambda ref: True}), \
             patch('subprocess.run', side_effect=[result, failure, Mock()]) as execute, \
             contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(CLI['main']([str(self.project), '--config-home', str(self.home)]), 1)
        self.assertEqual(execute.call_args_list[-1].args[0], ['docker', 'rm', '--force', '--volumes', owned])
        self.assertEqual(execute.call_count, 3)

    def test_picker_can_go_back_and_select_light_without_docker_calls(self):
        picker = runpy.run_path(str(ROOT / 'bin/pidcl'))
        screen = Mock()
        with patch.dict(picker['choose'].__globals__, {'menu': Mock(side_effect=[0, 'back', 1, 0, 0, 0])}), \
             patch('curses.curs_set'), patch('subprocess.run', side_effect=AssertionError('Dry picker never queries Docker')):
            selected = picker['choose'](screen, ROOT, True)
        self.assertEqual(selected, {'image': 'light', 'agent': 'pi', 'profile': 'none', 'interface': 'terminal'})

    def test_picker_offers_paseo_only_for_pi_base_or_full(self):
        picker = runpy.run_path(str(ROOT / 'bin/pidcl'))
        screen = Mock()
        with patch.dict(picker['choose'].__globals__, {'menu': Mock(side_effect=[0, 0, 0, 1, 0, 0])}):
            selected = picker['choose'](screen, ROOT, True)
        self.assertEqual(selected, {'image': 'base', 'agent': 'pi', 'interface': 'paseo', 'profile': 'none'})
        with patch.dict(picker['choose'].__globals__, {'menu': Mock(side_effect=[0, 1, 0, 0])}):
            selected = picker['choose'](screen, ROOT, True)
        self.assertEqual(selected, {'image': 'base', 'agent': 'claude', 'profile': 'none', 'interface': 'terminal'})

    def test_read_only_github_token_is_mounted_without_appearing_in_create_args(self):
        token = self.base / 'github-token'; token.write_text('github_pat_PUBLIC_SYNTHETIC_ONLY\n'); token.chmod(0o600)
        plan = self.plan(github_token_file=token)
        command = plan['create']; joined = ' '.join(command)
        self.assertTrue(plan['githubTokenMounted'])
        self.assertIn('target=/run/pidc/github-token,readonly', joined)
        self.assertIn('PIDC_GITHUB_TOKEN_FILE=/run/pidc/github-token', command)
        self.assertNotIn('github_pat_PUBLIC_SYNTHETIC_ONLY', joined)
        self.assertTrue(any(row.get('kind') == 'github-token' and row.get('access') == 'ro' for row in plan['mounts']))
        token.chmod(0o644)
        with self.assertRaisesRegex(ValueError, '0600'):
            self.plan(github_token_file=token)
        token.unlink()
        with self.assertRaises(ValueError):
            self.plan(github_token_file=token)

    def test_base_recipe_bundles_paseo_but_light_stays_terminal(self):
        base = (ROOT / 'containers/base/Dockerfile').read_text()
        self.assertIn('@getpaseo/cli@${PASEO_VERSION}', base)
        self.assertIn('paseo-entry.py', base)
        self.assertNotIn('getpaseo', (ROOT / 'containers/light/Dockerfile').read_text())
        manifest = DC['manifest'](ROOT)['images']
        self.assertEqual(manifest['base']['interfaces'], ['terminal', 'paseo'])
        self.assertEqual(manifest['full']['interfaces'], ['terminal', 'paseo'])
        self.assertEqual(manifest['light']['interfaces'], ['terminal'])

    def test_paseo_plan_is_pi_base_full_only_and_uses_loopback_publish(self):
        plan = self.plan(interface='paseo', paseo={'port': '4321', 'web_ui': 'on', 'project_trust': 'ignore'})
        self.assertEqual(plan['interface'], 'paseo')
        self.assertEqual(plan['paseo']['port'], '4321')
        command = plan['create']
        self.assertEqual(command[command.index('--publish') + 1], '127.0.0.1:4321:6767')
        self.assertIn('/opt/pidc/runtime/paseo-entry.py', command)
        self.assertIn('PISB_PASEO_BOOTSTRAP=0', command)
        self.assertIn('--append-system-prompt', command)
        for changes in ({'image': 'light'}, {'agent': 'claude'}):
            with self.subTest(changes=changes):
                with self.assertRaisesRegex(ValueError, 'Paseo|LIGHT'):
                    self.plan(interface='paseo', paseo={'port': '4321', 'web_ui': 'on', 'project_trust': 'ignore'}, **changes)
        with self.assertRaisesRegex(ValueError, 'TTY'):
            self.plan(interface='paseo', tty=False, paseo={'port': '4321', 'web_ui': 'on', 'project_trust': 'ignore'})
        with self.assertRaisesRegex(ValueError, 'native'):
            self.plan(interface='paseo', native=['--version'], paseo={'port': '4321', 'web_ui': 'on', 'project_trust': 'ignore'})

    def test_existing_pidc_executable_collision_refuses_install(self):
        binpath = self.home / '.local/bin'; binpath.mkdir(parents=True)
        (binpath / 'pidc').write_text('PUBLIC_UNRELATED_COMMAND')
        env = {**os.environ, 'HOME': str(self.home), 'PISB_DATA_HOME': str(self.home / 'data'),
               'PISB_CONFIG_HOME': str(self.home / 'config'), 'PISB_STATE_HOME': str(self.home / 'state'),
               'PISB_CACHE_HOME': str(self.home / 'cache')}
        with self.assertRaisesRegex(ValueError, 'collisions'): INSTALL['install'](ROOT, env)
        self.assertEqual((binpath / 'pidc').read_text(), 'PUBLIC_UNRELATED_COMMAND')


if __name__ == '__main__': unittest.main()


class PiAddonMergeTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='pidc addon merge ')
        self.home = Path(self.temporary.name) / 'profile'; self.home.mkdir(parents=True)

    def tearDown(self): self.temporary.cleanup()

    def settings(self):
        path = self.home / '.pi/agent/settings.json'
        return path, (json.loads(path.read_text()) if path.exists() else None)

    def test_missing_settings_file_is_created_with_added_packages(self):
        added = DC['merge_pi_addons'](self.home, ['npm:foo', 'git:host/repo'])
        self.assertEqual(added, ['npm:foo', 'git:host/repo'])
        path, data = self.settings()
        self.assertEqual(data['packages'], ['npm:foo', 'git:host/repo'])
        self.assertEqual(path.stat().st_mode & 0o777, 0o600)

    def test_existing_packages_are_preserved_and_merge_is_idempotent(self):
        path = self.home / '.pi/agent/settings.json'; path.parent.mkdir(parents=self.home != path.parent)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({'packages': ['npm:existing', {'source': 'npm:structured'}]}))
        path.chmod(0o600)
        self.assertEqual(DC['merge_pi_addons'](self.home, ['npm:existing', 'npm:new']), ['npm:new'])
        self.assertEqual(DC['merge_pi_addons'](self.home, ['npm:new']), [])
        _, data = self.settings()
        self.assertEqual(data['packages'], ['npm:existing', {'source': 'npm:structured'}, 'npm:new'])

    def test_broken_settings_are_refused(self):
        path = self.home / '.pi/agent/settings.json'; path.parent.mkdir(parents=True)
        path.write_text('{not json')
        with self.assertRaisesRegex(ValueError, 'readable JSON'):
            DC['merge_pi_addons'](self.home, ['npm:foo'])

    def test_empty_addons_change_nothing(self):
        self.assertEqual(DC['merge_pi_addons'](self.home, ()), [])
        self.assertFalse((self.home / '.pi/agent/settings.json').exists())

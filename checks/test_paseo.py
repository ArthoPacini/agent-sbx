"""Optional direct-local Paseo: public plans/config only; no auth or model calls."""
import io
import json
from pathlib import Path
import runpy
import socket
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parent.parent
PASEO = runpy.run_path(str(ROOT / 'lib/pisb_paseo.py'))
CACHE = runpy.run_path(str(ROOT / 'lib/pisb_image_cache.py'))
GUEST = runpy.run_path(str(ROOT / 'guest/paseo-entry.py'))
RUNNER = runpy.run_path(str(ROOT / 'bin/pisb-run'))
RENDERER = runpy.run_path(str(ROOT / 'bin/pisb-prepare-kit'))
LAUNCHER = runpy.run_path(str(ROOT / 'bin/pisbl'))
DEFAULTS = RUNNER['load_defaults'](ROOT)


class PaseoTests(unittest.TestCase):
    def test_public_options_are_bounded_and_closed(self):
        self.assertEqual(PASEO['options'](), {'port': 'auto', 'web_ui': 'on', 'project_trust': 'ignore'})
        for port in ('0', '80', '65536', '-1', '0.0.0.0:6767', '１２３４', '', None, True):
            with self.assertRaises(ValueError): PASEO['options'](port)
        for field in ({'web_ui': 'maybe'}, {'project_trust': 'always'}):
            with self.assertRaises(ValueError): PASEO['options'](**field)

    def test_terminal_and_paseo_share_each_declared_tier(self):
        path = ROOT / 'layers/tiers.json'; before = path.read_bytes()
        tiers = json.loads(before)
        for tier, row in tiers.items():
            for interface in row.get('interfaces', ('terminal', 'paseo')):
                spec = RENDERER['render_spec'](ROOT, 'pi-commandcode', tier, interface=interface)
                self.assertEqual(spec['sandbox']['image'], row['image'])
                self.assertNotIn('agent-sbx-paseo:', row['image'])
        self.assertEqual(path.read_bytes(), before)

    def test_automatic_port_is_loopback_and_conflicts_fail_closed(self):
        self.assertGreaterEqual(PASEO['host_port']('auto'), 1024)
        with socket.socket() as occupied:
            occupied.bind(('127.0.0.1', 0))
            with self.assertRaises(OSError): PASEO['host_port'](str(occupied.getsockname()[1]))

    def test_selection_consumes_paseo_flags_locally(self):
        selected = RUNNER['parse_selection']('pi', ['--interface', 'paseo', '--paseo-port=6768',
            '--paseo-web-ui', 'off', '--paseo-project-trust', 'allow'], DEFAULTS)
        self.assertEqual(selected['paseo'], {'port': '6768', 'web_ui': 'off', 'project_trust': 'allow'})
        self.assertEqual(selected['sandbox_args'], [])
        self.assertEqual(selected['interface'], 'paseo')
        for args in (['--paseo-port', '6767'], ['--interface', 'bad'],
                     ['--interface', 'paseo', '--agent', 'claude'],
                     ['--interface', 'paseo', '--', '--continue']):
            with self.assertRaises(ValueError): RUNNER['parse_selection']('pi', args, DEFAULTS)

    def test_sbx_command_is_attached_disposable_and_loopback_only(self):
        command = RUNNER['build_command'](ROOT, 'pi', ['--interface', 'paseo', '--paseo-port', '6768'], DEFAULTS)
        self.assertIn('--rm', command)
        self.assertEqual(command[command.index('--publish') + 1], '127.0.0.1:6768:6767')
        self.assertEqual(command[command.index('--skills') + 1], 'off')
        self.assertEqual(command[command.index('--static-mcp') + 1], 'none')
        self.assertTrue(any(item.endswith('pi-commandcode-paseo') for item in command))
        self.assertIn('--no-session', command)
        self.assertNotIn('--detach', command)
        self.assertNotIn('PASEO_PASSWORD', ' '.join(command))
        saved = RUNNER['build_command'](ROOT, 'pi', ['--interface', 'paseo', '--paseo-port', '6768'],
                                         DEFAULTS, session={'guest': '/project/.pisb/sessions/pi'})
        self.assertIn('PI_CODING_AGENT_SESSION_DIR=/project/.pisb/sessions/pi', saved)
        self.assertNotIn('--no-session', saved)

    def test_paseo_rejects_sbx_setup_overrides(self):
        for override in (['--publish', '0.0.0.0:6767:6767'], ['-e', 'PASEO_RELAY_ENABLED=true'],
                         ['--kit', './other'], ['--skills', 'readwrite'], ['--detach'], ['--cloud']):
            with self.assertRaises(ValueError):
                RUNNER['build_command'](ROOT, 'pi', ['--interface', 'paseo', '--paseo-port', '6768', *override], DEFAULTS)

    def test_terminal_behavior_remains_default(self):
        command = RUNNER['build_command'](ROOT, 'pi', [], DEFAULTS)
        self.assertNotIn('--publish', command)
        self.assertNotIn('--no-session', command)
        self.assertFalse(any('paseo' in item for item in command))

    def test_renderer_switches_entrypoint_not_image(self):
        terminal = RENDERER['render_spec'](ROOT, 'pi-commandcode', 'raw')
        paseo = RENDERER['render_spec'](ROOT, 'pi-commandcode', 'raw', interface='paseo')
        self.assertEqual(terminal['sandbox']['image'], paseo['sandbox']['image'])
        self.assertEqual(paseo['sandbox']['entrypoint'][0], 'python3')
        self.assertEqual(terminal['credentials'], paseo['credentials'])
        self.assertEqual(terminal['agentInstructions'], paseo['agentInstructions'])
        self.assertTrue(any(row['path'].endswith('/paseo-entry.py') for row in paseo['setup']['files']))
        with self.assertRaises(ValueError): RENDERER['render_spec'](ROOT, 'claude', interface='paseo')

    def test_wrapper_preserves_guarded_startup_and_shell_quoting(self):
        text = GUEST['wrapper_text'](['--model', 'commandcode/test;echo BAD', '--thinking', 'off'])
        self.assertIn('codex-bootstrap.mjs', text)
        self.assertNotIn('--extension', text)  # default package declaration handles every Pi entrypoint
        self.assertIn('--no-approve', text)
        self.assertIn("'commandcode/test;echo BAD'", text)
        self.assertTrue(text.endswith(' "$@"\n'))
        result = subprocess.run(['sh', '-n'], input=text, text=True, capture_output=True)
        self.assertEqual(result.returncode, 0)
        self.assertIn('--approve', GUEST['wrapper_text']([], 'allow'))
        ordinary = GUEST['wrapper_text'](['--append-system-prompt', '/opt/pidc/runtime/AGENTS.md'], bootstrap=False)
        self.assertNotIn('codex-bootstrap.mjs', ordinary)
        self.assertIn("exec pi --no-approve", ordinary)

    def test_guest_configuration_disables_relay_and_optional_services(self):
        config = GUEST['config']('/guest/pi-entry', False)
        self.assertFalse(config['daemon']['relay']['enabled'])
        self.assertFalse(config['daemon']['usage']['enabled'])
        self.assertFalse(config['daemon']['mcp']['enabled'])
        self.assertFalse(config['features']['webUi']['enabled'])
        self.assertFalse(config['features']['voiceMode']['enabled'])
        self.assertFalse(config['pluginsEnabled'])
        self.assertFalse(config['agents']['providers']['claude']['enabled'])
        self.assertTrue(config['agents']['providers']['pi']['enabled'])
        self.assertNotIn('auth', config['daemon'])  # official TTY prompt must set this before listening

    def test_guest_files_are_private_and_symlinks_refused(self):
        with tempfile.TemporaryDirectory() as temporary:
            home = Path(temporary) / 'paseo'
            GUEST['prepare'](home, ['--model', 'commandcode/test'])
            self.assertEqual(home.stat().st_mode & 0o777, 0o700)
            self.assertEqual((home / 'config.json').stat().st_mode & 0o777, 0o600)
            self.assertEqual((home / 'pi-entry').stat().st_mode & 0o777, 0o700)
            link = Path(temporary) / 'link'; link.symlink_to(home, target_is_directory=True)
            with self.assertRaises(ValueError): GUEST['prepare'](link, [])
            target = home / 'config.json'; target.unlink(); target.symlink_to(Path(temporary) / 'untouched')
            with self.assertRaises(OSError): GUEST['prepare'](home, [])
            self.assertFalse((Path(temporary) / 'untouched').exists())

    def test_inherited_paseo_overrides_are_cleared(self):
        env = GUEST['environment']('/guest/paseo', original={
            'PASEO_PASSWORD': 'TEST_ONLY_NOT_REAL', 'PASEO_HOST': 'untrusted.invalid:80',
            'PASEO_RELAY_ENABLED': 'true', 'HTTP_PROXY': 'http://proxy.invalid:8080'})
        self.assertNotIn('PASEO_PASSWORD', env)
        self.assertNotIn('PASEO_HOST', env)
        self.assertEqual(env['PASEO_RELAY_ENABLED'], 'false')
        self.assertEqual(env['HTTP_PROXY'], 'http://proxy.invalid:8080')

    def test_launcher_plan_does_not_launch_or_prompt(self):
        command = LAUNCHER['launch_command'](ROOT, ROOT / 'checks/base-audit-project', 'base', 'pi', interface='paseo')
        self.assertIn('--interface', command)
        self.assertNotIn('--paseo-port', command)  # prompt only when actually launching
        result = subprocess.run([sys.executable, str(ROOT / 'bin/pisbl'), str(ROOT / 'checks/base-audit-project'),
                                 '--plan', '--interface', 'paseo'], capture_output=True, text=True, timeout=20)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(json.loads(result.stdout)['sandboxStarted'])
        for values in ({'agent': 'claude'}, {'agent': 'pi', 'resume': True}):
            with self.assertRaises(ValueError):
                LAUNCHER['launch_command'](ROOT, ROOT / 'checks/base-audit-project', 'base', interface='paseo', **values)

    def test_interactive_setup_only_asks_port_and_project_trust(self):
        asked=[]
        def answer(prompt):
            asked.append(prompt)
            if prompt.startswith('Host port'): return '6768'
            if prompt.startswith('Load project .pi/ code'): return 'y'
            return ''
        with patch('builtins.input', side_effect=answer), patch('sys.stdout', new=io.StringIO()):
            public = PASEO['configure'](PASEO['options']())
        self.assertEqual(public, {'port':'6768','web_ui':'on','project_trust':'allow'})
        self.assertEqual(len(asked), 2)
        self.assertTrue(asked[0].startswith('Host port'))
        self.assertTrue(asked[1].startswith('Load project .pi/ code'))
        # No redundant browser-UI or "continue?" question.
        self.assertFalse(any('browser UI?' in item or 'Continue' in item for item in asked))

    def test_interactive_defaults_enable_ui_and_deny_project_trust(self):
        with patch('builtins.input', side_effect=['', '']), patch('sys.stdout', new=io.StringIO()):
            public = PASEO['configure'](PASEO['options']())
        self.assertEqual(public, {'port':'auto','web_ui':'on','project_trust':'ignore'})

    def test_explicit_flag_can_still_disable_the_web_ui(self):
        self.assertEqual(PASEO['options']('auto', 'off', 'ignore')['web_ui'], 'off')

    def test_invalid_project_trust_answer_still_raises(self):
        with patch('builtins.input', side_effect=['', 'maybe']), patch('sys.stdout', new=io.StringIO()):
            with self.assertRaises(ValueError): PASEO['configure'](PASEO['options']())

    def test_build_dry_run_has_no_processes_or_writes(self):
        with tempfile.TemporaryDirectory() as temporary:
            cache = Path(temporary) / 'nonexistent'
            with patch('subprocess.run', side_effect=AssertionError('No process in dry run')), patch('sys.stdout', new=io.StringIO()):
                result = CACHE['import_images'](cache, ['local/test:parent'], dry=True)
            self.assertEqual(result, ['local/test:parent'])
            self.assertFalse(cache.exists())

    def test_build_access_gate_precedes_builds_and_archive_writes(self):
        denied = Mock(side_effect=RuntimeError('Host login required'))
        with tempfile.TemporaryDirectory() as temporary:
            cache = Path(temporary) / 'nonexistent'
            with patch.dict(CACHE['import_images'].__globals__, {'inventory': denied, 'docker_exists': lambda image: True}):
                with self.assertRaisesRegex(RuntimeError, 'Host login'):
                    CACHE['import_images'](cache, ['local/test:parent'])
            self.assertFalse(cache.exists())

    def test_access_gate_lists_templates_not_credentials(self):
        with patch('subprocess.run', return_value=Mock(returncode=1, stderr='TEST_ONLY_DETAIL_DO_NOT_ECHO')) as process:
            with self.assertRaises(RuntimeError) as error: CACHE['inventory']()
        self.assertEqual(process.call_args.args[0], ['sbx', '--no-input', 'template', 'ls', '--json'])
        self.assertNotIn('TEST_ONLY_DETAIL', str(error.exception))

    def test_runner_access_gate_precedes_session_writes(self):
        class Terminal(io.StringIO):
            def isatty(self): return True
        denied = Mock(side_effect=RuntimeError('Host login required'))
        session = Mock(side_effect=AssertionError('No session writes before preflight'))
        replacements = {'CACHE': {**RUNNER['main'].__globals__['CACHE'], 'require': denied},
                        'session_layout': session}
        with patch.dict(RUNNER['main'].__globals__, replacements), \
             patch.object(sys, 'argv', ['pisb-run', 'pi', str(ROOT / 'checks/base-audit-project'),
                                       '--interface', 'paseo', '--provider', 'commandcode']), \
             patch.object(sys, 'stdin', Terminal()), patch.object(sys, 'stdout', Terminal()), \
             patch.object(sys, 'stderr', io.StringIO()):
            self.assertEqual(RUNNER['main'](), 1)
        denied.assert_called_once()
        session.assert_not_called()

    def test_template_inventory_is_validated_without_echoing_content(self):
        with patch('subprocess.run', return_value=Mock(returncode=0, stdout='[]')):
            self.assertEqual(CACHE['inventory'](), [])
        for body in ('TEST_ONLY_UNTRUSTED_CONTENT', '{}', '[null]'):
            with patch('subprocess.run', return_value=Mock(returncode=0, stdout=body)):
                with self.assertRaises(RuntimeError) as error: CACHE['inventory']()
                self.assertNotIn('TEST_ONLY_UNTRUSTED_CONTENT', str(error.exception))

    def test_missing_sbx_image_reports_exact_build_import_command(self):
        tag = RUNNER['IMAGES']['resolve'](ROOT, 'base')['image']
        with patch.dict(CACHE['require'].__globals__, {'inventory': lambda: []}):
            with self.assertRaises(RuntimeError) as error:
                CACHE['require'](ROOT, 'base')
        message = str(error.exception)
        self.assertIn(tag, message)
        self.assertIn('--target base', message)
        self.assertIn('separate image stores', message)
        self.assertIn('No session directories', message)
        self.assertNotIn('--pull missing', message)
        restore = CACHE['recovery_command'](ROOT, 'full', 'c' * 32)
        self.assertEqual(restore[-5:], ['--import-only', '--tier', 'full', '--image-version', 'c' * 32])

    def test_sbx_image_match_accepts_registry_qualified_and_short_names(self):
        tag = RUNNER['IMAGES']['resolve'](ROOT, 'base')['image']
        repository, version = tag.rsplit(':', 1)
        for repo in (repository, repository.removeprefix('docker.io/')):
            rows = [{'repository': repo, 'tag': version, 'id': 'TEST'}]
            with patch.dict(CACHE['require'].__globals__, {'inventory': lambda: rows}):
                self.assertEqual(CACHE['require'](ROOT, 'base'), tag)
                self.assertEqual(CACHE['require'](ROOT, 'base', interface='paseo'), tag)


if __name__ == '__main__': unittest.main()

"""No network/model calls: selectors, disposal, resources and workspace guards."""
import json
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
RUNNER = runpy.run_path(str(ROOT / 'bin/pisb-run'))
DEFAULTS = {'provider': 'commandcode', 'model': 'openrouter/deepseek/deepseek-v4-flash',
            'commandcode_model': 'commandcode/deepseek/deepseek-v4-flash',
            'deepseek_model': 'deepseek/deepseek-flash',
            'chatgpt_model': 'openai-codex/gpt-6.1-sol', 'claude_model': 'sonnet', 'claude_effort': 'low',
            'thinking': 'off', 'cpus': 10, 'memory': '24g'}


class LauncherTests(unittest.TestCase):
    def command(self, args=(), flavor='pi-tools', defaults=None):
        return RUNNER['build_command'](ROOT, flavor, list(args), defaults or DEFAULTS)

    def value(self, command, flag):
        return command[command.index(flag) + 1]

    def test_bare_pisb_now_selects_commandcode(self):
        self.assertEqual(self.value(self.command(flavor='pi'), '--model'), DEFAULTS['commandcode_model'])

    def test_compatibility_shortcuts_keep_their_providers(self):
        self.assertEqual(self.value(self.command(), '--model'), DEFAULTS['model'])
        self.assertEqual(self.value(self.command(flavor='pi-commandcode'), '--model'), DEFAULTS['commandcode_model'])

    def test_default_provider_can_be_changed_in_one_field(self):
        settings = {**DEFAULTS, 'provider': 'openrouter'}
        self.assertEqual(self.value(self.command(flavor='pi', defaults=settings), '--model'), DEFAULTS['model'])
        self.assertEqual(DEFAULTS['provider'], 'commandcode')

    def test_all_pi_profiles_use_the_same_image_kit(self):
        for flavor in ('pi', 'pi-tools', 'pi-commandcode'):
            command = self.command(flavor=flavor)
            self.assertIn(str(ROOT / '.run/kits/pi-commandcode'), command)
            self.assertEqual(self.value(command, '--pull'), 'never')
            self.assertNotIn('-e', command)
            self.assertNotIn('docker.io/sbx/pi-kit:latest', command)

    def test_profile_changes_the_kit_for_both_agents(self):
        for agent in ('pi','claude'):
            with self.subTest(agent=agent):
                command=self.command(['--agent',agent,'--profile','coding'],flavor='pi')
                kit='claude-p-coding' if agent=='claude' else 'pi-commandcode-p-coding'
                self.assertIn(str(ROOT/'.run/kits'/kit),command)
                self.assertNotIn('--profile',command[:command.index('--')])

    def test_launcher_selectors_never_reach_sbx(self):
        command = self.command(['--agent', 'pi', '--provider', 'chatgpt', '--tools', 'base',
                                '--model', 'openai-codex/chatgpt-6.1-sol'], flavor='pi')
        sbx_args = command[:command.index('--')]
        for flag in ('--agent', '--provider', '--tools', '--model'):
            self.assertNotIn(flag, sbx_args)
        self.assertEqual(command[-2:], ['--model', 'openai-codex/chatgpt-6.1-sol'])

    def test_chatgpt_default_and_equals_syntax(self):
        command = self.command(['--provider=chatgpt', '--thinking=low'], flavor='pi')
        self.assertEqual(self.value(command, '--model'), DEFAULTS['chatgpt_model'])
        self.assertEqual(command[-2:], ['--thinking', 'low'])

    def test_fully_qualified_friendly_model_infers_provider(self):
        command = self.command(['--model', 'openai-codex/gpt-6.1-sol'], flavor='pi')
        self.assertEqual(self.value(command, '--model'), DEFAULTS['chatgpt_model'])
        self.assertEqual(command[-2:], ['--model', 'openai-codex/gpt-6.1-sol'])

    def test_legacy_aliases_use_same_pi_profile_not_codex_cli(self):
        for provider in ('chatgpt','codex','openai-codex','openai'):
            command=self.command(['--provider',provider],flavor='pi')
            self.assertEqual(self.value(command,'--model'),DEFAULTS['chatgpt_model'])
            self.assertIn('PISB_CODEX_REQUIRED=1',command)
            self.assertNotIn('--api-key',command)

    def test_modern_grant_prefix_is_not_silently_rewritten(self):
        with self.assertRaisesRegex(ValueError,'separate modern grant'):
            self.command(['--model','openai/gpt-6.1-sol'],flavor='pi')

    def test_bare_vendor_model_gets_selected_provider_prefix(self):
        command = self.command(['--provider', 'commandcode', '--model', 'moonshot/kimi-k2'])
        self.assertEqual(command[-2:], ['--model', 'commandcode/moonshot/kimi-k2'])

    def test_deepseek_api_provider_uses_its_own_default_model(self):
        settings = {**DEFAULTS, 'provider': 'deepseek'}
        self.assertEqual(self.value(self.command(flavor='pi', defaults=settings), '--model'),
                         DEFAULTS['deepseek_model'])
        command = self.command(['--provider', 'deepseek'], flavor='pi')
        self.assertEqual(self.value(command, '--model'), DEFAULTS['deepseek_model'])
        self.assertEqual(RUNNER['parse_selection']('pi', ['--provider', 'deepseek'], DEFAULTS)['provider'],
                         'deepseek')

    def test_fully_qualified_deepseek_model_infers_provider(self):
        command = self.command(['--model', 'deepseek/deepseek-flash'], flavor='pi')
        self.assertEqual(command[-2:], ['--model', 'deepseek/deepseek-flash'])
        with self.assertRaisesRegex(ValueError, 'does not match'):
            self.command(['--provider', 'openrouter', '--model', 'deepseek/deepseek-flash'], flavor='pi')

    def test_mismatched_friendly_provider_model_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'does not match'):
            self.command(['--provider', 'openrouter', '--model', 'openai-codex/gpt-6.1-sol'])

    def test_raw_base_full_rust_tiers_and_full_aliases(self):
        for tier,canonical in (('raw','raw'),('base','base'),('full','full'),('docs','full'),('ocr','full'),
                               ('base-rust','base-rust'),('full-rust','full-rust')):
            with self.subTest(tier=tier):
                command=self.command(['--tools',tier],flavor='pi')
                suffix='' if canonical=='base' else '-'+canonical
                self.assertIn(str(ROOT/('.run/kits/pi-commandcode'+suffix)),command)
                self.assertNotIn('--tools',command[:command.index('--')])
        raw=self.command(flavor='pi-raw')
        self.assertIn(str(ROOT/'.run/kits/pi-commandcode-raw'),raw)
        self.assertEqual(self.value(raw,'--model'),DEFAULTS['commandcode_model'])

    def test_invalid_or_missing_selector_values(self):
        for args in (['--agent'], ['--provider'], ['--model'], ['--thinking', 'bad'],
                     ['--agent', 'bad'], ['--provider', 'bad'], ['--tools', 'bad']):
            with self.subTest(args=args):
                with self.assertRaises(ValueError): self.command(args)

    def test_every_run_is_fresh_and_disposable(self):
        first, second = self.command(), self.command()
        self.assertIn('--rm', first)
        self.assertNotEqual(self.value(first, '--name'), self.value(second, '--name'))
        self.assertRegex(self.value(first, '--name'), r'^pisb-pi-tools-[a-f0-9]{32}$')
        self.assertNotIn('--new', first)

    def test_paths_and_sbx_value_options_are_preserved(self):
        args = ['/tmp/project with spaces', '--publish', '3000:3000', '-e', 'LABEL=--provider', '--', '--no-tools']
        command = self.command(args)
        kit = command.index(str(ROOT / '.run/kits/pi-commandcode'))
        self.assertEqual(command[kit + 1:command.index('--')], args[:5])
        self.assertEqual(command[-1], '--no-tools')

    def test_pi_args_after_separator_are_not_launcher_selectors(self):
        args = ['--', '--provider', 'openai', '--model', 'some-model', '--tools', 'read', '--thinking', 'low']
        command = self.command(args)
        self.assertEqual(command[-len(args[1:]):], args[1:])
        self.assertEqual(command.count('--model'), 2)

    def test_extra_workspaces_and_host_mounts_are_rejected(self):
        for args in (['/tmp/one', '/tmp/two'], ['--mount', '/home:/home'], ['--volume', 'somewhere']):
            with self.subTest(args=args):
                with self.assertRaises(ValueError): self.command(args)

    def test_reuse_detach_cloud_and_disabled_cleanup_rejected(self):
        for args in (['--name', 'old'], ['--name=old'], ['--detach'], ['-d'], ['-d=true'],
                     ['--detach=false'], ['--detach-keys', 'ctrl-x'], ['--cloud'], ['--new'], ['--rm=false']):
            with self.subTest(args=args):
                with self.assertRaises(ValueError): self.command(args)

    def test_pi_conversation_name_still_allowed(self):
        command = self.command(['--', '--name', 'conversation'])
        self.assertEqual(command[-2:], ['--name', 'conversation'])

    def test_resource_overrides_remain_canonical(self):
        for args in (['--cpus', '4', '--memory', '8g'], ['--cpus=4', '-m', '8g']):
            with self.subTest(args=args):
                command = self.command(args)
                self.assertEqual(self.value(command, '--cpus'), '4')
                self.assertEqual(self.value(command, '--memory'), '8g')
                self.assertEqual(command.count('--cpus'), 1)
                self.assertEqual(command.count('--memory'), 1)
        self.assertEqual(self.value(self.command(['--cpus', '0', '--memory', '512m']), '--cpus'), '0')

    def test_invalid_resources_rejected(self):
        for args in (['--cpus'], ['--cpus', 'bad'], ['--cpus', '-1'], ['--memory'],
                     ['--memory', '256m'], ['--memory', '24GB']):
            with self.subTest(args=args):
                with self.assertRaises(ValueError): self.command(args)

    def test_oversized_cpu_requests_use_the_host_maximum(self):
        host = RUNNER['RESOURCES']['host_cpus']() or 1
        with patch('builtins.print'):
            command = self.command(['--cpus', str(host + 8), '--memory', '32g'])
        self.assertEqual(self.value(command, '--cpus'), str(host))
        self.assertEqual(self.value(command, '--memory'), '32g')

    def test_explicit_rm_is_idempotent(self):
        self.assertEqual(self.command(['--rm']).count('--rm'), 1)

    def test_pi_end_of_options_preserved(self):
        self.assertEqual(self.command(['--', '--', '--model'])[-2:], ['--', '--model'])

    def test_invalid_profile_rejected(self):
        with self.assertRaises(ValueError): self.command(flavor='../other')

    def test_config_reread_and_credential_fields_rejected(self):
        scratch = ROOT / '.run/checks'; scratch.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=scratch) as temporary:
            root = Path(temporary); config = root / 'defaults.json'
            config.write_text(json.dumps(DEFAULTS))
            self.assertEqual(RUNNER['load_defaults'](root), DEFAULTS)
            changed = {**DEFAULTS, 'provider': 'openrouter', 'model': 'openrouter/openai/gpt-4o-mini', 'cpus': 4}
            config.write_text(json.dumps(changed))
            self.assertEqual(RUNNER['load_defaults'](root), changed)
            config.write_text(json.dumps({**DEFAULTS, 'unexpected': 'not allowed'}))
            with self.assertRaises(ValueError): RUNNER['load_defaults'](root)

    def test_wrong_model_prefix_rejected(self):
        scratch = ROOT / '.run/checks'; scratch.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=scratch) as temporary:
            root = Path(temporary)
            (root / 'defaults.json').write_text(json.dumps({**DEFAULTS, 'commandcode_model': 'openrouter/wrong'}))
            with self.assertRaisesRegex(ValueError, 'commandcode/ provider prefix'): RUNNER['load_defaults'](root)
            (root / 'defaults.json').write_text(json.dumps({**DEFAULTS, 'deepseek_model': 'openrouter/wrong'}))
            with self.assertRaisesRegex(ValueError, 'deepseek/ provider prefix'): RUNNER['load_defaults'](root)

    def test_workspace_guard_uses_paths_not_secret_contents(self):
        scratch = ROOT / '.run/checks'; scratch.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=scratch) as temporary:
            root = Path(temporary); home = root / 'home'; home.mkdir()
            project = home / 'Code/project'; project.mkdir(parents=True)
            private = home / '.pi/agent'; private.mkdir(parents=True)
            temp = root / 'broker-temp'; temp.mkdir()
            validate = RUNNER['validate_workspace']
            self.assertEqual(validate([], cwd=project, home=home, temp_root=temp), project.resolve())
            self.assertEqual(validate([str(project) + ':ro'], home=home, temp_root=temp), project.resolve())
            for bad in (home, Path('/'), private, root, temp):
                with self.subTest(bad=bad):
                    with self.assertRaises(ValueError): validate([str(bad)], home=home, temp_root=temp)

    def test_private_host_claude_bootstrap_code_cannot_be_shared(self):
        scratch=ROOT/'.run/checks';scratch.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=scratch) as temporary:
            root=Path(temporary);home=root/'home'
            private=home/'.local/share/agent-sbx-bootstrap/claude/2.1.317';private.mkdir(parents=True)
            validate=RUNNER['validate_workspace']
            with self.assertRaisesRegex(ValueError,'overlaps'):
                validate([str(private)],home=home,temp_root=root/'tmp')
            project=home/'Code/project';project.mkdir(parents=True)
            target=project/'PUBLIC_FAKE_BINARY';target.touch()
            (private/'claude').symlink_to(target)
            with self.assertRaisesRegex(ValueError,'overlaps'):
                validate([str(project)],home=home,temp_root=root/'tmp')

    def test_old_docker_claude_store_cannot_be_shared_as_workspace(self):
        scratch=ROOT/'.run/checks';scratch.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=scratch) as temporary:
            root=Path(temporary);home=root/'home';store=home/'.claude-docker-config'
            private=store/'.claude';private.mkdir(parents=True)
            validate=RUNNER['validate_workspace']
            for directory in (store,private):
                with self.assertRaisesRegex(ValueError,'overlaps'):
                    validate([str(directory)],home=home,temp_root=root/'tmp')
            project=home/'Code/project';project.mkdir(parents=True)
            target=project/'EMPTY_FAKE_CREDENTIAL_FILE';target.touch()
            (private/'.credentials.json').symlink_to(target)
            with self.assertRaisesRegex(ValueError,'overlaps'):
                validate([str(project)],home=home,temp_root=root/'tmp')

    def test_symlinked_host_auth_file_target_cannot_be_shared(self):
        scratch = ROOT / '.run/checks'; scratch.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=scratch) as temporary:
            root=Path(temporary); home=root/'home'; private=home/'.pi/agent'
            private.mkdir(parents=True); project=home/'Code/project'; project.mkdir(parents=True)
            target=project/'EMPTY_FAKE_AUTH_FILE'; target.touch()
            (private/'auth.json').symlink_to(target)
            with self.assertRaisesRegex(ValueError,'overlaps'):
                RUNNER['validate_workspace']([str(project)],home=home,temp_root=root/'tmp')

    def test_symlinked_host_sdk_target_cannot_be_shared(self):
        scratch = ROOT / '.run/checks'; scratch.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=scratch) as temporary:
            root=Path(temporary); home=root/'home'; home.mkdir()
            project=home/'Code/sdk-source'; project.mkdir(parents=True)
            link=root/'FAKE_INSTALLED_SDK'; link.symlink_to(project,target_is_directory=True)
            function=RUNNER['validate_workspace']
            with patch.dict(function.__globals__,{'HOST_BROKER_DEPENDENCIES':(link,)}):
                with self.assertRaisesRegex(ValueError,'overlaps'):
                    function([str(project)],home=home,temp_root=root/'tmp')

    def test_chatgpt_gate_is_metadata_only_not_token_reader(self):
        scratch = ROOT / '.run/checks'; scratch.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=scratch) as temporary:
            root = Path(temporary)
            selection = RUNNER['parse_selection']('pi', ['--provider', 'chatgpt'], DEFAULTS)
            with self.assertRaisesRegex(ValueError, 'not verified'): RUNNER['require_chatgpt_ready'](root, selection)
            metadata = RUNNER['parse_selection']('pi', ['--provider', 'chatgpt', '--', '--list-models'], DEFAULTS)
            RUNNER['require_chatgpt_ready'](root, metadata)
            ready = root / '.run/auth/chatgpt-verified.json'; ready.parent.mkdir(parents=True)
            (root/'.run/auth/codex-placeholder-id.json').write_text(json.dumps({'version':1,'id':'a'*32}))
            ready.write_text(json.dumps({'verified': True, 'host': 'api.openai.com', 'credentialType': 'oauth'}))
            with self.assertRaisesRegex(ValueError,'not verified'):RUNNER['require_chatgpt_ready'](root,selection)
            ready.write_text(json.dumps({'verified':True,'host':'chatgpt.com','credentialType':'oauth',
                'sourceProvider':'openai-codex','placeholderId':'a'*32}))
            self.assertEqual(RUNNER['require_chatgpt_ready'](root, selection),'a'*32)


if __name__ == '__main__':
    unittest.main()

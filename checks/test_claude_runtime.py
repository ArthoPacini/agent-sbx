"""Agent-aware routing/kit/readiness tests; NO native auth or model calls."""
import json
from pathlib import Path
import runpy
import tempfile
import unittest

ROOT=Path(__file__).resolve().parent.parent
RUNNER=runpy.run_path(str(ROOT/'bin/pisb-run'))
RENDERER=runpy.run_path(str(ROOT/'bin/pisb-prepare-kit'))
DEFAULTS={'provider':'commandcode','model':'openrouter/deepseek/deepseek-v4-flash',
 'commandcode_model':'commandcode/deepseek/deepseek-v4-flash','deepseek_model':'deepseek/deepseek-flash',
 'chatgpt_model':'openai-codex/gpt-6.1-sol',
 'claude_model':'sonnet','claude_effort':'low','thinking':'off','cpus':10,'memory':'24g'}


class ClaudeRuntimeTests(unittest.TestCase):
    def command(self,args=()):return RUNNER['build_command'](ROOT,'pi',['--agent','claude',*args],DEFAULTS)

    def scratch(self):
        folder=ROOT/'.run/checks';folder.mkdir(parents=True,exist_ok=True)
        return tempfile.TemporaryDirectory(dir=folder)

    def test_native_defaults_do_not_receive_pi_provider_or_thinking(self):
        command=self.command();before,after=command[:command.index('--')],command[command.index('--')+1:]
        self.assertIn(str(ROOT/'.run/kits/claude'),before)
        self.assertEqual(after,['--model','sonnet','--effort','low','--permission-mode','bypassPermissions'])
        self.assertNotIn('--agent',before);self.assertNotIn('--provider',command);self.assertNotIn('--thinking',command)
        self.assertNotIn('PISB_CODEX_REQUIRED=1',command)
        self.assertIn('--rm',command);self.assertEqual(command[command.index('--memory')+1],'24g')

    def test_friendly_native_overrides_and_native_passthrough(self):
        command=self.command(['--model','opus','--effort','medium','--','--effort','high','--permission-mode','plan'])
        self.assertEqual(command[-8:],['--model','opus','--effort','medium','--effort','high','--permission-mode','plan'])

    def test_pi_only_flags_and_bad_native_models_rejected(self):
        for args in (['--provider','commandcode'],['--thinking','off'],['--model','commandcode/test'],
                     ['--model','sk-FAKE_NOT_REAL'],['--effort','bad']):
            with self.subTest(args=args):
                with self.assertRaises(ValueError):self.command(args)
        with self.assertRaisesRegex(ValueError,'Claude-only'):
            RUNNER['build_command'](ROOT,'pi',['--effort','low'],DEFAULTS)

    def test_disposable_auth_policy_cannot_be_bypassed_with_native_flags(self):
        for args in (['--bare'],['--bg'],['--cloud'],['--settings','{}'],['--debug'],['auth','login'],['setup-token']):
            with self.subTest(args=args):
                with self.assertRaises(ValueError):self.command(['--',*args])

    def test_same_image_distinct_native_context_no_host_auth_mount(self):
        pi=RENDERER['render_spec'](ROOT,'pi-commandcode');claude=RENDERER['render_spec'](ROOT,'claude')
        self.assertEqual(pi['sandbox']['image'],claude['sandbox']['image'])
        self.assertEqual(claude['name'],'native-claude')  # Do not collide with built-in command dispatch.
        self.assertEqual(claude['agentInstructions']['filename'],'CLAUDE.md')
        self.assertIn('# Sandbox',claude['agentInstructions']['content'])
        self.assertEqual(claude['agentInstructions']['content'],pi['agentInstructions']['content'])
        self.assertNotIn('credentials',claude);self.assertNotIn('volumes',claude)
        self.assertEqual([f['path'] for f in claude['setup']['files'] if '/pisb/reference/' not in f['path']],
                         ['/home/agent/.local/share/pisb/claude-entry.mjs'])
        self.assertFalse(any('/pisb/reference/' in f['path'] for f in claude['setup']['files']))
        self.assertEqual(claude['sandbox']['entrypoint'][0],'node')

    def test_readiness_requires_oauth_host_and_matching_public_id(self):
        with self.scratch() as temporary:
            root=Path(temporary);folder=root/'.run/auth';folder.mkdir(parents=True)
            selection=RUNNER['parse_selection']('pi',['--agent','claude'],DEFAULTS)
            with self.assertRaisesRegex(ValueError,'not verified'):RUNNER['require_claude_ready'](root,selection)
            (folder/'claude-placeholder-id.json').write_text(json.dumps({'version':1,'id':'f'*32}))
            ready=folder/'claude-verified.json'
            ready.write_text(json.dumps({'verified':True,'host':'api.anthropic.com','authMethod':'api_key','placeholderId':'f'*32}))
            with self.assertRaises(ValueError):RUNNER['require_claude_ready'](root,selection)
            ready.write_text(json.dumps({'verified':True,'host':'api.anthropic.com','authMethod':'oauth_token','placeholderId':'f'*32}))
            self.assertEqual(RUNNER['require_claude_ready'](root,selection),'f'*32)

    def test_native_config_fields_validated_without_credentials(self):
        with self.scratch() as temporary:
            root=Path(temporary);path=root/'defaults.json';path.write_text(json.dumps(DEFAULTS))
            self.assertEqual(RUNNER['load_defaults'](root),DEFAULTS)
            path.write_text(json.dumps({**DEFAULTS,'claude_effort':[]}))
            with self.assertRaises(ValueError):RUNNER['load_defaults'](root)


if __name__=='__main__':unittest.main()

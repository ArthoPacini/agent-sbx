"""Auth UI metadata tests. Do not read real secret values or run setup commands."""
import json
from pathlib import Path
import runpy
import subprocess
import sys
import unittest

ROOT=Path(__file__).resolve().parent.parent
AUTH=runpy.run_path(str(ROOT/'lib/pisb_auth.py'))


class AuthTests(unittest.TestCase):
    def test_status_is_name_based_and_does_not_require_secret_values(self):
        import tempfile
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary);auth=root/'.run/auth';auth.mkdir(parents=True)
            missing=AUTH['providers'](root,available=[])
            self.assertEqual({row['id'] for row in missing},{'commandcode','openrouter','github','deepseek','codex','claude'})
            self.assertTrue(all(row['status']=='missing' for row in missing))
            (auth/'codex-placeholder-id.json').write_text(json.dumps({'version':1,'id':'a'*32}))
            (auth/'claude-placeholder-id.json').write_text(json.dumps({'version':1,'id':'b'*32}))
            custom={'COMMAND_CODE_API_KEY':'sbx-cs-CC123','DEEPSEEK_API_KEY':'sbx-cs-DS456'}
            known={'openrouter','github',*custom.values(),*AUTH['CODEX']['placeholders']('a'*32).values(),
                   'sk-ant-oat01-pisb-'+'b'*32}
            configured=AUTH['providers'](root,data={'services':known,'custom':custom})
            self.assertTrue(all(row['status']=='configured' for row in configured))

    def test_setup_commands_never_put_a_secret_in_arguments(self):
        for row in AUTH['providers'](ROOT,available=[]):
            rendered=' '.join(row['setup'])
            self.assertNotIn('--value',rendered)
            self.assertNotIn('--token',rendered)
            self.assertNotIn('--value-stdin',rendered)
            self.assertNotIn('sk-ant-',rendered)
            self.assertNotIn('COMMAND_CODE_API_KEY=',rendered)
            self.assertNotIn('DEEPSEEK_API_KEY=',rendered)

    def test_commandcode_reuses_existing_placeholder_to_update_in_place(self):
        data={'services':set(),'custom':{'COMMAND_CODE_API_KEY':'sbx-cs-EXISTING123'}}
        command=AUTH['commandcode_command'](data)
        self.assertEqual(command[-2:],['--placeholder','sbx-cs-EXISTING123'])
        fresh=AUTH['commandcode_command']({'services':set(),'custom':{}})
        self.assertNotIn('--placeholder',fresh)
        for bad in ('', 'not-a-placeholder', 'sbx-cs-', '--host other.example.com'):
            self.assertIsNone(AUTH['commandcode_placeholder']({'services':set(),'custom':{'COMMAND_CODE_API_KEY':bad}}))

    def test_status_prefers_live_placeholder_over_stale_registry(self):
        data={'services':{'openrouter'},'custom':{'COMMAND_CODE_API_KEY':'sbx-cs-LIVE456'}}
        rows=AUTH['providers'](ROOT,data=data)
        commandcode=next(r for r in rows if r['id']=='commandcode')
        self.assertEqual(commandcode['status'],'configured')
        self.assertIn('sbx-cs-LIVE456',commandcode['setup'])
        # Live name wins, so a stale saved name cannot cause a false "missing".
        self.assertNotIn('sbx-cs-STALE',commandcode['setup'])

    def test_deepseek_reuses_existing_placeholder_to_update_in_place(self):
        data={'services':set(),'custom':{'DEEPSEEK_API_KEY':'sbx-cs-DEEP123'}}
        command=AUTH['deepseek_command'](data)
        self.assertEqual(command,['sbx','secret','set-custom','--host','api.deepseek.com',
                                  '--env','DEEPSEEK_API_KEY','--placeholder','sbx-cs-DEEP123'])
        fresh=AUTH['deepseek_command']({'services':set(),'custom':{}})
        self.assertEqual(fresh,['sbx','secret','set-custom','--host','api.deepseek.com',
                                '--env','DEEPSEEK_API_KEY'])
        self.assertIsNone(AUTH['deepseek_placeholder']({'services':set(),'custom':{'DEEPSEEK_API_KEY':'bad'}}))

    def test_registry_sync_writes_only_public_names(self):
        import tempfile
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary);(root/'.run/auth').mkdir(parents=True)
            data={'services':set(),'custom':{'COMMAND_CODE_API_KEY':'sbx-cs-LIVE456',
                                             'DEEPSEEK_API_KEY':'sbx-cs-DEEP789'}}
            self.assertTrue(AUTH['sync_registry'](root,data))
            saved=json.loads((root/'.run/auth/custom-placeholders.json').read_text())
            self.assertEqual(set(saved['commandcode']),{'host','env','placeholderName'})
            self.assertEqual(saved['commandcode']['placeholderName'],'sbx-cs-LIVE456')
            self.assertEqual(saved['deepseek']['placeholderName'],'sbx-cs-DEEP789')
            self.assertEqual(saved['deepseek']['host'],'api.deepseek.com')
            self.assertFalse(AUTH['sync_registry'](root,data))

    def test_auth_status_cli_is_safe_and_readable(self):
        result=subprocess.run([sys.executable,str(ROOT/'bin/pisb-auth'),'status'],capture_output=True,text=True,timeout=20)
        self.assertEqual(result.returncode,0)
        for label in ('CommandCode GOAT','OpenRouter','GitHub read-only token','DeepSeek API','OpenAI Codex legacy','Claude subscription'):
            self.assertIn(label,result.stdout)
        self.assertNotIn('sk-ant-oat01',result.stdout)
        self.assertNotIn('--value',result.stdout)


if __name__=='__main__':unittest.main()

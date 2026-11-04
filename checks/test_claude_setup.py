"""Public code/metadata only. NEVER execute real Claude authentication in tests."""
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parent.parent
SETUP=runpy.run_path(str(ROOT/'bin/pisb-claude-setup'))


class ClaudeSetupTests(unittest.TestCase):
    def scratch(self):
        folder=ROOT/'.run/checks';folder.mkdir(parents=True,exist_ok=True)
        return tempfile.TemporaryDirectory(dir=folder)

    def test_lock_pins_both_official_platform_artifacts_and_parent(self):
        lock=json.loads((ROOT/'flavors/base/claude-lock.json').read_text())
        self.assertEqual(lock['version'],'2.1.317')
        self.assertTrue(lock['baseImageId'].startswith('sha256:dc875cb6563c'))
        for name in ('claude-code-linux-arm64','claude-code-darwin-arm64'):
            artifact=lock['artifacts'][name]
            self.assertTrue(artifact['url'].startswith('https://registry.npmjs.org/@anthropic-ai/'))
            self.assertTrue(artifact['integrity'].startswith('sha512-'))
            self.assertEqual(len(artifact['binarySha256']),64)
        dockerfile=(ROOT/'flavors/base/Dockerfile').read_text()
        self.assertNotIn('RUN ',dockerfile)
        self.assertNotIn('CLAUDE_CODE_OAUTH_TOKEN',dockerfile)

    def test_private_binary_hash_verified_without_execution(self):
        self.assertEqual(SETUP['checked_binary'](),SETUP['BINARY'])
        with self.scratch() as temporary:
            fake=Path(temporary)/'PUBLIC_FAKE_BINARY';fake.write_bytes(b'not-the-artifact')
            with self.assertRaises(ValueError):SETUP['checked_binary'](fake)

    def test_isolated_env_cannot_inherit_host_auth_or_old_configs(self):
        directory=Path('/tmp/PUBLIC_FAKE_CLAUDE_SETUP')
        env=SETUP['isolated_env'](directory)
        self.assertEqual(env['HOME'],str(directory))
        self.assertEqual(env['CLAUDE_CONFIG_DIR'],str(directory/'.claude'))
        self.assertEqual(env['DISABLE_UPDATES'],'1')
        for name in ('ANTHROPIC_API_KEY','ANTHROPIC_AUTH_TOKEN','CLAUDE_CODE_OAUTH_TOKEN',
                     'NODE_OPTIONS','NODE_PATH','BASH_ENV','CLAUDE_CODE_USE_BEDROCK'):
            self.assertNotIn(name,env)
        self.assertNotIn(str(Path.home()),' '.join(env.values()))

    def test_storage_uses_hidden_prompt_not_inline_value(self):
        command=SETUP['storage_command']('d'*32)
        self.assertEqual(command[:3],['sbx','secret','set-custom'])
        self.assertEqual(command[command.index('--host')+1],'api.anthropic.com')
        self.assertEqual(command[command.index('--env')+1],'CLAUDE_CODE_OAUTH_TOKEN')
        self.assertEqual(command[command.index('--placeholder')+1],'sk-ant-oat01-pisb-'+'d'*32)
        for flag in ('--value','--token','--show-error','--no-verify','--command'):
            self.assertNotIn(flag,command)

    def test_public_seed_refuses_credential_fields_and_symlinks(self):
        with self.scratch() as temporary:
            path=Path(temporary)/'id.json'
            path.write_text(json.dumps({'version':1,'id':'e'*32}))
            self.assertEqual(SETUP['read_identifier'](path),'e'*32)
            link=Path(temporary)/'link';link.symlink_to(path)
            with self.assertRaises(ValueError):SETUP['read_identifier'](link)
            path.write_text(json.dumps({'version':1,'id':'e'*32,'token':'FAKE_NOT_ALLOWED'}))
            with self.assertRaises(ValueError):SETUP['read_identifier'](path)

    def test_describe_does_not_authenticate_or_store_a_secret(self):
        result=subprocess.run([sys.executable,str(ROOT/'bin/pisb-claude-setup'),'--describe'],
                              capture_output=True,text=True,timeout=15)
        self.assertEqual(result.returncode,0)
        data=json.loads(result.stdout)
        self.assertFalse(data['tokenGenerated']);self.assertFalse(data['secretStored'])
        self.assertFalse(data['globalInstall']);self.assertTrue(data['hashVerified'])


if __name__=='__main__':unittest.main()

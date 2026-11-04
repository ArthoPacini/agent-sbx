"""Host broker tests use ONLY isolated FAKE credentials; never the real store."""
import json
from pathlib import Path
import runpy
import subprocess
import tempfile
import time
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parent.parent
BROKER=runpy.run_path(str(ROOT/'bin/pisb-register-chatgpt'))
FAKE='PISB_FAKE_OAUTH_BEARER_FOR_UNIT_TEST_ONLY'


class BrokerTests(unittest.TestCase):
    def test_registration_stores_literal_resolver_not_project_helper(self):
        command=BROKER['registration_command']()
        self.assertEqual(command[:3],['sbx','secret','set-custom'])
        self.assertIn('api.openai.com',command)
        self.assertIn('OPENAI_API_KEY',command)
        self.assertNotIn('--token',command)
        self.assertNotIn('--value',command)
        resolver=command[command.index('--command')+1]
        self.assertNotIn(str(ROOT),resolver)
        self.assertIn('modelsPath: null',resolver)
        self.assertIn('refreshOnCreate: false',resolver)
        self.assertNotIn('ResourceLoader',resolver)
        self.assertIn('/opt/homebrew/bin/node',resolver)

    def fake_case(self, credential, models_config=False):
        scratch=ROOT/'.run/checks';scratch.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=scratch) as temporary:
            directory=Path(temporary)
            (directory/'auth.json').write_text(json.dumps({'openai':credential}))
            flag=directory/'MODEL_HELPER_SHOULD_NOT_RUN'
            if models_config:
                (directory/'models.json').write_text(json.dumps({'providers':{'openai':{
                    'apiKey':f'!touch {flag}; printf NOT_THE_OAUTH_MARKER'}}}))
            command=BROKER['resolver_command'](directory)
            result=subprocess.run(['/bin/sh','-c',command],capture_output=True,text=True,timeout=25)
            return result,flag.exists()

    def test_unreviewed_sdk_version_is_rejected_before_resolution(self):
        scratch=ROOT/'.run/checks';scratch.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=scratch) as temporary:
            fake=Path(temporary)
            (fake/'package.json').write_text(json.dumps({'version':'999.0.0'}))
            function=BROKER['resolver_command']
            with patch.dict(function.__globals__, {'SDK_ROOT':fake}):
                with self.assertRaisesRegex(ValueError,'reviewed version'):
                    function(fake/'auth')

    def test_fake_oauth_resolves_without_loading_model_commands(self):
        credential={'type':'oauth','access':FAKE,'refresh':'FAKE_REFRESH_NOT_REAL',
                    'expires':int(time.time()*1000)+86400000,'clientId':'fake-client',
                    'scopes':['chatgpt.tokens.use.direct']}
        result,flag=self.fake_case(credential,models_config=True)
        self.assertEqual(result.returncode,0,'Isolated fake resolver failed; no real store was used')
        self.assertEqual(result.stdout,FAKE+'\n')
        self.assertFalse(flag,'User model credential command was executed')
        self.assertNotIn(FAKE,result.stderr)

    def test_api_key_mode_is_rejected_without_echoing_value(self):
        result,_=self.fake_case({'type':'api_key','key':'FAKE_API_KEY_NOT_REAL'})
        self.assertEqual(result.returncode,1)
        self.assertEqual(result.stdout,'')
        self.assertNotIn('FAKE_API_KEY_NOT_REAL',result.stderr)

    def test_placeholder_cannot_be_mistaken_for_host_oauth_token(self):
        credential={'type':'oauth','access':'sbx-cs-fake-placeholder','refresh':'FAKE',
                    'expires':int(time.time()*1000)+86400000,'clientId':'fake-client',
                    'scopes':['chatgpt.tokens.use.direct']}
        result,_=self.fake_case(credential)
        self.assertEqual(result.returncode,1)
        self.assertEqual(result.stdout,'')
        self.assertNotIn('sbx-cs-fake-placeholder',result.stderr)


if __name__=='__main__':unittest.main()

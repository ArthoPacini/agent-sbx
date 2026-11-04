"""Legacy bridge tests: FAKE stores only; never real host credentials or sbx set."""
import base64
import json
from pathlib import Path
import runpy
import subprocess
import tempfile
import time
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
BROKER = runpy.run_path(str(ROOT/'bin/pisb-register-codex'))
IDENTIFIER = 'a'*32
FAKE_ACCOUNT = 'FAKE_HOST_ACCOUNT_FOR_UNIT_TEST_ONLY'


def fake_host_token():
    def encode(value):
        return base64.urlsafe_b64encode(json.dumps(value).encode()).decode().rstrip('=')
    return encode({'alg':'FAKE'})+'.'+encode({'https://api.openai.com/auth':{
        'chatgpt_account_id':FAKE_ACCOUNT}})+'.FAKE_SIGNATURE_NOT_A_REAL_TOKEN'


def fake_record(access=None):
    return {'type':'oauth','access':access or fake_host_token(),'refresh':'FAKE_REFRESH_NOT_REAL',
            'expires':int(time.time()*1000)+86400000,'accountId':FAKE_ACCOUNT}


class CodexBrokerTests(unittest.TestCase):
    def fake_case(self, kind, records):
        scratch=ROOT/'.run/checks';scratch.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=scratch) as temporary:
            directory=Path(temporary)
            (directory/'auth.json').write_text(json.dumps(records))
            flag=directory/'MODEL_HELPER_MUST_NOT_RUN'
            (directory/'models.json').write_text(json.dumps({'providers':{'openai-codex':{
                'apiKey':f'!touch {flag}; printf NOT_OAUTH'}}}))
            command=BROKER['resolver_command'](kind,directory)
            result=subprocess.run(['/bin/sh','-c',command],cwd='/tmp',capture_output=True,text=True,timeout=25)
            self.assertFalse(flag.exists())
            return result

    def test_mask_is_fabricated_and_decodable_without_real_metadata(self):
        masked=BROKER['placeholders'](IDENTIFIER)
        payload=json.loads(base64.b64decode(masked['bearer'].split('.')[1]+'==='))
        self.assertTrue(payload['pisb_placeholder'])
        self.assertEqual(payload['https://api.openai.com/auth']['chatgpt_account_id'],masked['account'])
        self.assertTrue(masked['bearer'].endswith('.PISB_NOT_A_VALID_SIGNATURE'))
        self.assertNotIn(masked['account'],masked['bearer'])
        self.assertNotIn(FAKE_ACCOUNT,masked['bearer'])

    def test_fake_legacy_bearer_source(self):
        result=self.fake_case('bearer',{'openai-codex':fake_record()})
        self.assertEqual(result.returncode,0,'Fake legacy source failed; real store was not used')
        self.assertEqual(result.stdout,fake_host_token()+'\n')
        self.assertNotIn(FAKE_ACCOUNT,result.stderr)

    def test_fake_account_source(self):
        result=self.fake_case('account',{'openai-codex':fake_record()})
        self.assertEqual(result.returncode,0,'Fake account source failed; real store was not used')
        self.assertEqual(result.stdout,FAKE_ACCOUNT+'\n')
        self.assertNotIn(fake_host_token(),result.stdout+result.stderr)

    def test_api_key_or_modern_grant_cannot_replace_legacy_oauth(self):
        for records in ({'openai-codex':{'type':'api_key','key':'FAKE_KEY_NOT_REAL'}},
                        {'openai':fake_record()}):
            with self.subTest(kind=list(records)):
                result=self.fake_case('bearer',records)
                self.assertEqual(result.returncode,1)
                self.assertEqual(result.stdout,'')
                self.assertNotIn('FAKE_KEY_NOT_REAL',result.stderr)

    def test_guest_mask_cannot_be_used_as_host_credential(self):
        result=self.fake_case('bearer',{'openai-codex':fake_record(BROKER['placeholders'](IDENTIFIER)['bearer'])})
        self.assertEqual(result.returncode,1)
        self.assertEqual(result.stdout,'')

    def test_two_immutable_exact_host_sources_no_project_dependency(self):
        commands=BROKER['registration_commands'](IDENTIFIER)
        self.assertEqual(len(commands),2)
        for command in commands:
            self.assertEqual(command[:3],['sbx','secret','set-custom'])
            self.assertEqual(command[command.index('--host')+1],'chatgpt.com')
            self.assertNotIn('--value',command)
            self.assertNotIn('--token',command)
            self.assertNotIn('--show-error',command)
            self.assertNotIn('--no-verify',command)
            source=command[command.index('--command')+1]
            self.assertNotIn(str(ROOT),source)
            self.assertIn('modelsPath: null',source)
            self.assertIn('minOAuthValidityMs: 600000',source)
        self.assertNotEqual(commands[0][commands[0].index('--placeholder')+1],
                            commands[1][commands[1].index('--placeholder')+1])

    def test_version_and_seed_validation_fail_closed(self):
        scratch=ROOT/'.run/checks';scratch.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=scratch) as temporary:
            directory=Path(temporary)
            (directory/'package.json').write_text(json.dumps({'version':'999.0.0'}))
            function=BROKER['resolver_command']
            with patch.dict(function.__globals__,{'SDK_ROOT':directory}):
                with self.assertRaisesRegex(ValueError,'SDK changed'):function('bearer',directory)
            seed=directory/'seed.json'
            seed.write_text(json.dumps({'version':1,'id':IDENTIFIER,'token':'FAKE_NOT_ALLOWED'}))
            with self.assertRaises(ValueError):BROKER['read_identifier'](seed)
            with self.assertRaises(ValueError):BROKER['placeholders']('not-an-id')


if __name__=='__main__':unittest.main()

"""Guest facade tests invoke pure function with ONLY a temporary FAKE directory."""
import json
from pathlib import Path
import runpy
import subprocess
import tempfile
import unittest

ROOT=Path(__file__).resolve().parent.parent
BROKER=runpy.run_path(str(ROOT/'bin/pisb-register-codex'))
IDENTIFIER='b'*32
PAIR=BROKER['placeholders'](IDENTIFIER)


class GuestBootstrapTests(unittest.TestCase):
    def invoke(self,directory,env,required):
        program=f'''import {{bootstrap}} from {json.dumps((ROOT/'guest/codex-bootstrap.mjs').as_uri())};
try {{const result=bootstrap({json.dumps(env)},{json.dumps(str(directory))},{str(required).lower()});
console.log(JSON.stringify({{ok:true,result}}));}} catch {{console.log(JSON.stringify({{ok:false}}));}}'''
        result=subprocess.run(['/opt/homebrew/bin/node','--input-type=module','--eval',program],capture_output=True,text=True,timeout=10)
        self.assertEqual(result.returncode,0)
        return json.loads(result.stdout)

    def scratch(self):
        folder=ROOT/'.run/checks';folder.mkdir(parents=True,exist_ok=True)
        return tempfile.TemporaryDirectory(dir=folder)

    def env(self):return {'PISB_CODEX_BEARER':PAIR['bearer'],'PISB_CODEX_ACCOUNT':PAIR['account'],
                          'PISB_EXPECTED_CODEX_ID':IDENTIFIER}

    def test_optional_absence_does_not_affect_other_providers(self):
        with self.scratch() as temp:
            directory=Path(temp)/'FAKE_AGENT'
            self.assertEqual(self.invoke(directory,{},False),{'ok':True,'result':False})
            self.assertFalse(directory.exists())

    def test_required_pair_missing_fails_before_writing(self):
        with self.scratch() as temp:
            directory=Path(temp)/'FAKE_AGENT'
            self.assertFalse(self.invoke(directory,{'PISB_CODEX_ACCOUNT':PAIR['account']},True)['ok'])
            self.assertFalse(directory.exists())

    def test_unexpected_value_never_written_or_echoed(self):
        with self.scratch() as temp:
            directory=Path(temp)/'FAKE_AGENT'
            self.assertFalse(self.invoke(directory,{**self.env(),'PISB_CODEX_BEARER':'FAKE_WRONG_VALUE'},True)['ok'])
            self.assertFalse(directory.exists())

    def test_only_synthetic_oauth_written_and_existing_stub_preserved(self):
        with self.scratch() as temp:
            directory=Path(temp)
            previous={'openrouter':{'type':'api_key','key':'FAKE_PUBLIC_STUB_NOT_REAL'}}
            auth=directory/'auth.json';auth.write_text(json.dumps(previous))
            self.assertTrue(self.invoke(directory,self.env(),True)['ok'])
            data=json.loads(auth.read_text())
            self.assertEqual(data['openrouter'],previous['openrouter'])
            record=data['openai-codex']
            self.assertEqual(record,{'type':'oauth','access':PAIR['bearer'],'accountId':PAIR['account'],
              'refresh':'PISB_HOST_MANAGED_NO_GUEST_REFRESH','expires':4102444800000})
            self.assertEqual(auth.stat().st_mode&0o777,0o600)
            before=auth.read_bytes()
            self.assertFalse(self.invoke(directory,{**self.env(),'PISB_EXPECTED_CODEX_ID':'c'*32},True)['ok'])
            self.assertEqual(auth.read_bytes(),before)

    def test_symlink_not_followed(self):
        with self.scratch() as temp:
            directory=Path(temp);target=directory/'EMPTY_FAKE_TARGET';target.touch()
            (directory/'auth.json').symlink_to(target)
            self.assertFalse(self.invoke(directory,self.env(),True)['ok'])
            self.assertEqual(target.read_bytes(),b'')


if __name__=='__main__':unittest.main()

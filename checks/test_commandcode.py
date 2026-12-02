"""Review/package/kit checks only; no real credentials, network or model calls."""

import hashlib
import json
from pathlib import Path
import runpy
import tarfile
import unittest


ROOT = Path(__file__).resolve().parent.parent
FLAVOR = ROOT / 'flavors/pi-commandcode'
ARTIFACT = FLAVOR / 'vendor/pi-commandcode-provider-0.7.3.tgz'
SHA512 = 'dceeeb916c132179c888f28bc8ebb6214f6aecf4769abfcb550a8b7cdc2d37dc7daa71be4af37df2ed7b3f330c53ffb14fc4eaa0617f907cfc55acbcd12156cd'
RENDERER = runpy.run_path(str(ROOT / 'bin/pisb-prepare-kit'))
RUNNER = runpy.run_path(str(ROOT / 'bin/pisb-run'))


class CommandCodeTests(unittest.TestCase):
    def test_published_artifact_integrity_and_build_pin(self):
        self.assertEqual(hashlib.sha512(ARTIFACT.read_bytes()).hexdigest(), SHA512)
        self.assertIn(SHA512, (FLAVOR / 'Dockerfile').read_text())

    def test_package_is_exact_version_without_duplicate_runtime_dependencies(self):
        with tarfile.open(ARTIFACT, 'r:gz') as archive:
            metadata = json.load(archive.extractfile('package/package.json'))
            self.assertEqual(metadata['name'], 'pi-commandcode-provider')
            self.assertEqual(metadata['version'], '0.7.3')
            self.assertFalse(metadata.get('dependencies'))
            self.assertEqual(metadata['pi']['extensions'], ['./index.ts'])
            self.assertIsNotNone(archive.getmember('package/LICENSE'))
            index = archive.extractfile('package/index.ts').read()
            self.assertEqual(hashlib.sha256(index).hexdigest(),
                             'a6031864e1d0693575b1526b3bda75d0e1972edc3da2ab6479525bdddddf210b')

    def test_artifact_has_no_path_escapes_or_links(self):
        with tarfile.open(ARTIFACT, 'r:gz') as archive:
            for member in archive.getmembers():
                self.assertTrue(member.name.startswith('package/'))
                self.assertNotIn('..', Path(member.name).parts)
                self.assertFalse(Path(member.name).is_absolute())
                self.assertFalse(member.issym() or member.islnk())

    def test_kit_declares_commandcode_as_default_guest_package(self):
        spec = RENDERER['render_spec'](ROOT, 'pi-commandcode')
        entrypoint=spec['sandbox']['entrypoint']
        self.assertEqual(entrypoint[:2],['bash','-c'])
        self.assertIn('codex-bootstrap.mjs',entrypoint[2])
        self.assertTrue(entrypoint[2].endswith('fi; exec pi \"$@\"'))
        self.assertIn('COMMAND_CODE_API_KEY',entrypoint[2])
        self.assertIn('DEEPSEEK_API_KEY',entrypoint[2])
        self.assertNotIn('--extension',entrypoint[2])
        self.assertNotIn('PISB_',entrypoint[2])
        # Guard must be syntactically valid shell and must exec pi in both cases.
        import subprocess as sp
        for value in ('', 'PUBLIC_SYNTHETIC_ONLY'):
            script=entrypoint[2].replace('codex-bootstrap.mjs','true').replace('exec pi \"$@\"','echo EXEC_PI')
            result=sp.run(['bash','-c',script],capture_output=True,text=True,env={**__import__('os').environ,
                           'COMMAND_CODE_API_KEY':value,'DEEPSEEK_API_KEY':value})
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertIn('EXEC_PI',result.stdout)
            self.assertEqual('missing' in result.stderr, not value)
        self.assertNotIn('--api-key',entrypoint[2])
        self.assertEqual(spec['sandbox']['image'], 'docker.io/local/agent-sbx-base:tools-v6')
        self.assertNotIn('resources', spec['sandbox'])
        self.assertNotIn('environment', spec)
        self.assertNotIn('volumes', spec)
        files=spec['setup']['files']
        settings=json.loads(next(f['content'] for f in files if f['path'].endswith('/settings.json')))
        self.assertEqual(settings, {'transport':'sse','packages':['/opt/pi-commandcode']})
        for tier in ('raw','base','full'):
            for interface in ('terminal','paseo'):
                other=RENDERER['render_spec'](ROOT,'pi-commandcode',tier,interface=interface)
                declared=json.loads(next(f['content'] for f in other['setup']['files'] if f['path'].endswith('/settings.json')))
                self.assertEqual(declared['packages'], ['/opt/pi-commandcode'])
        executable_files=[f for f in files if '/pisb/reference/' not in f['path']]
        self.assertEqual({f['path'] for f in executable_files},{'/home/agent/.pi/agent/settings.json',
            '/home/agent/.local/share/pisb/codex-bootstrap.mjs',
            '/home/agent/.local/share/pisb/pi-self-update.sh'})
        self.assertFalse(any('/pisb/reference/' in f['path'] for f in files))
        self.assertTrue(all(f['mode']=='0600' for f in files if not f['path'].endswith('pi-self-update.sh')))
        self.assertEqual(next(f['mode'] for f in files if f['path'].endswith('pi-self-update.sh')), '0755')
        self.assertFalse(any(f['path'].endswith('/auth.json') for f in files))
        self.assertEqual([c['service'] for c in spec['credentials']], ['openrouter'])
        self.assertFalse(spec['credentials'][0]['required'])
        self.assertIn('api.commandcode.ai:443', spec['permissions']['network']['allow'])
        self.assertIn('api.deepseek.com:443', spec['permissions']['network']['allow'])
        self.assertFalse(any('*' in host for host in spec['permissions']['network']['allow']))

    def test_context_is_environment_only_and_shared_with_claude(self):
        pi = RENDERER['render_spec'](ROOT, 'pi-commandcode')['agentInstructions']['content']
        claude = RENDERER['render_spec'](ROOT, 'claude')['agentInstructions']['content']
        self.assertEqual(pi, claude)
        self.assertIn('# Sandbox', pi)
        self.assertIn('# Tools', pi)
        self.assertIn('# More tools', pi)
        for forbidden in ('pi-commandcode', 'GOAT', 'CommandCode', 'Claude Code'):
            self.assertNotIn(forbidden, pi)

    def test_new_flavour_keeps_defaults_and_disposable_resource_contract(self):
        defaults = RUNNER['load_defaults'](ROOT)
        before = dict(defaults)
        command = RUNNER['build_command'](ROOT, 'pi-commandcode', [], defaults)
        self.assertIn(str(ROOT / '.run/kits/pi-commandcode'), command)
        self.assertEqual(command[command.index('--pull') + 1], 'never')
        self.assertIn('--rm', command)
        self.assertEqual(command[command.index('--cpus') + 1], str(defaults['cpus']))
        self.assertEqual(command[command.index('--model') + 1], defaults['commandcode_model'])
        self.assertEqual(defaults, before)
        self.assertTrue(defaults['commandcode_model'].startswith('commandcode/'))


if __name__ == '__main__':
    unittest.main()

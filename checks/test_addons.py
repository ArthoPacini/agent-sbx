"""Pi add-on persistence and host clipboard helper tests; no sbx/npm/network."""
import json
from pathlib import Path
import runpy
import tempfile
from types import SimpleNamespace
import unittest

ROOT = Path(__file__).resolve().parent.parent
ADDONS = runpy.run_path(str(ROOT / 'lib/pisb_addons.py'))
CLIPBOARD = runpy.run_path(str(ROOT / 'lib/pisb_clipboard.py'))
RENDERER = runpy.run_path(str(ROOT / 'bin/pisb-prepare-kit'))


class AddonTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(dir=ROOT / '.run/checks' if (ROOT / '.run/checks').is_dir() else None)
        self.root = Path(self.temporary.name)
        (self.root / 'layers').mkdir()
        (self.root / 'layers/tiers.json').write_text((ROOT / 'layers/tiers.json').read_text())

    def tearDown(self):
        self.temporary.cleanup()

    def test_short_names_become_npm_and_sources_are_validated(self):
        self.assertEqual(ADDONS['normalize']('pi-knowledge'), 'npm:pi-knowledge')
        self.assertEqual(ADDONS['normalize']('@scope/pi-tools@1.2.3'), 'npm:@scope/pi-tools@1.2.3')
        self.assertEqual(ADDONS['normalize']('git:github.com/user/repo@v1'), 'git:github.com/user/repo@v1')
        self.assertEqual(ADDONS['normalize']('https://example.com/pi.tgz'), 'https://example.com/pi.tgz')
        for bad in ('', 'bad name', './local', '/opt/pi', '~/.pi/x', 'npm:', 'git:'):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    ADDONS['normalize'](bad)

    def test_saved_rows_are_toggled_enabled_and_removed(self):
        self.assertEqual(ADDONS['load'](self.root), [])
        self.assertEqual(ADDONS['add'](self.root, 'pi-knowledge'), 'npm:pi-knowledge')
        self.assertEqual(ADDONS['add'](self.root, 'pi-knowledge'), 'npm:pi-knowledge')
        self.assertEqual(ADDONS['load'](self.root), [{'spec': 'npm:pi-knowledge', 'enabled': True}])
        self.assertFalse(ADDONS['toggle'](self.root, 'npm:pi-knowledge'))
        self.assertEqual(ADDONS['enabled'](self.root), ())
        self.assertTrue(ADDONS['toggle'](self.root, 'npm:pi-knowledge'))
        self.assertEqual(ADDONS['enabled'](self.root), ('npm:pi-knowledge',))
        ADDONS['remove'](self.root, 'npm:pi-knowledge')
        self.assertEqual(ADDONS['load'](self.root), [])
        with self.assertRaises(ValueError):
            ADDONS['remove'](self.root, 'npm:pi-knowledge')

    def test_invalid_or_symlinked_store_is_rejected(self):
        file = ADDONS['path'](self.root)
        file.write_text('{"version":1,"packages":[{"spec":"bad name","enabled":true}]}')
        with self.assertRaises(ValueError):
            ADDONS['load'](self.root)
        file.unlink()
        file.symlink_to(ROOT / 'defaults.json')
        with self.assertRaises(ValueError):
            ADDONS['load'](self.root)

    def test_renderer_installs_selected_packages_only_for_pi(self):
        spec = RENDERER['render_spec'](ROOT, 'pi-commandcode', 'base', addons=('npm:pi-knowledge',))
        settings = next(row for row in spec['setup']['files'] if row['path'] == '/home/agent/.pi/agent/settings.json')
        self.assertEqual(json.loads(settings['content'])['packages'], ['/opt/pi-commandcode', 'npm:pi-knowledge'])
        short = RENDERER['render_spec'](ROOT, 'pi-commandcode', 'base', addons=('pi-knowledge',))
        short_settings = next(row for row in short['setup']['files'] if row['path'] == '/home/agent/.pi/agent/settings.json')
        self.assertEqual(json.loads(short_settings['content'])['packages'], ['/opt/pi-commandcode', 'npm:pi-knowledge'])
        with self.assertRaises(ValueError):
            RENDERER['render_spec'](ROOT, 'claude', 'base', addons=('npm:pi-knowledge',))
        with self.assertRaises(ValueError):
            RENDERER['render_spec'](ROOT, 'pi-commandcode', 'base', addons=('./local-package',))


class FakeRunner:
    def __init__(self, value, set_returncode=0, get_returncode=0):
        self.value = value
        self.set_returncode = set_returncode
        self.get_returncode = get_returncode
        self.commands = []

    def __call__(self, command, **options):
        self.commands.append(command)
        if 'get' in command:
            return SimpleNamespace(returncode=self.get_returncode,
                                   stdout=json.dumps({'value': self.value}) if self.get_returncode == 0 else '')
        return SimpleNamespace(returncode=self.set_returncode, stdout='')


class ClipboardTests(unittest.TestCase):
    def test_enabled_copy_is_not_changed(self):
        runner = FakeRunner(True)
        self.assertTrue(CLIPBOARD['ensure'](runner=runner, out=lambda text: None))
        self.assertEqual(len(runner.commands), 1)

    def test_disabled_copy_is_enabled_once(self):
        runner = FakeRunner(False)
        messages = []
        self.assertTrue(CLIPBOARD['ensure'](runner=runner, out=messages.append))
        self.assertEqual(runner.commands[-1], ['sbx', '--no-input', 'settings', 'set', 'clipboard.textCopy', 'true'])
        self.assertIn('enabled sbx clipboard text copy', messages[0])

    def test_failed_or_unknown_setting_prints_actionable_help(self):
        runner = FakeRunner(False, set_returncode=1)
        messages = []
        self.assertFalse(CLIPBOARD['ensure'](runner=runner, out=messages.append))
        self.assertIn('sbx settings set clipboard.textCopy true', messages[0])
        runner = FakeRunner(False, get_returncode=1)
        self.assertFalse(CLIPBOARD['ensure'](runner=runner, out=lambda text: None))
        self.assertEqual(len(runner.commands), 1)
        self.assertIsNone(CLIPBOARD['status'](runner=runner))


if __name__ == '__main__':
    unittest.main()

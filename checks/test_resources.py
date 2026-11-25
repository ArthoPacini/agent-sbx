"""Pre-defined pisbl sandbox resource profiles; no sbx/Docker/network."""
from pathlib import Path
import runpy
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent.parent
RESOURCES = runpy.run_path(str(ROOT / 'lib/pisb_resources.py'))
LAUNCHER = runpy.run_path(str(ROOT / 'bin/pisbl'))


class ResourceTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(dir=ROOT / '.run/checks' if (ROOT / '.run/checks').is_dir() else None)
        self.root = Path(self.temporary.name)

    def tearDown(self):
        self.temporary.cleanup()

    def test_shipped_profiles_include_10_cpu_24_gb_default(self):
        self.assertEqual(RESOURCES['DEFAULT'], 'standard')
        profiles = {row['id']: row for row in RESOURCES['PROFILES']}
        self.assertEqual((profiles['standard']['cpus'], profiles['standard']['memory']), (10, '24g'))
        self.assertEqual(set(profiles), {'compact', 'balanced', 'standard', 'large'})
        for row in profiles.values():
            RESOURCES['validate'](row)
            self.assertEqual(RESOURCES['args'](row)[:1], ['--cpus'])

    def test_missing_file_uses_standard_and_selection_persists(self):
        self.assertEqual(RESOURCES['load'](self.root)['id'], 'standard')
        RESOURCES['save'](self.root, 'compact')
        self.assertEqual(RESOURCES['load'](self.root)['id'], 'compact')
        self.assertEqual(RESOURCES['args'](RESOURCES['load'](self.root)), ['--cpus', '4', '--memory', '8g'])
        self.assertIn('default', RESOURCES['label'](RESOURCES['by_id']('standard')))

    def test_invalid_or_symlinked_file_is_rejected(self):
        file = RESOURCES['path'](self.root)
        file.write_text('{"version":1,"profile":"unknown"}')
        with self.assertRaises(ValueError):
            RESOURCES['load'](self.root)
        file.unlink(); file.symlink_to(ROOT / 'defaults.json')
        with self.assertRaises(ValueError):
            RESOURCES['load'](self.root)
        with self.assertRaises(ValueError):
            RESOURCES['save'](self.root, 'unknown')

    def test_launcher_adds_explicit_cpu_and_memory_overrides(self):
        workspace = ROOT / 'checks/base-audit-project'
        command = LAUNCHER['launch_command'](ROOT, workspace, 'base', 'pi', cpus=4, memory='8g')
        self.assertEqual(command[command.index('--cpus')+1], '4')
        self.assertEqual(command[command.index('--memory')+1], '8g')
        with self.assertRaises(ValueError):
            LAUNCHER['launch_command'](ROOT, workspace, 'base', 'pi', cpus=4)


if __name__ == '__main__':
    unittest.main()

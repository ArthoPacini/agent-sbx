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

    def test_profiles_above_host_cpus_are_reduced_not_rejected(self):
        scope = RESOURCES['limit_cpus'].__globals__
        original = scope['host_cpus']
        try:
            scope['host_cpus'] = lambda: 6
            large = RESOURCES['by_id']('large')
            self.assertTrue(RESOURCES['reduced'](large))
            self.assertEqual(RESOURCES['limit_cpus'](large['cpus']), 6)
            self.assertEqual(RESOURCES['args'](large), ['--cpus', '6', '--memory', '32g'])
            self.assertIn('6 CPUs / 32 GB', RESOURCES['summary'](large))
            self.assertIn('host max', RESOURCES['label'](large))
            self.assertFalse(RESOURCES['reduced'](RESOURCES['by_id']('compact')))
            self.assertEqual(RESOURCES['limit_cpus'](0), 0)
            self.assertEqual(RESOURCES['limit_cpus'](4), 4)
        finally:
            scope['host_cpus'] = original

    def test_launcher_requests_never_exceed_host_cpus(self):
        workspace = ROOT / 'checks/base-audit-project'
        host = RESOURCES['host_cpus']() or 1
        command = LAUNCHER['launch_command'](ROOT, workspace, 'base', 'pi', cpus=host + 8, memory='32g')
        self.assertEqual(command[command.index('--cpus')+1], str(host))


if __name__ == '__main__':
    unittest.main()

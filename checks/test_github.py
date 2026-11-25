"""Read-only GitHub token config tests; no sbx, gh, network or real tokens."""
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
GITHUB = runpy.run_path(str(ROOT / 'lib/pisb_github.py'))
TOKEN = 'github_pat_PUBLIC_SYNTHETIC_TEST_ONLY'


class GitHubTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(dir=ROOT / '.run/checks' if (ROOT / '.run/checks').is_dir() else None)
        self.root = Path(self.temporary.name)

    def tearDown(self):
        self.temporary.cleanup()

    def test_sbx_setup_never_passes_a_token_argument(self):
        self.assertEqual(GITHUB['sbx_setup_command'](), ['sbx', 'secret', 'set', 'github'])
        with patch.dict(GITHUB['sbx_status'].__globals__, {'AUTH': {'inventory': lambda: {'services': {'github'}, 'custom': {}}}}):
            self.assertEqual(GITHUB['sbx_status'](), 'configured')
        with patch.dict(GITHUB['sbx_status'].__globals__, {'AUTH': {'inventory': lambda: None}}):
            self.assertEqual(GITHUB['sbx_status'](), 'unknown')

    def test_token_is_saved_private_and_can_be_removed(self):
        file = GITHUB['token_path'](self.root)
        self.assertEqual(GITHUB['pidc_status'](self.root), 'missing')
        self.assertIsNone(GITHUB['pidc_token_file'](self.root))
        GITHUB['pidc_configure'](self.root, prompt=lambda label: TOKEN)
        self.assertEqual(file.read_text().strip(), TOKEN)
        self.assertEqual(file.stat().st_mode & 0o777, 0o600)
        self.assertEqual(GITHUB['pidc_status'](self.root), 'configured')
        self.assertEqual(GITHUB['pidc_token_file'](self.root), file)
        GITHUB['pidc_remove'](self.root)
        self.assertEqual(GITHUB['pidc_status'](self.root), 'missing')

    def test_invalid_or_unsafe_tokens_are_rejected(self):
        for bad in ('', 'not a token', 'github_pat_' + 'a' * 3000, 'basicvalue'):
            with self.subTest(bad=bad[:20]):
                with self.assertRaises(ValueError):
                    GITHUB['validate_token'](bad)
        file = GITHUB['token_path'](self.root)
        file.write_text(TOKEN + '\n'); file.chmod(0o644)
        self.assertEqual(GITHUB['pidc_status'](self.root), 'unsafe-permissions')
        self.assertIsNone(GITHUB['pidc_token_file'](self.root))
        file.chmod(0o600)
        file.unlink(); file.symlink_to(ROOT / 'defaults.json')
        self.assertEqual(GITHUB['pidc_status'](self.root), 'invalid')
        with self.assertRaises(ValueError):
            GITHUB['pidc_remove'](self.root)

    def test_summary_is_public_status_only(self):
        for value in ('configured', 'missing', 'unknown', 'invalid', 'unsafe-permissions'):
            text = GITHUB['summary'](value)
            self.assertIsInstance(text, str)
            self.assertNotIn(TOKEN, text)


if __name__ == '__main__':
    unittest.main()

"""Three-tier routing, recipe and public-lock contracts; no containers/model calls."""
import json
from pathlib import Path
import runpy
import unittest

ROOT=Path(__file__).resolve().parent.parent
RUNNER=runpy.run_path(str(ROOT/'bin/pisb-run'))
RENDERER=runpy.run_path(str(ROOT/'bin/pisb-prepare-kit'))


class TierTests(unittest.TestCase):
    def test_three_additive_tiers_plus_minimal_alpine_light(self):
        tiers=json.loads((ROOT/'layers/tiers.json').read_text())
        self.assertEqual(set(tiers),{'raw','base','full','light'})
        self.assertEqual(tiers['light']['agents'], ['pi'])
        self.assertEqual(tiers['light']['interfaces'], ['terminal'])
        self.assertFalse(tiers['light']['privateDocker'])
        self.assertEqual(len({v['image'] for v in tiers.values()}),4)
        self.assertEqual(tiers['raw']['instructions'],['tools-raw.md'])
        self.assertEqual(tiers['base']['instructions'],['tools-raw.md','tools-base.md'])
        self.assertEqual(tiers['full']['instructions'],['tools-raw.md','tools-base.md','tools-full.md'])

    def test_raw_shortcut_handler_preserves_default_provider_and_overrides(self):
        defaults=RUNNER['load_defaults'](ROOT)
        raw=RUNNER['parse_selection']('pi-raw',[],defaults)
        self.assertEqual(raw['toolset'],'raw');self.assertEqual(raw['provider'],defaults['provider'])
        other=RUNNER['parse_selection']('pi-raw',['--tools','full','--agent','claude'],defaults)
        self.assertEqual(RUNNER['runtime_kit'](other),'claude-full')
        full=RUNNER['parse_selection']('pi-full',[],defaults)
        self.assertEqual(full['toolset'],'full');self.assertEqual(full['provider'],defaults['provider'])

    def test_both_agents_reference_same_image_in_each_tier(self):
        for tier in ('raw','base','full'):
            pi=RENDERER['render_spec'](ROOT,'pi-commandcode',tier)
            claude=RENDERER['render_spec'](ROOT,'claude',tier)
            self.assertEqual(pi['sandbox']['image'],claude['sandbox']['image'])
            self.assertNotIn('volumes',pi);self.assertNotIn('volumes',claude)
            self.assertEqual(pi['agentInstructions']['filename'],'AGENTS.md')
            self.assertEqual(claude['agentInstructions']['filename'],'CLAUDE.md')

    def test_base_is_utilities_not_documents_and_safe_environment(self):
        dockerfile=(ROOT/'layers/base/Dockerfile').read_text()
        for tool in ('file zip zstd','pkg-config','cmake','ninja-build','git-lfs','shellcheck','miller',
                     'bat git-delta just','ast-grep','actionlint','hadolint'):
            self.assertIn(tool,dockerfile)
        for forbidden in ('CI=true','TERM=dumb','NO_COLOR=1','EDITOR=true','PIP_BREAK_SYSTEM_PACKAGES','libreoffice','pandoc'):
            self.assertNotIn(forbidden,dockerfile)
        self.assertIn('FROM ${RAW_IMAGE}',dockerfile)

    def test_full_lock_and_venv_wrapper_avoid_system_python_confusion(self):
        dockerfile=(ROOT/'layers/full/Dockerfile').read_text()
        active='\n'.join(x for x in dockerfile.splitlines() if not x.lstrip().startswith('#'))
        self.assertNotIn('libreoffice',active)
        for tool in ('mupdf-tools','typst','htmlq','tesseract-ocr-osd'):
            self.assertIn(tool,active)
        self.assertIn('--require-hashes',active)
        self.assertIn('--only-binary :all:',active)
        self.assertIn('exec /opt/pisb-full/venv/bin/python "$@"',(ROOT/'layers/full/python-docs').read_text())
        lock=(ROOT/'layers/full/requirements.lock').read_text()
        for package in ('python-docx==','openpyxl==','python-pptx==','duckdb==','markitdown==','weasyprint=='):
            self.assertIn(package,lock)
        self.assertIn('--hash=sha256:',lock)

    def test_public_binary_pins_are_hashes_not_secrets(self):
        lock=json.loads((ROOT/'layers/tools-lock.json').read_text())
        self.assertTrue(lock['rawImageId'].startswith('sha256:8fe6356'))
        self.assertEqual(len(lock['yq']['sha256']),64)
        self.assertEqual(len(lock['ruff']['wheelSha256']),64)
        self.assertEqual(len(lock['ruff']['binarySha256']),64)


if __name__=='__main__':unittest.main()

"""Cache deletion/recovery and shared tier build regression tests. No real backend/auth."""
import contextlib
import io
import json
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parent.parent
CACHE = runpy.run_path(str(ROOT / 'lib/pisb_image_cache.py'))
IMAGES = runpy.run_path(str(ROOT / 'lib/pisb_images.py'))
BUILD = runpy.run_path(str(ROOT / 'bin/pisb-build'))
RUNNER = runpy.run_path(str(ROOT / 'bin/pisb-run'))


class ImageCacheTests(unittest.TestCase):
    def setUp(self):
        release = {**BUILD['RELEASE'], 'stage': lambda root, folder: folder}
        guard = patch.dict(BUILD['build'].__globals__, {'RELEASE': release})
        guard.start(); self.addCleanup(guard.stop)

    def fixture(self):
        temporary = tempfile.TemporaryDirectory()
        root = Path(temporary.name)
        (root / 'layers').mkdir()
        (root / 'layers/tiers.json').write_bytes((ROOT / 'layers/tiers.json').read_bytes())
        (root / 'config').mkdir()
        (root / 'config/runtime-lock.json').write_bytes((ROOT / 'config/runtime-lock.json').read_bytes())
        history = root / '.run/updates/history.json'; history.parent.mkdir(parents=True)
        rows = [{'id': letter * 32, 'tier': 'base', 'image': 'docker.io/local/agent-sbx-base:os-TEST-' + letter,
                 'imageId': 'sha256:' + letter * 64, 'verified': True, 'templateLoaded': True, 'created': letter}
                for letter in ('a', 'b', 'c')]
        history.write_text(json.dumps({'version': 1, 'images': rows}))
        return temporary, root, rows

    def inventory(self, *images):
        return [{'repository': image.rsplit(':', 1)[0], 'tag': image.rsplit(':', 1)[1]} for image in images]

    def test_empty_sbx_cache_never_presents_history_as_available(self):
        temporary, root, history = self.fixture()
        with temporary:
            before = (root / '.run/updates/history.json').read_bytes()
            for interface in ('terminal', 'paseo'):
                for docker in (True, False):
                    menu = CACHE['menu'](root, 'base', interface, rows=[], docker_check=lambda image: docker)
                    self.assertEqual([row['action'] for row in menu], ['provision', 'update'])
                    self.assertEqual(menu[0]['status'], 'missing')
                    self.assertIn('NOT cached', menu[0]['label'])
                    self.assertNotIn('OS refresh — cached', ' '.join(row['label'] for row in menu))
                    self.assertEqual(menu[-1]['id'], 'update')
            self.assertEqual((root / '.run/updates/history.json').read_bytes(), before)

    def test_only_actual_sbx_tags_are_launchable(self):
        temporary, root, history = self.fixture()
        with temporary:
            pinned = IMAGES['resolve'](root, 'base')['image']
            rows = self.inventory(pinned, history[1]['image'])
            menu = CACHE['menu'](root, 'base', rows=rows, docker_check=lambda image: True)
            self.assertEqual([row['id'] for row in menu], ['pinned', 'b' * 32, 'update'])
            self.assertEqual([row['action'] for row in menu], ['launch', 'launch', 'update'])

    def test_backend_error_is_unknown_not_a_fake_cached_menu(self):
        with patch.dict(CACHE['menu'].__globals__, {'inventory': Mock(side_effect=RuntimeError('Backend unavailable'))}):
            with self.assertRaisesRegex(RuntimeError, 'Backend unavailable'): CACHE['menu'](ROOT, 'base')

    def test_legacy_snapshot_is_terminal_only_but_new_refresh_supports_both(self):
        temporary, root, history = self.fixture()
        with temporary:
            history[1]['agentVersions'] = {'paseo': '0.15.3'}
            (root / '.run/updates/history.json').write_text(json.dumps({'version': 1, 'images': history}))
            rows = self.inventory(*(row['image'] for row in history))
            terminal = CACHE['menu'](root, 'base', 'terminal', rows=rows, docker_check=lambda image: False)
            paseo = CACHE['menu'](root, 'base', 'paseo', rows=rows, docker_check=lambda image: False)
            self.assertEqual([row['id'] for row in terminal], ['pinned', 'c' * 32, 'update'])
            self.assertEqual([row['id'] for row in paseo], ['pinned', 'b' * 32, 'update'])
            with patch.dict(CACHE['require'].__globals__, {'inventory': lambda: rows}):
                with self.assertRaisesRegex(RuntimeError, 'no Paseo'):
                    CACHE['require'](root, 'base', 'a' * 32, 'paseo')

    def test_run_only_cache_works_without_host_docker(self):
        pinned = IMAGES['resolve'](ROOT, 'raw')['image']
        rows = self.inventory(pinned)
        menu = CACHE['menu'](ROOT, 'raw', rows=rows, docker_check=lambda image: False)
        self.assertEqual([row['action'] for row in menu], ['launch', 'update'])
        self.assertEqual(menu[0]['status'], 'cached')
        with patch.dict(CACHE['require'].__globals__, {'inventory': lambda: rows, 'docker_exists': Mock(side_effect=AssertionError)}):
            self.assertEqual(CACHE['require'](ROOT, 'raw'), pinned)

    def test_import_from_docker_does_not_rebuild(self):
        tag = IMAGES['resolve'](ROOT, 'base')['image']
        importer = Mock()
        replacements = {'inventory': Mock(side_effect=[[], self.inventory(tag)]),
                        'docker_exists': lambda image: True, 'import_images': importer}
        with patch.dict(CACHE['provision'].__globals__, replacements), patch('subprocess.run', side_effect=AssertionError('No build')):
            self.assertEqual(CACHE['provision'](ROOT, 'base'), tag)
        importer.assert_called_once_with(ROOT, [tag])

    def test_build_is_explicit_and_only_when_absent_from_docker(self):
        tag = IMAGES['resolve'](ROOT, 'base')['image']
        replacements = {'inventory': Mock(side_effect=[[], self.inventory(tag)]), 'docker_exists': lambda image: False}
        with patch.dict(CACHE['provision'].__globals__, replacements), patch('subprocess.run') as process:
            self.assertEqual(CACHE['provision'](ROOT, 'base', interface='paseo'), tag)
        self.assertEqual(process.call_args.args[0][-3:], ['--target', 'base', '--yes'])

    def test_lost_history_cannot_be_rebuilt_as_if_it_were_the_same_snapshot(self):
        temporary, root, _ = self.fixture()
        with temporary, patch.dict(CACHE['provision'].__globals__, {'inventory': lambda: [], 'docker_exists': lambda image: False}), \
             patch('subprocess.run', side_effect=AssertionError('No implicit historical rebuild')):
            with self.assertRaisesRegex(RuntimeError, 'cannot be reconstructed'):
                CACHE['provision'](root, 'base', 'a' * 32)

    def test_missing_cache_gate_precedes_session_writes_for_both_interfaces(self):
        class Terminal(io.StringIO):
            def isatty(self): return True
        for interface in ('terminal', 'paseo'):
            write = Mock(side_effect=AssertionError('No session writes'))
            cache = {**RUNNER['main'].__globals__['CACHE'], 'require': Mock(side_effect=RuntimeError('Missing image'))}
            with patch.dict(RUNNER['main'].__globals__, {'CACHE': cache, 'session_layout': write}), \
                 patch('sys.argv', ['pisb-run', 'pi', str(ROOT / 'checks/paseo-project'), '--interface', interface]), \
                 patch('sys.stdin', Terminal()), patch('sys.stdout', Terminal()), patch('sys.stderr', io.StringIO()):
                self.assertEqual(RUNNER['main'](), 1)
            write.assert_not_called()

    def test_builder_imports_even_when_all_docker_builds_are_skipped(self):
        temporary, root, _ = self.fixture()
        importer = Mock(side_effect=lambda root, images, dry=False: images)
        cache = {**BUILD['CACHE'], 'inventory': lambda: [], 'import_images': importer}
        with temporary, patch.dict(BUILD['build'].__globals__, {'ROOT': root, 'exists': lambda tag: True,
             'CACHE': cache, 'run': Mock(side_effect=AssertionError('No builds needed'))}), contextlib.redirect_stdout(io.StringIO()):
            result = BUILD['build']('all')
            expected = [IMAGES['resolve'](root, tier)['image'] for tier in BUILD['TARGETS']]
            self.assertEqual(result['imports'], expected)
            self.assertTrue(all(not needed for needed in result['build'].values()))
            importer.assert_called_once_with(root, expected, False)

    def test_builder_does_not_reimport_unaffected_cached_tiers(self):
        temporary, root, _ = self.fixture()
        with temporary:
            raw = IMAGES['resolve'](root, 'raw')['image']
            importer = Mock(side_effect=lambda root, images, dry=False: images)
            cache = {**BUILD['CACHE'], 'inventory': lambda: self.inventory(raw), 'import_images': importer}
            with patch.dict(BUILD['build'].__globals__, {'ROOT': root, 'exists': lambda tag: True, 'CACHE': cache}), \
                 contextlib.redirect_stdout(io.StringIO()):
                result = BUILD['build']('all')
            self.assertNotIn(raw, result['imports'])
            self.assertEqual(len(result['imports']), len(BUILD['TARGETS']) - 1)

    def test_local_import_permission_cannot_escalate_to_a_build_if_docker_image_disappears(self):
        replacements = {'inventory': lambda: [], 'docker_exists': lambda image: False}
        with patch.dict(CACHE['provision'].__globals__, replacements), \
             patch('subprocess.run', side_effect=AssertionError('No unapproved download/build')):
            with self.assertRaisesRegex(RuntimeError, 'no download started'):
                CACHE['provision'](ROOT, 'base', allow_build=False)

    def test_common_packaging_builds_one_new_tag_per_tier_without_replacing_foundations(self):
        temporary, root, _ = self.fixture()
        execute = Mock()
        foundations = set(BUILD['FOUNDATIONS'].values())
        with temporary, patch.dict(BUILD['build'].__globals__, {'ROOT': root, 'exists': lambda tag: tag in foundations,
             'run': execute, 'CACHE': {'inventory': Mock(side_effect=AssertionError('Build-only must not query sbx'))}}), \
             contextlib.redirect_stdout(io.StringIO()):
            result = BUILD['build']('all', build_only=True)
            commands = [call.args[0] for call in execute.call_args_list]
            # Two Rust-layer builds (BASE-RUST, FULL-RUST) plus one runtime layer per tier.
            self.assertEqual(len(commands), 2 + len(BUILD['TARGETS']))
            runtime=[c for c in commands if c[-1].endswith('/runtime-release')]
            self.assertEqual(len(runtime), len(BUILD['TARGETS']))
            for command in runtime:
                release=json.loads((root/'config/runtime-lock.json').read_text())
                self.assertIn('NODE_IMAGE=' + release['nodeDebian'], command)
                self.assertIn('UV_IMAGE=' + release['uvImage'], command)
                self.assertNotIn(command[command.index('-t') + 1], foundations)
            self.assertEqual(result['imports'], [])

    def test_full_build_target_is_complete_full_not_document_intermediate(self):
        temporary, root, _ = self.fixture()
        with temporary, patch.dict(BUILD['build'].__globals__, {'ROOT': root, 'exists': lambda tag: True}), \
             contextlib.redirect_stdout(io.StringIO()):
            result = BUILD['build']('full', build_only=True)
            self.assertEqual(result['selected'], [IMAGES['resolve'](root, 'full')['image']])
            self.assertTrue(result['selected'][0].endswith(':browser-v8'))

    def test_full_can_reuse_its_existing_foundation_without_rebuilding_intermediates(self):
        temporary, root, _ = self.fixture()
        available = {BUILD['FOUNDATIONS']['raw'], BUILD['FOUNDATIONS']['browser']}
        execute = Mock()
        with temporary, patch.dict(BUILD['build'].__globals__, {'ROOT': root, 'exists': lambda tag: tag in available,
             'run': execute, 'stage_base': Mock(side_effect=AssertionError('Do not rebuild existing FULL ancestors')),
             'stage_full': Mock(side_effect=AssertionError('Do not rebuild existing FULL ancestors'))}), \
             contextlib.redirect_stdout(io.StringIO()):
            BUILD['build']('full', build_only=True)
        self.assertEqual(execute.call_count, 1)
        self.assertIn('BASE_IMAGE=' + BUILD['FOUNDATIONS']['browser'], execute.call_args.args[0])

    def test_base_rust_layers_the_rust_recipe_on_the_base_foundation(self):
        temporary, root, _ = self.fixture()
        available = {tag for tag in BUILD['FOUNDATIONS'].values() if 'rust' not in tag}
        execute = Mock()
        with temporary, patch.dict(BUILD['build'].__globals__, {'ROOT': root, 'exists': lambda tag: tag in available,
             'run': execute, 'stage_base': Mock(side_effect=AssertionError('BASE foundation already exists')),
             'stage_rust': Mock()}), contextlib.redirect_stdout(io.StringIO()):
            result = BUILD['build']('base-rust', build_only=True)
        rust=[call.args[0] for call in execute.call_args_list]
        self.assertEqual(len(rust), 2, 'one Rust layer build plus one runtime build')
        layer=next(c for c in rust if not c[-1].endswith('/runtime-release'))
        self.assertEqual(layer[layer.index('-t') + 1], BUILD['FOUNDATIONS']['base-rust'])
        self.assertIn('PARENT_IMAGE=' + BUILD['FOUNDATIONS']['base'], layer)
        runtime=next(c for c in rust if c[-1].endswith('/runtime-release'))
        self.assertIn('BASE_IMAGE=' + BUILD['FOUNDATIONS']['base-rust'], runtime)
        self.assertEqual(result['selected'], [IMAGES['resolve'](root, 'base-rust')['image']])

    def test_full_rust_reuses_its_rust_foundation(self):
        temporary, root, _ = self.fixture()
        available = {BUILD['FOUNDATIONS']['raw'], BUILD['FOUNDATIONS']['browser'],
                     BUILD['FOUNDATIONS']['full-rust']}
        execute = Mock()
        with temporary, patch.dict(BUILD['build'].__globals__, {'ROOT': root, 'exists': lambda tag: tag in available,
             'run': execute, 'stage_rust': Mock(side_effect=AssertionError('Rust foundation already exists')),
             'stage_base': Mock(side_effect=AssertionError('No ancestor rebuild'))}), \
             contextlib.redirect_stdout(io.StringIO()):
            BUILD['build']('full-rust', build_only=True)
        self.assertEqual(execute.call_count, 1)
        self.assertIn('BASE_IMAGE=' + BUILD['FOUNDATIONS']['full-rust'], execute.call_args.args[0])

    def test_common_recipe_never_autostarts_paseo(self):
        recipe = (ROOT / 'layers/paseo/Dockerfile').read_text()
        self.assertIn('AS runtime-dependencies', recipe)
        self.assertIn('COPY --link --from=runtime-dependencies', recipe)
        self.assertIn('npm ci --ignore-scripts', recipe)
        self.assertNotIn('daemon run', recipe)
        self.assertNotIn('ENTRYPOINT', recipe)


if __name__ == '__main__': unittest.main()

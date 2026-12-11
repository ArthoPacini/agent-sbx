"""Standard-library checks for the draft kit renderer; no Docker/sbx calls."""

import json
from pathlib import Path
import runpy
import tempfile
import unittest


ROOT = Path(__file__).resolve().parent.parent
RENDERER = runpy.run_path(str(ROOT / "bin" / "pisb-prepare-kit"))


class PrepareKitTests(unittest.TestCase):
    def test_instructions_are_layered_without_project_files(self):
        spec = RENDERER["render_spec"](ROOT, "pi-tools")
        content = spec["agentInstructions"]["content"]
        common = (ROOT / "agents/common.md").read_text().strip()
        flavor = (ROOT / "flavors/pi-tools/AGENTS.md").read_text().strip()
        self.assertEqual(content, common + "\n\n---\n\n" + flavor + "\n")
        self.assertEqual(spec["agentInstructions"]["filename"], "AGENTS.md")
        self.assertNotIn("files", spec.get("setup", {}))
        self.assertNotIn("volumes", spec)
        self.assertNotIn("extends", spec)

    def test_both_runtime_agents_receive_identical_environment_only_content(self):
        for tier in ('raw','base','full','base-rust','full-rust'):
            with self.subTest(tier=tier):
                pi=RENDERER['render_spec'](ROOT,'pi-commandcode',tier)
                claude=RENDERER['render_spec'](ROOT,'claude',tier)
                self.assertEqual(pi['agentInstructions']['content'],claude['agentInstructions']['content'])
                self.assertEqual(pi['agentInstructions']['filename'],'AGENTS.md')
                self.assertEqual(claude['agentInstructions']['filename'],'CLAUDE.md')
                content=pi['agentInstructions']['content']
                for forbidden in ('CommandCode','GOAT','OpenRouter','You are Pi','Claude Code','not Pi','native Claude'):
                    self.assertNotIn(forbidden,content)

    def test_all_tier_images_and_append_only_environment_overlays(self):
        registry=json.loads((ROOT/'layers/tiers.json').read_text())
        for flavor in ('pi-commandcode','claude'):
            for tier in ('raw','base','full','base-rust','full-rust'):
                with self.subTest(flavor=flavor,tier=tier):
                    spec=RENDERER['render_spec'](ROOT,flavor,tier)
                    self.assertEqual(spec['sandbox']['image'],registry[tier]['image'])
                    content=spec['agentInstructions']['content']
                    self.assertIn('# Sandbox',content)
                    self.assertIn('# Tools',content)
                    self.assertEqual('# More tools' in content,tier in {'base','full','base-rust','full-rust'})
                    self.assertEqual('pisb-browser' in content,tier in {'full','full-rust'})
                    self.assertEqual('# Rust development toolchain' in content,tier in {'base-rust','full-rust'})
        self.assertEqual(RENDERER['canonical_toolset']('docs'),'full')

    def test_capabilities_explain_private_docker_workspace_and_limits(self):
        content=RENDERER['render_spec'](ROOT,'pi-commandcode')['agentInstructions']['content']
        for expected in ('private engine','docker run --rm hello-world','separate from the host',
                         'original absolute path','Do not mount the host Docker socket','/login','report blocked hosts'):
            self.assertIn(expected,content)
        self.assertNotIn('PIP_BREAK_SYSTEM_PACKAGES=1',content)

    def test_active_profiles_have_a_small_context_budget_and_keep_core_rules(self):
        for flavor in ('pi-commandcode','claude'):
            for tier,budget in (('raw',3300),('base',4600),('full',6900),
                                ('base-rust',6600),('full-rust',8900)):
                with self.subTest(flavor=flavor,tier=tier):
                    content=RENDERER['render_spec'](ROOT,flavor,tier)['agentInstructions']['content']
                    self.assertLessEqual(len(content),budget)
                    for rule in ('Guest files, packages, and containers are temporary',
                                 'Do not mount the host Docker socket','/login','report blocked hosts'):
                        self.assertIn(rule,content)

    def test_no_agent_specific_reference_files_are_injected(self):
        for flavor in ('pi-commandcode','claude'):
            for tier in ('raw','base','full','base-rust','full-rust'):
                spec=RENDERER['render_spec'](ROOT,flavor,tier)
                docs=[f for f in spec['setup']['files'] if '/pisb/reference/' in f['path']]
                self.assertEqual(docs,[])

    def test_only_proxy_managed_openrouter_is_declared(self):
        spec = RENDERER["render_spec"](ROOT, "pi-tools")
        self.assertEqual([c["service"] for c in spec["credentials"]], ["openrouter"])
        credential = spec["credentials"][0]["apiKey"]
        self.assertTrue(credential["proxyManaged"])
        self.assertEqual(credential["name"], "OPENROUTER_API_KEY")
        self.assertEqual(credential["inject"][0]["domain"], "openrouter.ai")
        self.assertNotIn("environment", spec)

    def test_invalid_flavour_cannot_escape_project(self):
        for flavor in ("../pi-tools", "/tmp/pi-tools", "pi tools", "pi--tools", ""):
            with self.subTest(flavor=flavor):
                with self.assertRaises(ValueError):
                    RENDERER["render_spec"](ROOT, flavor)

    def test_output_is_deterministic_and_contains_both_fragments(self):
        scratch = ROOT / ".run" / "checks"
        scratch.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=scratch) as temporary:
            root = Path(temporary)
            (root / "agents").mkdir()
            (root / "flavors/pi-tools").mkdir(parents=True)
            (root / "agents/common.md").write_text("# Common\n")
            (root / "flavors/pi-tools/AGENTS.md").write_text("# Tools\n")
            (root / "flavors/pi-tools/spec.template.json").write_text(json.dumps({
                "schemaVersion": "2", "kind": "sandbox", "name": "pi-tools",
                "sandbox": {"image": "docker.io/local/example:dev"},
            }))
            kit = RENDERER["prepare"](root, "pi-tools")
            before = (kit / "spec.yaml").read_bytes()
            RENDERER["prepare"](root, "pi-tools")
            self.assertEqual(before, (kit / "spec.yaml").read_bytes())
            self.assertEqual(json.loads(before)["agentInstructions"]["content"],
                             "# Common\n\n---\n\n# Tools\n")
            self.assertEqual(list(kit.iterdir()), [kit / "spec.yaml"])


if __name__ == "__main__":
    unittest.main()


class PiRefreshTests(unittest.TestCase):
    def test_pi_commandcode_renders_guest_self_update(self):
        spec = RENDERER['render_spec'](ROOT, 'pi-commandcode')
        files = {row['path']: row for row in spec['setup']['files']}
        self.assertIn('/home/agent/.local/share/pisb/pi-self-update.sh', files)
        self.assertEqual(files['/home/agent/.local/share/pisb/pi-self-update.sh']['mode'], '0755')
        entry = ' '.join(spec['sandbox']['entrypoint'])
        self.assertIn('pi-self-update.sh', entry)
        self.assertIn('pi-latest/bin', entry)

    def test_claude_flavor_has_no_pi_refresh(self):
        spec = RENDERER['render_spec'](ROOT, 'claude')
        paths = [row['path'] for row in spec['setup'].get('files', [])]
        self.assertNotIn('/home/agent/.local/share/pisb/pi-self-update.sh', paths)

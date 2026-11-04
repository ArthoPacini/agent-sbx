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

    def test_both_runtime_agents_receive_same_verified_capability_fragment(self):
        fragment=(ROOT/'agents/tools-base.md').read_text().strip()
        for flavor,filename in (('pi-commandcode','AGENTS.md'),('claude','CLAUDE.md')):
            with self.subTest(flavor=flavor):
                spec=RENDERER['render_spec'](ROOT,flavor);content=spec['agentInstructions']['content']
                self.assertEqual(spec['agentInstructions']['filename'],filename)
                self.assertEqual(content.count(fragment),1)
                self.assertLess(content.index('# Shared Docker Sandboxes guidance'),content.index('# Verified raw runtime capabilities'))
                agent_heading='# pi-commandcode flavour' if flavor=='pi-commandcode' else '# Native Claude Code environment'
                self.assertLess(content.index('# Verified base utility layer'),content.index(agent_heading))

    def test_three_tier_images_and_instruction_overlays_for_both_agents(self):
        registry=json.loads((ROOT/'layers/tiers.json').read_text())
        for flavor in ('pi-commandcode','claude'):
            for tier in ('raw','base','full'):
                with self.subTest(flavor=flavor,tier=tier):
                    spec=RENDERER['render_spec'](ROOT,flavor,tier)
                    self.assertEqual(spec['sandbox']['image'],registry[tier]['image'])
                    content=spec['agentInstructions']['content']
                    self.assertIn('# Verified raw runtime capabilities',content)
                    self.assertEqual('# Verified base utility layer' in content,tier in {'base','full'})
                    self.assertEqual('# Verified full document/data/OCR/media layer' in content,tier=='full')
        self.assertEqual(RENDERER['canonical_toolset']('docs'),'full')

    def test_capabilities_explain_private_docker_disposal_and_actual_limits(self):
        content=RENDERER['render_spec'](ROOT,'pi-commandcode')['agentInstructions']['content']
        for expected in ('private engine','docker run --rm hello-world',"not on the user's Mac",
                         'uutils','Mac-created','Never add a host Docker socket','/login'):
            self.assertIn(expected,content)
        self.assertNotIn('PIP_BREAK_SYSTEM_PACKAGES=1',content)

    def test_active_profiles_have_a_small_context_budget_and_keep_core_rules(self):
        for flavor in ('pi-commandcode','claude'):
            for tier,budget in (('raw',4000),('base',5000),('full',7500)):
                with self.subTest(flavor=flavor,tier=tier):
                    content=RENDERER['render_spec'](ROOT,flavor,tier)['agentInstructions']['content']
                    self.assertLessEqual(len(content),budget)
                    for rule in ('Only project files persist','Never add a host Docker socket','/login','report blocked destinations'):
                        self.assertIn(rule,content)

    def test_long_references_are_guest_local_not_automatically_inlined(self):
        for flavor in ('pi-commandcode','claude'):
            for tier in ('raw','base','full'):
                spec=RENDERER['render_spec'](ROOT,flavor,tier)
                docs=[f for f in spec['setup']['files'] if '/pisb/reference/' in f['path']]
                self.assertTrue(docs)
                self.assertTrue(all(f['path'].endswith('.md') and f['mode']=='0600' for f in docs))
                environment=next(f for f in docs if f['path'].endswith('/environment.md'))
                self.assertNotIn(environment['content'].strip(),spec['agentInstructions']['content'])
                self.assertNotIn('@/home/agent/.local/share/pisb/reference',spec['agentInstructions']['content'])
                self.assertEqual(any(f['path'].endswith('/tools-browser.md') for f in docs),tier=='full')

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

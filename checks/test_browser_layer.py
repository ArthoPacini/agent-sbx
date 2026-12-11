"""Pure browser/routing/public-recipe tests. No browser/network/auth process started."""
import json
import os
from pathlib import Path
import runpy
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parent.parent
BROWSER=runpy.run_path(str(ROOT/'layers/browser/pisb-browser'))
RENDERER=runpy.run_path(str(ROOT/'bin/pisb-prepare-kit'))


class BrowserLayerTests(unittest.TestCase):
    def test_browser_overlay_only_in_full_for_both_agents(self):
        for flavor in ('pi-commandcode','claude'):
            for tier in ('raw','base','full'):
                spec=RENDERER['render_spec'](ROOT,flavor,tier)
                self.assertEqual('pisb-browser' in spec['agentInstructions']['content'],tier=='full')
                if tier=='full':self.assertEqual(spec['sandbox']['image'],'docker.io/local/agent-sbx-full:browser-v8')

    def test_proxy_options_do_not_leak_credentials_into_server_url(self):
        with patch.dict(os.environ,{'HTTPS_PROXY':'http://fake-user:FAKE_PASSWORD@127.0.0.1:3128','NO_PROXY':'localhost,127.0.0.1'},clear=True):
            options=BROWSER['launch_options']()
        self.assertEqual(options['proxy']['server'],'http://127.0.0.1:3128')
        self.assertNotIn('FAKE_PASSWORD',options['proxy']['server'])
        self.assertEqual(options['proxy']['username'],'fake-user')
        with patch.dict(os.environ,{'HTTPS_PROXY':'file:///NOT_A_PROXY'},clear=True):
            with self.assertRaises(ValueError):BROWSER['launch_options']()

    def test_browser_pin_cache_and_tls_policy(self):
        lock=(ROOT/'layers/browser/requirements.lock').read_text()
        self.assertIn('playwright==1.65.2',lock);self.assertIn('--hash=sha256:',lock)
        recipe=(ROOT/'layers/browser/Dockerfile').read_text()
        self.assertIn('PLAYWRIGHT_BROWSERS_PATH=/opt/pisb-browsers',recipe)
        self.assertIn('install --with-deps chromium',recipe)
        # CDP clients (pi-browser-use/chrome-devtools-mcp) do not use Playwright's
        # browser cache: the recipe ships real Chrome Stable on the paths they probe.
        chrome=json.loads((ROOT/'layers/browser/chrome-lock.json').read_text())
        self.assertRegex(chrome['sha256'],r'^[a-f0-9]{64}$')
        self.assertIn('google-chrome-stable_'+chrome['version']+'_arm64.deb',chrome['url'])
        self.assertIn('sha256sum -c -',recipe)
        self.assertIn('CHROME_PATH=/usr/bin/google-chrome-stable',recipe)
        self.assertIn('ln -sf /usr/bin/google-chrome-stable /usr/bin/chromium',recipe)
        script=(ROOT/'layers/browser/pisb-browser').read_text()
        self.assertIn('ignore_https_errors=False',script)
        self.assertNotIn('ignore_https_errors=True',script)
        self.assertNotIn('--ignore-certificate-errors',script)
        self.assertNotIn('host.docker.internal:',script)

    def test_bounded_cli_and_temporary_profile(self):
        script=(ROOT/'layers/browser/pisb-browser').read_text()
        self.assertIn('0<=args.text_limit<=100000',script)
        self.assertIn('100<=args.timeout_ms<=120000',script)
        self.assertIn('accept_downloads=False',script)
        self.assertIn('context.close();browser.close()',script)

    def test_shell_shortcuts_are_additive_and_use_correct_handlers(self):
        module=(Path.home()/'dotfiles/zsh/.config/zsh/55-pisb.zsh').read_text()
        for name,handler in [('pisbr','pi-raw'),('pisb','pi'),('pisbf','pi-full')]:
            self.assertIn(name+'() {',module)
            self.assertIn('pisb-run" '+handler+' "$@"',module)
        rawbase=json.loads((ROOT/'layers/tiers.json').read_text())
        self.assertEqual(rawbase['raw']['image'],'docker.io/local/agent-sbx-raw:agents-v4')
        self.assertEqual(rawbase['base']['image'],'docker.io/local/agent-sbx-base:tools-v6')


if __name__=='__main__':unittest.main()

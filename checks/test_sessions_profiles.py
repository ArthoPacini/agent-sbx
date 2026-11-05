"""Session/profile contracts under temporary project roots; no agent/model calls."""
import json
import os
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parent.parent
SESSIONS=runpy.run_path(str(ROOT/'lib/pisb_sessions.py'))
PROFILES=runpy.run_path(str(ROOT/'lib/pisb_profiles.py'))
RENDERER=runpy.run_path(str(ROOT/'bin/pisb-prepare-kit'))
LAUNCHER=runpy.run_path(str(ROOT/'bin/pisbl'))


class SessionTests(unittest.TestCase):
    def setUp(self):
        folder=ROOT/'.run/checks';folder.mkdir(parents=True,exist_ok=True)
        self.temp=tempfile.TemporaryDirectory(dir=folder);self.workspace=Path(self.temp.name)/'project';self.workspace.mkdir()
    def tearDown(self):self.temp.cleanup()

    def write(self,agent,name):
        path=self.workspace/'.pisb/sessions'/agent/(name if agent=='pi' else 'encoded')/(name+'.jsonl')
        path.parent.mkdir(parents=True,exist_ok=True);path.write_text('{"type":"session"}\n');return path

    def test_lists_metadata_without_transcript_content(self):
        self.write('pi','2026-01-01T00-00-00-000Z_'+'a'*32)
        self.write('claude','b'*32)
        rows=SESSIONS['entries'](self.workspace)
        self.assertEqual({r['agent'] for r in rows},{'pi','claude'})
        ids={r['agent']:r['id'] for r in rows}
        self.assertEqual(ids['pi'],'a'*32);self.assertEqual(ids['claude'],'b'*32)
        self.assertTrue(all(r['size']>0 and 'transcript' not in r for r in rows))

    def test_remove_exact_session_and_empty_parent(self):
        self.write('claude','c'*32)
        row=SESSIONS['find'](self.workspace,'c'*32,'claude')
        SESSIONS['remove'](self.workspace,'c'*32,'claude')
        self.assertFalse(Path(row['path']).exists())
        self.assertFalse((self.workspace/'.pisb/sessions/claude/encoded').exists())

    def test_unknown_ambiguous_and_symlink_are_rejected(self):
        with self.assertRaises(ValueError):SESSIONS['find'](self.workspace,'missing')
        target=self.write('pi','2026-01-01T00-00-00-000Z_'+'d'*32)
        link=self.workspace/'.pisb/sessions/pi/link.jsonl';link.symlink_to(target)
        with self.assertRaisesRegex(ValueError,'symlink'):SESSIONS['entries'](self.workspace)
        link.unlink()
        with self.assertRaisesRegex(ValueError,'not found'):SESSIONS['remove'](self.workspace,'missing')


class ProfileTests(unittest.TestCase):
    def setUp(self):
        folder=ROOT/'.run/checks';folder.mkdir(parents=True,exist_ok=True)
        self.temp=tempfile.TemporaryDirectory(dir=folder);self.root=Path(self.temp.name)
        (self.root/'profiles/coding').mkdir(parents=True)
        (self.root/'profiles/coding/AGENTS.md').write_text('# Coding\n\nKeep changes small.\n')
    def tearDown(self):self.temp.cleanup()

    def test_profile_lists_and_appends_after_environment(self):
        listing=PROFILES['listing'](self.root)
        self.assertEqual(listing,[{'id':'coding','title':'Coding'}])
        text=PROFILES['read'](self.root,'coding')
        self.assertIn('Keep changes small',text)
        self.assertNotIn('Keep changes small',RENDERER['render_spec'](ROOT,'claude')['agentInstructions']['content'])

    def test_bad_names_files_and_symlinks_are_rejected(self):
        for name in ('../x','Bad Name','coding/extra',''):
            with self.subTest(name=name):
                with self.assertRaises(ValueError):PROFILES['read'](self.root,name)
        empty=self.root/'profiles/empty';empty.mkdir();(empty/'AGENTS.md').write_text('')
        with self.assertRaisesRegex(ValueError,'empty'):PROFILES['read'](self.root,'empty')
        link=self.root/'profiles/link';link.mkdir();(link/'AGENTS.md').symlink_to(self.root/'profiles/coding/AGENTS.md')
        with self.assertRaisesRegex(ValueError,'not found'):PROFILES['read'](self.root,'link')

    def test_tui_launch_command_adds_resume_profile_and_ephemeral_mode(self):
        workspace=Path(self.temp.name)/'workspace';workspace.mkdir()
        claude=LAUNCHER['launch_command'](ROOT,workspace,'base','claude',sessions='persistent',
            instruction_profile='coding',resume=True)
        self.assertIn('--profile',claude);self.assertIn('coding',claude);self.assertEqual(claude[-2:],['--','-c'])
        pi=LAUNCHER['launch_command'](ROOT,workspace,'base','commandcode',sessions='off',
            instruction_profile='none',resume=False)
        self.assertIn('--sessions',pi);self.assertIn('off',pi)
        self.assertNotIn('coding',pi)
        pi_resume=LAUNCHER['launch_command'](ROOT,workspace,'base','commandcode',resume=True)
        self.assertEqual(pi_resume[-2:],['--','--continue'])

    def test_renderer_appends_selected_profile_for_both_agents(self):
        # Render against the real repo profiles, then verify the profile tail.
        pi=RENDERER['render_spec'](ROOT,'pi-commandcode','base','pinned','coding')
        claude=RENDERER['render_spec'](ROOT,'claude','base','pinned','coding')
        self.assertEqual(pi['agentInstructions']['content'],claude['agentInstructions']['content'])
        self.assertIn('# Coding profile',pi['agentInstructions']['content'])
        self.assertEqual(pi['name'],'pi-commandcode-p-coding')
        self.assertEqual(RENDERER['prepare'](ROOT,'claude','base','pinned','coding').name,'claude-p-coding')


if __name__=='__main__':unittest.main()

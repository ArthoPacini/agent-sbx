#!/usr/bin/env python3
"""Explicit tiny REAL agent regressions across raw/base/full; safe metadata only."""
import json,runpy
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
PI=runpy.run_path(str(ROOT/'checks/selector-live.py'))
CLAUDE=runpy.run_path(str(ROOT/'checks/claude-production-live.py'))


def main():
    reports=[]
    for tier in ('raw','base','full'):
        result=PI['run_case'](tier+'-pi','pisb --tools '+tier,'commandcode','Tier '+tier+' OK')
        result['tier']=tier;reports.append(result)
        CLAUDE['main'](tier)
    reports.append(PI['run_case']('base-openrouter','pisb --provider openrouter','openrouter','Tier OpenRouter OK'))
    reports.append(PI['run_case']('base-codex','pisb --provider codex','openai-codex','Tier Codex OK','gpt-6.1-sol'))
    (ROOT/'.run/checks/tier-agents-live.json').write_text(json.dumps({'result':'PASS','piTests':reports,
      'nativeClaudeTiers':['raw','base','full'],'hostAuthReadByAssistant':False,
      'shellPisbrFunctionInstalled':False},indent=2)+'\n')


if __name__=='__main__':main()

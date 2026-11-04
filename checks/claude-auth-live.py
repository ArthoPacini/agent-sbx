#!/usr/bin/env python3
"""Explicit REAL Claude subscription tests. No token, auth-file or raw error output."""
import errno,fcntl,json,os,pty,re,select,signal,struct,subprocess,termios,time,uuid
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
WORKSPACE=ROOT/'checks/claude-project'
IMAGE='docker.io/local/agent-sbx-base:claude-2.1.317-candidate'


def inventory():return json.loads(subprocess.check_output(['sbx','ls','--json'],text=True,timeout=15))


def prepare_kit():
    common=(ROOT/'agents/common.md').read_text()
    spec={'schemaVersion':'2','kind':'sandbox','name':'claude-auth-smoke',
      'sandbox':{'image':IMAGE,'entrypoint':['node','/home/agent/.local/share/pisb/claude-entry.mjs']},
      'agentInstructions':{'filename':'CLAUDE.md','content':common+'\n\nNative Claude subscription smoke test. No host auth/config access or guest login.\n'},
      'permissions':{'network':{'allow':['api.anthropic.com:443']}},
      'setup':{'files':[{'path':'/home/agent/.local/share/pisb/claude-entry.mjs',
        'content':(ROOT/'guest/claude-entry.mjs').read_text(),'mode':'0600'}]}}
    kit=ROOT/'.run/kits/claude-auth-smoke';kit.mkdir(parents=True,exist_ok=True)
    (kit/'spec.yaml').write_text(json.dumps(spec,indent=2)+'\n')
    return kit


def run_phase(phase,identifier,kit):
    guard_report=WORKSPACE/f'guard-{phase}.json'
    if guard_report.exists():guard_report.unlink()
    mcp={'mcpServers':{}}
    if phase=='simple':
        prompt='Do not use any tool. Reply with exactly these four words and nothing else: Claude subscription sandbox OK'
        wanted='claude subscription sandbox ok';max_turns='1';allowed=[]
    else:
        mcp={'mcpServers':{'pisb_probe':{'command':'node','args':[str(WORKSPACE/'probe.mjs')]}}}
        prompt='Call mcp__pisb_probe__verify exactly once with empty arguments. After its result, reply with exactly PISB_CLAUDE_TOOL_OK_1618 and nothing else. Do not use any other operational tool.'
        wanted='pisb_claude_tool_ok_1618';max_turns='3';allowed=['--allowedTools','mcp__pisb_probe__verify']
    native=['-p',prompt,'--model','sonnet','--effort','low','--tools','',
      '--no-session-persistence','--output-format','stream-json','--verbose','--max-turns',max_turns,
      '--max-budget-usd','0.50','--setting-sources','user','--strict-mcp-config','--mcp-config',json.dumps(mcp),
      '--permission-mode','dontAsk',*allowed]
    name='pisb-claude-smoke-'+uuid.uuid4().hex
    command=['sbx','run','--rm','--name',name,'--cpus','10','--memory','24g','--pull','never',str(kit),
      str(WORKSPACE),'-e','PISB_EXPECTED_CLAUDE_ID='+identifier,'-e','PISB_CLAUDE_SAFE_REPORT='+str(guard_report),'--',*native]
    baseline={r['name']:r['id'] for r in inventory()}
    pid,fd=pty.fork()
    if pid==0:os.environ['TERM']='xterm-256color';os.execvp(command[0],command)
    fcntl.ioctl(fd,termios.TIOCSWINSZ,struct.pack('HHHH',35,180,0,0))
    output=bytearray();observed=None;finished=False;poll=0;deadline=time.monotonic()+180
    try:
        while time.monotonic()<deadline:
            ready,_,_=select.select([fd],[],[],0.2)
            if ready:
                try:chunk=os.read(fd,65536)
                except OSError as exc:
                    if exc.errno==errno.EIO:finished=True;break
                    raise
                if not chunk:finished=True;break
                output.extend(chunk)
            if observed is None and time.monotonic()>=poll:
                observed=next((r for r in inventory() if r['name']==name),None);poll=time.monotonic()+0.4
        if not finished:os.kill(pid,signal.SIGTERM);raise RuntimeError('Owned Claude test timed out; inspect before cleanup')
        _,status=os.waitpid(pid,0);rc=os.waitstatus_to_exitcode(status)
        final={r['name']:r['id'] for r in inventory()}
        assert name not in final and all(final.get(k)==v for k,v in baseline.items()),'Cleanup/unrelated guest mismatch'
        text=re.sub(r'\x1b\[[0-?]*[ -/]*[@-~]','',output.decode(errors='replace'))
        verified='PISB_CLAUDE_PLACEHOLDER_VERIFIED' in text and guard_report.exists()
        events=[]
        for line in text.splitlines():
            start=line.find('{')
            if start<0:continue
            try:event,_=json.JSONDecoder().raw_decode(line[start:])
            except ValueError:continue
            if isinstance(event,dict):events.append(event)
        results=[e for e in events if e.get('type')=='result']
        result=results[-1] if results else {}
        safe={'phase':phase,'placeholderVerified':verified,'processExit':rc,'resultPresent':bool(results),
          'resultSuccess':result.get('subtype')=='success' and result.get('is_error') is False,'removed':True}
        if not safe['resultSuccess']:
            safe['diagnosticFlags']={
              'tlsFailure':any(x in text.lower() for x in ['certificate','unable_to_verify','cert_has_expired']),
              'authenticationFailure':any(x in text.lower() for x in ['authentication_error','invalid oauth','invalid bearer','401']),
              'policyConflict':any(x in text.lower() for x in ['forceloginmethod','login method','requires a claude.ai']),
              'mcpFailure':'mcp' in text.lower() and 'failed' in text.lower()}
            print(json.dumps(safe,indent=2));raise RuntimeError('Claude did not succeed; arbitrary output/errors withheld')
        assert verified and rc==0
        mode=json.loads(guard_report.read_text())
        assert mode=={'placeholderVerified':True,'authMethod':'oauth_token','apiProvider':'firstParty','noInheritedApiKey':True}
        calls=[]
        for event in events:
            if event.get('type')=='assistant':
                for item in event.get('message',{}).get('content',[]):
                    if item.get('type')=='tool_use':calls.append(item.get('name'))
        operational=[n for n in calls if n!='EndConversation']
        assert operational==([] if phase=='simple' else ['mcp__pisb_probe__verify']),'Unexpected operational tool count'
        assert str(result.get('result','')).strip().lower()==wanted,'Unexpected reply; arbitrary output withheld'
        assert observed and observed['cpus']==10 and observed['memory_mib']==24576
        safe.update({'name':name,'id':observed['id'],'cpus':10,'memoryMiB':24576,'authMethod':'oauth_token',
          'apiProvider':'firstParty','reply':str(result['result']).strip(),'tools':operational,
          'models':list(result.get('modelUsage',{})),'effortRequested':'low'})
        print(json.dumps(safe,indent=2));return safe
    finally:os.close(fd)


def main():
    seed=json.loads((ROOT/'.run/auth/claude-placeholder-id.json').read_text());identifier=seed['id']
    assert re.fullmatch(r'[a-f0-9]{32}',identifier)
    names=subprocess.check_output(['sbx','secret','ls','--quiet'],text=True,timeout=15).splitlines()
    assert 'sk-ant-oat01-pisb-'+identifier in names and 'anthropic' not in names,'Expected OAuth-only secret NAME missing/conflicting'
    kit=prepare_kit();subprocess.run(['sbx','kit','validate',str(kit),'--offline'],check=True)
    tests=[]
    for phase in ('simple','tool'):tests.append(run_phase(phase,identifier,kit))
    report={'result':'PASS','tests':tests,'realCredentialReadOrLoggedByAssistant':False,
      'actualTokenExpiryBoundaryTested':False,'modelAccessVerified':True,'nativeClaudeVersion':'2.1.317'}
    (ROOT/'.run/checks/claude-auth-live.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))


if __name__=='__main__':main()

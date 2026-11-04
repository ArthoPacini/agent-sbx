#!/usr/bin/env python3
"""Explicit REAL legacy subscription tests; only safe metadata leaves each guest."""
import errno,fcntl,json,os,pty,runpy,select,signal,struct,subprocess,termios,time
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
WORKSPACE=ROOT/'checks/codex-project'
RUNNER=runpy.run_path(str(ROOT/'bin/pisb-run'))
RENDERER=runpy.run_path(str(ROOT/'bin/pisb-prepare-kit'))
BROKER=runpy.run_path(str(ROOT/'bin/pisb-register-codex'))


def inventory():
    result=subprocess.run(['sbx','ls','--json'],capture_output=True,text=True,timeout=15)
    if result.returncode:raise RuntimeError('Inventory unavailable; diagnose before retry')
    return json.loads(result.stdout)


def prepare_kit():
    spec=RENDERER['render_spec'](ROOT,'pi-commandcode')
    spec['name']='pi-codex-auth-smoke'
    spec['sandbox']['entrypoint']=['bash','-c',
      'node /home/agent/.local/share/pisb/codex-bootstrap.mjs && exec pi --extension ./codex-probe.ts --extension /opt/pi-commandcode/index.ts "$@"','pisb-codex-smoke']
    if 'chatgpt.com:443' not in spec['permissions']['network']['allow']:
        spec['permissions']['network']['allow'].append('chatgpt.com:443')
    files=spec.setdefault('setup',{}).setdefault('files',[])
    files[:]=[f for f in files if f['path'] not in {
        '/home/agent/.local/share/pisb/codex-bootstrap.mjs','/home/agent/.pi/agent/settings.json'}]
    files.extend([
      {'path':'/home/agent/.local/share/pisb/codex-bootstrap.mjs','content':(ROOT/'guest/codex-bootstrap.mjs').read_text(),'mode':'0600'},
      {'path':'/home/agent/.pi/agent/settings.json','content':json.dumps({'transport':'sse',
        'retry':{'enabled':False,'maxRetries':0,'provider':{'maxRetries':0}},
        'compaction':{'enabled':False},'cacheWarming':'off'}),'mode':'0600'}])
    target=ROOT/'.run/kits/pi-codex-auth-smoke';target.mkdir(parents=True,exist_ok=True)
    (target/'spec.yaml').write_text(json.dumps(spec,indent=2)+'\n')
    return target


def run_phase(phase,identifier,kit,defaults):
    report_path=WORKSPACE/f'auth-report-{phase}.json'
    if report_path.exists():report_path.unlink()  # Only our safe test report.
    if phase=='simple':
        prompt='Do not use tools. Reply with exactly these four words and nothing else: Legacy Codex sandbox OK'
        tool_args=['--no-tools'];wanted='legacy codex sandbox ok'
    else:
        prompt='Call pisb_codex_probe exactly once with empty arguments. After its result, reply with exactly the returned text and nothing else.'
        tool_args=['--tools','pisb_codex_probe'];wanted='pisb_codex_tool_ok_3141'
    args=[str(WORKSPACE),'-e','PISB_CODEX_REQUIRED=1','-e',f'PISB_EXPECTED_CODEX_ID={identifier}',
      '-e',f'PISB_AUTH_SMOKE_PHASE={phase}','--','--model','openai-codex/gpt-6.1-sol',
      '--thinking','low','--mode','json','--offline','--no-session','--no-extensions',
      '--no-skills','--no-prompt-templates',*tool_args,'--print',prompt]
    command=RUNNER['build_command'](ROOT,'pi',args,defaults)
    command[command.index(str(ROOT/'.run/kits/pi-commandcode'))]=str(kit)
    name=command[command.index('--name')+1]
    baseline={r['name']:r['id'] for r in inventory()}
    pid,fd=pty.fork()
    if pid==0:
        os.environ['TERM']='xterm-256color';os.execvp(command[0],command)
    fcntl.ioctl(fd,termios.TIOCSWINSZ,struct.pack('HHHH',35,180,0,0))
    output=bytearray();observed=None;next_poll=0;finished=False;deadline=time.monotonic()+150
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
            if observed is None and time.monotonic()>=next_poll:
                observed=next((r for r in inventory() if r['name']==name),None);next_poll=time.monotonic()+0.4
        if not finished:
            os.kill(pid,signal.SIGTERM)
            raise RuntimeError(f'Owned test timed out: {name}; inventory before any cleanup')
        _,status=os.waitpid(pid,0);rc=os.waitstatus_to_exitcode(status)
        final={r['name']:r['id'] for r in inventory()}
        assert name not in final,'Owned --rm guest not removed'
        assert all(final.get(k)==v for k,v in baseline.items()),'Unrelated guest changed'
        guard=b'PISB_CODEX_MASK_VERIFIED' in output
        if not report_path.exists():raise RuntimeError(f'No safe report; mask guard={guard}; process exit={rc}; arbitrary output withheld')
        report=json.loads(report_path.read_text())
        print(json.dumps({'phase':phase,'safeProbe':report,'maskGuard':guard,'exit':rc,'removed':True},indent=2))
        assert guard and report['placeholderVerified']
        assert report['provider']=='openai-codex' and report['model']=='gpt-6.1-sol' and report['thinking']=='low'
        assert report['statuses'] and all(s==200 for s in report['statuses']),'Non-success response; raw errors withheld'
        assert '/backend-api/codex/responses' in report['paths'],'Expected native SSE route not observed'
        assert report['toolCalls']==(0 if phase=='simple' else 1)
        assert set(report['activeTools'])==(set() if phase=='simple' else {'pisb_codex_probe'})
        messages=[]
        for raw in bytes(output).split(b'\n'):
            start=raw.find(b'{')
            if start<0:continue
            try:event,_=json.JSONDecoder().raw_decode(raw[start:].decode('utf8'))
            except(ValueError,UnicodeError):continue
            if event.get('type')=='message_end' and event.get('message',{}).get('role')=='assistant':messages.append(event['message'])
        assert messages,'No assistant result'
        message=messages[-1]
        assert message.get('stopReason')=='stop','Assistant did not complete normally; details withheld'
        text=''.join(p.get('text','') for p in message.get('content',[]) if p.get('type')=='text').strip()
        assert text.lower()==wanted,'Unexpected reply; arbitrary output withheld'
        assert rc==0 and observed and observed['cpus']==10 and observed['memory_mib']==24576
        return {'phase':phase,'name':name,'id':observed['id'],'cpus':10,'memoryMiB':24576,
          'reply':text,'provider':report['provider'],'model':report['model'],'thinking':report['thinking'],
          'paths':report['paths'],'statuses':report['statuses'],'toolCalls':report['toolCalls'],
          'placeholderVerified':True,'removed':True}
    finally:os.close(fd)


def main():
    identifier=BROKER['read_identifier']();masked=BROKER['placeholders'](identifier)
    names=subprocess.check_output(['sbx','secret','ls','--quiet'],text=True,timeout=15).splitlines()
    assert all(p in names for p in masked.values()),'Both registered secret NAMES must match public masks'
    kit=prepare_kit();subprocess.run(['sbx','kit','validate',str(kit),'--offline'],check=True)
    results=[]
    for phase in ('simple','tool'):results.append(run_phase(phase,identifier,kit,RUNNER['load_defaults'](ROOT)))
    report={'result':'PASS','tests':results,'realCredentialOrAccountValueReadByAssistant':False,
      'actualHostRefreshExpiryBoundaryTested':False,'host':'chatgpt.com','credentialType':'oauth','sourceProvider':'openai-codex'}
    (ROOT/'.run/checks/codex-auth-live.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))


if __name__=='__main__':main()

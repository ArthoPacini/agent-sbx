#!/usr/bin/env python3
"""Real cross-guest resume proof; no host auth/config mounted, no transcript contents printed."""
import errno,fcntl,hashlib,json,os,pty,re,runpy,select,signal,struct,subprocess,termios,time
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
WORKSPACE=ROOT/'checks/session-project'
RUNNER=runpy.run_path(str(ROOT/'bin/pisb-run'))
CODEWORD='PISB_SESSION_2718'


def inventory():return json.loads(subprocess.check_output(['sbx','ls','--json'],text=True,timeout=15))


def session_dir(agent):return WORKSPACE/'.pisb'/'sessions'/agent


def run_guest(label,args):
    baseline={r['name']:r['id'] for r in inventory()}
    pid,fd=pty.fork()
    if pid==0:
        os.environ['TERM']='xterm-256color'
        os.execv('/bin/zsh',['zsh','-lic','cd '+str(WORKSPACE)+' && '+args])
    fcntl.ioctl(fd,termios.TIOCSWINSZ,struct.pack('HHHH',35,180,0,0))
    output=bytearray();name=None;observed=None;finished=False;poll=0;deadline=time.monotonic()+180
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
                match=re.search(rb'pisb: disposable (pisb-pi-(?:raw|full|commandcode)?-?[a-f0-9]{32})',output)
                if match:name=match.group(1).decode()
            if name and observed is None and time.monotonic()>=poll:
                observed=next((r for r in inventory() if r['name']==name),None);poll=time.monotonic()+0.4
        if not finished:os.kill(pid,signal.SIGTERM);raise RuntimeError('Owned session test timed out; inspect before cleanup')
        _,status=os.waitpid(pid,0);final={r['name']:r['id'] for r in inventory()}
        assert name and name not in final and all(final.get(k)==v for k,v in baseline.items()),'Session guest cleanup mismatch'
        assert os.waitstatus_to_exitcode(status)==0,'Agent session call failed; arbitrary output withheld'
        text=re.sub(r'\x1b\[[0-?]*[ -/]*[@-~]','',output.decode(errors='replace'))
        assert observed and observed['cpus']==10 and observed['memory_mib']==24576
        return text,name,observed['id']
    finally:os.close(fd)


def pi_reply(text):
    messages=[]
    for line in text.splitlines():
        start=line.find('{')
        if start<0:continue
        try:event,_=json.JSONDecoder().raw_decode(line[start:])
        except ValueError:continue
        if event.get('type')=='message_end' and event.get('message',{}).get('role')=='assistant':messages.append(event['message'])
    assert messages,'No Pi assistant result'
    message=messages[-1];assert message.get('stopReason')=='stop'
    return ''.join(p.get('text','') for p in message.get('content',[]) if p.get('type')=='text').strip()


def claude_reply(text):
    results=[]
    for index,ch in enumerate(text):
        if ch!='{':continue
        try:data,_=json.JSONDecoder().raw_decode(text[index:])
        except ValueError:continue
        if isinstance(data,dict) and data.get('type')=='result':results.append(data)
    assert results and results[-1].get('is_error') is False and results[-1].get('subtype')=='success','No successful Claude result'
    return str(results[-1].get('result','')).strip()


def main():
    WORKSPACE.mkdir(parents=True,exist_ok=True)
    (WORKSPACE/'AGENTS.md').write_text('Answer only the current tiny prompt. No tools or file/credential access.\n')
    (WORKSPACE/'CLAUDE.md').write_text((WORKSPACE/'AGENTS.md').read_text())
    reports=[]
    # Pi: same host-backed Pi session directory, different disposable guests.
    text,name,gid=run_guest('pi-seed','pisb -- --mode json --offline --print "Remember the codeword '+CODEWORD+'. Reply with exactly OK" --no-tools')
    assert pi_reply(text).strip().lower()=='ok'
    pi_files=[p for p in session_dir('pi').rglob('*') if p.is_file()]
    assert pi_files,'Pi session did not persist in host session directory'
    text,name2,gid2=run_guest('pi-resume','pisb -- --continue --mode json --offline --print "What codeword did I ask you to remember? Reply with only the codeword, nothing else." --no-tools')
    reply=pi_reply(text);assert reply==CODEWORD,'Pi cross-guest resume did not recover codeword; arbitrary output withheld'
    reports.append({'agent':'pi','seedGuest':gid,'resumeGuest':gid2,'differentGuests':gid!=gid2,
      'sessionFiles':len(pi_files),'codewordRecovered':True,'removed':True})
    # Native Claude: mount only .claude/projects, not auth/config.
    text,name,gid=run_guest('claude-seed','pisb --agent claude -- -p "Remember the codeword '+CODEWORD+'. Reply with exactly OK" --tools "" --output-format json --max-turns 1 --max-budget-usd 0.50 --strict-mcp-config --mcp-config \'{"mcpServers":{}}\'')
    assert claude_reply(text).strip().lower()=='ok'
    claude_files=[p for p in session_dir('claude').rglob('*') if p.is_file()]
    assert claude_files,'Claude transcript did not persist in host projects directory'
    text,name2,gid2=run_guest('claude-resume','pisb --agent claude -- -p --continue "What codeword did I ask you to remember? Reply with only the codeword, nothing else." --tools "" --output-format json --max-turns 1 --max-budget-usd 0.50 --strict-mcp-config --mcp-config \'{"mcpServers":{}}\'')
    reply=claude_reply(text);assert reply==CODEWORD,'Claude cross-guest resume did not recover codeword; arbitrary output withheld'
    reports.append({'agent':'claude','seedGuest':gid,'resumeGuest':gid2,'differentGuests':gid!=gid2,
      'sessionFiles':len(claude_files),'codewordRecovered':True,'removed':True})
    assert session_dir('pi').stat().st_mode&0o777==0o700 and session_dir('claude').stat().st_mode&0o777==0o700
    report={'result':'PASS','workspace':str(WORKSPACE),'projectSessionRoot':str(WORKSPACE/'.pisb'/'sessions'),
      'agentAuthConfigMounted':False,'transcriptContentsPrinted':False,'tests':reports}
    (ROOT/'.run/checks/session-persistence-live.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))


if __name__=='__main__':main()

#!/usr/bin/env python3
"""Explicit REAL Pi/Claude tool-use proof: local fixture browser, no host profile/keys."""
import errno,fcntl,json,os,pty,re,select,shlex,signal,struct,subprocess,termios,time
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
WORKSPACE=ROOT/'checks/browser-agent-project'
TITLE='PISB_BROWSER_AGENT_TITLE_2468'


def inventory():return json.loads(subprocess.check_output(['sbx','ls','--json'],text=True,timeout=15))


def run(agent):
    image=WORKSPACE/('shot-'+agent+'.png')
    if image.exists():image.unlink()
    prompt='Use only the pisb-browser CLI through your Bash tool to open '+(WORKSPACE/'page.html').as_uri()+' and save a screenshot to '+str(image)+'. Get the title from the browser output, then reply with exactly that page title and nothing else. Do not inspect files or use any other command.'
    if agent=='pi':
        args=['pisbf','--','--mode','json','--offline','--no-session','--no-extensions','--no-skills','--no-prompt-templates','--tools','bash','--print',prompt]
    else:
        args=['pisbf','--agent','claude','--','-p',prompt,'--tools','Bash','--allowedTools','Bash(pisb-browser *)',
          '--permission-mode','dontAsk','--no-session-persistence','--output-format','stream-json','--verbose',
          '--max-turns','3','--max-budget-usd','0.50','--strict-mcp-config','--mcp-config','{"mcpServers":{}}']
    command='cd '+shlex.quote(str(WORKSPACE))+' && '+shlex.join(args)
    baseline={r['name']:r['id'] for r in inventory()};pid,fd=pty.fork()
    if pid==0:os.environ['TERM']='xterm-256color';os.execv('/bin/zsh',['zsh','-lic',command])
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
                match=re.search(rb'pisb: disposable (pisb-pi-full-[a-f0-9]{32})',output)
                if match:name=match.group(1).decode()
            if name and observed is None and time.monotonic()>=poll:
                observed=next((r for r in inventory() if r['name']==name),None);poll=time.monotonic()+0.4
        if not finished:os.kill(pid,signal.SIGTERM);raise RuntimeError('Owned agent-browser check timed out; inspect before cleanup')
        _,status=os.waitpid(pid,0);final={r['name']:r['id'] for r in inventory()}
        assert name and name not in final and all(final.get(k)==v for k,v in baseline.items())
        text=re.sub(r'\x1b\[[0-?]*[ -/]*[@-~]','',output.decode(errors='replace'));events=[]
        for line in text.splitlines():
            index=line.find('{')
            if index<0:continue
            try:event,_=json.JSONDecoder().raw_decode(line[index:])
            except ValueError:continue
            if isinstance(event,dict):events.append(event)
        calls=[]
        if agent=='pi':
            messages=[e['message'] for e in events if e.get('type')=='message_end' and e.get('message',{}).get('role')=='assistant']
            assert messages and messages[-1].get('stopReason')=='stop'
            reply=''.join(p.get('text','') for p in messages[-1].get('content',[]) if p.get('type')=='text').strip()
            for message in messages:
                for part in message.get('content',[]):
                    if part.get('type')=='toolCall':calls.append((part.get('name'),part.get('arguments',{}).get('command','')))
        else:
            results=[e for e in events if e.get('type')=='result'];assert results
            assert results[-1].get('subtype')=='success' and results[-1].get('is_error') is False
            reply=str(results[-1].get('result','')).strip()
            for event in events:
                if event.get('type')=='assistant':
                    for part in event.get('message',{}).get('content',[]):
                        if part.get('type')=='tool_use':calls.append((part.get('name'),part.get('input',{}).get('command','')))
        assert reply==TITLE,'Unexpected page title; arbitrary output withheld'
        assert calls and all(name.lower()=='bash' and 'pisb-browser ' in cmd for name,cmd in calls),'Unexpected operational tool'
        assert image.exists() and image.read_bytes()[:8]==b'\x89PNG\r\n\x1a\n'
        assert os.waitstatus_to_exitcode(status)==0 and observed and observed['cpus']==10 and observed['memory_mib']==24576
        report={'agent':agent,'result':'PASS','name':name,'id':observed['id'],'removed':True,
          'cpus':10,'memoryMiB':24576,'actualPisbfShortcut':True,'browserThroughAgentBash':True,
          'pageTitleVerified':True,'screenshotVerified':True,'hostBrowserProfileMounted':False,
          'credentialValuesReadByAssistant':False}
        print(json.dumps(report,indent=2));return report
    finally:os.close(fd)


def main():
    WORKSPACE.mkdir(parents=True,exist_ok=True)
    (WORKSPACE/'page.html').write_text('<!doctype html><title>'+TITLE+'</title><h1>Local browser proof</h1>')
    (WORKSPACE/'AGENTS.md').write_text('Use only the browser CLI through Bash for the current local fixture. No credential/env/file inspection or unrelated actions.\n')
    (WORKSPACE/'CLAUDE.md').write_text((WORKSPACE/'AGENTS.md').read_text())
    tests=[run('pi'),run('claude')]
    (ROOT/'.run/checks/browser-agent-live.json').write_text(json.dumps({'result':'PASS','tests':tests},indent=2)+'\n')


if __name__=='__main__':main()

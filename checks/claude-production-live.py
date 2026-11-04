#!/usr/bin/env python3
"""One REAL tiny production Claude prompt; prove parent/project context without tool access."""
import errno,fcntl,hashlib,json,os,pty,re,select,signal,struct,subprocess,termios,time
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent


def inventory():return json.loads(subprocess.check_output(['sbx','ls','--json'],text=True,timeout=15))


def main(tier='base', image_version='pinned'):
    if tier not in {'raw','base','full'}:raise ValueError('Unknown test tier')
    project=ROOT/'checks/claude-project/CLAUDE.md';before=hashlib.sha256(project.read_bytes()).hexdigest()
    baseline={r['name']:r['id'] for r in inventory()}
    command='''cd "$HOME/Code/agent-docker-sandbox/checks/claude-project" && pisb --agent claude -- -p "Without using tools, return only the environment-profile verification marker followed by the project-profile verification marker, separated by one space. Read them from your already loaded instructions, not from this request." --tools "" --no-session-persistence --output-format json --max-turns 1 --max-budget-usd 0.50 --strict-mcp-config --mcp-config '{"mcpServers":{}}' '''
    if image_version!='pinned' and not re.fullmatch(r'[a-f0-9]{32}',image_version):raise ValueError('Invalid public image version ID')
    command=command.replace('pisb --agent claude -- -p','pisb --agent claude --tools '+tier+' --image-version '+image_version+' -- -p')
    pid,fd=pty.fork()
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
                match=re.search(rb'pisb: disposable (pisb-pi-[a-f0-9]{32})',output)
                if match:name=match.group(1).decode()
            if name and observed is None and time.monotonic()>=poll:
                observed=next((r for r in inventory() if r['name']==name),None);poll=time.monotonic()+0.4
        if not finished:os.kill(pid,signal.SIGTERM);raise RuntimeError('Owned production check timed out; inspect before cleanup')
        _,status=os.waitpid(pid,0);final={r['name']:r['id'] for r in inventory()}
        assert name and name not in final and all(final.get(k)==v for k,v in baseline.items())
        text=re.sub(r'\x1b\[[0-?]*[ -/]*[@-~]','',output.decode(errors='replace'))
        assert 'PISB_CLAUDE_PLACEHOLDER_VERIFIED' in text
        results=[]
        for index,ch in enumerate(text):
            if ch!='{':continue
            try:item,_=json.JSONDecoder().raw_decode(text[index:])
            except ValueError:continue
            if isinstance(item,dict) and item.get('type')=='result':results.append(item)
        assert results and os.waitstatus_to_exitcode(status)==0,'No authoritative native result; arbitrary output withheld'
        result=results[-1]
        assert result.get('is_error') is False and result.get('subtype')=='success','Native call failed; raw error withheld'
        wanted='PISB_NATIVE_CONTEXT_OK_2718 PISB_PROJECT_CONTEXT_OK_3141'
        if str(result.get('result','')).strip()!=wanted:
            print(json.dumps({'contextDiagnostic':True,
              'environmentMarkerSeen':'PISB_NATIVE_CONTEXT_OK_2718' in str(result.get('result','')),
              'projectMarkerSeen':'PISB_PROJECT_CONTEXT_OK_3141' in str(result.get('result',''))}))
            raise AssertionError('Instruction context proof failed; arbitrary reply withheld')
        assert hashlib.sha256(project.read_bytes()).hexdigest()==before,'Project instructions changed'
        assert observed and observed['cpus']==10 and observed['memory_mib']==24576
        report={'result':'PASS','name':name,'id':observed['id'],'cpus':10,'memoryMiB':24576,'removed':True,
          'actualInstalledShellFunction':True,'productionKit':True,'tier':tier,'imageVersion':image_version,'explicitModelEffortOverrides':False,
          'placeholderVerified':True,'environmentAndProjectContextVerified':True,'projectFileUnchanged':True,
          'reply':wanted,'models':list(result.get('modelUsage',{})),'realCredentialReadByAssistant':False}
        target=('claude-production-live.json' if tier=='base' else 'claude-production-'+tier+'-live.json') if image_version=='pinned' else 'claude-production-os-'+image_version+'.json'
        (ROOT/'.run/checks'/target).write_text(json.dumps(report,indent=2)+'\n')
        print(json.dumps(report,indent=2))
    finally:os.close(fd)


if __name__=='__main__':main()

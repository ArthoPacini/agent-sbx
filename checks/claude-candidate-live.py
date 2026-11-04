#!/usr/bin/env python3
"""Public version/FAKE auth-mode checks in one disposable candidate VM. NO model call."""
import errno,fcntl,json,os,pty,re,runpy,select,signal,struct,subprocess,termios,time
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
RUNNER=runpy.run_path(str(ROOT/'bin/pisb-run'))
RENDERER=runpy.run_path(str(ROOT/'bin/pisb-prepare-kit'))
IMAGE='docker.io/local/agent-sbx-base:claude-2.1.317-candidate'


def inventory():return json.loads(subprocess.check_output(['sbx','ls','--json'],text=True,timeout=15))


def main():
    workspace=ROOT/'checks/claude-project';workspace.mkdir(parents=True,exist_ok=True)
    spec=RENDERER['render_spec'](ROOT,'pi-commandcode')
    spec['name']='pi-claude-public-check';spec['sandbox']['image']=IMAGE
    spec['sandbox']['entrypoint']=['bash','-c',
      'unset ANTHROPIC_API_KEY ANTHROPIC_AUTH_TOKEN ANTHROPIC_OAUTH_TOKEN CLAUDE_CODE_USE_BEDROCK CLAUDE_CODE_USE_VERTEX CLAUDE_CODE_USE_FOUNDRY ANTHROPIC_PROFILE; '
      'export CLAUDE_CODE_OAUTH_TOKEN=sk-ant-oat01-pisb-public-placeholder-not-a-token DISABLE_TELEMETRY=1 DISABLE_ERROR_REPORTING=1 CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1; '
      'pi --version && claude --version && docker compose version && claude auth status','pisb-public-metadata']
    kit=ROOT/'.run/kits/pi-claude-public-check';kit.mkdir(parents=True,exist_ok=True)
    (kit/'spec.yaml').write_text(json.dumps(spec,indent=2)+'\n')
    subprocess.run(['sbx','kit','validate',str(kit),'--offline'],check=True)
    command=RUNNER['build_command'](ROOT,'pi',[str(workspace)],RUNNER['load_defaults'](ROOT))
    command[command.index(str(ROOT/'.run/kits/pi-commandcode'))]=str(kit)
    name=command[command.index('--name')+1];baseline={r['name']:r['id'] for r in inventory()}
    pid,fd=pty.fork()
    if pid==0:os.environ['TERM']='xterm-256color';os.execvp(command[0],command)
    fcntl.ioctl(fd,termios.TIOCSWINSZ,struct.pack('HHHH',35,180,0,0))
    output=bytearray();observed=None;finished=False;deadline=time.monotonic()+120;poll=0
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
        if not finished:os.kill(pid,signal.SIGTERM);raise RuntimeError('Owned metadata check timed out; inspect before cleanup')
        _,status=os.waitpid(pid,0)
        final={r['name']:r['id'] for r in inventory()}
        assert name not in final and all(final.get(k)==v for k,v in baseline.items())
        # Claude syntax-highlights auth-status JSON when attached to a terminal.
        text=re.sub(r'\x1b\[[0-?]*[ -/]*[@-~]','',output.decode(errors='replace'))
        assert os.waitstatus_to_exitcode(status)==0 and '2.1.317 (Claude Code)' in text and '1.4.0' in text
        assert re.search(r'Docker Compose version v?5\.6\.1',text)
        candidates=[]
        for index,character in enumerate(text):
            if character!='{':continue
            try:data,_=json.JSONDecoder().raw_decode(text[index:])
            except ValueError:continue
            if isinstance(data,dict) and 'authMethod' in data:candidates.append(data)
        assert candidates and candidates[-1]['authMethod']=='oauth_token' and candidates[-1]['apiProvider']=='firstParty'
        assert observed and observed['cpus']==10 and observed['memory_mib']==24576
        report={'result':'PASS','name':name,'id':observed['id'],'cpus':10,'memoryMiB':24576,
          'piVersion':'1.4.0','claudeVersion':'2.1.317','composeVersion':'5.6.1',
          'dummyOnlyAuthMethod':'oauth_token','apiProvider':'firstParty','removed':True,
          'realClaudeCredential':False,'modelRequests':0,'productionImageChanged':False}
        (ROOT/'.run/checks/claude-candidate-live.json').write_text(json.dumps(report,indent=2)+'\n')
        print(json.dumps(report,indent=2))
    finally:os.close(fd)


if __name__=='__main__':main()

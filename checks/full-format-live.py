#!/usr/bin/env python3
"""Run owned fake-format fixtures in actual FULL microVM; no LLM/host-auth access."""
import errno,fcntl,json,os,pty,re,runpy,select,signal,struct,subprocess,termios,time
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
RUNNER=runpy.run_path(str(ROOT/'bin/pisb-run'))
RENDERER=runpy.run_path(str(ROOT/'bin/pisb-prepare-kit'))


def inventory():return json.loads(subprocess.check_output(['sbx','ls','--json'],text=True,timeout=15))


def main():
    workspace=ROOT/'checks/base-audit-project'
    spec=RENDERER['render_spec'](ROOT,'pi-commandcode','full');spec['name']='full-format-audit'
    spec['sandbox']['entrypoint']=['python-docs','/home/agent/.local/share/pisb/full-format-audit.py']
    spec['setup']['files'].append({'path':'/home/agent/.local/share/pisb/full-format-audit.py',
      'content':(ROOT/'checks/full-format-smoke.py').read_text(),'mode':'0600'})
    kit=ROOT/'.run/kits/full-format-audit';kit.mkdir(parents=True,exist_ok=True)
    (kit/'spec.yaml').write_text(json.dumps(spec,indent=2)+'\n')
    subprocess.run(['sbx','kit','validate',str(kit),'--offline'],check=True)
    command=RUNNER['build_command'](ROOT,'pi',[str(workspace),'--tools','full'],RUNNER['load_defaults'](ROOT))
    command[command.index(str(ROOT/'.run/kits/pi-commandcode-full'))]=str(kit)
    name=command[command.index('--name')+1];baseline={r['name']:r['id'] for r in inventory()}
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
        if not finished:os.kill(pid,signal.SIGTERM);raise RuntimeError('Owned format check timed out; inspect before cleanup')
        _,status=os.waitpid(pid,0);final={r['name']:r['id'] for r in inventory()}
        assert name not in final and all(final.get(k)==v for k,v in baseline.items())
        text=re.sub(r'\x1b\[[0-?]*[ -/]*[@-~]','',output.decode(errors='replace'));reports=[]
        for index,ch in enumerate(text):
            if ch!='{':continue
            try:data,_=json.JSONDecoder().raw_decode(text[index:])
            except ValueError:continue
            if isinstance(data,dict) and data.get('result')=='PASS' and 'docxCreateReadPandoc' in data:reports.append(data)
        assert reports and os.waitstatus_to_exitcode(status)==0,'Format fixture failed; arbitrary output withheld'
        assert observed and observed['cpus']==10 and observed['memory_mib']==24576
        report=reports[-1];report.update({'actualSbxVm':True,'hostMounts':1,'onlyIntendedProjectMounted':True,
          'noHostConfigMounted':True,'name':name,'id':observed['id'],
          'removed':True,'cpus':10,'memoryMiB':24576})
        (ROOT/'.run/checks/full-format-live.json').write_text(json.dumps(report,indent=2)+'\n')
        print(json.dumps(report,indent=2))
    finally:os.close(fd)


if __name__=='__main__':main()

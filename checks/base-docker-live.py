#!/usr/bin/env python3
"""No LLM calls: prove private engine, nested project bind/write, cleanup. Public busybox pull."""
import errno,fcntl,hashlib,json,os,pty,runpy,select,signal,struct,subprocess,termios,time
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
RUNNER=runpy.run_path(str(ROOT/'bin/pisb-run'))
RENDERER=runpy.run_path(str(ROOT/'bin/pisb-prepare-kit'))


def inventory():return json.loads(subprocess.check_output(['sbx','ls','--json'],text=True,timeout=15))


def main():
    workspace=ROOT/'checks/base-audit-project';workspace.mkdir(parents=True,exist_ok=True)
    (workspace/'canary.txt').write_text('PISB_PUBLIC_NESTED_DOCKER_CANARY\n')
    reportfile=workspace/'docker-report.json';written=workspace/'nested-result.txt'
    for p in (reportfile,written):
        if p.exists():p.unlink()  # Only our owned harmless fixture outputs.
    program='''import json,subprocess,hashlib,os
from pathlib import Path
server=subprocess.check_output(['docker','info','--format','{{.ID}}'],text=True,timeout=20).strip()
version=subprocess.check_output(['docker','version','--format','{{.Server.Version}}'],text=True,timeout=20).strip()
compose=subprocess.check_output(['docker','compose','version','--short'],text=True,timeout=10).strip()
workspace=Path.cwd()
subprocess.run(['docker','run','--rm','--user',str(os.getuid())+':'+str(os.getgid()),
 '--mount','type=bind,src='+str(workspace)+',dst=/work','-w','/work','busybox:1.37.0',
 'sh','-c','test "$(cat canary.txt)" = PISB_PUBLIC_NESTED_DOCKER_CANARY && printf PISB_NESTED_WRITE_OK > nested-result.txt'],check=True,timeout=90)
assert Path('nested-result.txt').read_text()=='PISB_NESTED_WRITE_OK'
assert Path('nested-result.txt').stat().st_uid==os.getuid()
Path('docker-report.json').write_text(json.dumps({'serverIdHash':hashlib.sha256(server.encode()).hexdigest(),
 'serverVersion':version,'composeVersion':compose,'nestedBindAndWriteVerified':True,
 'nestedContainerAgentUid':True,'realModelRequests':0},indent=2)+'\\n')
'''
    spec=RENDERER['render_spec'](ROOT,'pi-commandcode')
    spec['name']='base-private-docker-audit';spec['sandbox']['entrypoint']=['python3','/home/agent/.local/share/pisb/docker-audit.py']
    spec['setup']['files'].append({'path':'/home/agent/.local/share/pisb/docker-audit.py','content':program,'mode':'0600'})
    kit=ROOT/'.run/kits/base-private-docker-audit';kit.mkdir(parents=True,exist_ok=True)
    (kit/'spec.yaml').write_text(json.dumps(spec,indent=2)+'\n')
    subprocess.run(['sbx','kit','validate',str(kit),'--offline'],check=True)
    host_id=subprocess.check_output(['docker','info','--format','{{.ID}}'],text=True,timeout=20).strip()
    command=RUNNER['build_command'](ROOT,'pi',[str(workspace)],RUNNER['load_defaults'](ROOT))
    command[command.index(str(ROOT/'.run/kits/pi-commandcode'))]=str(kit)
    name=command[command.index('--name')+1];baseline={r['name']:r['id'] for r in inventory()}
    pid,fd=pty.fork()
    if pid==0:os.environ['TERM']='xterm-256color';os.execvp(command[0],command)
    fcntl.ioctl(fd,termios.TIOCSWINSZ,struct.pack('HHHH',35,180,0,0))
    output=bytearray();observed=None;finished=False;poll=0;deadline=time.monotonic()+150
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
        if not finished:os.kill(pid,signal.SIGTERM);raise RuntimeError('Owned audit timed out; inspect before cleanup')
        _,status=os.waitpid(pid,0);final={r['name']:r['id'] for r in inventory()}
        assert name not in final and all(final.get(k)==v for k,v in baseline.items())
        assert os.waitstatus_to_exitcode(status)==0 and reportfile.exists(),'Docker audit failed; arbitrary output withheld'
        report=json.loads(reportfile.read_text())
        assert report.pop('serverIdHash')!=hashlib.sha256(host_id.encode()).hexdigest(),'Engine not private'
        assert written.read_text()=='PISB_NESTED_WRITE_OK'
        assert observed and observed['cpus']==10 and observed['memory_mib']==24576
        report.update({'result':'PASS','privateEngineDistinctFromHost':True,'name':name,'id':observed['id'],
          'cpus':10,'memoryMiB':24576,'removed':True,'basePackagesInstalled':False})
        (ROOT/'.run/checks/base-docker-live.json').write_text(json.dumps(report,indent=2)+'\n')
        print(json.dumps(report,indent=2))
    finally:os.close(fd)


if __name__=='__main__':main()

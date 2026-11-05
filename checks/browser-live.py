#!/usr/bin/env python3
"""Owned full-browser VM: local interaction + strict external HTTPS, NO model/auth data."""
import errno,fcntl,json,os,pty,re,runpy,select,signal,struct,subprocess,termios,time
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
RUNNER=runpy.run_path(str(ROOT/'bin/pisb-run'))
RENDERER=runpy.run_path(str(ROOT/'bin/pisb-prepare-kit'))
IMAGE='docker.io/local/agent-sbx-full:browser-v3'


def inventory():return json.loads(subprocess.check_output(['sbx','ls','--json'],text=True,timeout=15))


def main():
    program=(ROOT/'checks/browser-smoke.py').read_text()+'''
r=subprocess.run(['pisb-browser','https://example.com','--text-limit','200'],capture_output=True,text=True,timeout=60)
if r.returncode:
    print(json.dumps({'safeBrowserDiagnostic':True,'tlsError':'ERR_CERT' in r.stderr,
      'proxyError':'ERR_PROXY' in r.stderr,'timeout':'Timeout' in r.stderr,'trustSetupError':'certutil' in r.stderr}))
    raise RuntimeError('External browser HTTPS check failed; error details withheld')
data=json.loads(r.stdout)
assert data['status']==200 and data['title']=='Example Domain' and data['tlsVerification'] is True
print(json.dumps({'result':'PASS','externalHttpsVerified':True,'localInteractionVerified':True,
  'strictTls':True,'guestAdditionalCaCount':data['guestAdditionalCaCount'],
  'hostBrowserOrProfileMounted':False,'realModelRequests':0}))
'''
    spec=RENDERER['render_spec'](ROOT,'pi-commandcode','full');spec['name']='full-browser-audit'
    spec['sandbox']['image']=IMAGE;spec['sandbox']['entrypoint']=['python-docs','/home/agent/.local/share/pisb/browser-audit.py']
    spec['setup']['files'].append({'path':'/home/agent/.local/share/pisb/browser-audit.py','content':program,'mode':'0600'})
    kit=ROOT/'.run/kits/full-browser-audit';kit.mkdir(parents=True,exist_ok=True);(kit/'spec.yaml').write_text(json.dumps(spec,indent=2)+'\n')
    subprocess.run(['sbx','kit','validate',str(kit),'--offline'],check=True)
    command=RUNNER['build_command'](ROOT,'pi',[str(ROOT/'checks/base-audit-project'),'--tools','full'],RUNNER['load_defaults'](ROOT))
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
        if not finished:os.kill(pid,signal.SIGTERM);raise RuntimeError('Owned browser check timed out; inspect before cleanup')
        _,status=os.waitpid(pid,0);final={r['name']:r['id'] for r in inventory()}
        assert name not in final and all(final.get(k)==v for k,v in baseline.items())
        text=re.sub(r'\x1b\[[0-?]*[ -/]*[@-~]','',output.decode(errors='replace'));reports=[]
        for index,ch in enumerate(text):
            if ch!='{':continue
            try:data,_=json.JSONDecoder().raw_decode(text[index:])
            except ValueError:continue
            if not isinstance(data,dict):continue
            if data.get('safeBrowserDiagnostic'):print(json.dumps(data))
            if data.get('result')=='PASS' and data.get('externalHttpsVerified'):reports.append(data)
        assert reports and os.waitstatus_to_exitcode(status)==0,'Browser verification failed; arbitrary output withheld'
        assert observed and observed['cpus']==10 and observed['memory_mib']==24576
        report=reports[-1];report.update({'actualSbxVm':True,'name':name,'id':observed['id'],'removed':True,
          'cpus':10,'memoryMiB':24576})
        (ROOT/'.run/checks/browser-live.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
    finally:os.close(fd)


if __name__=='__main__':main()

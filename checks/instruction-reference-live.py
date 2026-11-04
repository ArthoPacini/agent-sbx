#!/usr/bin/env python3
"""No model calls: verify lean parent profile and selected reference files in owned VMs."""
import errno,fcntl,hashlib,json,os,pty,re,runpy,select,signal,struct,subprocess,termios,time
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
RENDERER=runpy.run_path(str(ROOT/'bin/pisb-prepare-kit'))
RUNNER=runpy.run_path(str(ROOT/'bin/pisb-run'))


def inventory():return json.loads(subprocess.check_output(['sbx','ls','--json'],text=True,timeout=15))


def check(flavor,tier):
    workspace=ROOT/'checks/instruction-audit-project';workspace.mkdir(parents=True,exist_ok=True)
    project=workspace/('CLAUDE.md' if flavor=='claude' else 'AGENTS.md')
    if not project.exists():project.write_text('PISB_PROJECT_INSTRUCTIONS_UNCHANGED\n')
    before=hashlib.sha256(project.read_bytes()).hexdigest()
    spec=RENDERER['render_spec'](ROOT,flavor,tier)
    content=spec['agentInstructions']['content'];filename=spec['agentInstructions']['filename']
    docs={f['path']:hashlib.sha256(f['content'].encode()).hexdigest() for f in spec['setup']['files'] if '/pisb/reference/' in f['path']}
    program='''from pathlib import Path
import hashlib,json
content=CONTENT
profile=Path.cwd().parent/FILENAME
text=profile.read_text()
assert content in text
references=REFERENCES
for name,expected in references.items():
 p=Path(name);assert p.is_file();assert hashlib.sha256(p.read_bytes()).hexdigest()==expected
 assert p.read_text().strip() not in text
print(json.dumps({'result':'PASS','customChars':len(content),'referencesVerified':len(references),
 'leanParentProfileVerified':True,'longReferencesNotInlined':True,'realModelCalls':0}))
'''.replace('CONTENT',repr(content)).replace('FILENAME',repr(filename)).replace('REFERENCES',repr(docs))
    spec['name']='instruction-reference-'+flavor+'-'+tier
    spec['sandbox']['entrypoint']=['python3','/home/agent/pisb-instruction-audit.py']
    spec['setup']['files'].append({'path':'/home/agent/pisb-instruction-audit.py','content':program,'mode':'0600'})
    kit=ROOT/'.run/kits'/spec['name'];kit.mkdir(parents=True,exist_ok=True)
    (kit/'spec.yaml').write_text(json.dumps(spec,indent=2)+'\n')
    subprocess.run(['sbx','kit','validate',str(kit),'--offline'],check=True)
    command=RUNNER['build_command'](ROOT,'pi',[str(workspace),'--tools',tier],RUNNER['load_defaults'](ROOT))
    selection=RUNNER['parse_selection']('pi',['--tools',tier],RUNNER['load_defaults'](ROOT))
    command[command.index(str(ROOT/'.run/kits'/RUNNER['runtime_kit'](selection)))]=str(kit)
    name=command[command.index('--name')+1];baseline={r['name']:r['id'] for r in inventory()}
    pid,fd=pty.fork()
    if pid==0:os.environ['TERM']='xterm-256color';os.execvp(command[0],command)
    fcntl.ioctl(fd,termios.TIOCSWINSZ,struct.pack('HHHH',35,180,0,0))
    output=bytearray();done=False;deadline=time.monotonic()+120
    try:
        while time.monotonic()<deadline:
            ready,_,_=select.select([fd],[],[],0.2)
            if ready:
                try:chunk=os.read(fd,65536)
                except OSError as exc:
                    if exc.errno==errno.EIO:done=True;break
                    raise
                if not chunk:done=True;break
                output.extend(chunk)
        if not done:os.kill(pid,signal.SIGTERM);raise RuntimeError('Owned instruction audit timed out; inspect before cleanup')
        _,status=os.waitpid(pid,0);final={r['name']:r['id'] for r in inventory()}
        assert name not in final and all(final.get(k)==v for k,v in baseline.items())
        text=re.sub(r'\x1b\[[0-?]*[ -/]*[@-~]','',output.decode(errors='replace'));reports=[]
        for index,ch in enumerate(text):
            if ch!='{':continue
            try:data,_=json.JSONDecoder().raw_decode(text[index:])
            except ValueError:continue
            if isinstance(data,dict) and data.get('leanParentProfileVerified'):reports.append(data)
        assert reports and os.waitstatus_to_exitcode(status)==0,'Instruction audit failed; arbitrary output withheld'
        assert hashlib.sha256(project.read_bytes()).hexdigest()==before
        report={**reports[-1],'agent':flavor,'tier':tier,'name':name,'removed':True,'projectFileUnchanged':True}
        print(json.dumps(report,indent=2));return report
    finally:os.close(fd)


if __name__=='__main__':
    reports=[check('pi-commandcode','base'),check('claude','full')]
    (ROOT/'.run/checks/instruction-reference-live.json').write_text(json.dumps({'result':'PASS','tests':reports},indent=2)+'\n')

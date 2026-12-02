#!/usr/bin/env python3
"""Drive real curses UI; dry runs or mocked recovery only. No guests/builds/imports."""
import errno,fcntl,json,os,pty,re,runpy,select,signal,struct,sys,termios,time
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
RESOURCES=runpy.run_path(str(ROOT/'lib/pisb_resources.py'))


def drive(mode):
    pid,fd=pty.fork()
    if pid==0:
        os.environ['TERM']='xterm-256color'
        launcher=runpy.run_path(str(ROOT/'bin/pisbl'))
        original=launcher['CACHE']['menu']
        empty=mode in ('empty-terminal','empty-paseo','recovery-decline','recovery-import')
        def fixture_menu(root,tier,interface):
            image=launcher['IMAGES']['resolve'](root,tier)['image']
            repo,tag=image.rsplit(':',1)
            rows=[] if empty else [{'repository':repo,'tag':tag}]
            return original(root,tier,interface,rows=rows,docker_check=lambda image:mode!='recovery-decline')
        launcher['CACHE']['menu']=fixture_menu
        def recover(*args,**kwargs):
            assert mode=='recovery-import' and kwargs.get('allow_build') is False
            print('TEST_ONLY_LOCAL_IMPORT',flush=True)
        launcher['CACHE']['provision']=recover
        if mode=='recovery-import':
            def stop_exec(*args):
                print('TEST_ONLY_LAUNCH_REQUEST',flush=True);os._exit(0)
            launcher['os'].execv=stop_exec
        sys.argv=[str(ROOT/'bin/pisbl'),str(ROOT/'checks/base-audit-project')]
        if mode not in ('recovery-decline','recovery-import'):sys.argv.append('--dry-run')
        code=launcher['main']();sys.stdout.flush();sys.stderr.flush();os._exit(code)
    fcntl.ioctl(fd,termios.TIOCSWINSZ,struct.pack('HHHH',35,125,0,0))
    tier_keys=b'\x1b' if mode=='cancel' else (b'\x1bOB\r' if mode=='cached' else (b'\r' if mode.startswith('empty-') or mode.startswith('recovery-') else b'\x1bOA\r'))
    if mode=='light':tier_keys=b'\x1bOB\x1bOB\r'
    sequence=[('Tool tier',tier_keys),('Agent /',b'\x1bOB\r' if mode=='cached' else b'\r')]
    if mode!='cached':sequence.append(('Pi packages / add-ons',b'\r'))
    sequence.append(('Sandbox resources',b'\r'))
    if mode!='light':sequence.append(('GitHub access',b'\r'))
    sequence.extend([(': Interface',b'\x1bOB\r' if mode in ('paseo-plan','empty-paseo') else b'\r'),
                     (': Session',b'\r'),
                     ('Instruction profile',b'\x1bOB\r' if mode=='cached' else b'\r'),
                     (': Image',b'\x1bOB\r' if mode=='update-plan' else b'\r')])
    if mode=='recovery-decline':sequence.append(('Build and import this image?',b'n\r'))
    output=bytearray();position=0;deadline=time.monotonic()+45;finished=False
    try:
        while time.monotonic()<deadline:
            ready,_,_=select.select([fd],[],[],0.1)
            if ready:
                try:chunk=os.read(fd,65536)
                except OSError as exc:
                    if exc.errno==errno.EIO:finished=True;break
                    raise
                if not chunk:finished=True;break
                output.extend(chunk)
            text=output.decode(errors='replace')
            if position<len(sequence) and sequence[position][0] in text:
                os.write(fd,sequence[position][1]);position+=1
        if not finished:os.kill(pid,signal.SIGTERM);raise RuntimeError('Local dry-run TUI timed out')
        _,status=os.waitpid(pid,0)
        assert os.waitstatus_to_exitcode(status)==0
        text=re.sub(r'\x1b\[[0-?]*[ -/]*[@-~]','',output.decode(errors='replace'))
        if mode=='cancel':assert 'Cancelled; no sandbox/build started.' in text
        elif mode in ('cached','paseo-plan','empty-terminal','empty-paseo','light'):
            matches=[]
            for index,ch in enumerate(text):
                if ch!='{':continue
                try:data,_=json.JSONDecoder().raw_decode(text[index:])
                except ValueError:continue
                if isinstance(data,dict) and 'selection' in data:matches.append(data)
            assert matches
            selected=matches[-1]['selection']
            if mode.startswith('empty-'):
                assert selected['tier']=='base' and selected['image_action']=='provision'
                assert selected['interface']==('paseo' if mode=='empty-paseo' else 'terminal')
                assert matches[-1]['action']=='import-or-build'
                assert '0 available in sbx' in text and 'NOT cached' in text
                assert 'Plan only: no import/build/launch.' in text
            elif mode=='light':
                assert selected['tier']=='light' and selected['interface']=='terminal'
                assert selected['profile']=='pi'
                assert '--tools' in matches[-1]['command'] and 'light' in matches[-1]['command']
            elif mode=='cached':
                assert selected['tier']=='full' and selected['profile']=='claude'
                assert 'Pi packages / add-ons' not in text
                assert selected['instruction_profile']=='coding' and selected['interface']=='terminal'
            else:
                assert selected['tier']=='raw' and selected['profile']=='pi'
                assert 'Pi packages / add-ons' in text
                assert selected['interface']=='paseo'
                assert '--interface' in matches[-1]['command']
            assert selected['image_version']=='pinned' and selected['session']=='persistent'
            assert selected['resume'] is False
            profile={row['id']:row for row in RESOURCES['PROFILES']}[selected['resources']]
            if 'command' in matches[-1]:
                command=matches[-1]['command']
                assert command[command.index('--cpus')+1]==str(RESOURCES['limit_cpus'](profile['cpus']))
                assert command[command.index('--memory')+1]==profile['memory']
            assert matches[-1]['sandboxStarted'] is False
        elif mode=='recovery-decline':assert 'Cancelled; no import/build/launch.' in text
        elif mode=='update-plan':
            # Selecting NEW refresh in the picker must not re-ask for the same consent.
            assert 'Refreshing apt in a NEW BASE image' in text or 'Plan only: no build/network/launch.' in text
            assert 'Build/test/cache NEW image' not in text
        elif mode=='recovery-import':
            assert 'TEST_ONLY_LOCAL_IMPORT' in text and 'TEST_ONLY_LAUNCH_REQUEST' in text
            assert 'Importing the selected BASE image' in text
            assert 'import-or-build' not in text and '[y/N]' not in text
        else:assert 'Plan only: no build/network/launch.' in text and '"kernelUpdated": false' in text
        print(json.dumps({'mode':mode,'result':'PASS','actualArrowEnterKeys':mode!='cancel','cancelKey':mode=='cancel',
                          'realBuildOrGuestStarted':False}))
    finally:os.close(fd)


if __name__=='__main__':
    for mode in ('cached','update-plan','cancel','paseo-plan','empty-terminal','empty-paseo','recovery-decline','recovery-import','light'):drive(mode)

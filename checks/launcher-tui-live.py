#!/usr/bin/env python3
"""Drive real curses arrow/Enter/back/cancel UI in PTY. Dry-run ONLY; no guests/builds."""
import errno,fcntl,json,os,pty,re,runpy,select,signal,struct,sys,termios,time
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent


def drive(mode):
    pid,fd=pty.fork()
    if pid==0:
        os.environ['TERM']='xterm-256color'
        launcher=runpy.run_path(str(ROOT/'bin/pisbl'))
        original=launcher['CACHE']['menu']
        empty=mode in ('empty-terminal','empty-paseo','recovery-decline')
        def fixture_menu(root,tier,interface):
            image=launcher['IMAGES']['resolve'](root,tier)['image']
            repo,tag=image.rsplit(':',1)
            rows=[] if empty else [{'repository':repo,'tag':tag}]
            return original(root,tier,interface,rows=rows,docker_check=lambda image:True)
        launcher['CACHE']['menu']=fixture_menu
        launcher['CACHE']['provision']=lambda *args: (_ for _ in ()).throw(AssertionError('No real recovery in PTY test'))
        sys.argv=[str(ROOT/'bin/pisbl'),str(ROOT/'checks/base-audit-project')]
        if mode!='recovery-decline':sys.argv.append('--dry-run')
        code=launcher['main']();sys.stdout.flush();sys.stderr.flush();os._exit(code)
    fcntl.ioctl(fd,termios.TIOCSWINSZ,struct.pack('HHHH',35,125,0,0))
    output=bytearray();step=0;deadline=time.monotonic()+45;finished=False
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
            if step==0 and 'Tool tier' in text:
                keys=b'\x1b' if mode=='cancel' else (b'\x1bOB\r' if mode=='cached' else (b'\r' if mode.startswith('empty-') or mode=='recovery-decline' else b'\x1bOA\r'))
                os.write(fd,keys);step=1
            elif step==1 and 'Agent /' in text:
                os.write(fd,b'\x1bOB\x1bOB\x1bOB\r' if mode=='cached' else b'\r');step=2
            elif step==2 and '3/6: Interface' in text:
                os.write(fd,b'\x1bOB\r' if mode in ('paseo-plan','empty-paseo') else b'\r');step=3
            elif step==3 and '4/6: Session' in text:
                os.write(fd,b'\r');step=4
            elif step==4 and 'Instruction profile' in text:
                os.write(fd,b'\x1bOB\r' if mode=='cached' else b'\r');step=5
            elif step==5 and '6/6: Image' in text:
                os.write(fd,b'\x1bOB\r' if mode=='update-plan' else b'\r');step=6
            elif step==6 and mode=='recovery-decline' and 'Image NOT cached in sbx.' in text:
                os.write(fd,b'n\r');step=7
        if not finished:os.kill(pid,signal.SIGTERM);raise RuntimeError('Local dry-run TUI timed out')
        _,status=os.waitpid(pid,0)
        assert os.waitstatus_to_exitcode(status)==0
        text=re.sub(r'\x1b\[[0-?]*[ -/]*[@-~]','',output.decode(errors='replace'))
        if mode=='cancel':assert 'Cancelled; no sandbox/build started.' in text
        elif mode in ('cached','paseo-plan','empty-terminal','empty-paseo'):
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
            elif mode=='cached':
                assert selected['tier']=='full' and selected['profile']=='claude'
                assert selected['instruction_profile']=='coding' and selected['interface']=='terminal'
            else:
                assert selected['tier']=='raw' and selected['profile']=='commandcode'
                assert selected['interface']=='paseo'
                assert '--interface' in matches[-1]['command']
            assert selected['image_version']=='pinned' and selected['session']=='persistent'
            assert selected['resume'] is False
            assert matches[-1]['sandboxStarted'] is False
        elif mode=='recovery-decline':assert 'Cancelled; no import/build/launch.' in text
        else:assert 'Plan only: no build/network/launch.' in text and '"kernelUpdated": false' in text
        print(json.dumps({'mode':mode,'result':'PASS','actualArrowEnterKeys':mode!='cancel','cancelKey':mode=='cancel',
                          'realBuildOrGuestStarted':False}))
    finally:os.close(fd)


if __name__=='__main__':
    for mode in ('cached','update-plan','cancel','paseo-plan','empty-terminal','empty-paseo','recovery-decline'):drive(mode)

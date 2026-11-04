#!/usr/bin/env python3
"""Explicit live routing checks: three tiny real prompts, then available-model metadata.

No host auth reads, credential values, feature settings or manually removed guests.
"""
import errno,fcntl,json,os,pty,re,select,signal,struct,subprocess,termios,time
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent


def inventory():
    result=subprocess.run(['sbx','ls','--json'],capture_output=True,text=True,timeout=15)
    if result.returncode:raise RuntimeError('Inventory unavailable; diagnose first')
    return json.loads(result.stdout)


def run_case(label, prefix, expected_provider=None, expected_reply=None, expected_model='deepseek/deepseek-v4-flash'):
    baseline={r['name']:r['id'] for r in inventory()}
    if label=='chatgpt-metadata':
        command='pisb -- --no-session --no-extensions --offline --list-models gpt-6.1-sol'
    else:
        command=prefix+' -- --mode json --offline --no-session --no-extensions --no-skills --no-prompt-templates --no-tools --print "Do not use tools. Reply with exactly these words and nothing else: '+expected_reply+'"'
    pid,fd=pty.fork()
    if pid==0:
        os.environ['TERM']='xterm-256color'
        os.execv('/bin/zsh',['zsh','-lic','cd "$HOME/Code/agent-docker-sandbox/checks/commandcode-project" && '+command])
    fcntl.ioctl(fd,termios.TIOCSWINSZ,struct.pack('HHHH',35,180,0,0))
    output=bytearray();name=None;observed=None;next_poll=0;deadline=time.monotonic()+150;finished=False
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
                match=re.search(rb'pisb: disposable (pisb-(?:pi|pi-raw|pi-full)-[a-f0-9]{32})',output)
                if match:name=match.group(1).decode('ascii')
            if name and observed is None and time.monotonic()>=next_poll:
                observed=next((r for r in inventory() if r['name']==name),None)
                next_poll=time.monotonic()+0.4
        if not finished:
            os.kill(pid,signal.SIGTERM)
            raise RuntimeError(f'Owned routing test timed out: {name}')
        _,status=os.waitpid(pid,0)
        final={r['name']:r['id'] for r in inventory()}
        assert name and name not in final,'Owned disposable run not removed'
        assert all(final.get(k)==v for k,v in baseline.items()),'Unrelated guest changed'
        assert os.waitstatus_to_exitcode(status)==0,'Pi/sbx failed; arbitrary output withheld'
        assert observed and observed['cpus']==10 and observed['memory_mib']==24576
        report={'case':label,'name':name,'id':observed['id'],'cpus':10,'memoryMiB':24576,'removed':True}
        text=re.sub(r'\x1b\[[0-?]*[ -/]*[@-~]','',output.decode('utf-8',errors='replace'))
        if label=='chatgpt-metadata':
            rows=re.findall(r'(?m)^\s*openai-codex\s+(\S+)',text)
            assert 'gpt-6.1-sol' in rows,'Legacy model not available from the default CC session'
            report.update({'model':'openai-codex/gpt-6.1-sol','availableFromDefaultCC':True,'inferenceCalls':0})
        else:
            messages=[]
            for raw in bytes(output).split(b'\n'):
                start=raw.find(b'{')
                if start<0:continue
                try:event,_=json.JSONDecoder().raw_decode(raw[start:].decode('utf-8'))
                except(ValueError,UnicodeError):continue
                if event.get('type')=='message_end' and event.get('message',{}).get('role')=='assistant':messages.append(event['message'])
            assert messages,'No assistant result'
            message=messages[-1]
            assert message.get('stopReason')=='stop','Model request failed; error details not printed'
            assert message['provider']==expected_provider and message['model']==expected_model
            reply=''.join(p.get('text','') for p in message.get('content',[]) if p.get('type')=='text').strip()
            assert reply.lower()==expected_reply.lower(),'Unexpected reply; arbitrary output withheld'
            report.update({'provider':message['provider'],'model':message['model'],'reply':reply})
        print(json.dumps(report,indent=2))
        return report
    finally:os.close(fd)


def main():
    results=[run_case('bare-default','pisb','commandcode','Selector commandcode OK'),
             run_case('explicit-openrouter','pisb --provider openrouter','openrouter','Selector openrouter OK'),
             run_case('legacy-account-defaults','pisb --provider chatgpt','openai-codex','Selector Codex OK','gpt-6.1-sol'),
             run_case('chatgpt-metadata','')]
    target=ROOT/'.run/checks/selector-live.json';target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(json.dumps({'result':'PASS','tests':results,'experimentalSettingsChanged':False},indent=2)+'\n')


if __name__=='__main__':main()

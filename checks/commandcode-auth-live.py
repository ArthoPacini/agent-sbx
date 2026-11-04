#!/usr/bin/env python3
"""Explicit real GOAT smoke tests. NO host auth reads or secret values logged.

Two fresh --rm guests: tiny CLI response, then a fixed no-IO tool call. The
fixture guard verifies the generated placeholder BEFORE Pi is started.
"""
import errno
import fcntl
import json
import os
from pathlib import Path
import pty
import runpy
import select
import signal
import struct
import subprocess
import termios
import time

ROOT = Path(__file__).resolve().parent.parent
WORKSPACE = ROOT / 'checks/commandcode-project'
RUNNER = runpy.run_path(str(ROOT / 'bin/pisb-run'))
RENDERER = runpy.run_path(str(ROOT / 'bin/pisb-prepare-kit'))


def inventory():
    result = subprocess.run(['sbx', 'ls', '--json'], capture_output=True, text=True, timeout=15)
    if result.returncode:
        raise RuntimeError('Inventory unavailable; diagnose before retry')
    return json.loads(result.stdout)


def prepare_smoke_kit():
    spec = RENDERER['render_spec'](ROOT, 'pi-commandcode')
    spec['name'] = 'pi-commandcode-auth-smoke'
    spec['sandbox']['entrypoint'] = [
        'bash', '-c',
        'node ./placeholder-check.mjs && exec pi --extension ./commandcode-probe.ts --extension /opt/pi-commandcode/index.ts "$@"',
        'pisb-commandcode-smoke',
    ]
    files = spec.setdefault('setup', {}).setdefault('files', [])
    files[:] = [f for f in files if f['path'] != '/home/agent/.pi/agent/settings.json']
    files.append({
        'path': '/home/agent/.pi/agent/settings.json',
        'content': json.dumps({'retry': {'enabled': False, 'maxRetries': 0, 'provider': {'maxRetries': 0}},
                               'compaction': {'enabled': False}, 'cacheWarming': 'off'}),
        'mode': '0600',
    })
    target = ROOT / '.run/kits/pi-commandcode-auth-smoke'
    target.mkdir(parents=True, exist_ok=True)
    (target / 'spec.yaml').write_text(json.dumps(spec, indent=2) + '\n')
    return target


def run_phase(phase, placeholder_name, kit, defaults):
    report_path = WORKSPACE / f'auth-report-{phase}.json'
    # Only our prior, whitelisted test report; never credential/session files.
    if report_path.exists():
        report_path.unlink()
    if phase == 'simple':
        prompt = 'Do not use tools. Reply with exactly these three words and nothing else: GOAT sandbox OK'
        tool_args = ['--no-tools']
        wanted = 'goat sandbox ok'
    else:
        prompt = 'Call pisb_commandcode_probe exactly once with empty arguments. After its result, reply with exactly the returned text and nothing else.'
        tool_args = ['--tools', 'pisb_commandcode_probe']
        wanted = 'pisb_commandcode_tool_ok_2718'
    args = [str(WORKSPACE), '-e', f'PISB_EXPECTED_CUSTOM_PLACEHOLDER={placeholder_name}',
            '-e', f'PISB_AUTH_SMOKE_PHASE={phase}', '--', '--model', 'commandcode/deepseek/deepseek-v4-flash',
            '--thinking', 'off', '--mode', 'json', '--offline', '--no-session', '--no-extensions',
            '--no-skills', '--no-prompt-templates', *tool_args, '--print', prompt]
    command = RUNNER['build_command'](ROOT, 'pi-commandcode', args, defaults)
    command[command.index(str(ROOT / '.run/kits/pi-commandcode'))] = str(kit)
    name = command[command.index('--name') + 1]
    baseline = {row['name']: row['id'] for row in inventory()}
    pid, fd = pty.fork()
    if pid == 0:
        os.environ['TERM'] = 'xterm-256color'
        os.execvp(command[0], command)
    fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack('HHHH', 35, 180, 0, 0))
    output = bytearray()
    observed, next_poll = None, 0
    deadline, finished = time.monotonic() + 150, False
    try:
        while time.monotonic() < deadline:
            ready, _, _ = select.select([fd], [], [], 0.2)
            if ready:
                try:
                    chunk = os.read(fd, 65536)
                except OSError as exc:
                    if exc.errno == errno.EIO:
                        finished = True
                        break
                    raise
                if not chunk:
                    finished = True
                    break
                output.extend(chunk)
            if observed is None and time.monotonic() >= next_poll:
                observed = next((row for row in inventory() if row['name'] == name), None)
                next_poll = time.monotonic() + 0.4
        if not finished:
            os.kill(pid, signal.SIGTERM)
            raise RuntimeError(f'Owned test timed out: {name}; inspect before cleanup')
        _, status = os.waitpid(pid, 0)
        rc = os.waitstatus_to_exitcode(status)
        final = {row['name']: row['id'] for row in inventory()}
        assert name not in final, 'Owned --rm guest not removed'
        assert all(final.get(k) == v for k, v in baseline.items()), 'Unrelated guest changed'
        if not report_path.exists():
            guard_passed = b'PISB_COMMANDCODE_PLACEHOLDER_VERIFIED' in output
            # Raw CLI output is deliberately NOT printed/saved on failure.
            raise RuntimeError(f'No safe probe report; placeholder guard passed={guard_passed}; process exit={rc}')
        report = json.loads(report_path.read_text())
        print(json.dumps({'phase': phase, 'safeProbe': report, 'exit': rc, 'removed': True}, indent=2))
        assert rc == 0, 'Pi/sbx process did not exit successfully'
        assert report['placeholderVerified'] and report['provider'] == 'commandcode'
        assert report['model'] == 'deepseek/deepseek-v4-flash' and report['thinking'] == 'off'
        assert not report['blockedLegacy'], 'Legacy Go route attempted; verify GOAT credential/entitlement'
        assert all('params' not in keys for keys in report['payloadKeys']), 'Unexpected legacy request envelope'
        assert any('messages' in keys and 'model' in keys for keys in report['payloadKeys']), 'No native request envelope observed'
        assert '/provider/v1/chat/completions' in report['paths'], 'Native route not observed'
        assert report['statuses'] and all(s == 200 for s in report['statuses']), 'Non-success HTTP response'
        assert report['toolCalls'] == (0 if phase == 'simple' else 1), 'Unexpected tool-call count'
        assert set(report['activeTools']) == (set() if phase == 'simple' else {'pisb_commandcode_probe'})
        messages = []
        for raw in bytes(output).split(b'\n'):
            start = raw.find(b'{')
            if start < 0:
                continue
            try:
                event, _ = json.JSONDecoder().raw_decode(raw[start:].decode('utf-8'))
            except (ValueError, UnicodeError):
                continue
            if event.get('type') == 'message_end' and event.get('message', {}).get('role') == 'assistant':
                messages.append(event['message'])
        assert messages, 'No assistant result found'
        message = messages[-1]
        assert message['stopReason'] == 'stop', 'Assistant did not complete normally; error details withheld'
        text = ''.join(p.get('text', '') for p in message.get('content', []) if p.get('type') == 'text').strip()
        assert text.lower() == wanted, 'Unexpected reply; arbitrary output not emitted'
        assert observed and observed['cpus'] == defaults['cpus'] and observed['memory_mib'] == 24576
        return {'phase': phase, 'name': name, 'id': observed['id'], 'cpus': observed['cpus'],
                'memoryMiB': observed['memory_mib'], 'reply': text, 'model': message['model'],
                'provider': message['provider'], 'thinking': report['thinking'], 'toolCalls': report['toolCalls'],
                'paths': report['paths'], 'statuses': report['statuses'], 'placeholderVerified': True, 'removed': True}
    finally:
        os.close(fd)


def main():
    # Secret NAMES only. The custom-secret name is its generated placeholder ID.
    names = subprocess.check_output(['sbx', 'secret', 'ls', '--quiet'], text=True, timeout=15).splitlines()
    registry = ROOT / '.run/auth/custom-placeholders.json'
    known = json.loads(registry.read_text()).get('commandcode', {}).get('placeholderName') if registry.exists() else None
    candidates = [known] if known in names else [name for name in names if name.startswith('sbx-cs-')]
    if len(candidates) != 1:
        raise SystemExit('Cannot unambiguously select the registered custom placeholder NAME; no values inspected')
    defaults = RUNNER['load_defaults'](ROOT)
    kit = prepare_smoke_kit()
    subprocess.run(['sbx', 'kit', 'validate', str(kit), '--offline'], check=True)
    results = []
    for phase in ('simple', 'tool'):
        results.append(run_phase(phase, candidates[0], kit, defaults))
    report = {'result': 'PASS', 'tests': results, 'existingGuestsUnchanged': True,
              'realCredentialReadOrLogged': False, 'legacyRouteUsed': False}
    target = ROOT / '.run/checks/commandcode-auth-live.json'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()

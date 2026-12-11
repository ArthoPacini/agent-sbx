#!/usr/bin/env python3
"""Verify new tools in disposable BASE/FULL guests; no model calls."""
import errno,fcntl,json,os,pty,re,runpy,select,signal,struct,subprocess,termios,time
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
RUNNER=runpy.run_path(str(ROOT/'bin/pisb-run'))
RENDERER=runpy.run_path(str(ROOT/'bin/pisb-prepare-kit'))
WORKSPACE=ROOT/'checks/base-audit-project'


def inventory():return json.loads(subprocess.check_output(['sbx','ls','--json'],text=True,timeout=15))


def check(tier,script,name):
    spec=RENDERER['render_spec'](ROOT,'pi-commandcode',tier);spec['name']=name
    spec['sandbox']['entrypoint']=['bash','-c',script,name]
    kit=ROOT/'.run/kits'/name;kit.mkdir(parents=True,exist_ok=True);(kit/'spec.yaml').write_text(json.dumps(spec,indent=2)+'\n')
    subprocess.run(['sbx','kit','validate',str(kit),'--offline'],check=True)
    cmd=RUNNER['build_command'](ROOT,'pi',[str(WORKSPACE),'--tools',tier],RUNNER['load_defaults'](ROOT))
    cmd[cmd.index(str(ROOT/'.run/kits'/RUNNER['runtime_kit'](RUNNER['parse_selection']('pi',['--tools',tier],RUNNER['load_defaults'](ROOT)))))]=str(kit)
    run_name=cmd[cmd.index('--name')+1];baseline={r['name']:r['id'] for r in inventory()}
    pid,fd=pty.fork()
    if pid==0:os.environ['TERM']='xterm-256color';os.execvp(cmd[0],cmd)
    fcntl.ioctl(fd,termios.TIOCSWINSZ,struct.pack('HHHH',35,180,0,0));out=bytearray();done=False;deadline=time.monotonic()+120
    try:
        while time.monotonic()<deadline:
            ready,_,_=select.select([fd],[],[],0.2)
            if ready:
                try:chunk=os.read(fd,65536)
                except OSError as exc:
                    if exc.errno==errno.EIO:done=True;break
                    raise
                if not chunk:done=True;break
                out.extend(chunk)
        if not done:os.kill(pid,signal.SIGTERM);raise RuntimeError('Owned tool check timed out')
        _,status=os.waitpid(pid,0);final={r['name']:r['id'] for r in inventory()}
        assert run_name not in final and all(final.get(k)==v for k,v in baseline.items())
        text=re.sub(r'\x1b\[[0-?]*[ -/]*[@-~]','',out.decode(errors='replace'))
        assert os.waitstatus_to_exitcode(status)==0,'Tool check failed; arbitrary output withheld'
        marker='PISB_TOOLS_V2_OK'
        assert marker in text
        return {'tier':tier,'name':run_name,'removed':True}
    finally:os.close(fd)


def main():
    base='''set -e
ast-grep --version >/dev/null; sg --version >/dev/null; bat --version >/dev/null
delta --version >/dev/null; just --version >/dev/null; actionlint --version >/dev/null
hadolint --version >/dev/null; ruff --version >/dev/null
rustc --version >/dev/null; cargo --version >/dev/null; rustfmt --version >/dev/null
cargo +nightly-2026-11-01 --version >/dev/null; cargo clippy --version >/dev/null
protoc --version >/dev/null; test -f /usr/include/google/protobuf/empty.proto
pg_config --version >/dev/null; diesel --version >/dev/null; wasm-pack --version >/dev/null
mkdir -p /tmp/pisb-rust/src
printf '[package]\nname = "pisb-rust"\nversion = "0.0.0"\nedition = "2021"\n' > /tmp/pisb-rust/Cargo.toml
printf 'fn main() { println!("ok"); }\n' > /tmp/pisb-rust/src/main.rs
(cd /tmp/pisb-rust && cargo build --offline --quiet)
printf 'syntax = "proto3"; import "google/protobuf/empty.proto"; message X { google.protobuf.Empty e = 1; }\n' > /tmp/pisb-empty.proto
protoc -I/usr/include -o /tmp/pisb-empty.pb /tmp/pisb-empty.proto
test -s /tmp/pisb-empty.pb
printf PISB_TOOLS_V2_OK
'''
    rust='''set -e
clang --version >/dev/null; llvm-config --version >/dev/null
ld.lld --version >/dev/null; lldb --version >/dev/null; mold --version >/dev/null; gdb --version >/dev/null
command -v rust-gdb; command -v rust-lldb; zig version >/dev/null
cargo nextest --version >/dev/null; cargo audit --version >/dev/null; cargo deny --version >/dev/null
cargo outdated --version >/dev/null; cargo watch --version >/dev/null; cargo insta --version >/dev/null
cargo expand --version >/dev/null; cargo llvm-cov --version >/dev/null; cargo fuzz --version >/dev/null
command -v cargo-zigbuild; command -v cargo-binstall; command -v bacon; command -v cross
sccache --version >/dev/null; flamegraph --version >/dev/null; mdbook --version >/dev/null
test -x "$(rustc +nightly-2026-11-01 --print sysroot)/bin/cargo-miri"
test -d "$(rustc --print sysroot)/lib/rustlib/src/rust/library"
test -x "$(find "$(rustc --print sysroot)/lib/rustlib" -name llvm-cov -type f | head -1)"
mkdir -p /tmp/pisb-rust/src
printf '[package]\nname = "pisb-rust"\nversion = "0.0.0"\nedition = "2021"\n' > /tmp/pisb-rust/Cargo.toml
printf 'fn main() { println!("ok"); }\n' > /tmp/pisb-rust/src/main.rs
(cd /tmp/pisb-rust && cargo build --offline --quiet && cargo nextest --version >/dev/null)
printf PISB_TOOLS_V2_OK
'''
    full='''set -e
typst --version >/dev/null; mutool -v >/dev/null 2>&1; htmlq --version >/dev/null
tesseract --list-langs 2>/dev/null | grep -qx osd
printf 'flowchart LR\\n A-->B\\n' > /tmp/pisb.mmd
mmdc -i /tmp/pisb.mmd -o /tmp/pisb.svg >/dev/null 2>&1
test -s /tmp/pisb.svg
printf PISB_TOOLS_V2_OK
'''
    results=[check('base',base,'tools-v2-base-audit'),check('base-rust',rust,'tools-v3-base-rust-audit'),
             check('full',full,'tools-v3-full-audit')]
    report={'result':'PASS','tests':results,'realModelCalls':0}
    (ROOT/'.run/checks/tools-v2-live.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))

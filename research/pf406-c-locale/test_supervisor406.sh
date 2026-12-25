#!/usr/bin/env bash
set -euo pipefail
g="$1";box="$2";out="$3";root=$(mktemp -d);trap 'rm -rf "$root"' EXIT
chmod 700 "$root";mkdir -m700 "$root"/{home,tmp};touch "$root/guest-ctype406";chmod 700 "$root/guest-ctype406"
run(){ env -i LC_ALL=C HOME="$root/home" TMPDIR="$root/tmp" "$g" "$box" "$root" "$1"; }
run positive > "$out/positive.txt" 2>&1
for m in PF406_SCOPE_THREAD_ONLY_ACTIVE PF406_HOST_FORK_DENIED_THREAD_PASSED PF406_KERNEL_NO_CHILDREN PF406_SUPERVISOR_CHILD_EXIT=0;do grep -Fx "$m" "$out/positive.txt";done
set +e;run utf8 > "$out/abort.txt" 2>&1;e=$?;set -e;test "$e" = 134
for m in PF406_SCOPE_THREAD_ONLY_ACTIVE PF406_KERNEL_NO_CHILDREN PF406_SUPERVISOR_CHILD_SIGNAL=6;do grep -Fx "$m" "$out/abort.txt";done
set +e;run wrong > "$out/wrong.txt" 2>&1;e=$?;set -e;test "$e" = 125;grep -Fx PF406_SUPERVISOR_INPUT_REJECTED "$out/wrong.txt"
python3 - "$g" "$box" "$root" "$out" <<'PY'
import os,ctypes,sys,time,signal,subprocess,pathlib
g,b,r,o=sys.argv[1:];assert ctypes.CDLL(None,use_errno=True).prctl(36,1,0,0,0)==0
env={"LC_ALL":"C","HOME":r+"/home","TMPDIR":r+"/tmp"}
for mode in ("cancel","parentdeath"):
    dest=pathlib.Path(o)/(mode+".txt")
    with dest.open("wb") as f:
        p=subprocess.Popen([g,b,r,"thread"],env=env,stdout=f,stderr=subprocess.STDOUT)
        until=time.monotonic()+5
        while time.monotonic()<until:
            if b"PF406_HOST_FORK_DENIED_THREAD_PASSED" in dest.read_bytes():break
            assert p.poll() is None;time.sleep(.05)
        else:raise AssertionError("mock not ready")
        if mode=="cancel":
            p.terminate();assert p.wait(timeout=5)==126
            assert b"PF406_KERNEL_NO_CHILDREN" in dest.read_bytes() and b"PF406_SUPERVISOR_CANCELLED" in dest.read_bytes()
        else:
            p.kill();assert p.wait(timeout=5)==-signal.SIGKILL
            statuses=[];until=time.monotonic()+5
            while time.monotonic()<until:
                try:pid,st=os.waitpid(-1,os.WNOHANG)
                except ChildProcessError:break
                if pid:statuses.append(st)
                else:time.sleep(.05)
            else:raise AssertionError("orphan child remained")
            assert len(statuses)==1 and os.WIFSIGNALED(statuses[0]) and os.WTERMSIG(statuses[0])==signal.SIGKILL,statuses
print("PF406_HOST_THREAD_ONLY_EXACT_SIGNAL_CANCEL_PARENTDEATH_AND_ECHILD_OK")
PY

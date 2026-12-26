#!/usr/bin/env python3
"""Host-only PF408 local authenticated status proof; no Wine, game, or network."""
import ctypes, os, pathlib, secrets, select, signal, socket, struct, subprocess, sys, tempfile, threading, time
old,guard,box,out=sys.argv[1:];out=pathlib.Path(out);out.mkdir(parents=True,exist_ok=True)
libc=ctypes.CDLL(None,use_errno=True)
assert libc.prctl(36,1,0,0,0)==0 # host harness subreaper only
CAP=512*1024
def setup(base,name):
    r=base/name;r.mkdir(mode=0o700)
    for p in ['home','tmp','prefix','guest-libs','wine-wow64','wine-wow64/bin','wine-wow64/lib','wine-wow64/lib/wine','wine-wow64/lib/wine/x86_64-unix']:
        (r/p).mkdir(mode=0o700)
    for p in ['wine','wineserver']:
        f=r/'wine-wow64/bin'/p;f.touch(mode=0o700)
    env={'HOME':str(r/'home'),'TMPDIR':str(r/'tmp'),'WINEPREFIX':str(r/'prefix'),'LC_ALL':'C',
        'WINEDLLOVERRIDES':'mscoree,mshtml=;dnsapi=;winex11.drv=;winemenubuilder.exe=','BOX64_LD_LIBRARY_PATH':str(r/'guest-libs')+':'+str(r/'wine-wow64/lib/wine/x86_64-unix')}
    return r,env
def server():
    name='pf408-'+secrets.token_hex(16);s=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM);s.bind('\0'+name);s.listen(2);s.settimeout(8);return name,s
def creds(c):return struct.unpack('3i',c.getsockopt(socket.SOL_SOCKET,socket.SO_PEERCRED,12))
def start(r,env,name,mode='pe64',bin=guard,parent=None):
    args=[bin,box,str(r),mode]
    if bin==guard:args+=[name,str(os.getpid() if parent is None else parent)]
    return subprocess.Popen(args,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,close_fds=True)
def first_line(p,timeout=4):
    got=b'';end=time.monotonic()+timeout
    while len(got)<160 and time.monotonic()<end:
        wait=end-time.monotonic()
        if wait<=0 or not select.select([p.stdout],[],[],wait)[0]:break
        b=os.read(p.stdout.fileno(),1)
        if not b:break
        got+=b
        if b==b'\n':return got
    raise AssertionError('missing bounded first guardian line')
def validate_hello(line,peer_pid,peer_uid,token,parent=None):
    if parent is None:parent=os.getpid()
    exact=('PF410_HELLO pid=%d parent=%d uid=%d token=%s\n'%(peer_pid,parent,peer_uid,token)).encode('ascii')
    return peer_pid>1 and peer_uid==os.getuid() and line==exact
def accept(s,p,ack=True):
    c,_=s.accept();pid,uid,gid=creds(c);assert pid==p.pid and uid==os.getuid(),(pid,uid,p.pid)
    token=s.getsockname()[1:].decode('ascii') if isinstance(s.getsockname(),bytes) else s.getsockname()[1:]
    line=first_line(p);assert validate_hello(line,pid,uid,token)
    c.settimeout(10)
    if ack:c.sendall(('PF410_ACK '+token+'\n').encode('ascii'));c.shutdown(socket.SHUT_WR)
    return c
def packet(c,p,parent=None):
    got=b''
    while len(got)<65:
        n=c.recv(65-len(got))
        if not n:break
        got+=n
    c.close();assert len(got)==64 and got[:8]==b'PF408ST1',(len(got),got[:8])
    version,size,gpid,ppid,uid,result,clean,absent,client,server,drain,adopted,reaped,flags=struct.unpack('!14I',got[8:])
    assert (version,size,gpid,ppid,uid)==(1,64,p.pid,os.getpid() if parent is None else parent,os.getuid())
    assert clean==3 and result in (0,1) and absent in (0,1) and flags<8
    return dict(result=result,clean=clean,absent=absent,client=client,server=server,drain=drain,adopted=adopted,reaped=reaped,flags=flags)
def drain(p):
    state={'total':0,'head':bytearray(),'tail':bytearray(),'overflow':False}
    def reader():
        with p.stdout as f:
            while True:
                b=f.read(8192)
                if not b:break
                state['total']+=len(b);state['head']+=b[:max(0,CAP-len(state['head']))]
                state['tail']=(state['tail']+b)[-4096:];state['overflow']|=state['total']>CAP
    t=threading.Thread(target=reader);t.start();return t,state
def finish(p,t,state,name):
    rc=p.wait(timeout=25);t.join(5);assert not t.is_alive()
    (out/(name+'.txt')).write_bytes(state['head'][:8192]+b'\n---bounded-tail---\n'+state['tail'])
    return rc
def reap_orphans(wait=10):
    rows=[];until=time.monotonic()+wait
    while time.monotonic()<until:
        try:pid,st=os.waitpid(-1,os.WNOHANG)
        except ChildProcessError:return rows
        if pid:rows.append((pid,st))
        else:time.sleep(.05)
    raise AssertionError('descendants not reaped')
def prove_no_orphans():
    try:os.waitpid(-1,os.WNOHANG);raise AssertionError('unexpected child')
    except ChildProcessError:pass
def until_marker(p,marker,timeout=8):
    got=b'';end=time.monotonic()+timeout
    while marker not in got and time.monotonic()<end:
        if not select.select([p.stdout],[],[],.05)[0]:continue
        n=os.read(p.stdout.fileno(),8192)
        if not n:break
        got+=n;assert len(got)<CAP
    assert marker in got,got[-1000:]
    return got
with tempfile.TemporaryDirectory(prefix='pf408-') as tmp:
    base=pathlib.Path(tmp)
    for mode in ['pe64','cmd']:
        r,e=setup(base,mode);name,s=server();p=start(r,e,name,mode);c=accept(s,p);s.close();t,st=drain(p)
        v=packet(c,p);rc=finish(p,t,st,mode);assert rc==0 and v==dict(result=0,clean=3,absent=1,client=0,server=0,drain=0,adopted=0,reaped=0,flags=0),v
        assert not st['overflow'];prove_no_orphans();print('PF408_HOST_NORMAL_'+mode.upper()+'_STATUS_AUTHENTIC',v)
    r,e=setup(base,'overflow');e['PF408_MOCK_OVERFLOW']='1';name,s=server();p=start(r,e,name);c=accept(s,p);s.close();t,st=drain(p)
    v=packet(c,p);rc=finish(p,t,st,'overflow');assert rc==0 and v['result']==0 and v['absent']==1 and v['client']==v['server']==v['drain']==0 and st['overflow'] and st['total']>CAP and len(st['head'])==CAP
    assert b'PF404_CLEANUP_DESCENDANTS_ZERO=1' in st['tail'];assert b'PF404_FINAL_SOCKET_ABSENT=1' in st['tail'];prove_no_orphans()
    print('PF408_HOST_OVERFLOW_DRAINED_DISCARDED_FAILURE_WITH_AUTHENTIC_CLEANUP total=%d retained=%d'%(st['total'],len(st['head'])))
    # Old and new broken pipes use exactly same fixture, actual default child SIGPIPE.
    for binary,label in [(old,'old-broken'),(guard,'new-broken')]:
        r,e=setup(base,label);e['PF408_MOCK_OVERFLOW']='1'
        name,s=server() if binary==guard else (None,None);p=start(r,e,name,bin=binary)
        c=accept(s,p) if s else None
        if s:s.close()
        got=until_marker(p,b'PF404_PRIVATE_PREFIX_SOCKET_OWNER_MODE_OK');p.stdout.close()
        if c:
            v=packet(c,p);rc=p.wait(timeout=25)
            assert rc==1 and v['result']==1 and v['clean']==3 and v['client']==signal.SIGPIPE and v['flags']&4,v
            prove_no_orphans();print('PF408_HOST_NEW_BROKEN_PIPE_STATUS_ACTUAL_SIGPIPE_AND_ECHILD',v)
        else:
            rc=p.wait(timeout=15);assert rc==-signal.SIGPIPE,rc
            rows=reap_orphans();assert rows and all(os.WIFSIGNALED(v) and os.WTERMSIG(v)==signal.SIGKILL for _,v in rows),rows
            print('PF408_HOST_OLD_BROKEN_PIPE_LOST_GUARDIAN_STDOUT_STATUS',rc,len(rows))
        (out/(label+'.txt')).write_bytes(got[-8192:])
    r,e=setup(base,'cancel');e['PF404_MOCK_HANG']='1';name,s=server();p=start(r,e,name);c=accept(s,p);s.close();got=until_marker(p,b'PF404_PRIVATE_PREFIX_SOCKET_OWNER_MODE_OK');p.terminate();t,st=drain(p);v=packet(c,p);rc=finish(p,t,st,'cancel');assert rc==1 and v['result']==1 and v['clean']==3 and v['flags']&2
    prove_no_orphans();print('PF408_HOST_CANCEL_AUTHENTIC_ECHILD',v)
    # Wrong same-UID client cannot be accepted as guardian.
    r,e=setup(base,'forged-client');name,s=server()
    fake=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM);fake.connect('\0'+name);p=start(r,e,name);c,_=s.accept()
    assert creds(c)[0]==os.getpid() and creds(c)[0]!=p.pid;c.close();fake.close()
    c=accept(s,p);s.close();t,st=drain(p);v=packet(c,p);assert finish(p,t,st,'forged-client')==0 and v['result']==0
    prove_no_orphans();print('PF408_HOST_FORGED_SAME_UID_CLIENT_PID_REJECTED')
    # A different process owns listener, even same UID. Guardian must decline it.
    r,e=setup(base,'forged-server');name='pf408-'+secrets.token_hex(16)
    helper=subprocess.Popen([sys.executable,'-c','import socket,sys; s=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM);s.bind(chr(0)+sys.argv[1]);s.listen(1);print("ready",flush=True);c,_=s.accept();print(len(c.recv(65)),flush=True);c.close()',name],stdout=subprocess.PIPE)
    assert helper.stdout.readline()==b'ready\n';p=start(r,e,name);raw=p.communicate(timeout=10)[0];assert p.returncode==126 and b'PF404_LIFECYCLE_PREFLIGHT_STAGE=status_peer' in raw and b'PF405_PRIVATE_SESSION_ANCHOR_READY' not in raw
    assert helper.communicate(timeout=5)[0]==b'0\n' and helper.returncode==0;prove_no_orphans();print('PF408_HOST_FORGED_SAME_UID_PARENT_SERVER_PID_REJECTED')
    r,e=setup(base,'wrong-parent');name,s=server();p=start(r,e,name,parent=os.getpid()+1);raw=p.communicate(timeout=10)[0];s.close();assert p.returncode==126 and b'PF404_LIFECYCLE_PREFLIGHT_STAGE=status_parent' in raw;prove_no_orphans();print('PF408_HOST_WRONG_PARENT_ARG_REJECTED')
    # Guardian SIGKILL must still release anchor-owned group; no terminal packet.
    r,e=setup(base,'guardian-death');e.update(PF404_MOCK_ESCAPED_CHILD='1',PF405_MOCK_PARENT_DEATH='1');name,s=server();p=start(r,e,name);c=accept(s,p);s.close()
    got=until_marker(p,b'PF405_HOSTILE_CHILD_GROUP_AND_ANCHOR_ESCAPE_BLOCKED');p.kill();assert p.wait(timeout=5)==-signal.SIGKILL
    assert c.recv(65)==b'';c.close();p.stdout.close();rows=reap_orphans();assert len(rows)>=3 and all(os.WIFSIGNALED(v) and os.WTERMSIG(v)==signal.SIGKILL for _,v in rows),rows
    print('PF408_HOST_GUARDIAN_DEATH_NO_STATUS_ANCHOR_REAPED',len(rows))
    # Parent death: helper owns exact listener and guardian, dies after child starts.
    r,e=setup(base,'parent-death');e.update(PF404_MOCK_ESCAPED_CHILD='1',PF405_MOCK_PARENT_DEATH='1')
    childcode=r'''import os,socket,subprocess,sys,secrets,signal,select
g,b,r=sys.argv[1:];name="pf408-"+secrets.token_hex(16);s=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM);s.bind(chr(0)+name);s.listen(1)
p=subprocess.Popen([g,b,r,"pe64",name,str(os.getpid())],stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
c,_=s.accept();first=p.stdout.readline();assert first==("PF410_HELLO pid=%d parent=%d uid=%d token=%s\n"%(p.pid,os.getpid(),os.getuid(),name)).encode()
c.sendall(("PF410_ACK "+name+"\n").encode());c.shutdown(socket.SHUT_WR);got=b""
while b"PF405_HOSTILE_CHILD_GROUP_AND_ANCHOR_ESCAPE_BLOCKED" not in got:got+=os.read(p.stdout.fileno(),8192)
print(p.pid,flush=True);os.kill(os.getpid(),signal.SIGKILL)'''
    helper=subprocess.Popen([sys.executable,'-c',childcode,guard,box,str(r)],env=e,stdout=subprocess.PIPE)
    assert select.select([helper.stdout],[],[],10)[0];pid=int(helper.stdout.readline());assert pid>1
    assert helper.wait(timeout=5)==-signal.SIGKILL;rows=reap_orphans();assert any(p==pid and os.WIFEXITED(v) and os.WEXITSTATUS(v)==1 for p,v in rows),rows
    print('PF408_HOST_PARENT_DEATH_NO_STATUS_CLEANUP',len(rows))
    # Wrong ACK, extra bytes, incomplete ACK, no ACK and disconnect: no anchor/guest.
    for label in ('wrong-nonce','extra','partial','no-ack','disconnect'):
        r,e=setup(base,label);name,s=server();p=start(r,e,name);c=accept(s,p,ack=False);s.close()
        start_ms=time.monotonic()
        if label=='wrong-nonce':c.sendall(('PF410_ACK pf408-'+('0'*32)+'\n').encode());c.shutdown(socket.SHUT_WR)
        elif label=='extra':c.sendall(('PF410_ACK '+name+'\nX').encode());c.shutdown(socket.SHUT_WR)
        elif label=='partial':c.sendall(b'PF410_ACK ');c.shutdown(socket.SHUT_WR)
        elif label=='disconnect':c.close();c=None
        raw=p.communicate(timeout=8)[0];elapsed=time.monotonic()-start_ms
        if c:assert c.recv(65)==b'';c.close()
        assert p.returncode==126 and b'PF404_LIFECYCLE_PREFLIGHT_STAGE=status_ack' in raw and b'PF405_PRIVATE_SESSION_ANCHOR_READY' not in raw
        assert not (r/'prefix/.wineserver').exists();assert elapsed<6
        if label=='no-ack':assert elapsed>=4.5,elapsed
        prove_no_orphans();print('PF410_HOST_NO_GUEST_ON_'+label.upper().replace('-','_'),round(elapsed,2))
    # Parent death before ACK: no anchor, no guest, no terminal status.
    r,e=setup(base,'parent-death-before-ack')
    predeath=r'''import os,socket,subprocess,sys,secrets,signal
g,b,r=sys.argv[1:];name="pf408-"+secrets.token_hex(16);s=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM);s.bind(chr(0)+name);s.listen(1)
p=subprocess.Popen([g,b,r,"pe64",name,str(os.getpid())],stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
c,_=s.accept();first=p.stdout.readline();assert first==("PF410_HELLO pid=%d parent=%d uid=%d token=%s\n"%(p.pid,os.getpid(),os.getuid(),name)).encode()
print(p.pid,flush=True);os.kill(os.getpid(),signal.SIGKILL)'''
    helper=subprocess.Popen([sys.executable,'-c',predeath,guard,box,str(r)],env=e,stdout=subprocess.PIPE)
    assert select.select([helper.stdout],[],[],10)[0];pid=int(helper.stdout.readline());assert pid>1
    assert helper.wait(timeout=5)==-signal.SIGKILL;rows=reap_orphans();assert len(rows)==1 and rows[0][0]==pid and os.WIFEXITED(rows[0][1]) and os.WEXITSTATUS(rows[0][1])==126,rows
    assert not (r/'prefix/.wineserver').exists();print('PF410_HOST_PARENT_DEATH_BEFORE_ACK_NO_GUEST')
    # Exact first-line parent parser controls on genuine peer PID and nonce.
    r,e=setup(base,'marker-controls');name,s=server();p=start(r,e,name);c,_=s.accept();pid,uid,_=creds(c)
    assert (pid,uid)==(p.pid,os.getuid());line=first_line(p)
    assert validate_hello(line,pid,uid,name)
    assert not validate_hello(b'noise\n'+line,pid,uid,name)
    assert not validate_hello(line,pid+1,uid,name)
    assert not validate_hello(line,pid,uid+1,name)
    assert not validate_hello(line,pid,uid,'pf408-'+'0'*32)
    assert not validate_hello(line+b'PF405_PRIVATE_SESSION_ANCHOR_READY\n',pid,uid,name)
    c.sendall(('PF410_ACK '+name+'\n').encode());c.shutdown(socket.SHUT_WR);s.close();t,st=drain(p);v=packet(c,p)
    assert finish(p,t,st,'marker-controls')==0 and v['result']==0;prove_no_orphans()
    print('PF410_HOST_EXACT_FIRST_MARKER_FORGED_REORDERED_NONCE_REJECTED')
print('PF410_HOST_AUTHENTIC_PRE_ANCHOR_HANDSHAKE_LIFECYCLE_PASS_NOT_ANDROID')

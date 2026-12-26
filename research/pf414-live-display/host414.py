#!/usr/bin/env python3
"""Real QEMU child private Unix frame protocol proof. Never saves pixel data."""
import sys,os,socket,struct,subprocess,time,hashlib,pathlib,json
d=pathlib.Path(sys.argv[1]);cmd=sys.argv[2:]
assert cmd and cmd[0].endswith('/qemu-system-x86_64')
p=d/'screen.sock';assert len(os.fsencode(p))<=100 and not p.exists()
s=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM);s.bind(str(p));p.chmod(0o600);s.listen(1);s.settimeout(35)
rows=[];log=d/'evidence/guest.raw';child=None;c=None
def exact(c,n,seconds=12):
    b=bytearray(n);view=memoryview(b);off=0;end=time.monotonic()+seconds
    while off<n:
        c.settimeout(max(.01,end-time.monotonic()))
        k=c.recv_into(view[off:]);assert k>0;off+=k
    return b
try:
    with log.open('wb') as f:
        child=subprocess.Popen(cmd+['-device','virtio-serial-pci,id=pf414ports','-chardev','socket,id=pf414screen,path='+str(p)+',server=off','-device','virtserialport,bus=pf414ports.0,chardev=pf414screen,name=playforge.screen414'],stdout=f,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL)
        c,_=s.accept();peer=struct.unpack('3i',c.getsockopt(socket.SOL_SOCKET,socket.SO_PEERCRED,12))
        assert peer[0]==child.pid and peer[1]==os.getuid() and child.poll() is None,peer
        s.close();print('PF414_PRIVATE_QEMU_SCREEN_PEER_EXACT_PID_UID')
        for seq in range(1,9):
            start=time.monotonic_ns();h=exact(c,56,40 if seq==1 else 12);magic,version,hs,actual,w,height,n,digest=struct.unpack('!4sHHQHHI32s',h)
            assert (magic,version,hs,actual,w,height,n)==(b'PFS1',1,56,seq,1280,720,2764800)
            pixels=exact(c,n);end=time.monotonic_ns();computed=hashlib.sha256(pixels).digest();assert computed==digest
            center=list(pixels[(360*1280+640)*3:(360*1280+640)*3+3])
            op=1 if seq==3 else 2 if seq==8 else 0;x,y=(640,360) if op==1 else (0,0)
            rows.append(dict(seq=seq,sha256=digest.hex(),center=center,receive_us=(end-start)//1000,verified_ns=end,op=op))
            c.sendall(struct.pack('!4sHHQHHHH',b'PFA1',1,24,seq,op,x,y,0))
            print('PF414_REAL_FRAME seq=%d bytes=%d center=%s rx_us=%d op=%d'%(seq,n,center,(end-start)//1000,op),flush=True)
            del pixels
        c.settimeout(10);assert c.recv(1)==b'', 'data after STOP';c.close();c=None
        assert child.wait(timeout=30)==0
    assert len({x['sha256'] for x in rows[:3]})>=2 and len({x['sha256'] for x in rows[3:]})>=2
    assert all(x['center'][2]>x['center'][1] for x in rows[:3])
    assert any(x['center'][1]>x['center'][2] for x in rows[3:]),rows
    span=(rows[-1]['verified_ns']-rows[0]['verified_ns'])/1e9
    assert span>0
    report={'frames':rows,'raw_bytes':8*2764800,'unique':len({x['sha256'] for x in rows}),'delivery_span_s':span,'delivery_frames_per_s':7/span,'scope':'host accelerated Linux X11 viewport verified transport only, no Android/game or physical scan-out/FPS'}
    (d/'evidence/frames.json').write_text(json.dumps(report,indent=2)+'\n')
    print('PF414_ACTUAL_LIVE_VIEWPORT_SHA_TAP_STOP_PASS frames=8 unique=%d transport_fps=%.3f'%(report['unique'],report['delivery_frames_per_s']))
finally:
    if c:c.close()
    s.close()
    if child and child.poll() is None:
        child.terminate()
        try:child.wait(timeout=5)
        except subprocess.TimeoutExpired:child.kill();child.wait(timeout=5)
    if p.exists():p.unlink()

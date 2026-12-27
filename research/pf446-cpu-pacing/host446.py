#!/usr/bin/env python3
"""Authenticated QEMU child, exact PFS2 live viewport reconstruction; no pixel files."""
import sys,os,socket,struct,subprocess,time,hashlib,pathlib,json,re,resource
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent.parent/'pf427-nohash-experiment'))
from wire427 import header427
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent.parent/'pf430-merkle-host'))
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent.parent/'pf433-adaptive-host'))
import tree433
d=pathlib.Path(sys.argv[1]);cmd=sys.argv[2:]
assert cmd and cmd[0].endswith('/qemu-system-x86_64')
p=d/'screen416.sock';assert len(os.fsencode(p))<=100 and not p.exists()
s=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM);s.bind(str(p));p.chmod(0o600);s.listen(1);s.settimeout(35)
RGB=1280*720*3;rows=[];log=d/'evidence/guest.raw';child=None;c=None
def exact(c,n,seconds=12,m=None,first=False):
    assert 0<=n<=RGB
    b=bytearray(n);view=memoryview(b);off=0;end=time.monotonic()+seconds
    while off<n:
        remain=end-time.monotonic();assert remain>0,'frame deadline'
        c.settimeout(remain)
        a=time.monotonic_ns()
        # One byte only on first call: its blocking duration is explicitly separate.
        k=c.recv_into(view[off:off+1] if first and off==0 else view[off:])
        btime=time.monotonic_ns();assert k>0,'screen EOF'
        if m is not None:
            if first and off==0:
                assert k==1;m['wait_first_read_ns']=btime-a
            else:m['transfer_read_ns']+=btime-a
            m['read_calls']+=1;m['read_bytes']+=k
        off+=k
    return b
r0=resource.getrusage(resource.RUSAGE_CHILDREN);start_child=time.monotonic_ns()
try:
    with log.open('wb') as f:
        child=subprocess.Popen(cmd+['-chardev','socket,id=pf416screen,path='+str(p)+',server=off','-device','virtserialport,bus=pf355files.0,chardev=pf416screen,name=playforge.screen416'],stdout=f,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL)
        c,_=s.accept();peer=struct.unpack('3i',c.getsockopt(socket.SOL_SOCKET,socket.SO_PEERCRED,12))
        assert peer[0]==child.pid and peer[1]==os.getuid() and child.poll() is None,peer
        s.close();print('PF416_PRIVATE_QEMU_SCREEN_PEER_EXACT_PID_UID',flush=True)
        mode=os.environ.get('PF430_WIRE');assert mode=='PFA4';merkle=True;nohash=False;header_size=136 if merkle else 104
        base_tree=None;base_type=0;streak=0;base_flat=None
        base=None;base_sha=None;base_seq=0;stopped=False;wine_exit=None;selected_ready=False
        def timely_read(n,seconds,m,first=False):return exact(c,n,seconds,m,first)
        for seq in range(1,1001):
            mtr=dict(wait_first_read_ns=0,transfer_read_ns=0,read_calls=0,read_bytes=0,reconstruct_ns=0,sender_sha_ns=0,sender_digest_compare_ns=0,observer_sha_ns=0)
            start=time.monotonic_ns();h=timely_read(header_size,180 if seq==1 else 12,mtr,True)
            if merkle:n,bs,bsha,digest,kind,count,flat=tree433.header(h,seq,base_seq,base_sha,base_type)
            else:n,bs,bsha,digest,kind,count=header427(h,mode,seq,base_seq,base_sha);flat=None
            first_dirty=None;ids=[]
            if nohash:assert bsha==bytes(32) and digest==bytes(32),'PFP2 digest fields must be zero'
            if kind==0:
                assert (merkle or (bs==0 and bsha==bytes(32))) and count==0 and n==RGB
                pixels=timely_read(n,12,mtr);payload=pixels
            else:
                assert base is not None and bs==base_seq and bsha==base_sha
                assert 0<=n<RGB and 0<=count<=240 and ((count==0)==(n==0))
                payload=timely_read(n,12,mtr);recon_start=time.monotonic_ns();pixels=base if count==0 else bytearray(base);off=0;last=-1
                for _ in range(count):
                    assert off+4<=n
                    tile,zero=struct.unpack_from('!HH',payload,off);off+=4
                    assert last<tile<240 and zero==0;last=tile;ids.append(tile)
                    x=(tile%20)*64;y=(tile//20)*64;rh=min(64,720-y);bytes_tile=64*rh*3
                    assert off+bytes_tile<=n
                    tile_changed=False
                    for row in range(rh):
                        dest=((y+row)*1280+x)*3
                        incoming=payload[off+row*64*3:off+(row+1)*64*3]
                        if incoming!=base[dest:dest+64*3]:tile_changed=True;first_dirty=y+row if first_dirty is None else min(first_dirty,y+row)
                        pixels[dest:dest+64*3]=incoming
                    assert tile_changed
                    off+=bytes_tile
                assert off==n
                mtr['reconstruct_ns']=time.monotonic_ns()-recon_start
            if kind!=0:assert (first_dirty is None)==(count==0)
            # Independent full RGB observer in BOTH matched trials, separate measured phase.
            a=time.monotonic_ns();computed=hashlib.sha256(pixels).digest();mtr['observer_sha_ns']=time.monotonic_ns()-a
            a=time.monotonic_ns()
            if merkle:
                actual_ids=tree433.dirty_ids(base,pixels) if kind==0 and base is not None and (seq-1)%60!=0 else ids
                expected,pending_streak=tree433.mode(seq,actual_ids,base_type,streak)
                assert kind==expected,(seq,kind,expected,len(actual_ids))
                if kind<2:
                    assert computed==flat
                    if kind==1 and count==0:assert base_type==1 and flat==base_flat
                    pending_tree=None;content=flat;pending_type=1
                elif kind==3:
                    assert base_type==1 and count>0
                    pending_tree=tree433.full(pixels);content=pending_tree[1];pending_type=2
                else:
                    assert base_type==2 and base_tree is not None
                    pending_tree=tree433.update(base_tree,pixels,ids);content=pending_tree[1];pending_type=2
                assert tree433.root(seq,kind,base_type,base_seq,bsha,content)==digest
            else:assert computed==digest
            mtr['sender_sha_ns']=time.monotonic_ns()-a
            end=time.monotonic_ns()
            with log.open('rb') as observed:
                offset=max(0,log.stat().st_size-65536);observed.seek(offset)
                lines=observed.read(65536).splitlines()
                if offset:lines=lines[1:]
                if b'PF416_SELECTED_WINE_EXEC_READY' in lines:selected_ready=True
                for line in lines:
                    m=re.fullmatch(rb'PF315_GUEST_PROCESS_EXIT=([0-9]{1,3})',line)
                    if m:wine_exit=int(m[1])
            op=2 if wine_exit is not None else 0
            stopped=op==2
            ack_begin=time.monotonic_ns();c.sendall(struct.pack('!4sHHQHHHH',b'PFK3',3,24,seq,op,0,0,0));ack_end=time.monotonic_ns()
            mtr['ack_write_ns']=ack_end-ack_begin;mtr['ready_to_ack_ns']=ack_end-end
            assert mtr['read_bytes']==n+header_size
            rows.append(dict(seq=seq,sha256=computed.hex(),metrics=mtr,kind=kind,tiles=count,payload=n,wire=n+header_size,verified_ns=end,op=op,first_dirty=first_dirty,selected_started=selected_ready,observed_exit=wine_exit))
            base=pixels;base_sha=digest;base_seq=seq
            if merkle:base_tree=pending_tree;base_type=pending_type;streak=pending_streak;base_flat=flat if pending_type==1 else None
            if stopped:break
        assert stopped and wine_exit==0 and selected_ready,'bounded natural CPU fixture exit required'
        # VirtIO chardev stays connected until the real QEMU process exits.
        # The Win64 fixture intentionally waits 15s after the click before exit.
        # One shared terminal deadline; never accept any post-STOP payload.
        stop_start=time.monotonic();stop_deadline=stop_start+120
        while True:
            remaining=stop_deadline-time.monotonic();assert remaining>0,'terminal EOF deadline after STOP'
            c.settimeout(min(1.0,remaining))
            try: extra=c.recv(1)
            except TimeoutError: continue
            assert extra==b'', 'data after STOP';break
        c.close();c=None
        remaining=stop_deadline-time.monotonic();assert remaining>0,'terminal QEMU exit deadline'
        child_rc=child.wait(timeout=remaining)
        print('PF416_POST_STOP_EOF_QEMU_EXIT_BOUNDED exit=%d elapsed_ms=%d'%(child_rc,(time.monotonic()-stop_start)*1000),flush=True)
    r1=resource.getrusage(resource.RUSAGE_CHILDREN)
    assert child_rc==0 and rows and rows[0]['kind']==0
    serial=log.read_text(errors='replace').splitlines()
    expected='PF416_GUEST_SCREEN_STREAM_DONE frames=%d taps=0 stop=1 keys=%d deltas=%d payload_bytes=%d'%(len(rows),sum(r['kind']==0 for r in rows),sum(r['kind']!=0 for r in rows),sum(r['payload'] for r in rows))
    assert serial.count(expected)==1
    order=['PF416_SCREEN_WINE_UID_RAW_PORT_OPEN_DENIED','PF416_GUEST_SCREEN_PORT_READY','PF416_SCREEN_PRIVATE_NAMESPACE_ISOLATED','PF416_SCREEN_DEDICATED_UID_INHERITED_CHAR_FD_OK','PF443_RAW_ACKED_BGRX_CHANGED_RGB','PF416_GUEST_SCREEN_CAPTURE_READY size=1280x720','PF416_GUEST_SCREEN_PARENT_FDS_CLOSED','PF416_SELECTED_WINE_EXEC_READY','PF315_GUEST_PROCESS_EXIT=0',expected,'PF416_GUEST_SCREEN_STREAM_CLEAN','PF315_GUEST_WINESERVER_DRAINED','PF355_DIRECT_SOURCE_UNMOUNTED','PF315_GUEST_SESSION_COMPLETE']
    assert all(serial.count(m)==1 for m in order)
    assert [serial.index(m) for m in order]==sorted(serial.index(m) for m in order)
    assert serial.count('PF439_KEYBOARD_COUNTS keys=0 printable=0 backspace=0 enter=0 escape=0')==1
    span=(rows[-1]['verified_ns']-rows[0]['verified_ns'])/1e9 if len(rows)>1 else 0
    report=dict(wire_mode='PFA4',sender_digest_verified=True,frames=rows,transport_per_second=(len(rows)-1)/span if span else 0,qemu_exit=child_rc,child_cpu_seconds=(r1.ru_utime+r1.ru_stime)-(r0.ru_utime+r0.ru_stime),child_wall_seconds=(time.monotonic_ns()-start_child)/1e9,scope='Host QEMU process total including boot/cleanup; not measured CPU body time')
    (d/'evidence/frames.json').write_text(json.dumps(report,indent=2)+'\n')
    print('PF446_AUTHENTICATED_PFA4_ALL_FRAMES_NATURAL_CPU_EXIT_NO_INPUT_PASS',len(rows),flush=True)
finally:
    if c:c.close()
    s.close()
    if child and child.poll() is None:
        child.terminate()
        try:child.wait(timeout=5)
        except subprocess.TimeoutExpired:child.kill();child.wait(timeout=5)
    if p.exists():p.unlink()

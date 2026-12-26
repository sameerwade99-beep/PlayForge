#!/usr/bin/env python3
"""Authenticated QEMU child, exact PFS2 live viewport reconstruction; no pixel files."""
import sys,os,socket,struct,subprocess,time,hashlib,pathlib,json,re
from wire427 import header427
d=pathlib.Path(sys.argv[1]);cmd=sys.argv[2:]
assert cmd and cmd[0].endswith('/qemu-system-x86_64')
p=d/'screen416.sock';assert len(os.fsencode(p))<=100 and not p.exists()
s=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM);s.bind(str(p));p.chmod(0o600);s.listen(1);s.settimeout(35)
RGB=1280*720*3;rows=[];log=d/'evidence/guest.raw';child=None;c=None
def exact(c,n,seconds=12):
    assert 0<=n<=RGB
    b=bytearray(n);view=memoryview(b);off=0;end=time.monotonic()+seconds
    while off<n:
        remain=end-time.monotonic();assert remain>0,'frame deadline'
        c.settimeout(remain);k=c.recv_into(view[off:]);assert k>0,'screen EOF';off+=k
    return b
def color(rgb):
    center=list(rgb[(360*1280+640)*3:(360*1280+640)*3+3])
    if all(abs(x-y)<=2 for x,y in zip(center,[26,51,204])): tag='blue'
    elif all(abs(x-y)<=2 for x,y in zip(center,[0,191,26])): tag='green'
    else: tag='other'
    return center,tag
try:
    with log.open('wb') as f:
        child=subprocess.Popen(cmd+['-chardev','socket,id=pf416screen,path='+str(p)+',server=off','-device','virtserialport,bus=pf355files.0,chardev=pf416screen,name=playforge.screen416'],stdout=f,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL)
        c,_=s.accept();peer=struct.unpack('3i',c.getsockopt(socket.SOL_SOCKET,socket.SO_PEERCRED,12))
        assert peer[0]==child.pid and peer[1]==os.getuid() and child.poll() is None,peer
        s.close();print('PF416_PRIVATE_QEMU_SCREEN_PEER_EXACT_PID_UID',flush=True)
        mode=os.environ.get('PF427_WIRE');assert mode in ('PFS2','PFP2');nohash=mode=='PFP2'
        base=None;base_sha=None;base_seq=0;blue=green=0;tapped=False;stopped=False;present_ready=False
        first_capture=None;wine_exit=None;stop_reason=None;selected_ready=False
        for seq in range(1,501):
            start=time.monotonic_ns();h=exact(c,104,180 if seq==1 else 12)
            n,bs,bsha,digest,kind,count=header427(h,mode,seq,base_seq,base_sha)
            first_dirty=None
            if nohash:assert bsha==bytes(32) and digest==bytes(32),'PFP2 digest fields must be zero'
            if kind==0:
                assert bs==0 and bsha==bytes(32) and count==0 and n==RGB
                pixels=exact(c,n)
            else:
                assert base is not None and bs==base_seq and bsha==base_sha
                assert 0<=n<RGB and 0<=count<=240 and ((count==0)==(n==0))
                pixels=bytearray(base);payload=exact(c,n);off=0;last=-1
                for _ in range(count):
                    assert off+4<=n
                    tile,zero=struct.unpack_from('!HH',payload,off);off+=4
                    assert last<tile<240 and zero==0;last=tile
                    x=(tile%20)*64;y=(tile//20)*64;rh=min(64,720-y);bytes_tile=64*rh*3
                    assert off+bytes_tile<=n
                    for row in range(rh):
                        dest=((y+row)*1280+x)*3
                        incoming=payload[off+row*64*3:off+(row+1)*64*3]
                        if incoming!=base[dest:dest+64*3]:first_dirty=y+row if first_dirty is None else min(first_dirty,y+row)
                        pixels[dest:dest+64*3]=incoming
                    off+=bytes_tile
                assert off==n
            if kind==1:assert (first_dirty is None)==(count==0)
            computed=hashlib.sha256(pixels).digest()
            if not nohash:assert computed==digest
            end=time.monotonic_ns();center,tag=color(pixels)
            if first_capture is None:first_capture=time.monotonic()
            with log.open('rb') as observed:
                offset=max(0,log.stat().st_size-65536);observed.seek(offset)
                lines=observed.read(65536).splitlines()
                if offset:lines=lines[1:]
                if b'PF416_SELECTED_WINE_EXEC_READY' in lines:selected_ready=True
                if selected_ready and tag=='blue':present_ready=True
                for line in lines:
                    m=re.fullmatch(rb'PF315_GUEST_PROCESS_EXIT=([0-9]{1,3})',line)
                    if m:wine_exit=int(m[1])
            if not present_ready:tag='other'
            if tag=='blue' and not tapped:blue+=1
            if tag=='green' and tapped:green+=1
            op=0;x=y=0
            if wine_exit is not None:
                op=2;stopped=True
                if tapped and green>=5 and wine_exit==0:
                    stop_reason='verified_natural_wine_exit'
                else:
                    stop_reason='wine_exit_before_live_tap'
                print('PF416_HOST_STOP_AFTER_ACTUAL_WINE_EXIT code=%d'%wine_exit,flush=True)
            elif not present_ready and time.monotonic()-first_capture>=150:
                op=2;stopped=True;stop_reason='present_deadline'
                print('PF416_PRESENT_DEADLINE_EXPIRED',flush=True)
            elif blue>=3 and not tapped:
                op=1;x=640;y=360;tapped=True
            # Avoid saturating guest Xorg/TCG while the selected process starts.
            if not present_ready and op==0:time.sleep(0.5)
            c.sendall(struct.pack('!4sHHQHHHH',b'PFA1',1,24,seq,op,x,y,0))
            rows.append(dict(seq=seq,sha256=computed.hex(),center=center,tag=tag,kind=kind,tiles=count,payload=n,wire=n+104,receive_verify_us=(end-start)//1000,verified_ns=end,op=op,first_dirty=first_dirty))
            if tag!='other' or n>0 or seq%20==0:
                print('PF416_REAL_FRAME seq=%d kind=%d tiles=%d payload=%d center=%s tag=%s rx_verify_us=%d op=%d'%(seq,kind,count,n,center,tag,(end-start)//1000,op),flush=True)
            base=pixels;base_sha=digest;base_seq=seq
            if stopped:break
        assert stopped,'bounded stream exhausted without STOP'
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
    visible=[r for r in rows if r['tag'] in ('blue','green')]
    span=(visible[-1]['verified_ns']-visible[0]['verified_ns'])/1e9 if len(visible)>1 else 0
    actual=sum(r['wire'] for r in visible);full=len(visible)*(RGB+104)
    report={'wire_mode':mode,'sender_digest_verified':not nohash,'frames':rows,'visible_frames':len(visible),'visible_unique':len({r['sha256'] for r in visible}),'visible_wire_bytes':actual,'visible_full_frame_equivalent_bytes':full,'wire_reduction':1-actual/full if full else 0,'visible_transport_fps':(len(visible)-1)/span if span>0 else 0,'stop_reason':stop_reason,'wine_exit_before_stop':wine_exit,'qemu_exit':child_rc,'scope':'host exact accelerated Wine selected synthetic PE, full RGB viewport transport only; no tablet, GTA, game or physical scanout FPS'}
    (d/'evidence/frames.json').write_text(json.dumps(report,indent=2)+'\n')
    assert child_rc==0
    assert stop_reason=='verified_natural_wine_exit' and wine_exit==0 and tapped and blue>=3 and green>=5, stop_reason
    assert rows[0]['kind']==0 and len({r['sha256'] for r in visible if r['tag']=='blue'})>=2
    assert len({r['sha256'] for r in visible if r['tag']=='green'})>=2
    assert any(r['kind']==1 and r['tiles']>0 for r in visible), 'no actual changed-tile delta'
    assert span>0
    # Reporter has independently counted precisely what this private channel ACKed.
    serial=log.read_text(errors='replace').splitlines()
    expected='PF416_GUEST_SCREEN_STREAM_DONE frames=%d taps=1 stop=1 keys=%d deltas=%d payload_bytes=%d'%(len(rows),sum(r['kind']==0 for r in rows),sum(r['kind']==1 for r in rows),sum(r['payload'] for r in rows))
    assert serial.count(expected)==1,expected
    order=['PF416_SCREEN_WINE_UID_RAW_PORT_OPEN_DENIED','PF416_GUEST_SCREEN_PORT_READY','PF416_SCREEN_PRIVATE_NAMESPACE_ISOLATED','PF416_SCREEN_DEDICATED_UID_INHERITED_CHAR_FD_OK','PF416_GUEST_SCREEN_CAPTURE_READY size=1280x720','PF416_GUEST_SCREEN_PARENT_FDS_CLOSED','PF416_SELECTED_WINE_EXEC_READY','PF315_GUEST_PROCESS_EXIT=0',expected,'PF416_GUEST_SCREEN_STREAM_CLEAN','PF315_GUEST_WINESERVER_DRAINED','PF355_DIRECT_SOURCE_UNMOUNTED','PF315_GUEST_SESSION_COMPLETE']
    assert all(serial.count(m)==1 for m in order)
    assert [serial.index(m) for m in order]==sorted(serial.index(m) for m in order)
    print('PF416_AUTHENTICATED_REPORTER_COUNTERS_AND_NATURAL_EXIT_ORDER_PASS',flush=True)
    print('PF427_HOST_EXPECTED_WIRE=%s sender_digest_verified=%s observational_sha_all_frames=1'%(mode,str(not nohash)),flush=True)
    print('PF416_ACTUAL_WINE_LIVE_DELTA_TAP_STOP_PASS frames=%d visible=%d unique=%d wire_bytes=%d full_equivalent=%d reduction=%.4f transport_fps=%.3f'%(len(rows),len(visible),report['visible_unique'],actual,full,report['wire_reduction'],report['visible_transport_fps']),flush=True)
finally:
    if c:c.close()
    s.close()
    if child and child.poll() is None:
        child.terminate()
        try:child.wait(timeout=5)
        except subprocess.TimeoutExpired:child.kill();child.wait(timeout=5)
    if p.exists():p.unlink()

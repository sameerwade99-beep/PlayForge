#!/usr/bin/env python3
"""Authenticated QEMU child, exact PFS2 live viewport reconstruction; no pixel files."""
import sys,os,socket,struct,subprocess,time,hashlib,pathlib,json,re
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
        mode=os.environ.get('PF430_WIRE');assert mode=='PFA4';merkle=True;nohash=False;header_size=136 if merkle else 104
        trial='correctness';correctness=True
        base_tree=None;base_type=0;streak=0;base_flat=None;wire_bytes=0;replay_expected=[]
        replay=None
        blue_hashes=set();first_blue_ns=None;last_blue_hash=None
        base=None;base_sha=None;base_seq=0;blue=green=0;tapped=False;stopped=False;present_ready=False
        # Fixed synthetic all-printable input only; never save typed bytes in logs.
        input_codes=list(range(32,127))+[ord('X'),8,13,27];key_index=0
        escape_sent=False;escape_return=False;escape_deadline=None;pre_escape_sha=None;returned_green=0
        tap_rgb_sha=None;tap_deadline=None;edit_deadline=None;edit_hits=0;edit_ready=False
        first_capture=None;wine_exit=None;stop_reason=None;selected_ready=False
        def read_budget(default):
            if correctness and first_blue_ns is not None and not tapped:
                remain=(first_blue_ns+5000000000-time.monotonic_ns())/1e9
                if remain<=0:
                    raise AssertionError('correctness deadline')
                return min(default,remain)
            return default
        def timely_read(n,default,m,first=False):
            try:return exact(c,n,read_budget(default),m,first)
            except (TimeoutError,AssertionError):
                if correctness and first_blue_ns is not None and not tapped and time.monotonic_ns()-first_blue_ns>=5000000000:
                    reason='NO_SECOND_FINGERPRINT_BEFORE_TAP' if len(blue_hashes)<2 else 'CORRECTNESS_TAP_GATE_DEADLINE'
                    print('%s frames=%d last_hash=%s'%(reason,blue,last_blue_hash),flush=True)
                    raise AssertionError(reason)
                raise
        for seq in range(1,501):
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
            if tag=='blue' and not tapped:
                blue+=1
                if first_blue_ns is None:first_blue_ns=time.monotonic_ns()
                if correctness:
                    assert computed is not None;last_blue_hash=computed.hex();blue_hashes.add(last_blue_hash)
            if tag=='green' and tapped:green+=1
            op=0;x=y=0
            # Known fixed synthetic EDIT rectangle from actual Win32 source, not an arbitrary game.
            # Test real verified RGB in its lower interior (away from typed text), plus contrast.
            edit_samples=[tuple(pixels[(yy*1280+xx)*3:(yy*1280+xx)*3+3]) for xx in (180,410,640,870,1100) for yy in (570,578)]
            bright=sum(min(p)>=200 and max(p)-min(p)<=12 for p in edit_samples)
            field_visible=bright>=8 and min(center)<160 and computed!=tap_rgb_sha
            if escape_sent and not escape_return and tag=='green' and not field_visible and computed!=pre_escape_sha:
                escape_return=True
                print('PF439_ESCAPE_RETURN_PIXELS_VERIFIED seq=%d center=%s field_bright=%d/10'%(seq,center,bright),flush=True)
            if escape_return and tag=='green':returned_green+=1
            if tapped and not edit_ready and field_visible:edit_hits+=1
            elif tapped and not edit_ready:edit_hits=0
            if tapped and not edit_ready and edit_hits>=2:
                edit_ready=True;edit_deadline=time.monotonic()+30
                print('PF439_EDIT_VISIBLE_VERIFIED samples=%d/10 center=%s'%(bright,center),flush=True)
            if wine_exit is not None:
                op=2;stopped=True
                if tapped and returned_green>=5 and escape_return and wine_exit==0 and key_index==len(input_codes):
                    stop_reason='verified_natural_wine_exit'
                else:
                    stop_reason='wine_exit_before_live_tap'
                print('PF416_HOST_STOP_AFTER_ACTUAL_WINE_EXIT code=%d'%wine_exit,flush=True)
            elif not present_ready and time.monotonic()-first_capture>=150:
                op=2;stopped=True;stop_reason='present_deadline'
                print('PF416_PRESENT_DEADLINE_EXPIRED',flush=True)
            elif correctness and first_blue_ns is not None and not tapped and time.monotonic_ns()-first_blue_ns>=5000000000:
                op=2;stopped=True;stop_reason='NO_SECOND_FINGERPRINT_BEFORE_TAP' if len(blue_hashes)<2 else 'CORRECTNESS_TAP_GATE_DEADLINE'
                print('%s frames=%d last_hash=%s'%(stop_reason,blue,last_blue_hash),flush=True)
            elif blue>=3 and not tapped and (not correctness or len(blue_hashes)>=2):
                op=1;x=640;y=360;tapped=True;tap_rgb_sha=computed;tap_deadline=time.monotonic()+5
            elif tapped and not edit_ready and time.monotonic()>=tap_deadline:
                op=2;stopped=True;stop_reason='EDIT_VISIBLE_DEADLINE'
                print('PF439_EDIT_VISIBLE_DEADLINE samples=%s center=%s'%(edit_samples,center),flush=True)
            elif edit_ready and key_index<len(input_codes):
                if time.monotonic()>=edit_deadline or not field_visible:
                    op=2;stopped=True;stop_reason='EDIT_INPUT_DEADLINE_OR_VISIBILITY_LOST'
                    print('PF439_EDIT_INPUT_TIMEOUT_OR_LOSS count=%d samples=%s center=%s'%(key_index,edit_samples,center),flush=True)
                else:
                    op=3;x=input_codes[key_index];key_index+=1
                    if x==27:escape_sent=True;pre_escape_sha=computed;escape_deadline=time.monotonic()+5
            elif escape_sent and not escape_return and time.monotonic()>=escape_deadline:
                op=2;stopped=True;stop_reason='ESCAPE_RETURN_PIXEL_DEADLINE'
                print('PF439_ESCAPE_RETURN_PIXEL_DEADLINE center=%s field_bright=%d/10'%(center,bright),flush=True)
            # Avoid saturating guest Xorg/TCG while the selected process starts.
            if not present_ready and op==0:time.sleep(0.5)
            ack_begin=time.monotonic_ns();c.sendall(struct.pack('!4sHHQHHHH',b'PFK3',3,24,seq,op,x,y,0));ack_end=time.monotonic_ns()
            mtr['ack_write_ns']=ack_end-ack_begin;mtr['ready_to_ack_ns']=ack_end-end
            assert mtr['read_bytes']==n+header_size
            rows.append(dict(seq=seq,sha256=computed.hex() if computed is not None else None,metrics=mtr,center=center,tag=tag,kind=kind,tiles=count,payload=n,wire=n+header_size,receive_verify_us=(end-start)//1000,verified_ns=end,op=op,key_class=('backspace' if x==8 else 'enter' if x==13 else 'escape' if x==27 else 'printable') if op==3 else None,first_dirty=first_dirty))
            if tag!='other' or n>0 or seq%20==0:
                print('PF416_REAL_FRAME seq=%d kind=%d tiles=%d payload=%d center=%s tag=%s rx_verify_us=%d op=%d'%(seq,kind,count,n,center,tag,(end-start)//1000,op),flush=True)
            base=pixels;base_sha=digest;base_seq=seq
            if merkle:base_tree=pending_tree;base_type=pending_type;streak=pending_streak;base_flat=flat if pending_type==1 else None
            if stopped:break
        assert stopped,'bounded stream exhausted without STOP'
        if stop_reason in ('NO_SECOND_FINGERPRINT_BEFORE_TAP','CORRECTNESS_TAP_GATE_DEADLINE'):raise AssertionError(stop_reason)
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
    actual=sum(r['wire'] for r in visible);full=len(visible)*(RGB+header_size)
    report={'wire_mode':mode,'trial':trial,'sender_digest_verified':True,'frames':rows,'visible_frames':len(visible),'visible_unique':len({r['sha256'] for r in visible}) if not nohash or correctness else None,'visible_wire_bytes':actual,'visible_full_frame_equivalent_bytes':full,'wire_reduction':1-actual/full if full else 0,'visible_transport_fps':(len(visible)-1)/span if span>0 else 0,'stop_reason':stop_reason,'wine_exit_before_stop':wine_exit,'qemu_exit':child_rc,'scope':'host exact accelerated Wine selected synthetic PE, full RGB viewport transport only; no tablet, GTA, game or physical scanout FPS'}
    (d/'evidence/frames.json').write_text(json.dumps(report,indent=2)+'\n')
    assert child_rc==0
    assert edit_ready and escape_sent and escape_return and returned_green>=5 and key_index==len(input_codes)==99
    assert sum(r['op']==3 for r in rows)==99
    assert stop_reason=='verified_natural_wine_exit' and wine_exit==0 and tapped and blue>=3 and green>=5, stop_reason
    assert rows[0]['kind']==0
    if correctness:
        assert len({r['sha256'] for r in visible if r['tag']=='blue'})>=2
        assert len({r['sha256'] for r in visible if r['tag']=='green'})>=2

    assert any(r['kind']!=0 and r['tiles']>0 for r in visible), 'no actual changed-tile delta'
    assert span>0
    # Reporter has independently counted precisely what this private channel ACKed.
    serial=log.read_text(errors='replace').splitlines()
    expected='PF416_GUEST_SCREEN_STREAM_DONE frames=%d taps=1 stop=1 keys=%d deltas=%d payload_bytes=%d'%(len(rows),sum(r['kind']==0 for r in rows),sum(r['kind']!=0 for r in rows),sum(r['payload'] for r in rows))
    assert serial.count(expected)==1,expected
    assert serial.count('PF439_KEYBOARD_CONTROL_PFK3_ASCII_ESCAPE_ONLY')==1
    assert serial.count('PF439_KEYBOARD_COUNTS keys=99 printable=96 backspace=1 enter=1 escape=1')==1
    assert serial.count('PF318_APP_LOG: PF436_WIN32_EDIT_EXACT_ASCII_BACKSPACE_ENTER_PASS chars=95')==1
    order=['PF416_SCREEN_WINE_UID_RAW_PORT_OPEN_DENIED','PF416_GUEST_SCREEN_PORT_READY','PF416_SCREEN_PRIVATE_NAMESPACE_ISOLATED','PF416_SCREEN_DEDICATED_UID_INHERITED_CHAR_FD_OK','PF416_GUEST_SCREEN_CAPTURE_READY size=1280x720','PF416_GUEST_SCREEN_PARENT_FDS_CLOSED','PF416_SELECTED_WINE_EXEC_READY','PF315_GUEST_PROCESS_EXIT=0',expected,'PF416_GUEST_SCREEN_STREAM_CLEAN','PF315_GUEST_WINESERVER_DRAINED','PF355_DIRECT_SOURCE_UNMOUNTED','PF315_GUEST_SESSION_COMPLETE']
    assert all(serial.count(m)==1 for m in order)
    assert [serial.index(m) for m in order]==sorted(serial.index(m) for m in order)
    assert serial.count('PF318_APP_LOG: PF439_WIN32_ESCAPE_KEY_RECEIVED')==1
    assert serial.count('PF318_APP_LOG: PF439_WIN32_ESCAPE_PANE_CLOSED_PARENT_FOCUS_PASS')==1
    print('PF439_AUTHENTICATED_PFK3_ASCII_ESCAPE_REAL_WIN32_PANE_RETURN_PASS',flush=True)
    print('PF416_AUTHENTICATED_REPORTER_COUNTERS_AND_NATURAL_EXIT_ORDER_PASS',flush=True)
    print('PF430_HOST_EXPECTED_WIRE=%s sender_digest_verified=True independent_rgb_sha=all_frames'%mode,flush=True)
    print('PF416_ACTUAL_WINE_LIVE_DELTA_TAP_STOP_PASS frames=%d visible=%d unique=%s wire_bytes=%d full_equivalent=%d reduction=%.4f transport_fps=%.3f'%(len(rows),len(visible),report['visible_unique'],actual,full,report['wire_reduction'],report['visible_transport_fps']),flush=True)
finally:
    if c:c.close()
    s.close()
    if child and child.poll() is None:
        child.terminate()
        try:child.wait(timeout=5)
        except subprocess.TimeoutExpired:child.kill();child.wait(timeout=5)
    if p.exists():p.unlink()

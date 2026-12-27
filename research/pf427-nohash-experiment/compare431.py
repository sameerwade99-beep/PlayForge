import json,pathlib,statistics,sys
d=pathlib.Path(sys.argv[1]);order=[50,100,100,50,50,100];rows=[]
for i,ms in enumerate(order,1):
 p=d/('evidence-%d-%d'%(i,ms))
 a=json.loads((p/'aggregate428-result.json').read_text());q=json.loads((p/'benchmark-result.json').read_text());f=json.loads((p/'frames.json').read_text())
 assert a['wire_mode']=='PFP2' and f['sender_digest_verified']==False and f['trial']=='timing'
 assert a['minimum_capture_start_gap_ns']>=ms*10**6
 assert all(x['metrics']['observer_sha_ns']==0 and x['metrics']['sender_sha_ns']==0 for x in f['frames'])
 gap=[(y['verified_ns']-x['verified_ns'])/1e6 for x,y in zip(f['frames'],f['frames'][1:]) if x['tag']==y['tag']=='green']
 assert len(gap)>=5
 row=dict(trial=i,pacing_ms=ms,frames=a['frames'],visible_frames=f['visible_frames'],transport_fps=f['visible_transport_fps'],green_gap_median_ms=statistics.median(gap),capture=a['stages']['capture'],compare=a['stages']['compare'],pace=a['stages']['pace'],qpc=q,host_qemu_cpu_s=f['host_qemu_cpu_ticks_tap_to_observed_exit']/f['host_clock_ticks_per_second'],host_wall_s=f['host_wall_ns_tap_to_observed_exit']/1e9)
 rows.append(row)
 for name in ('control.sha256','original.sha256','exact-source-inputs.sha256'):
  assert (p/name).read_bytes()==(d/'evidence-1-50'/name).read_bytes(),name
pairs=[]
for i in range(0,6,2):
 a,b=sorted(rows[i:i+2],key=lambda x:x['pacing_ms'])
 assert a['pacing_ms']==50 and b['pacing_ms']==100
 pairs.append(dict(pair=i//2+1,qpc50=a['qpc']['fps_x1000']/1000,qpc100=b['qpc']['fps_x1000']/1000,qpc_change=(b['qpc']['fps_x1000']/a['qpc']['fps_x1000']-1),cpu50=a['host_qemu_cpu_s'],cpu100=b['host_qemu_cpu_s']))
r=dict(rows=rows,pairs=pairs,median_paired_qpc_change=statistics.median(x['qpc_change'] for x in pairs),scope='Three same-runner alternating pairs PFP2 no sender integrity, no observer SHA; only pacing changed. QEMU process CPU ticks measured from TAP response to observed Wine exit, includes warmup and observation latency. Host-only synthetic QPC, not tablet, game or scanout FPS.')
(d/'evidence-shared'/'pacing431-result.json').write_text(json.dumps(r,indent=2)+'\n')
print('PF431_THREE_ALTERNATING_PACING_PAIRS_COMPLETE',json.dumps(r))

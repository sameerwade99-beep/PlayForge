#!/usr/bin/env python3
import pathlib,time,os,json,re
def stat(path):
    s=path.read_text()
    a=s.index('(');b=s.rindex(')')
    f=s[b+2:].split()
    return {'tid':int(s[:a]),'name':s[a+1:b],'start':int(f[19]),'utime':int(f[11]),'stime':int(f[12])}
def sample(pid,log,out,stop):
    rows=[];path=pathlib.Path('/proc')/str(pid)
    try:
        identity=stat(path/'stat')['start']
        for i in range(12):
            if stop.is_set():return
            with log.open('rb') as f:
                f.seek(max(0,log.stat().st_size-65536))
                if b'PF440_MEASURE_BEGIN' in f.read(65536).splitlines():break
            stop.wait(1)
        else:raise RuntimeError('missing exact measured trigger')
        for i in range(13):
            if stop.is_set():break
            assert stat(path/'stat')['start']==identity
            threads=[]
            for task in sorted((path/'task').iterdir()):
                try:
                    v=stat(task/'stat')
                    if re.fullmatch(r'CPU [0-9]+/TCG',v['name']):v['role']='tcg'
                    else:v['name']='unclassified';v['role']='other'
                    try:
                        a,b,c=map(int,(task/'schedstat').read_text().split());v.update(runtime_ns=a,delay_ns=b,slices=c)
                    except (PermissionError,FileNotFoundError,ValueError):pass
                    threads.append(v)
                except FileNotFoundError:continue
            rows.append({'monotonic_ns':time.monotonic_ns(),'process':{k:v for k,v in stat(path/'stat').items() if k!='name'},'threads':threads})
            stop.wait(1)
        out.write_text(json.dumps({'clock_ticks_per_sec':os.sysconf('SC_CLK_TCK'),'pid':pid,'start':identity,'samples':rows}))
    except Exception as e:
        out.write_text(json.dumps({'error':str(e),'samples':rows}))

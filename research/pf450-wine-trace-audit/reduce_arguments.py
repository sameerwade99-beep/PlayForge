#!/usr/bin/env python3
"""Bounded, synthetic-only trace reducer. Raw trace stays in disposable job.
No raw addresses, PIDs, paths outside existing signed virtual IDs, payloads,
credentials or arbitrary text enter output. Unknowns are explicit classes."""
import re,sys,json,pathlib,collections,hashlib
MAX_RAW=80*1024*1024
MAX_KEYS=24000
def parts(s):
    out=[];start=0;stack=[];quote=False;esc=False;angle=False
    for i,c in enumerate(s):
        if quote:
            if esc:esc=False
            elif c=="\\":esc=True
            elif c=='"':quote=False
            continue
        if c=='"':quote=True;continue
        if c=='<' and not stack:angle=True;continue
        if c=='>' and angle:angle=False;continue
        if angle:continue
        if c in '([{':stack.append(c)
        elif c in ')]}' and stack:stack.pop()
        elif c==',' and not stack:out.append(s[start:i].strip());start=i+1
    out.append(s[start:].strip());return out
def num(s):
    q=re.fullmatch(r'(?:0x[0-9a-fA-F]+|[0-9]+|-1)',s)
    if not q:return None
    return int(s,16 if s.startswith('0x') else 10)
def token(s):
    if re.fullmatch(r'(?:[A-Z][A-Z0-9_]*(?:\|[A-Z0-9_]+)*|0x[0-9a-fA-F]+|[0-9]+|-1)',s):return s
    return 'UNPARSED'
def sz(s):return num(s) if num(s) is not None and 0<=num(s)<=2**32 else 'UNPARSED'
def extract(line):
    m=re.match(r'^(\d+\.\d+)\s+([a-zA-Z_][a-zA-Z0-9_]*)\((.*)\)\s+=\s+([^ ]+)(?: +(.*))?$',line)
    if not m:return None
    t,name,a,r,tail=m.groups();r=num(r.split('<',1)[0])
    if r is None:return None
    err=re.match(r'^([A-Z][A-Z0-9]+)\b',tail or '')
    return (int(t.replace('.','')),name,parts(a),r,err[1] if r<0 and err else ('FAILED_UNKNOWN' if r<0 else 'OK'))
def classify(d):
    root=d/'chroot'; manifest=json.loads((d/'candidate/manifest.json').read_text())
    paths={'/runtime/'+p:i+1 for i,p in enumerate(sorted(set(manifest['files'])|set(manifest['dirs'])|set(manifest['links'])))}
    # Stable trace IDs are independent of broker catalogue object IDs.
    for p in ['/runtime/prefix/drive_c/pf444.exe','/etc/hosts','/etc/localtime','/etc/nsswitch.conf','/etc/resolv.conf','/lib64/ld-linux-x86-64.so.2']+[f'/lib/x86_64-linux-gnu/{x}' for x in ['libc.so.6','libm.so.6','libdl.so.2','libpthread.so.0','librt.so.1','libresolv.so.2','libutil.so.1','ld-linux-x86-64.so.2']]:
        if p not in paths:paths[p]=len(paths)+1
    def cls(p):
        if p.startswith(str(root)):p=p[len(str(root)):]
        if p.endswith(' (deleted)'):p=p[:-10]
        if p in paths:return 'SIGNED_'+str(paths[p])
        if p.startswith('/runtime/prefix/.wineserver/'):return 'PREFIX_SERVER_PRIVATE'
        if p.startswith('/runtime/prefix/'):return 'PREFIX_DYNAMIC_OR_ABSENT'
        if p.startswith('/runtime/wine-wow64/lib/wine/i386-unix/'):return 'ABSENT_I386'
        if p.startswith('/runtime/wine-wow64/'):return 'WINE_ABSENT_OR_UNPINNED'
        if p.startswith('/runtime/guest-libs/'):return 'LIB_ABSENT'
        if p.startswith('/proc/'):return 'PROC_SELF_EXE' if p in ('/proc/self/exe','/proc/thread-self/exe') else 'PROC_OTHER'
        if p.startswith('/dev/'):return 'DEV_FIXED' if p in ('/dev/null','/dev/zero','/dev/random','/dev/urandom') else 'DEV_OTHER'
        if p.startswith('/etc/'):return 'ETC_ABSENT_OR_SYNTHETIC'
        if p.startswith('/lib/') or p.startswith('/lib64/'):return 'GLIBC_ABSENT'
        if p.startswith('/usr/'):return 'USR_ABSENT'
        if p.startswith('/home/'):return 'HOME_SYNTHETIC'
        if p.startswith('/var/run/nscd/'):return 'NSCD_ABSENT'
        if p.startswith('/private-tmp/'):return 'PRIVATE_TMP'
        if p in ('/','/runtime','/runtime/prefix'):return 'ROOT_VIRTUAL'
        if p.startswith('pipe:['):return 'PIPE'
        if p.startswith('UNIX-STREAM:'):return 'VIRTUAL_UNIX_STREAM'
        if p.startswith('anon_inode:'):return 'ANON_INODE'
        if p.startswith(str(d/'evidence')+'/'):return 'LOG'
        return 'OTHER_ABSOLUTE' if p.startswith('/') else 'RELATIVE_UNRESOLVED'
    def patharg(s):
        if s=='""':return 'EMPTY'
        if not re.fullmatch(r'"[^"\\]*"',s):return 'PATH_UNPARSED'
        return cls(s[1:-1])
    def fdcls(s):
        q=re.match(r'^-?\d+<(.+)>',s)
        if q:return cls(q[1])
        if s.startswith('AT_FDCWD'):return 'CWD'
        return 'FD_NUMBER_ONLY'
    hist=collections.Counter();unknown=collections.Counter();vm={};events=[];total=0;tasks={}
    # Replay sorted syscall entries; inherited address space on clone, shared dict for CLONE_VM.
    # W+X only classify if complete coverage from tracked successful mmap ranges.
    def replace(m,a,b,k):
        out=[]
        for x,y,v in m:
            if y<=a or x>=b:out.append((x,y,v));continue
            if x<a:out.append((x,a,v))
            if y>b:out.append((b,y,v))
        if k:out.append((a,b,k))
        m[:]=sorted(out)
    def cover(m,a,b):
        k=set();cur=a
        for x,y,v in m:
            if y<=cur:continue
            if x>cur:break
            if x<=cur<y:k.add(v);cur=min(y,b)
            if cur==b:return sorted(k)
        return ['UNTRACKED_OR_PARTIAL']
    for f in sorted((d/'trace').iterdir()):
        total+=f.stat().st_size;assert total<=MAX_RAW
        pid=int(f.suffix[1:]);phase=f.name.split('.')[0];tasks[pid]=phase
        started=False;pending=None
        for i,line in enumerate(f.read_text(errors='replace').splitlines()):
            if re.search(r'\bexecve\("/runtime/wine-wow64/bin/(?:wine|wineserver)"',line):started=True
            # child traces have no initial launcher exec; detected below
            if '<unfinished ...>' in line:
                pending=line.split('<unfinished ...>',1)[0];continue
            resume=re.match(r'^\d+\.\d+\s+<\.\.\. [A-Za-z0-9_]+ resumed>\s*(.*)$',line)
            if resume and pending is not None:line=pending+resume[1];pending=None
            e=extract(line)
            if e:events.append((e[0],pid,i,phase,started,e[1:]))
    initial={pid for _,pid,_,_,s,_ in events if s}
    # Root launcher startup syscalls excluded; child events included even before its own exec.
    roots={pid for _,pid,_,_,_,(n,a,r,_) in events if n=='execve' and a and a[0] in ('"/runtime/wine-wow64/bin/wine"','"/runtime/wine-wow64/bin/wineserver"') and r==0}
    wx=collections.Counter()
    for _,pid,_,phase,started,(n,a,r,err) in sorted(events):
        if pid in roots and not started:continue
        m=vm.setdefault(pid,[])
        if n=='execve' and r==0:m=[];vm[pid]=m
        if n in ('clone','clone3') and r>0:
            flag=next((x for x in a if 'flags=' in x),'')
            ff=re.search(r'flags=([A-Z0-9_|]+)',flag)
            if ff and 'CLONE_VM' in ff[1].split('|'):vm[r]=m
            else:vm[r]=list(m)
        if n=='mmap' and len(a)==6 and r>=0 and num(a[1]) is not None:
            k=('SHARED' if 'MAP_SHARED' in a[3] else 'PRIVATE' if 'MAP_PRIVATE' in a[3] else 'UNKNOWN')+('_ANON' if 'MAP_ANONYMOUS' in a[3] else '_FILE_OR_OTHER')
            replace(m,r,r+num(a[1]),k)
        if n=='munmap' and len(a)==2 and r==0 and num(a[0]) is not None and num(a[1]) is not None:replace(m,num(a[0]),num(a[0])+num(a[1]),None)
        if n=='mprotect' and len(a)==3 and r==0 and 'PROT_WRITE' in a[2] and 'PROT_EXEC' in a[2]:
            k=cover(m,num(a[0]),num(a[0])+num(a[1])) if num(a[0]) is not None and num(a[1]) is not None else ['UNPARSED']
            wx[(phase,'+'.join(k),sz(a[1]))]+=1
        k=[]
        if n in ('open','openat') and len(a)>=2:
            j=1 if n=='openat' else 0;k=[fdcls(a[0]) if j else 'CWD',patharg(a[j]),token(a[j+1]),token(a[j+2]) if len(a)>j+2 else 'NONE']
        elif n in ('newfstatat',) and len(a)==4:k=[fdcls(a[0]),patharg(a[1]),token(a[3]),'STAT144_X86_ABI']
        elif n in ('fstat','fstatfs') and a:k=[fdcls(a[0]),'STAT144_X86_ABI' if n=='fstat' else 'STATFS120_X86_ABI']
        elif n in ('read','write','pread64','pwrite64') and len(a)>=3:k=[fdcls(a[0]),sz(a[2])]
        elif n=='writev' and len(a)==3:k=[fdcls(a[0]),sz(a[2])]
        elif n=='getdents64' and len(a)==3:k=[fdcls(a[0]),sz(a[2])]
        elif n in ('close','dup','fchdir') and a:k=[fdcls(a[0])]
        elif n=='dup2' and len(a)==2:k=[fdcls(a[0]),'SAME' if a[0].split('<')[0]==a[1].split('<')[0] else 'DIFFERENT']
        elif n=='fcntl' and len(a)>=2:k=[fdcls(a[0]),token(a[1]),token(a[2]) if len(a)>2 and a[1] in ('F_SETFD','F_SETFL','F_DUPFD','F_DUPFD_CLOEXEC') else 'STRUCT_OR_NONE']
        elif n in ('lseek','ftruncate') and len(a)>=2:k=[fdcls(a[0]),'NEGATIVE' if a[1].startswith('-') else 'NONNEGATIVE_OR_UNPARSED',token(a[2]) if len(a)>2 else sz(a[1])]
        elif n in ('mkdir','chmod','access') and len(a)==2:k=[patharg(a[0]),token(a[1])]
        elif n in ('chdir','unlink') and a:k=[patharg(a[0])]
        elif n=='rename' and len(a)==2:k=[patharg(a[0]),patharg(a[1])]
        elif n=='readlink' and len(a)==3:k=[patharg(a[0]),sz(a[2])]
        elif n=='faccessat2' and len(a)==4:k=[fdcls(a[0]),patharg(a[1]),token(a[2]),token(a[3])]
        elif n in ('getxattr','fgetxattr') and len(a)==4:
            # only fixed known system attribute labels; other unknown names not retained
            name=a[1] if a[1] in ('"user.DOSATTRIB"','"user.wine"','"user.xdg.origin.url"','"security.capability"') else 'OTHER_ATTR'
            k=[fdcls(a[0]) if n[0]=='f' else patharg(a[0]),name,sz(a[3])]
        elif n=='getcwd' and len(a)==2:k=[sz(a[1])]
        elif n=='umask' and a:k=[token(a[0])]
        elif n=='execve' and a:k=[patharg(a[0])] # argv/credentials not retained
        elif n in ('clone','clone3'):
            q=re.search(r'flags=([A-Z0-9_|]+)',','.join(a));k=[token(q[1]) if q else 'UNPARSED',sz(a[1]) if n=='clone3' and len(a)>1 else 'LEGACY']
        elif n in ('mmap','mprotect','munmap'):
            k=[sz(a[1])] if len(a)>1 else ['UNPARSED']
            if n!='munmap' and len(a)>2:k+=[token(a[2])]
            if n=='mmap' and len(a)==6:k+=[token(a[3]),fdcls(a[4])]
        else:continue
        # No returned pointer, raw PID/FD or string payload; bytes lengths for I/O only.
        outcome=err if r<0 else ('OK_BYTES_'+str(r) if n in ('read','write','pread64','pwrite64','writev','getdents64','readlink','getcwd','getxattr','fgetxattr') and r<=2**32 else 'OK')
        hist[(phase,n,*map(str,k),outcome)]+=1
        if 'UNPARSED' in k or 'PATH_UNPARSED' in k:unknown[(n,)]+=1
        assert len(hist)<=MAX_KEYS
    return {'schema':'PF450_TRACE_ARGS_V1','source':'exact authenticated closure; native host only','trace_bytes':total,'phase_count':dict(collections.Counter(tasks.values())),'signed_id_map':{str(i):p for p,i in sorted(paths.items())},'histogram':[[*k,v] for k,v in sorted(hist.items())],'parse_unknown':[[*k,v] for k,v in sorted(unknown.items())],'write_exec_mprotect':[[*k,v] for k,v in sorted(wx.items())],'scope':'No raw trace, address, pid, credential, buffer payload, or arbitrary path retained. Unknown classes are not allowlist.'}
if __name__=='__main__':
    d=pathlib.Path(sys.argv[1]);r=classify(d);assert r['histogram'] and r['write_exec_mprotect'];(d/'evidence/argument-histogram.json').write_text(json.dumps(r,separators=(',',':'))+'\n')
    print('PF450_BOUNDED_TRACE_ARGS',len(r['histogram']),'UNKNOWN',r['parse_unknown'],'WRITE_EXEC',r['write_exec_mprotect'])

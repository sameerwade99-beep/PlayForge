"""Host proof of the exact FIFO consumer: no inherited write cap, exact bounded prefix and real EOF."""
import pathlib,subprocess,sys,tempfile,resource
from prepare_profile412 import EXTRA
DRAIN='set -e; head -c 65536 > "$1"; wc -c > "$2"'
assert EXTRA.count(DRAIN)==1
assert "ulimit -f 1024" not in EXTRA
assert 'test "$(ulimit -f)" = unlimited' in EXTRA
for size in (0,1,65536,65537,737788):
    with tempfile.TemporaryDirectory() as td:
        p=pathlib.Path(td);head=p/"retained";excess=p/"excess";side=p/"producer.bin"
        code='''import sys,resource,pathlib
assert resource.getrlimit(resource.RLIMIT_FSIZE)[0]==resource.RLIM_INFINITY
pathlib.Path(sys.argv[1]).write_bytes(b"B"*(3*1024*1024))
n=int(sys.argv[2]);sys.stdout.buffer.write(bytes((i*17+3)%256 for i in range(n)))
'''
        prod=subprocess.Popen([sys.executable,"-c",code,str(side),str(size)],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        drain=subprocess.Popen(["sh","-c",DRAIN,"sh",str(head),str(excess)],stdin=prod.stdout)
        prod.stdout.close()
        d=drain.wait(timeout=10);rc=prod.wait(timeout=10)
        assert d==rc==0,(size,d,rc,prod.stderr.read())
        assert side.stat().st_size==3*1024*1024
        assert head.read_bytes()==bytes((i*17+3)%256 for i in range(min(size,65536)))
        assert int(excess.read_text())==max(0,size-65536)
print("PF412_EXACT_BOUNDED_DRAIN_5_CASES_PRODUCER_WRITES_3M_NO_RLIMIT_EOF_PASS")

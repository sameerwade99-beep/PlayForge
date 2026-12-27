import hashlib,pathlib,sys
src=pathlib.Path(sys.argv[1]);dst=pathlib.Path(sys.argv[2]);b=src.read_bytes()
assert hashlib.sha256(b).hexdigest()=="28378ca52b9f450ea6e219532fee6dc5c9ff82dbdc3afef6717e8efaa02c1cf3"
old=b'WINEDEBUG=+timestamp,+loaddll,+d3d,+wgl,+x11drv,+win"$pf354_dialog_debug" /github/home/wine-wow64/bin/wine "$executable"\n'
new=b'WINEDEBUG=-all /github/home/wine-wow64/bin/wine "$executable"\n'
mark=b'echo PF325_GUEST_DIAGNOSTIC_POLICY=timeout:2400,verbose:yes,winedebug:+timestamp,+loaddll'
quiet=b'echo PF434_EXPERIMENT_ONLY_SELECTED_WINEDEBUG=-all'
assert b.count(old)==b.count(mark)==1 and b.count(new)==b.count(quiet)==0
out=b.replace(old,new).replace(mark,quiet)
assert out.replace(new,old).replace(quiet,mark)==b
# All other guest launch and isolation controls byte-exact unchanged.
assert out.count(b'WINEDEBUG=-all,err+all')==b.count(b'WINEDEBUG=-all,err+all')==1
dst.write_bytes(out)
print('PF434_EXACT_SELECTED_NO_ARGS_WINEDEBUG_ONLY_AND_TRUTHFUL_MARKER',hashlib.sha256(out).hexdigest())

"""Repair merged-usr aliases damaged by raw historical package extraction.
Only exact source cache members are allowed as targets, never host files."""
import hashlib,os,pathlib,sys
root=pathlib.Path(sys.argv[1]).resolve();report=pathlib.Path(sys.argv[2])
def within(p):
    q=p.resolve(strict=True)
    assert q.is_relative_to(root),q
    return q
def digest(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
rows=[]
def alias(path,target):
    dst=root/path;src=root/target
    # Absolute symlinks inside root need explicit guest-relative resolution.
    if src.is_symlink() and os.readlink(src).startswith("/"):
        src=root/os.readlink(src).lstrip("/")
    q=within(src);assert q.is_file() or q.is_dir(),q
    if dst.exists():
        # Existing correct alias/real path remains unchanged.
        old=within(dst)
        if q.is_file():
            assert old.is_file() and digest(old)==digest(q),(dst,old,q)
            rows.append(f"existing {path} target={old.relative_to(root)} sha256={digest(q)}")
        else:
            assert old.is_dir()
        return
    if dst.is_symlink():dst.unlink()
    dst.parent.mkdir(parents=True,exist_ok=True)
    rel=os.path.relpath(q,dst.parent)
    dst.symlink_to(rel)
    assert within(dst)==q
    rows.append(f"restored {path} -> {rel} sha256={digest(q) if q.is_file() else 'directory'}")
# The exact previous source used /bin/sh. Preserve cached /usr/bin/sh's target
# (Debian dash symlink is relative). Do not substitute a host executable.
alias("bin/sh","usr/bin/sh")
alias("bin/bash","usr/bin/bash")
# Original dynamic loader uses merged-usr directory alias paths.
if not (root/"lib/x86_64-linux-gnu").exists():
    alias("lib/x86_64-linux-gnu","usr/lib/x86_64-linux-gnu")
if not (root/"lib64/ld-linux-x86-64.so.2").exists():
    # Handle a retained dangling merged-usr /lib64 link by restoring its
    # exact guest directory, then link only cached verified ELF loader.
    lib64=root/"lib64"
    if lib64.is_symlink():
        dest=os.readlink(lib64)
        p=(root/dest.lstrip("/")) if dest.startswith("/") else (lib64.parent/dest)
        assert p.resolve().is_relative_to(root)
        p.mkdir(parents=True,exist_ok=True)
        alias(str(p.relative_to(root)/"ld-linux-x86-64.so.2"),"usr/lib/x86_64-linux-gnu/ld-linux-x86-64.so.2")
    else:
        alias("lib64/ld-linux-x86-64.so.2","usr/lib/x86_64-linux-gnu/ld-linux-x86-64.so.2")
report.write_text("\n".join(rows)+"\n")
print("PF386_CACHE_ALIAS_REPAIRS")
print("\n".join(rows))

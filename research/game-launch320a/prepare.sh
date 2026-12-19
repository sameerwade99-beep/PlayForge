#!/usr/bin/env bash
set -euo pipefail
root="$1"; work="$2"; evidence="$3"
mkdir -p "$work"/{apt/etc/parts,apt/lists/partial,apt/cache/archives/partial,debs,tree,headers} "$evidence"
aptroot="$work/apt"
key=/usr/share/keyrings/debian-archive-keyring.gpg
test -s "$key"
debugfs -R "dump /var/lib/dpkg/status $aptroot/status" "$root"
test -s "$aptroot/status"
cat > "$aptroot/sources.list" <<EOF
deb [arch=amd64 signed-by=$key] https://deb.debian.org/debian bookworm main
deb [arch=amd64 signed-by=$key] https://deb.debian.org/debian bookworm-updates main
deb [arch=amd64 signed-by=$key] https://security.debian.org/debian-security bookworm-security main
EOF
cat > "$aptroot/apt.conf" <<EOF
Dir::Etc::main "/dev/null";
Dir::Etc::parts "$aptroot/etc/parts";
Dir::Etc::sourcelist "$aptroot/sources.list";
Dir::Etc::sourceparts "$aptroot/etc/parts";
Dir::State "$aptroot";
Dir::State::status "$aptroot/status";
Dir::State::lists "$aptroot/lists";
Dir::Cache "$aptroot/cache";
Dir::Cache::archives "$aptroot/cache/archives";
APT::Architecture "amd64";
APT::Architectures { "amd64"; };
APT::Install-Recommends "false";
APT::Install-Suggests "false";
Acquire::Retries "3";
Acquire::AllowInsecureRepositories "false";
Debug::NoLocking "true";
EOF
export APT_CONFIG="$aptroot/apt.conf"
apt-get update
apt-get -s --no-install-recommends install libegl1=1.6.0-1 libegl-mesa0=22.3.6-1+deb12u2 mesa-vulkan-drivers=22.3.6-1+deb12u2 libvulkan1 | tee "$evidence/apt-plan.txt"
python3 - "$evidence/apt-plan.txt" "$aptroot/status" "$work/plan.tsv" <<'PY'
from pathlib import Path
import re,sys
plan,status,out=map(Path,sys.argv[1:])
installed={}
for para in status.read_text().split("\n\n"):
    fields=dict(line.split(": ",1) for line in para.splitlines() if re.match(r"^[A-Za-z0-9-]+: ",line))
    if fields.get("Status")=="install ok installed":
        installed[fields["Package"]]=fields["Version"]
assert installed.get("libglx0")=="1.6.0-1"
assert installed.get("libglx-mesa0")=="22.3.6-1+deb12u2"
rows={}
for line in plan.read_text().splitlines():
    assert not line.startswith(("Remv ","Purg ")), line
    if not line.startswith("Inst "): continue
    m=re.fullmatch(r"Inst ([a-z0-9+.-]+)(?::amd64)? \((\S+) .+\)",line)
    assert m, ("upgrade or unrecognized apt plan",line)
    name,version=m.groups()
    assert name not in installed and name not in rows,(name,version)
    rows[name]=version
required={"libegl1":"1.6.0-1","libegl-mesa0":"22.3.6-1+deb12u2","mesa-vulkan-drivers":"22.3.6-1+deb12u2"}
for name,version in required.items():
    assert rows.get(name,installed.get(name))==version,(name,version)
assert 1<=len(rows)<=50,rows
out.write_text("".join(f"{n}\t{v}\n" for n,v in sorted(rows.items())))
print("PF320A_SIGNED_APT_NO_UPGRADES_PLAN_OK",rows)
PY
(cd "$work/debs"; while IFS=$'\t' read -r pkg ver; do apt-get download "$pkg=$ver"; done < "$work/plan.tsv")
unset APT_CONFIG
: > "$evidence/packages.tsv"
for deb in "$work/debs/"*.deb; do
    pkg=$(dpkg-deb -f "$deb" Package)
    ver=$(dpkg-deb -f "$deb" Version)
    arch=$(dpkg-deb -f "$deb" Architecture)
    [[ "$arch" = amd64 || "$arch" = all ]]
    printf '%s\t%s\n' "$pkg" "$ver" | grep -Fxq -f - "$work/plan.tsv"
    printf '%s\t%s\t%s\t%s\t%s\n' "$pkg" "$ver" "$arch" "$(stat -c %s "$deb")" "$(sha256sum "$deb" | cut -d ' ' -f1)" >> "$evidence/packages.tsv"
    dpkg-deb -x "$deb" "$work/tree"
done
sort "$evidence/packages.tsv" -o "$evidence/packages.tsv"
cut -f1,2 "$evidence/packages.tsv" | diff -u "$work/plan.tsv" -
# Only trusted package files; no maintainer scripts and no replacement of installed packages.
# Preserve package copyright notices and manifest in evidence.
cp "$work/plan.tsv" "$evidence/"
mkdir -p "$evidence/package-copyright"
for pkg in $(cut -f1 "$work/plan.tsv"); do
    if test -f "$work/tree/usr/share/doc/$pkg/copyright"; then
        cp -L "$work/tree/usr/share/doc/$pkg/copyright" "$evidence/package-copyright/$pkg.txt"
    fi
done
# Do not archive directory entries: Debian may have a merged /usr root where
# /lib and /bin are existing symlinks. Its directory layout must not be replaced.
(cd "$work/tree"; find . -mindepth 1 ! -type d -print0 | LC_ALL=C sort -z |
    tar --null --no-recursion --mtime=@0 --owner=0 --group=0 --numeric-owner -cf "$work/supplement.tar" -T -)
python3 - "$work/supplement.tar" <<'PY'
import pathlib,posixpath,sys,tarfile
p=pathlib.Path(sys.argv[1])
assert 0<p.stat().st_size<=512*1024*1024
roots=("usr/", "lib/", "lib64/", "bin/", "sbin/", "etc/", "var/lib/", "var/cache/")
def allowed(name):
    return any(name.startswith(prefix) and name!=prefix for prefix in roots)
def archive_path(raw):
    assert not raw.startswith("/") and ".." not in raw.split("/"),raw
    name=posixpath.normpath(raw)
    assert allowed(name),name
    return name
with tarfile.open(p) as t:
    members={}
    for m in t:
        name=archive_path(m.name)
        assert name not in members,name
        assert m.isfile() or m.issym() or m.islnk(),name
        members[name]=m
    for name,m in members.items():
        # A supplemental entry may not traverse an ancestor introduced by a link.
        parent=posixpath.dirname(name)
        while parent:
            assert parent not in members,(name,parent)
            parent=posixpath.dirname(parent)
        if m.issym():
            raw=m.linkname
            target=posixpath.normpath(raw if raw.startswith("/") else posixpath.join("/"+posixpath.dirname(name),raw))
            assert target.startswith("/") and allowed(target[1:]),(name,m.linkname)
        elif m.islnk():
            target=archive_path(m.linkname)
            assert target in members and members[target].isfile(),(name,m.linkname)
    assert members
    print("PF320A_PACKAGE_ARCHIVE_VALIDATED",len(members))
PY
gzip -1 -n -c "$work/supplement.tar" > "$work/supplement.tar.gz"
test "$(stat -c %s "$work/supplement.tar.gz")" -le 134217728
sha256sum "$work/supplement.tar.gz" | tee "$evidence/supplement.sha256"
# The amd64 native test uses glibc dlopen and no compile-time EGL headers.
x86_64-linux-gnu-gcc -O2 -Wall -Wextra -Werror research/game-launch320a/egl-probe.c -o "$work/egl-probe" -ldl
cp -a /usr/include/vulkan /usr/include/vk_video "$work/headers/"

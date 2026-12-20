#!/usr/bin/env bash
# Obtain only the XTEST runtime library from signed Debian bookworm metadata.
set -euo pipefail
work="$1"; out="$2"; evidence="$3"
mkdir -p "$work"/{apt/etc/parts,apt/lists/partial,apt/cache/archives/partial,debs,tree} "$evidence"
aptroot="$work/apt"
key=/usr/share/keyrings/debian-archive-keyring.gpg
test -s "$key"
: > "$aptroot/status"
printf 'deb [arch=amd64 signed-by=%s] https://deb.debian.org/debian bookworm main\n' "$key" > "$aptroot/sources.list"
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
Acquire::Retries "3";
Acquire::AllowInsecureRepositories "false";
Debug::NoLocking "true";
EOF
export APT_CONFIG="$aptroot/apt.conf"
apt-get update
version=$(apt-cache policy libxtst6 | awk '/Candidate:/ {print $2}')
[[ "$version" =~ ^[0-9A-Za-z.+:~-]+$ && "$version" != "(none)" ]]
apt-cache show "libxtst6=$version" > "$evidence/pf326b-xtst-metadata.txt"
(cd "$work/debs"; apt-get download "libxtst6=$version")
unset APT_CONFIG
shopt -s nullglob
debs=("$work/debs/"*.deb)
test "${#debs[@]}" = 1
deb="${debs[0]}"
test "$(dpkg-deb -f "$deb" Package)" = libxtst6
test "$(dpkg-deb -f "$deb" Architecture)" = amd64
test "$(dpkg-deb -f "$deb" Version)" = "$version"
sha=$(sha256sum "$deb" | cut -d' ' -f1)
grep -Fx "SHA256: $sha" "$evidence/pf326b-xtst-metadata.txt"
dpkg-deb -x "$deb" "$work/tree"
libs=("$work/tree/usr/lib/x86_64-linux-gnu/"libXtst.so.6.*)
test "${#libs[@]}" = 1
test -f "${libs[0]}" && test ! -L "${libs[0]}"
cp "${libs[0]}" "$out"
readelf -h -d -V "$out" > "$evidence/pf326b-xtst-elf.txt"
grep -F 'Advanced Micro Devices X86-64' "$evidence/pf326b-xtst-elf.txt"
grep -F 'Library soname: [libXtst.so.6]' "$evidence/pf326b-xtst-elf.txt"
cp -L "$work/tree/usr/share/doc/libxtst6/copyright" "$evidence/pf326b-xtst-copyright.txt"
printf '%s\t%s\t%s\t%s\n' libxtst6 "$version" amd64 "$sha" > "$evidence/pf326b-xtst-package.tsv"
sha256sum "$out" > "$evidence/pf326b-xtst.sha256"
echo PF326B_SIGNED_XTEST_LIBRARY_READY

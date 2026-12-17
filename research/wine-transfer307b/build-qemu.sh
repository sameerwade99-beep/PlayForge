#!/usr/bin/env bash
set -euo pipefail
cd "$RUNNER_TEMP"
mkdir -p pf307b/evidence pf307b-qemu-build
curl -fL --retry 3 https://download.qemu.org/qemu-11.1.4.tar.xz -o pf307b-qemu.tar.xz
echo '2ec793f6eb71425797906837e05f7539df2ba580810d5bcfcbb06f2dc9b07458  pf307b-qemu.tar.xz' | tee pf307b/evidence/qemu-source.sha256 | sha256sum -c -
test "$(stat -c %s pf307b-qemu.tar.xz)" = 141844288
tar -xJf pf307b-qemu.tar.xz
test "$(cat qemu-11.1.4/VERSION)" = 11.1.4
cd pf307b-qemu-build
"$RUNNER_TEMP/qemu-11.1.4/configure" \
  --target-list=x86_64-softmmu --enable-tcg --disable-tcg-interpreter \
  --disable-kvm --with-coroutine=sigaltstack --disable-coroutine-pool --disable-docs \
  --disable-gtk --disable-sdl --disable-vnc --disable-slirp --disable-werror \
  2>&1 | tee "$RUNNER_TEMP/pf307b/evidence/qemu-configure.log"
if grep -Eq '^#define CONFIG_(TCG_INTERPRETER|KVM|COROUTINE_POOL)( 1)?$' config-host.h; then
  exit 1
fi
ninja -j2 qemu-system-x86_64 > "$RUNNER_TEMP/pf307b/evidence/qemu-build.log" 2>&1 || { tail -n 100 "$RUNNER_TEMP/pf307b/evidence/qemu-build.log"; exit 1; }
grep -F 'tcg/tcg.c' compile_commands.json >/dev/null
grep -F 'coroutine-sigaltstack.c' compile_commands.json >/dev/null
if grep -F 'tcg/tci.c' compile_commands.json >/dev/null; then exit 1; fi
cp config-host.h "$RUNNER_TEMP/pf307b/evidence/"
./qemu-system-x86_64 --version | tee "$RUNNER_TEMP/pf307b/evidence/qemu-version.txt"
grep -E '^QEMU emulator version 11\.1\.4([[:space:]]|$)' "$RUNNER_TEMP/pf307b/evidence/qemu-version.txt"

#!/usr/bin/env bash
set -euo pipefail
g="$1";box="$2";out="$3";mkdir -p "$out"
base=$(mktemp -d);trap 'rm -rf "$base"' EXIT
setup(){
    local r="$1";mkdir -m700 "$r";mkdir -m700 "$r"/{home,tmp,prefix,guest-libs,wine-wow64};mkdir -m700 "$r/wine-wow64"/{bin,lib};mkdir -m700 "$r/wine-wow64/lib/wine";mkdir -m700 "$r/wine-wow64/lib/wine/x86_64-unix"
    touch "$r/wine-wow64/bin/"{wine,wineserver};chmod 700 "$r/wine-wow64/bin/"*
}
run(){
    local r="$1" mode="$2";shift 2
    env -i HOME="$r/home" TMPDIR="$r/tmp" WINEPREFIX="$r/prefix" LC_ALL=C \
      WINEDLLOVERRIDES='mscoree,mshtml=;dnsapi=;winex11.drv=' \
      BOX64_LD_LIBRARY_PATH="$r/guest-libs:$r/wine-wow64/lib/wine/x86_64-unix" "$@" "$g" "$box" "$r" "$mode"
}
for mode in pe64 cmd;do
    setup "$base/$mode"
    run "$base/$mode" "$mode" > "$out/$mode.txt" 2>&1
    for m in PF404_LIFECYCLE_PREFLIGHT_OK PF404_PRIVATE_PREFIX_SOCKET_OWNER_MODE_OK PF404_CLIENT_NORMAL_EXIT=0 PF404_SERVER_NORMAL_EXIT=0 PF404_DRAIN_NORMAL_EXIT=0 PF404_CLEANUP_DESCENDANTS_ZERO=1 PF404_FINAL_SOCKET_ABSENT=1 PF404_FIXED_SESSION_NORMAL_COMPLETE;do grep -Fx "$m" "$out/$mode.txt";done
done
setup "$base/escaped"
set +e;run "$base/escaped" pe64 PF404_MOCK_ESCAPED_CHILD=1 > "$out/escaped.txt" 2>&1;e=$?;set -e
test "$e" = 1;grep -Fx PF404_CLIENT_NORMAL_EXIT=5 "$out/escaped.txt";grep -Fx PF404_CLEANUP_DESCENDANTS_ZERO=1 "$out/escaped.txt";grep -Fx PF404_CLEANUP_CHILD_SIGNAL=9 "$out/escaped.txt"
setup "$base/cancel"
r="$base/cancel"
env -i HOME="$r/home" TMPDIR="$r/tmp" WINEPREFIX="$r/prefix" LC_ALL=C \
  WINEDLLOVERRIDES='mscoree,mshtml=;dnsapi=;winex11.drv=' \
  BOX64_LD_LIBRARY_PATH="$r/guest-libs:$r/wine-wow64/lib/wine/x86_64-unix" PF404_MOCK_HANG=1 "$g" "$box" "$r" pe64 > "$out/cancel.txt" 2>&1 & wrapper=$!
for _ in $(seq 1 100);do grep -q '^PF404_PRIVATE_PREFIX_SOCKET_OWNER_MODE_OK$' "$out/cancel.txt" && break;sleep .05;done
grep -q '^PF404_PRIVATE_PREFIX_SOCKET_OWNER_MODE_OK$' "$out/cancel.txt";kill -TERM "$wrapper"
set +e;wait "$wrapper";e=$?;set -e
test "$e" = 1;grep -Fx PF404_SESSION_FAILED_STAGE=cancelled "$out/cancel.txt";grep -Fx PF404_CLEANUP_DESCENDANTS_ZERO=1 "$out/cancel.txt"
setup "$base/wrong-mode";chmod 600 "$base/wrong-mode/wine-wow64/bin/wine"
set +e;run "$base/wrong-mode" pe64 > "$out/wrong-mode.txt" 2>&1;e=$?;set -e
test "$e" = 125;grep -Fx PF404_FIXED_LAYOUT_REJECTED "$out/wrong-mode.txt"
set +e;run "$base/wrong-mode" arbitrary > "$out/wrong-operation.txt" 2>&1;e=$?;set -e
test "$e" = 125;grep -Fx PF404_FIXED_INPUT_REJECTED "$out/wrong-operation.txt"
echo PF404_HOST_REAL_SOCKET_NORMAL_CANCEL_ESCAPED_CHILD_AND_NEGATIVE_SCOPE_PASS

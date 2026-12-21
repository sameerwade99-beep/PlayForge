#!/usr/bin/env bash
# PF337A: the reconstructed disk is a NEW identity. Never edits legacy pins.
set -euo pipefail
mode="${1:?}"
test "$mode" = prepare || test "$mode" = prepared
work="${RUNNER_TEMP:?}"
fixture="$work/wine-fixture"
review="$work/review"
disk="$fixture/wine-root.ext4"
log="$fixture/native-$mode.log"
test "$(stat -c %s "$disk")" = 8589934592
if [ "$mode" = prepared ]; then
    (cd "$fixture"; sha256sum --strict -c ROOT_SHA256SUMS)
    drive="file=$disk,format=raw,if=ide,snapshot=on"
    append="console=ttyS0 rdinit=/init panic=1"
else
    drive="file=$disk,format=raw,if=ide"
    append="console=ttyS0 rdinit=/init panic=1 pf_prepare=1"
fi
# Same offline native TCG boot profile as reviewed PF163.
set +e
timeout -k 10 1200 "$work/qemu-host-build/qemu-system-x86_64" \
    -no-user-config -L "$review/firmware" -bios "$review/firmware/bios-256k.bin" \
    -machine pc,accel=tcg -cpu max -smp 2 -m 6144 \
    -nodefaults -display none -monitor none -serial stdio -nic none -no-reboot \
    -global apic.vapic=off -kernel "$review/guest/bzImage" \
    -initrd "$fixture/root-bootstrap.cpio.gz" -drive "$drive" \
    -append "$append" 2>&1 | tee "$log"
rc=${PIPESTATUS[0]}
set -e
test "$rc" = 0
python3 - "$log" "$mode" <<'PY'
import pathlib,re,sys
raw=pathlib.Path(sys.argv[1]).read_bytes()
clean=re.sub(rb'\x1b\[\?25[lh]',b'',raw).replace(b'\r',b'')
lines=clean.splitlines()
special="WINEBOOT_RETURNED" if sys.argv[2]=="prepare" else "PREPARED_PREFIX_PRESENT"
markers=("ROOT_DISK_MOUNT_OK LINUX_USERSPACE_OK WINE_STORAGE_OK WINE_VERSION_OK "+special+" WINE_PREFIX_OK WINDOWS_CMD_OK PE64_ARITHMETIC_OK PE32_ARITHMETIC_OK WINE_FIXED_TESTS_OK").split()
positions=[]
for m in markers:
    marker=("PLAYFORGE_VM_"+m).encode()
    assert lines.count(marker)==1,m
    positions.append(lines.index(marker))
    print(marker.decode())
assert positions==sorted(positions)
assert b"reboot: Power down" in clean
assert not re.search(rb'Kernel panic|Oops:|BUG: unable to handle page fault|PLAYFORGE_VM_WINE_FAILED|boot event wait timed out|No space left on device|error[= ]112([^0-9]|$)',clean,re.I)
PY
e2fsck -fn "$disk"
cd "$fixture"
if [ "$mode" = prepare ]; then
    chmod 0444 wine-root.ext4
    sha256sum wine-root.ext4 > ROOT_SHA256SUMS
    echo PF337A_NEW_NATIVE_PREFIX_PREPARED
    exit 0
fi
sha256sum --strict -c ROOT_SHA256SUMS
echo PF337A_NEW_ROOT_IMMUTABLE_REBOOT_OK
# Read back guest init from the actual prepared image and independently compare.
debugfs -R "dump /init $work/prepared-init-readback" wine-root.ext4
cmp init "$work/prepared-init-readback"
cmp init "$work/pf334a-reviewed/trusted-scripts/init-original"
cp "$review/guest/bzImage" .
mkdir firmware
cp "$review/firmware/"* firmware/
gzip -1 -n -c wine-root.ext4 > wine-root.ext4.gz
gzip -t wine-root.ext4.gz
raw_sha=$(cut -d' ' -f1 ROOT_SHA256SUMS)
test "$(gzip -dc wine-root.ext4.gz | sha256sum | cut -d' ' -f1)" = "$raw_sha"
# Keep original trusted boot identities, record both new disk identities and provenance.
python3 - <<'PY'
import hashlib,json,os,pathlib
p=pathlib.Path(".")
def entry(name):
    f=p/name
    with f.open("rb") as stream:return {"bytes":f.stat().st_size,"sha256":hashlib.file_digest(stream,"sha256").hexdigest()}
old="467c81100a15d1ecbb103d47f9b2b9e945a76108f9b9a653d160ad039098ab6b"
raw=(p/"ROOT_SHA256SUMS").read_text().split()[0]
assert raw!=old, "New reconstruction must not masquerade as legacy identity"
assert (p/"wine-root.ext4").stat().st_size==8589934592
pins={
 "root-bootstrap.cpio.gz":"eb261781890175321bd375be3a3e70d0fbc52cba763d473f0ec978232d610f26",
 "bzImage":"83c9ad01c3198d234cdf451e416bb10f969c369b04855be1b5bcf9133b0c13cd",
 "firmware/bios-256k.bin":"ae6f6aa973aaccc143f57aa960fb035fd9de4daee4ad0cd713322f8c259e7650",
 "firmware/linuxboot.bin":"1ecfb26c19da9dc00cdec0d0d738db69aeea4f1231c0c0ffc483ff69b3cda6ce",
 "firmware/linuxboot_dma.bin":"9c49e255340c78fc12e54ed043462bca02fb7fca29b7cfab62ff88a5344b6950",
}
entries={name:entry(name) for name in ["wine-root.ext4.gz",*pins]}
for name,digest in pins.items():assert entries[name]["sha256"]==digest
manifest={
 "schema":1,"kind":"PF337A reconstructed candidate, not PF170 exact root",
 "build_run":int(os.environ["GITHUB_RUN_ID"]),"build_commit":os.environ["GITHUB_SHA"],
 "recipe_repo":"sameerwade99-beep/PlayForge-Runtimes",
 "recipe_commit":"9f177ce353df9f5d1d420b2addf5f94961a2980b",
 "wine_input_artifact":15897288366,"wine_input_zip_sha256":"bbfaebb02514e822e658874e2b7e01d30a01b20ce9d96f79cb6d166c4fc204d6",
 "wine_source_commit":(p/"WINE_SOURCE_COMMIT").read_text().strip(),
 "signed_boot_source_artifact":17446073307,"signed_boot_source_sha256":"ce1f8d908d0af38c3bee5e267ab07fe9f0ee31e6134963ea1d1f50c472a1750e",
 "raw_bytes":8589934592,"raw_sha256":raw,"legacy_raw_sha256":old,
 "entries":entries,"prepared_prefix":True,"native_x86_host_pe32_pe64_passed":True,
 "immutable_repeat_passed":True,"network":False,
 "full_arm64_regression_passed":False,"android_execution_verified":False,
 "android_import_pin_changed":False,
}
(p/"pf337a-manifest.json").write_text(json.dumps(manifest,indent=2,sort_keys=True)+"\n")
print("PF337A_NEW_ROOT_RAW_SHA256="+raw)
print("PF337A_NEW_ROOT_COMPRESSED_SHA256="+entries["wine-root.ext4.gz"]["sha256"])
PY
rm -- wine-root.ext4
find . -type f ! -name BUNDLE_SHA256SUMS -print0 | sort -z | xargs -0 sha256sum > BUNDLE_SHA256SUMS
sha256sum --strict -c BUNDLE_SHA256SUMS
echo PF337A_NEW_NATIVE_WINE_ROOT_QUALIFIED
printf '%s\n' 'New candidate reconstructed from exact reviewed Wine binary and boot inputs; native offline PE32/PE64 preparation and immutable reboot passed. Not the missing original PF170 root. No existing Android import pin, APK or full ARM64 proof changed.' >> "$GITHUB_STEP_SUMMARY"

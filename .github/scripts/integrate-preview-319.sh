#!/usr/bin/env bash
set -euo pipefail
repo="$GITHUB_REPOSITORY"
e="$RUNNER_TEMP/pf319a-reviewed"
# Require both the exact signed predecessor and the independently successful graphics proof.
gh api "repos/$repo/actions/runs/50280291602" | jq -e '.conclusion=="success" and .head_sha=="a21e13c9bab27991b1d6b70d1f0cfe8f8f9960f2"'
gh api "repos/$repo/actions/artifacts/17220937384" | jq -e '.workflow_run.id==50280291602 and .expired==false and .name=="PlayForge-preview-318.apk" and .size_in_bytes==984139824 and .digest=="sha256:12d0ec025a8ef4db61115e9cfe8a5aaec40faedc2c15be7410be4d4cba6bb23f"'
gh api "repos/$repo/actions/runs/50288700739" | jq -e '.conclusion=="success" and .head_sha=="7979a704b04118ffd98970820fcc40be781c394d"'
gh api "repos/$repo/actions/artifacts/17223747126" | jq -e '.workflow_run.id==50288700739 and .expired==false and .name=="playforge-319a-graphics-preflight-evidence" and .size_in_bytes==50145 and .digest=="sha256:de5561971ee5b7bde7a21a1190e15af8715f04f6f8c05416eab44def5ca22258"'
gh api "repos/$repo/actions/artifacts/17223747126/zip" > "$e.zip"
echo "de5561971ee5b7bde7a21a1190e15af8715f04f6f8c05416eab44def5ca22258  $e.zip" | sha256sum -c -
unzip -q "$e.zip" -d "$e"
echo "63d9cb85c9e7767b0b5b87069266571e4a18e07ee368d5b0fa7e88dd31379dbf  $e/trusted.cpio.gz" | sha256sum -c -
gh api "repos/$repo/contents/research/game-launch319a/verify.py?ref=7979a704b04118ffd98970820fcc40be781c394d" --jq .content | base64 -d > "$RUNNER_TEMP/pf319-verify.py"
for label in root nested; do
  python3 "$RUNNER_TEMP/pf319-verify.py" "$e/$label.log" | tee "$RUNNER_TEMP/pf319-$label-verified.txt"
  grep -Fx PF319A_HOST_SOFTPIPE_GL33_PIXEL_OK "$RUNNER_TEMP/pf319-$label-verified.txt"
done
grep -Fx PF318A_WINE_DIAGNOSTIC_OUTPUT_HOST_OK "$e/result.txt"
# Keep the original reviewed 318 payload and all fixed test assets unchanged.
python3 - "$e" "$RUNNER_TEMP/pf318a-reviewed" <<'PY'
from pathlib import Path
import gzip, hashlib, re, sys
e,old=map(Path,sys.argv[1:])
base=Path("android/app/src/main")
prior=(base/"assets/library318/trusted.bin").read_bytes()
assert hashlib.sha256(prior).hexdigest()=="3d23f96fb8ee963b39db77ea0e2dee203855d0f75504736212ca136d7240bffa"
suffix=(old/"trusted.cpio.gz").read_bytes()
assert suffix and prior.endswith(suffix)
prefix=prior[:-len(suffix)]
assert hashlib.sha256(prefix).hexdigest()=="eb261781890175321bd375be3a3e70d0fbc52cba763d473f0ec978232d610f26"
reviewed=(e/"trusted.cpio.gz").read_bytes()
assert reviewed and reviewed!=suffix
assert hashlib.sha256(reviewed).hexdigest()=="63d9cb85c9e7767b0b5b87069266571e4a18e07ee368d5b0fa7e88dd31379dbf"
gzip.decompress(reviewed)
# Verify that the only altered boot script is the guest script and the two softpipe settings exist.
for name in ("init","init-original"):
    assert (e/"trusted-scripts"/name).read_bytes()==(old/"trusted-scripts"/name).read_bytes()
script=(e/"trusted-scripts/init-guest").read_text()
assert script.count("GALLIUM_DRIVER=softpipe LIBGL_ALWAYS_SOFTWARE=1")==2
assert script.count("PF319_GUEST_GRAPHICS_PREFLIGHT_BEGIN")==1 and script.count("PF319_GUEST_SOFTPIPE_REQUESTED")==1
payload=prefix+reviewed
assets=base/"assets/library319"
assets.mkdir(exist_ok=False)
(assets/"trusted.bin").write_bytes(payload)
pin=hashlib.sha256(payload).hexdigest()
src=base/"kotlin/com/playforge/playforge"
f=src/"FixedSession315.kt"
s=f.read_text()
def edit(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
prior_pin=f'private val trustedPin = if (imported == null) session.trusted else FixedProfile309.Pin({len(prior)}L, "{hashlib.sha256(prior).hexdigest()}")'
new_pin=f'private val trustedPin = if (imported == null) session.trusted else FixedProfile309.Pin({len(payload)}L, "{pin}")'
edit(prior_pin,new_pin)
edit('else "library318/trusted.bin"','else "library319/trusted.bin"')
edit('else LibraryOutput318.report(rawLog)', 'else LibraryGraphics319.report(rawLog) + "\\n\\n" + LibraryOutput318.report(rawLog)')
s += r'''
internal object LibraryGraphics319 {
    private const val BEGIN = "PF319_GUEST_GRAPHICS_PREFLIGHT_BEGIN"
    private const val REQUESTED = "PF319_GUEST_SOFTPIPE_REQUESTED"
    private const val EXEC = "PF315_GUEST_EXEC_BEGIN"
    private val sonames = listOf("libEGL.so.1", "libGL.so.1", "libGLX.so.0")

    // Reports trusted configuration evidence only, never a claim of actual gameplay/graphics.
    fun report(raw: String): String {
        val lines = LibraryOutput318.evidence(raw).lines()
        val begin = lines.indexOf(BEGIN)
        val requested = lines.indexOf(REQUESTED)
        val exec = lines.indexOf(EXEC)
        val header = "Guest graphics preflight (configuration only; Android rendering not verified)"
        if (begin < 0 || requested <= begin || exec <= requested ||
            lines.count { it == BEGIN } != 1 || lines.count { it == REQUESTED } != 1 ||
            lines.count { it == EXEC } != 1) return header + "\nPF319_ANDROID_GRAPHICS_PREFLIGHT_UNVERIFIED"
        val region = lines.subList(begin + 1, requested)
        val entries = sonames.map { name ->
            val key = "PF319_GUEST_SONAME=$name "
            val found = region.filter { it == key + "present" || it == key + "missing-from-cache" }
            if (region.count { it.startsWith(key) } != 1 || found.size != 1)
                return header + "\nPF319_ANDROID_GRAPHICS_PREFLIGHT_UNVERIFIED"
            found.single()
        }
        return header + "\nPF319_ANDROID_SOFTPIPE_REQUEST_REPORTED\n" + entries.joinToString("\n")
    }
}
'''
f.write_text(s)
f=Path("android/app/src/test/java/com/playforge/playforge/FixedSessionEvidence315Test.kt")
s=f.read_text()
i=s.rfind('}')
assert i>=0
s=s[:i]+r'''
    @Test fun graphics319OnlyReportsTrustedPreflightConfiguration() {
        val valid = listOf(
            "PF319_GUEST_GRAPHICS_PREFLIGHT_BEGIN",
            "PF319_GUEST_SONAME=libEGL.so.1 missing-from-cache",
            "PF319_GUEST_SONAME=libGL.so.1 present",
            "PF319_GUEST_SONAME=libGLX.so.0 present",
            "PF319_GUEST_SOFTPIPE_REQUESTED",
            "PF315_GUEST_EXEC_BEGIN",
            "PF318_APP_LOG: PF319_GUEST_SOFTPIPE_REQUESTED"
        ).joinToString("\n")
        val report = LibraryGraphics319.report(valid)
        org.junit.Assert.assertTrue(report.contains("PF319_ANDROID_SOFTPIPE_REQUEST_REPORTED"))
        org.junit.Assert.assertTrue(report.contains("missing-from-cache"))
        org.junit.Assert.assertTrue(report.contains("Android rendering not verified"))
        for (bad in listOf(
            valid.replace("PF319_GUEST_GRAPHICS_PREFLIGHT_BEGIN", "PF318_APP_LOG: PF319_GUEST_GRAPHICS_PREFLIGHT_BEGIN"),
            valid.replace("PF319_GUEST_SONAME=libGL.so.1 present", "PF318_APP_LOG: PF319_GUEST_SONAME=libGL.so.1 present"),
            valid.replace("PF319_GUEST_SOFTPIPE_REQUESTED\nPF315_GUEST_EXEC_BEGIN", "PF315_GUEST_EXEC_BEGIN\nPF319_GUEST_SOFTPIPE_REQUESTED"),
            valid.replace("PF319_GUEST_SONAME=libGL.so.1 present", "PF319_GUEST_SONAME=libGL.so.1 present\nPF319_GUEST_SONAME=libGL.so.1 present")
        )) {
            org.junit.Assert.assertTrue(LibraryGraphics319.report(bad).contains("PF319_ANDROID_GRAPHICS_PREFLIGHT_UNVERIFIED"))
        }
    }
'''+s[i:]
f.write_text(s)
print("PF319_REVIEWED_SOFTPIPE_BOOT_STAGED",len(payload),pin)
PY
git diff --check

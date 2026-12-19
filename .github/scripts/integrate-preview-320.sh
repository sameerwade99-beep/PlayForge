#!/usr/bin/env bash
set -euo pipefail
repo="$GITHUB_REPOSITORY"
e="$RUNNER_TEMP/pf320a-reviewed"
gh api "repos/$repo/actions/runs/50292179878" | jq -e '.conclusion=="success" and .head_sha=="f62b4d412506dd4f34774ef3808d9b3ff7cdf8f4"'
gh api "repos/$repo/actions/artifacts/17226558162" | jq -e '.workflow_run.id==50292179878 and .expired==false and .name=="PlayForge-preview-319.apk" and .size_in_bytes==985318327 and .digest=="sha256:944a4bb8ef6f46eae5e673e2bf675e75f68d5e8aaec5248fc7f2101767c61249"'
gh api "repos/$repo/actions/runs/50525505192" | jq -e '.conclusion=="success" and .head_sha=="818afd504986fd353ec9a23ca01d8744d2cf2d64"'
gh api "repos/$repo/actions/artifacts/17324982599" | jq -e '.workflow_run.id==50525505192 and .expired==false and .name=="playforge-320a-egl-vulkan-evidence" and .size_in_bytes==43953825 and .digest=="sha256:e6e47e6e039faeb11ef7e47f03d29e21cb60db3463070139c3a7f7b3ab6a888e"'
gh api "repos/$repo/actions/artifacts/17324982599/zip" > "$e.zip"
echo "e6e47e6e039faeb11ef7e47f03d29e21cb60db3463070139c3a7f7b3ab6a888e  $e.zip" | sha256sum -c -
unzip -q "$e.zip" -d "$e"
echo "749f6480a849cc10f79c37ff70d5c95fa314134f6807a3e1cca6ef8670a55fe3  $e/trusted.cpio.gz" | sha256sum -c -
for row in 'research/game-launch315a/verify.py pf320-verify315.py' 'research/game-launch318a/verify.py pf320-verify318.py' 'research/game-launch319a/verify.py pf320-verify319.py' 'research/game-launch320a/verify.py pf320-verify.py' 'research/graphics-payload-validation/verify_320_bundle.py pf320-bundle.py'; do
    read -r path name <<< "$row"
    gh api "repos/$repo/contents/$path?ref=818afd504986fd353ec9a23ca01d8744d2cf2d64" --jq .content | base64 -d > "$RUNNER_TEMP/$name"
done
python3 "$RUNNER_TEMP/pf320-bundle.py" "$e"
python3 "$RUNNER_TEMP/pf320-verify315.py" "$e"
python3 "$RUNNER_TEMP/pf320-verify318.py" "$e"
for label in root nested; do
    python3 "$RUNNER_TEMP/pf320-verify319.py" "$e/$label.log"
    python3 "$RUNNER_TEMP/pf320-verify.py" "$e/$label.log" | tee "$RUNNER_TEMP/pf320-$label-verified.txt"
    grep -Fx PF320A_HOST_EGL_VULKAN_SOFTWARE_OK "$RUNNER_TEMP/pf320-$label-verified.txt"
done
grep -Fx PF320A_HOST_EGL_VULKAN_BOTH_SESSIONS_OK "$e/result.txt"
python3 - "$e" "$RUNNER_TEMP/pf319a-reviewed" <<'PY'
from pathlib import Path
import hashlib, shutil, sys, tarfile
e,old=map(Path,sys.argv[1:])
base=Path("android/app/src/main")
prior=(base/"assets/library319/trusted.bin").read_bytes()
assert hashlib.sha256(prior).hexdigest()=="511080c5e8f3e45268aa2f3199d987e20fdd15a744071d2c94e47edd11a5e4a9"
suffix=(old/"trusted.cpio.gz").read_bytes()
assert suffix and prior.endswith(suffix)
prefix=prior[:-len(suffix)]
assert hashlib.sha256(prefix).hexdigest()=="eb261781890175321bd375be3a3e70d0fbc52cba763d473f0ec978232d610f26"
reviewed=(e/"trusted.cpio.gz").read_bytes()
assert len(reviewed)==21894025
assert hashlib.sha256(reviewed).hexdigest()=="749f6480a849cc10f79c37ff70d5c95fa314134f6807a3e1cca6ef8670a55fe3"
assert (e/"trusted-scripts/init-original").read_bytes()==(old/"trusted-scripts/init-original").read_bytes()
script=(e/"trusted-scripts/init-guest").read_text()
assert script.count("GALLIUM_DRIVER=softpipe LIBGL_ALWAYS_SOFTWARE=1")==3
assert script.count("VK_ICD_FILENAMES=/usr/share/vulkan/icd.d/lvp_icd.x86_64.json")==1
payload=prefix+reviewed
assets=base/"assets/library320"
assets.mkdir(exist_ok=False)
(assets/"trusted.bin").write_bytes(payload)
pin=hashlib.sha256(payload).hexdigest()
# Retain Debian copyrights and exact package provenance within the distributed APK.
licenses=base/"assets/licenses/pf320"
licenses.mkdir(exist_ok=False)
for name in ("packages.tsv","plan.tsv"):
    shutil.copyfile(e/name,licenses/name)
shutil.copytree(e/"package-copyright",licenses/"package-copyright")
expected_names={row.split("\t")[0] for row in (licenses/"plan.tsv").read_text().splitlines()}
actual_names={p.stem for p in (licenses/"package-copyright").glob("*.txt")}
assert expected_names-actual_names=={"libncursesw6"} and actual_names<=expected_names
# This Debian package ships a relative documentation-directory link into the exact
# base guest's already-installed libtinfo6 package, not an independent notice file.
with tarfile.open(e/"trusted-supplement/pf320-supplement.tar.gz","r:gz") as t:
    doc=t.getmember("./usr/share/doc/libncursesw6")
    assert doc.issym() and doc.linkname=="libtinfo6"
(licenses/"package-copyright/libncursesw6-link.txt").write_text("Debian libncursesw6 6.4-4 ships /usr/share/doc/libncursesw6 as a symlink to libtinfo6. The exact base guest provides the target package. Corresponding source and copyright: https://sources.debian.org/src/ncurses/6.4-4/debian/copyright/ (Debian ncurses source package 6.4-4).\n")
(licenses/"PROVENANCE.txt").write_text("Unmodified Debian 12 amd64/all package files from signed APT archives. See packages.tsv for exact versions and .deb SHA256 hashes and package-copyright for distribution license notices. Source packages and corresponding upstream distribution source archives: https://deb.debian.org/debian/ and https://security.debian.org/debian-security/ (Debian source search: https://sources.debian.org/). PF320A exact build and proof: https://github.com/sameerwade99-beep/PlayForge/actions/runs/50525505192\n")
f=base/"kotlin/com/playforge/playforge/FixedSession315.kt"
s=f.read_text()
def edit(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
prior_pin=f'private val trustedPin = if (imported == null) session.trusted else FixedProfile309.Pin({len(prior)}L, "{hashlib.sha256(prior).hexdigest()}")'
new_pin=f'private val trustedPin = if (imported == null) session.trusted else FixedProfile309.Pin({len(payload)}L, "{pin}")'
edit(prior_pin,new_pin)
edit('else "library319/trusted.bin"','else "library320/trusted.bin"')
edit('else LibraryGraphics319.report(rawLog) + "\\n\\n" + LibraryOutput318.report(rawLog)', 'else LibraryGraphics320.report(rawLog) + "\\n\\n" + LibraryGraphics319.report(rawLog) + "\\n\\n" + LibraryOutput318.report(rawLog)')
s += r'''
internal object LibraryGraphics320 {
    private const val STAGED = "PF320_GUEST_SUPPLEMENT_STAGED"
    private const val CACHE = "PF320_GUEST_LIBRARY_CACHE_REBUILT"
    private const val EGL = "PF320_GUEST_EGL_INITIALIZE_OK"
    private const val EXEC = "PF315_GUEST_EXEC_BEGIN"
    private val versionPattern = Regex("PF320_GUEST_EGL_VERSION=[0-9]+\\.[0-9]+ vendor=[ -~]{1,96}")
    fun report(raw: String): String {
        val header = "Guest EGL supplement (Vulkan/game rendering on Android not verified)"
        val lines = LibraryOutput318.evidence(raw).lines()
        val ordered = listOf(STAGED, CACHE, EGL, EXEC)
        if (ordered.any { item -> lines.count { it == item } != 1 })
            return header + "\nPF320_ANDROID_EGL_PREFLIGHT_UNVERIFIED"
        val indices = ordered.map { lines.indexOf(it) }
        if (indices != indices.sorted() || indices.distinct().size != indices.size)
            return header + "\nPF320_ANDROID_EGL_PREFLIGHT_UNVERIFIED"
        val versions = lines.subList(indices[1] + 1, indices[2]).filter { versionPattern.matches(it) }
        if (versions.size != 1)
            return header + "\nPF320_ANDROID_EGL_PREFLIGHT_UNVERIFIED"
        return header + "\nPF320_ANDROID_GUEST_EGL_INITIALIZED_REPORTED\n" + versions.single()
    }
}
'''
f.write_text(s)
f=Path("android/app/src/test/java/com/playforge/playforge/FixedSessionEvidence315Test.kt")
s=f.read_text()
i=s.rfind('}')
assert i>=0
s=s[:i]+r'''
    @Test fun graphics320RequiresTrustedEglBeforeProcessAndNeverClaimsVulkan() {
        val valid = listOf("PF320_GUEST_SUPPLEMENT_STAGED", "PF320_GUEST_LIBRARY_CACHE_REBUILT",
            "PF320_GUEST_EGL_VERSION=1.4 vendor=Mesa Project", "PF320_GUEST_EGL_INITIALIZE_OK",
            "PF315_GUEST_EXEC_BEGIN", "PF318_APP_LOG: PF320_GUEST_EGL_INITIALIZE_OK").joinToString("\n")
        val report = LibraryGraphics320.report(valid)
        org.junit.Assert.assertTrue(report.contains("PF320_ANDROID_GUEST_EGL_INITIALIZED_REPORTED"))
        org.junit.Assert.assertTrue(report.contains("Vulkan/game rendering on Android not verified"))
        for (bad in listOf(
            valid.replace("PF320_GUEST_SUPPLEMENT_STAGED", "PF318_APP_LOG: PF320_GUEST_SUPPLEMENT_STAGED"),
            valid.replace("PF320_GUEST_EGL_INITIALIZE_OK\nPF315_GUEST_EXEC_BEGIN", "PF315_GUEST_EXEC_BEGIN\nPF320_GUEST_EGL_INITIALIZE_OK"),
            valid.replace("PF320_GUEST_EGL_VERSION=1.4 vendor=Mesa Project", "PF318_APP_LOG: PF320_GUEST_EGL_VERSION=1.4 vendor=Mesa Project"),
            valid.replace("PF320_GUEST_LIBRARY_CACHE_REBUILT", "PF320_GUEST_LIBRARY_CACHE_REBUILT\nPF320_GUEST_LIBRARY_CACHE_REBUILT")
        )) org.junit.Assert.assertTrue(LibraryGraphics320.report(bad).contains("PF320_ANDROID_EGL_PREFLIGHT_UNVERIFIED"))
    }
'''+s[i:]
f.write_text(s)
print("PF320_REVIEWED_EGL_VULKAN_BOOT_STAGED",len(payload),pin)
PY
git diff --check

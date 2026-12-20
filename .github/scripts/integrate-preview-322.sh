#!/usr/bin/env bash
set -euo pipefail
repo="$GITHUB_REPOSITORY"
e="$RUNNER_TEMP/pf322a-reviewed"
old="$RUNNER_TEMP/pf320a-reviewed"
gh api "repos/$repo/actions/runs/50593974119" | jq -e '.conclusion=="success" and .head_sha=="86786f0578e5960e97a90687a88cc12cab37be0c"'
gh api "repos/$repo/actions/runs/50631900027" | jq -e '.conclusion=="success" and .head_sha=="1bdc0d5b13d380ef42eb90dbeead435109e24a7a"'
gh api "repos/$repo/actions/artifacts/17369011740" | jq -e '.workflow_run.id==50631900027 and .expired==false and .name=="playforge-322a-godot-compat-evidence" and .size_in_bytes==43968525 and .digest=="sha256:b2f05083e332f7f9bca49e14c21c128545e13f44665611f0dbce677f052f1b2f"'
gh api "repos/$repo/actions/artifacts/17369011740/zip" > "$e.zip"
echo "b2f05083e332f7f9bca49e14c21c128545e13f44665611f0dbce677f052f1b2f  $e.zip" | sha256sum -c -
unzip -q "$e.zip" -d "$e"
rm "$e.zip"
echo "a8b733a98725cd9592a2b1e1a544ac78d831ad82a049bd6cc03cdea8bc5eee83  $e/trusted.cpio.gz" | sha256sum -c -
python3 "$RUNNER_TEMP/pf320-bundle.py" "$e"
python3 "$RUNNER_TEMP/pf320-verify315.py" "$e"
python3 "$RUNNER_TEMP/pf320-verify318.py" "$e"
for name in init init-original; do cmp "$old/trusted-scripts/$name" "$e/trusted-scripts/$name"; done
for name in pf320-supplement.tar.gz pf320-egl-probe; do cmp "$old/trusted-supplement/$name" "$e/trusted-supplement/$name"; done
cmp "$old/packages.tsv" "$e/packages.tsv"
cmp "$old/plan.tsv" "$e/plan.tsv"
diff -r "$old/package-copyright" "$e/package-copyright"
for item in adapt verify; do
    gh api "repos/$repo/contents/research/game-launch322a/$item.py?ref=1bdc0d5b13d380ef42eb90dbeead435109e24a7a" --jq .content | base64 -d > "$RUNNER_TEMP/pf322-$item.py"
done
cp "$old/trusted-scripts/init-guest" "$RUNNER_TEMP/pf322-reproduced-init-guest"
python3 "$RUNNER_TEMP/pf322-adapt.py" "$RUNNER_TEMP/pf322-reproduced-init-guest"
cmp "$RUNNER_TEMP/pf322-reproduced-init-guest" "$e/trusted-scripts/init-guest"
sh -n "$e/trusted-scripts/init-guest"
grep -Fx 'Nehalem,-vmx' "$e/cpu-model.txt"
for label in root nested; do
    python3 "$RUNNER_TEMP/pf320-verify319.py" "$e/$label.log"
    python3 "$RUNNER_TEMP/pf320-verify.py" "$e/$label.log"
    python3 "$RUNNER_TEMP/pf321-verify.py" "$e/$label.log"
done
python3 "$RUNNER_TEMP/pf322-verify.py" "$e"
grep -Fx PF322A_HOST_GODOT_GL_COMPATIBILITY_SHADER_AND_READBACK_OK "$e/result.txt"
python3 - "$e" "$old" <<'PY'
from pathlib import Path
import hashlib,sys
e,old=map(Path,sys.argv[1:])
base=Path("android/app/src/main")
prior=(base/"assets/library320/trusted.bin").read_bytes()
assert len(prior)==23069196 and hashlib.sha256(prior).hexdigest()=="7dca5642fd854662b7aab0980fa6a7972695fc53bdb7972782a0179364e553da"
suffix=(old/"trusted.cpio.gz").read_bytes()
assert suffix and prior.endswith(suffix)
prefix=prior[:-len(suffix)]
assert hashlib.sha256(prefix).hexdigest()=="eb261781890175321bd375be3a3e70d0fbc52cba763d473f0ec978232d610f26"
reviewed=(e/"trusted.cpio.gz").read_bytes()
assert hashlib.sha256(reviewed).hexdigest()=="a8b733a98725cd9592a2b1e1a544ac78d831ad82a049bd6cc03cdea8bc5eee83"
payload=prefix+reviewed
pin=hashlib.sha256(payload).hexdigest()
assets=base/"assets/library322"
assets.mkdir(exist_ok=False)
(assets/"trusted.bin").write_bytes(payload)
f=base/"kotlin/com/playforge/playforge/FixedSession315.kt"
s=f.read_text()
def edit(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
prior_pin=f'private val trustedPin = if (imported == null) session.trusted else FixedProfile309.Pin({len(prior)}L, "{hashlib.sha256(prior).hexdigest()}")'
new_pin=f'private val trustedPin = if (imported == null) session.trusted else FixedProfile309.Pin({len(payload)}L, "{pin}")'
edit(prior_pin,new_pin)
edit('else "library320/trusted.bin"','else "library322/trusted.bin"')
edit('else LibraryGraphics320.report(rawLog) + "\\n\\n" + LibraryGraphics319.report(rawLog) + "\\n\\n" + LibraryOutput318.report(rawLog)', 'else LibraryLaunch322.report(rawLog) + "\\n\\n" + LibraryGraphics320.report(rawLog) + "\\n\\n" + LibraryGraphics319.report(rawLog) + "\\n\\n" + LibraryOutput318.report(rawLog)')
assert 'LibraryCpu321.model(imported != null)' in s
s += r'''
internal object LibraryLaunch322 {
    private const val PROFILE = "PF322_GUEST_LAUNCH_PROFILE="
    private const val START = "PF315_GUEST_EXEC_BEGIN"
    private const val EXIT = "PF315_GUEST_PROCESS_EXIT="
    private const val DRAIN = "PF315_GUEST_WINESERVER_DRAINED"
    private const val FAULT_BEGIN = "PF322_GUEST_SIGSEGV_DIAGNOSTIC_BEGIN"
    private const val FAULT_END = "PF322_GUEST_SIGSEGV_DIAGNOSTIC_END"
    private const val FAULT = "PF322_GUEST_KERNEL_FAULT: "
    fun report(raw: String): String {
        val header = "Guest launch profile (request only; Android game rendering not verified)"
        val lines = LibraryOutput318.evidence(raw).lines()
        val profiles = lines.filter { it.startsWith(PROFILE) }
        val exits = lines.filter { it.startsWith(EXIT) }
        val profile = profiles.singleOrNull()
        val exit = exits.singleOrNull()
        if (profile == null || exit == null || lines.count { it == START } != 1 ||
            profile !in listOf(PROFILE + "generic", PROFILE + "godot-gl-compatibility") ||
            !(lines.indexOf(START) < lines.indexOf(profile) && lines.indexOf(profile) < lines.indexOf(exit))) {
            return header + "\nPF322_ANDROID_LAUNCH_PROFILE_UNVERIFIED"
        }
        val report = mutableListOf(header, "PF322_ANDROID_GUEST_LAUNCH_PROFILE_REPORTED=" + profile.removePrefix(PROFILE))
        if (exit == EXIT + "139") {
            val a = lines.indexOf(FAULT_BEGIN)
            val b = lines.indexOf(FAULT_END)
            val drain = lines.indexOf(DRAIN)
            if (lines.count { it == DRAIN } == 1 && lines.count { it == FAULT_BEGIN } == 1 &&
                lines.count { it == FAULT_END } == 1 && lines.indexOf(exit) < drain && drain < a && a < b) {
                val faults = lines.subList(a + 1, b).filter { it.startsWith(FAULT) }
                report.add("PF322_ANDROID_GUEST_SIGSEGV_DIAGNOSTIC_REPORTED")
                if (faults.isEmpty()) report.add("(No matching guest kernel fault lines reported.)")
                else report.addAll(faults.takeLast(10).map { it.take(270) })
            } else report.add("PF322_ANDROID_GUEST_SIGSEGV_DIAGNOSTIC_UNVERIFIED")
        }
        return report.joinToString("\n")
    }
}
'''
f.write_text(s)
f=Path("android/app/src/test/java/com/playforge/playforge/FixedSessionEvidence315Test.kt")
s=f.read_text()
i=s.rfind('}')
assert i>=0
s=s[:i]+r'''
    @Test fun launch322ReportsOnlyOrderedTrustedProfileAndBoundedFaultLines() {
        val valid = listOf("PF315_GUEST_EXEC_BEGIN", "PF322_GUEST_LAUNCH_PROFILE=godot-gl-compatibility",
            "PF315_GUEST_PROCESS_EXIT=139", "PF315_GUEST_WINESERVER_DRAINED",
            "PF322_GUEST_SIGSEGV_DIAGNOSTIC_BEGIN", "PF322_GUEST_KERNEL_FAULT: synthetic test",
            "PF322_GUEST_SIGSEGV_DIAGNOSTIC_END").joinToString("\n")
        val report = LibraryLaunch322.report(valid)
        org.junit.Assert.assertTrue(report.contains("PF322_ANDROID_GUEST_LAUNCH_PROFILE_REPORTED=godot-gl-compatibility"))
        org.junit.Assert.assertTrue(report.contains("PF322_ANDROID_GUEST_SIGSEGV_DIAGNOSTIC_REPORTED"))
        org.junit.Assert.assertTrue(report.contains("PF322_GUEST_KERNEL_FAULT: synthetic test"))
        org.junit.Assert.assertTrue(report.contains("Android game rendering not verified"))
        for (bad in listOf(
            valid.replace("PF322_GUEST_LAUNCH_PROFILE=godot-gl-compatibility", "PF318_APP_LOG: PF322_GUEST_LAUNCH_PROFILE=godot-gl-compatibility"),
            valid.replace("PF322_GUEST_LAUNCH_PROFILE=godot-gl-compatibility", "PF322_GUEST_LAUNCH_PROFILE=unknown"),
            valid.replace("PF315_GUEST_EXEC_BEGIN", "PF315_GUEST_EXEC_BEGIN\nPF322_GUEST_LAUNCH_PROFILE=generic")
        )) org.junit.Assert.assertTrue(LibraryLaunch322.report(bad).contains("PF322_ANDROID_LAUNCH_PROFILE_UNVERIFIED"))
        val generic = "PF315_GUEST_EXEC_BEGIN\nPF322_GUEST_LAUNCH_PROFILE=generic\nPF315_GUEST_PROCESS_EXIT=0"
        org.junit.Assert.assertTrue(LibraryLaunch322.report(generic).contains("PF322_ANDROID_GUEST_LAUNCH_PROFILE_REPORTED=generic"))
        org.junit.Assert.assertFalse(LibraryLaunch322.report(generic).contains("SIGSEGV"))
    }
'''+s[i:]
f.write_text(s)
print("PF322_REVIEWED_GODOT_COMPAT_BOOT_STAGED",len(payload),pin)
PY
git diff --check

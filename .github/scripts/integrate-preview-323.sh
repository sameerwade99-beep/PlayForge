#!/usr/bin/env bash
set -euo pipefail
repo="$GITHUB_REPOSITORY"
e="$RUNNER_TEMP/pf323a-reviewed"
old="$RUNNER_TEMP/pf322a-reviewed"
gh api "repos/$repo/actions/runs/50634655986" | jq -e '.conclusion=="success" and .head_sha=="872659f449a67130517124dccbc6825af3b33bee"'
gh api "repos/$repo/actions/runs/50641349144" | jq -e '.conclusion=="success" and .head_sha=="dff49ceb24895a113afaebc38f014a925902d6fe"'
gh api "repos/$repo/actions/artifacts/17372582862" | jq -e '.workflow_run.id==50641349144 and .expired==false and .name=="playforge-323a-llvmpipe-observation-evidence" and .size_in_bytes==43970219 and .digest=="sha256:443fb7399ded5dcb9107b794014b1d4e6f9348195bd7653fc4fb8be2d1a9d6b0"'
gh api "repos/$repo/actions/artifacts/17372582862/zip" > "$e.zip"
echo "443fb7399ded5dcb9107b794014b1d4e6f9348195bd7653fc4fb8be2d1a9d6b0  $e.zip" | sha256sum -c -
test "$(stat -c %s "$e.zip")" = 43970219
unzip -q "$e.zip" -d "$e"
rm "$e.zip"
echo "b75884150957bb6eec1d669be53a5c82545667764412174ae504ec26e1c251ac  $e/trusted.cpio.gz" | sha256sum -c -
python3 "$RUNNER_TEMP/pf320-bundle.py" "$e"
python3 "$RUNNER_TEMP/pf320-verify315.py" "$e"
python3 "$RUNNER_TEMP/pf320-verify318.py" "$e"
for name in init init-original; do cmp "$old/trusted-scripts/$name" "$e/trusted-scripts/$name"; done
for name in pf320-supplement.tar.gz pf320-egl-probe; do cmp "$old/trusted-supplement/$name" "$e/trusted-supplement/$name"; done
cmp "$old/packages.tsv" "$e/packages.tsv"
cmp "$old/plan.tsv" "$e/plan.tsv"
diff -r "$old/package-copyright" "$e/package-copyright"
for item in adapt verify; do
    gh api "repos/$repo/contents/research/game-launch323a/$item.py?ref=dff49ceb24895a113afaebc38f014a925902d6fe" --jq .content | base64 -d > "$RUNNER_TEMP/pf323-$item.py"
done
cp "$old/trusted-scripts/init-guest" "$RUNNER_TEMP/pf323-reproduced-init-guest"
python3 "$RUNNER_TEMP/pf323-adapt.py" "$RUNNER_TEMP/pf323-reproduced-init-guest"
cmp "$RUNNER_TEMP/pf323-reproduced-init-guest" "$e/trusted-scripts/init-guest"
sh -n "$e/trusted-scripts/init-guest"
grep -Fx 'Nehalem,-vmx' "$e/cpu-model.txt"
for label in root nested; do
    python3 "$RUNNER_TEMP/pf320-verify319.py" "$e/$label.log"
    python3 "$RUNNER_TEMP/pf320-verify.py" "$e/$label.log"
    python3 "$RUNNER_TEMP/pf321-verify.py" "$e/$label.log"
done
validation="$RUNNER_TEMP/pf323-validation"
mkdir -p "$validation/research/game-launch322a"
cp "$RUNNER_TEMP/pf322-verify.py" "$validation/research/game-launch322a/verify.py"
(cd "$validation"; python3 "$RUNNER_TEMP/pf323-verify.py" "$e")
grep -Fx PF323A_GODOT_CLIENT_LLVMPIPE_SHADER_READBACK_OK "$e/result.txt"
python3 - "$e" "$old" <<'PY'
from pathlib import Path
import hashlib,sys
e,old=map(Path,sys.argv[1:])
base=Path("android/app/src/main")
prior=(base/"assets/library322/trusted.bin").read_bytes()
assert len(prior)==23069605 and hashlib.sha256(prior).hexdigest()=="f891d4799bf3279089a00e77cbf48c657ea2620c2ec54f95b3468e44d465e587"
suffix=(old/"trusted.cpio.gz").read_bytes()
assert suffix and prior.endswith(suffix)
prefix=prior[:-len(suffix)]
assert hashlib.sha256(prefix).hexdigest()=="eb261781890175321bd375be3a3e70d0fbc52cba763d473f0ec978232d610f26"
reviewed=(e/"trusted.cpio.gz").read_bytes()
assert hashlib.sha256(reviewed).hexdigest()=="b75884150957bb6eec1d669be53a5c82545667764412174ae504ec26e1c251ac"
payload=prefix+reviewed
pin=hashlib.sha256(payload).hexdigest()
assets=base/"assets/library323"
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
edit('else "library322/trusted.bin"','else "library323/trusted.bin"')
edit(r'else LibraryLaunch322.report(rawLog) + "\n\n" + LibraryGraphics320.report(rawLog)', r'else LibraryObservation323.report(rawLog) + "\n\n" + LibraryLaunch322.report(rawLog) + "\n\n" + LibraryGraphics320.report(rawLog)')
assert 'LibraryCpu321.model(imported != null)' in s
s += r'''
internal object LibraryObservation323 {
    private const val PROFILE = "PF322_GUEST_LAUNCH_PROFILE="
    private const val POLICY = "PF323_GUEST_GODOT_CLIENT_POLICY=llvmpipe,threads=2,resolution=640x360,audio=Dummy"
    private const val SAMPLE = "PF323_GUEST_OBSERVATION="
    private const val DONE = "PF323_GUEST_OBSERVATION_COMPLETE"
    private const val START = "PF315_GUEST_EXEC_BEGIN"
    private const val EXIT = "PF315_GUEST_PROCESS_EXIT="
    private val observation = Regex("""PF323_GUEST_OBSERVATION=(\d+) uptime=(\d+(?:\.\d+)?) guest_busy_ticks=(\d+) x11_root_children=(\d+|unavailable) x11_root_hash=([0-9a-f]{64}|unavailable)""")
    fun report(raw: String): String {
        val header = "Guest observation (guest-wide CPU counters and optional X11 root fingerprint only; Android game frames not verified)"
        val lines = LibraryOutput318.evidence(raw).lines()
        val profile = lines.filter { it.startsWith(PROFILE) }.singleOrNull()
        val exit = lines.filter { it.startsWith(EXIT) }.singleOrNull()
        val policies = lines.filter { it.startsWith("PF323_GUEST_GODOT_CLIENT_POLICY=") }
        val samples = lines.filter { it.startsWith(SAMPLE) }
        if (profile == PROFILE + "generic" && exit != null && lines.count { it == START } == 1 &&
            lines.indexOf(START) < lines.indexOf(profile) && lines.indexOf(profile) < lines.indexOf(exit) &&
            policies.isEmpty() && samples.isEmpty() && DONE !in lines) {
            return header + "\nPF323_ANDROID_GENERIC_POLICY_UNCHANGED_REPORTED"
        }
        val unverified = header + "\nPF323_ANDROID_OBSERVATION_UNVERIFIED"
        if (profile != PROFILE + "godot-gl-compatibility" || exit == null || policies != listOf(POLICY) ||
            lines.count { it == START } != 1 || lines.count { it == DONE } != 1 || samples.size !in 1..120) return unverified
        val begin = lines.indexOf(POLICY)
        val end = lines.indexOf(DONE)
        if (!(lines.indexOf(START) < lines.indexOf(profile) && lines.indexOf(profile) < begin &&
            begin < end && end < lines.indexOf(exit))) return unverified
        if (lines.subList(begin + 1, end).filter { it.startsWith(SAMPLE) } != samples) return unverified
        val matches = samples.map { observation.matchEntire(it) ?: return unverified }
        val uptimes = matches.map { it.groupValues[2].toDoubleOrNull()?.takeIf { x -> x.isFinite() } ?: return unverified }
        val busy = matches.map { it.groupValues[3].toLongOrNull() ?: return unverified }
        if (matches.map { it.groupValues[1].toIntOrNull() } != matches.indices.toList() ||
            uptimes.zipWithNext().any { (a,b) -> b < a } || busy.zipWithNext().any { (a,b) -> b < a }) return unverified
        val hashes = matches.map { it.groupValues[5] }.filter { it != "unavailable" }
        val windows = matches.map { it.groupValues[4] }.filter { it != "unavailable" }
        return listOf(header,
            "PF323_ANDROID_GODOT_CLIENT_POLICY_REPORTED=llvmpipe,threads=2,resolution=640x360,audio=Dummy",
            "PF323_ANDROID_GUEST_OBSERVATIONS_REPORTED=" + samples.size,
            "PF323_ANDROID_GUEST_BUSY_TICK_DELTA=" + (busy.last() - busy.first()),
            "PF323_ANDROID_X11_ROOT_HASH_SAMPLES=" + hashes.size + " distinct=" + hashes.distinct().size,
            "PF323_ANDROID_X11_ROOT_WINDOW_COUNT_SAMPLES=" + windows.size,
            "First/last observations:").plus(samples.take(1)).plus(samples.takeLast(1).filter { it != samples.first() }).joinToString("\n")
    }
}
'''
f.write_text(s)
f=Path("android/app/src/test/java/com/playforge/playforge/FixedSessionEvidence315Test.kt")
s=f.read_text()
i=s.rfind('}')
assert i>=0
s=s[:i]+r'''
    @Test fun observation323ReportsBoundedGuestCountersNotGameFrames() {
        val profile = "PF322_GUEST_LAUNCH_PROFILE=godot-gl-compatibility"
        val policy = "PF323_GUEST_GODOT_CLIENT_POLICY=llvmpipe,threads=2,resolution=640x360,audio=Dummy"
        val s0 = "PF323_GUEST_OBSERVATION=0 uptime=82.35 guest_busy_ticks=7872 x11_root_children=unavailable x11_root_hash=unavailable"
        val s1 = "PF323_GUEST_OBSERVATION=1 uptime=97.55 guest_busy_ticks=9318 x11_root_children=unavailable x11_root_hash=unavailable"
        val raw = listOf("PF315_GUEST_EXEC_BEGIN", profile, policy, s0, s1, "PF323_GUEST_OBSERVATION_COMPLETE", "PF315_GUEST_PROCESS_EXIT=124").joinToString("\n")
        val report = LibraryObservation323.report(raw)
        org.junit.Assert.assertTrue(report.contains("PF323_ANDROID_GUEST_OBSERVATIONS_REPORTED=2"))
        org.junit.Assert.assertTrue(report.contains("PF323_ANDROID_GUEST_BUSY_TICK_DELTA=1446"))
        org.junit.Assert.assertTrue(report.contains("PF323_ANDROID_X11_ROOT_HASH_SAMPLES=0 distinct=0"))
        org.junit.Assert.assertTrue(report.contains("Android game frames not verified"))
        for (bad in listOf(
            raw.replace(policy, "PF318_APP_LOG: "+policy),
            raw.replace(s1,s0),
            raw.replace(s1,s1.replace("9318","7")),
            raw.replace("PF323_GUEST_OBSERVATION_COMPLETE",""),
            raw.replace(s0,s0.replace("unavailable","abc"))
        )) org.junit.Assert.assertTrue(LibraryObservation323.report(bad).contains("PF323_ANDROID_OBSERVATION_UNVERIFIED"))
        val generic = "PF315_GUEST_EXEC_BEGIN\nPF322_GUEST_LAUNCH_PROFILE=generic\nPF315_GUEST_PROCESS_EXIT=0"
        org.junit.Assert.assertTrue(LibraryObservation323.report(generic).contains("PF323_ANDROID_GENERIC_POLICY_UNCHANGED_REPORTED"))
    }
'''+s[i:]
f.write_text(s)
print("PF323_REVIEWED_LLVMPIPE_BOOT_STAGED",len(payload),pin)
PY
git diff --check

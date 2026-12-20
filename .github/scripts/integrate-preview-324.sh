#!/usr/bin/env bash
set -euo pipefail
repo="$GITHUB_REPOSITORY"
e="$RUNNER_TEMP/pf324a-reviewed"
old="$RUNNER_TEMP/pf323a-reviewed"
gh api "repos/$repo/actions/runs/50644019102" | jq -e '.conclusion=="success" and .head_sha=="54f71bbe5ed1c075d62350153557c68fdbfd46dd"'
gh api "repos/$repo/actions/runs/50653109953" | jq -e '.conclusion=="success" and .head_sha=="956b1d6b2a1cc879b58cad093f1fe38020521df3"'
gh api "repos/$repo/actions/artifacts/17377622667" | jq -e '.workflow_run.id==50653109953 and .expired==false and .name=="playforge-324a-x11-readback-evidence" and .size_in_bytes==43982445 and .digest=="sha256:99f23d447b569c337edf8d136fa248506f5046bdbe009f4aba5b42628604acd2"'
gh api "repos/$repo/actions/artifacts/17377622667/zip" > "$e.zip"
echo "99f23d447b569c337edf8d136fa248506f5046bdbe009f4aba5b42628604acd2  $e.zip" | sha256sum -c -
test "$(stat -c %s "$e.zip")" = 43982445
unzip -q "$e.zip" -d "$e"
rm "$e.zip"
echo "d72d35c586365dd48cc1a6739015808f190d5a921ddd3ee5a67cfd3c128da8b5  $e/trusted.cpio.gz" | sha256sum -c -
echo "303677b1fa764d621e77a77816aba4d065b50eb544d3e9ef041aad70b0a4968f  $e/trusted-supplement/pf324-x11-probe" | sha256sum -c -
for item in adapt.py verify.py verify-bundle.py x11-probe.c probe.gd proof.sh; do
    gh api "repos/$repo/contents/research/game-launch324a/$item?ref=956b1d6b2a1cc879b58cad093f1fe38020521df3" --jq .content | base64 -d > "$RUNNER_TEMP/pf324-$item"
    test -s "$RUNNER_TEMP/pf324-$item"
done
python3 "$RUNNER_TEMP/pf324-verify-bundle.py" "$e"
python3 "$RUNNER_TEMP/pf320-verify315.py" "$e"
python3 "$RUNNER_TEMP/pf320-verify318.py" "$e"
cmp "$old/trusted-scripts/init-original" "$e/trusted-scripts/init-original"
for name in pf320-supplement.tar.gz pf320-egl-probe; do cmp "$old/trusted-supplement/$name" "$e/trusted-supplement/$name"; done
cmp "$old/packages.tsv" "$e/packages.tsv"
cmp "$old/plan.tsv" "$e/plan.tsv"
diff -r "$old/package-copyright" "$e/package-copyright"
cp "$old/trusted-scripts/init" "$RUNNER_TEMP/pf324-reproduced-init"
cp "$old/trusted-scripts/init-guest" "$RUNNER_TEMP/pf324-reproduced-init-guest"
python3 "$RUNNER_TEMP/pf324-adapt.py" "$RUNNER_TEMP/pf324-reproduced-init" "$RUNNER_TEMP/pf324-reproduced-init-guest"
cmp "$RUNNER_TEMP/pf324-reproduced-init" "$e/trusted-scripts/init"
cmp "$RUNNER_TEMP/pf324-reproduced-init-guest" "$e/trusted-scripts/init-guest"
sh -n "$e/trusted-scripts/init"
sh -n "$e/trusted-scripts/init-guest"
grep -Fx 'Nehalem,-vmx' "$e/cpu-model.txt"
for label in root nested; do
    python3 "$RUNNER_TEMP/pf320-verify319.py" "$e/$label.log"
    python3 "$RUNNER_TEMP/pf320-verify.py" "$e/$label.log"
    python3 "$RUNNER_TEMP/pf321-verify.py" "$e/$label.log"
done
validation="$RUNNER_TEMP/pf324-validation"
mkdir -p "$validation/research/game-launch322a" "$validation/research/game-launch323a"
cp "$RUNNER_TEMP/pf322-verify.py" "$validation/research/game-launch322a/verify.py"
cp "$RUNNER_TEMP/pf323-verify.py" "$validation/research/game-launch323a/verify.py"
(cd "$validation"; python3 "$RUNNER_TEMP/pf324-verify.py" "$e")
grep -Fx PF324A_INDEPENDENT_X11_ROOT_GREEN_TO_RED_OK "$e/result.txt"
grep -Fx PF324A_COMM_MATCHED_CPU_COUNTER_OK "$e/result.txt"
python3 - "$e" "$old" <<'PY'
from pathlib import Path
import hashlib,sys
e,old=map(Path,sys.argv[1:])
base=Path("android/app/src/main")
prior=(base/"assets/library323/trusted.bin").read_bytes()
assert len(prior)==23070756 and hashlib.sha256(prior).hexdigest()=="91153e0fafac58f7ead28041491c7d6b988448362b60f35735845435c08feaf8"
suffix=(old/"trusted.cpio.gz").read_bytes()
assert suffix and prior.endswith(suffix)
prefix=prior[:-len(suffix)]
assert hashlib.sha256(prefix).hexdigest()=="eb261781890175321bd375be3a3e70d0fbc52cba763d473f0ec978232d610f26"
reviewed=(e/"trusted.cpio.gz").read_bytes()
assert hashlib.sha256(reviewed).hexdigest()=="d72d35c586365dd48cc1a6739015808f190d5a921ddd3ee5a67cfd3c128da8b5"
payload=prefix+reviewed
pin=hashlib.sha256(payload).hexdigest()
assets=base/"assets/library324"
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
edit('else "library323/trusted.bin"','else "library324/trusted.bin"')
edit(r'else LibraryObservation323.report(rawLog) + "\n\n" + LibraryLaunch322.report(rawLog)', r'else LibraryX11324.report(rawLog) + "\n\n" + LibraryObservation323.report(rawLog) + "\n\n" + LibraryLaunch322.report(rawLog)')
assert 'LibraryCpu321.model(imported != null)' in s
s += r'''
internal object LibraryX11324 {
    private const val PREFIX = "PF324_GUEST_X11_OBSERVATION="
    private const val STAGED = "PF324_GUEST_X11_PROBE_STAGED"
    private const val START = "PF315_GUEST_EXEC_BEGIN"
    private const val PROFILE = "PF322_GUEST_LAUNCH_PROFILE="
    private const val POLICY = "PF323_GUEST_GODOT_CLIENT_POLICY=llvmpipe,threads=2,resolution=640x360,audio=Dummy"
    private const val DONE = "PF323_GUEST_OBSERVATION_COMPLETE"
    private const val EXIT = "PF315_GUEST_PROCESS_EXIT="
    private val ok = Regex("""PF324_GUEST_X11_OBSERVATION=(\d+) x11=ok root=(\d+)x(\d+) children=(\d+) scanned=(\d+) mapped=(\d+) samples=576 fnv64=([a-f0-9]{16}) green=(\d+) red=(\d+) comm_matches=(\d+) comm_ticks=(\d+) tck=(\d+)""")
    private val unavailable = Regex("""PF324_GUEST_X11_OBSERVATION=(\d+) x11=unavailable comm_matches=(\d+) comm_ticks=(\d+) tck=(\d+)""")
    private val failed = Regex("""PF324_GUEST_X11_OBSERVATION=(\d+) x11=probe-failed""")
    private val prior = Regex("""PF323_GUEST_OBSERVATION=(\d+) .*""")
    private data class Reading(val index: Int, val line: String, val hash: String?, val mapped: Int, val matches: Int?, val ticks: Long?, val tck: Long?)
    private fun parse(line: String): Reading? {
        val m = ok.matchEntire(line)
        if (m != null) {
            val g = m.groupValues
            val idx = g[1].toIntOrNull() ?: return null
            val w = g[2].toIntOrNull() ?: return null
            val h = g[3].toIntOrNull() ?: return null
            val children = g[4].toIntOrNull() ?: return null
            val scanned = g[5].toIntOrNull() ?: return null
            val mapped = g[6].toIntOrNull() ?: return null
            val green = g[8].toIntOrNull() ?: return null
            val red = g[9].toIntOrNull() ?: return null
            val matches = g[10].toIntOrNull() ?: return null
            val ticks = g[11].toLongOrNull() ?: return null
            val tck = g[12].toLongOrNull() ?: return null
            if (w !in 1..4096 || h !in 1..4096 || w.toLong()*h > 4194304 ||
                scanned !in 0..minOf(children,256) || mapped !in 0..scanned ||
                green !in 0..576 || red !in 0..576 || green+red > 576 || tck <= 0) return null
            return Reading(idx,line,g[7],mapped,matches,ticks,tck)
        }
        val u = unavailable.matchEntire(line)
        if (u != null) {
            val g = u.groupValues
            return Reading(g[1].toIntOrNull() ?: return null,line,null,0,
                g[2].toIntOrNull() ?: return null,g[3].toLongOrNull() ?: return null,g[4].toLongOrNull() ?: return null)
        }
        val bad = failed.matchEntire(line) ?: return null
        return Reading(bad.groupValues[1].toIntOrNull() ?: return null,line,null,0,null,null,null)
    }
    fun report(raw: String): String {
        val header = "Guest X11 root samples and comm-matched process counters (not game FPS, not Android display)"
        val invalid = header + "\nPF324_ANDROID_X11_OBSERVATION_UNVERIFIED"
        val lines = LibraryOutput318.evidence(raw).lines()
        val profile = lines.filter { it.startsWith(PROFILE) }.singleOrNull() ?: return invalid
        val exit = lines.filter { it.startsWith(EXIT) }.singleOrNull() ?: return invalid
        val start = lines.indexOf(START)
        val end = lines.indexOf(exit)
        val samples = lines.filter { it.startsWith(PREFIX) }
        if (lines.count { it == START } != 1 || lines.count { it == STAGED } != 1 ||
            !(lines.indexOf(STAGED)<start && start<lines.indexOf(profile) && lines.indexOf(profile)<end)) return invalid
        if (profile == PROFILE+"generic" && samples.isEmpty()) return header+"\nPF324_ANDROID_GENERIC_NO_X11_OBSERVATION_REPORTED"
        val begin = lines.indexOf(POLICY)
        val done = lines.indexOf(DONE)
        if (profile != PROFILE+"godot-gl-compatibility" || lines.count { it == POLICY } != 1 ||
            lines.count { it == DONE } != 1 || !(lines.indexOf(profile)<begin && begin<done && done<end) ||
            samples.size !in 1..120 || lines.subList(begin+1,done).filter { it.startsWith(PREFIX) } != samples) return invalid
        val readings = samples.map { parse(it) ?: return invalid }
        val baseline = lines.filter { it.startsWith("PF323_GUEST_OBSERVATION=") }.map {
            prior.matchEntire(it)?.groupValues?.get(1)?.toIntOrNull() ?: return invalid
        }
        if (readings.map { it.index } != readings.indices.toList() || baseline != readings.indices.toList()) return invalid
        val valid = readings.filter { it.hash != null }
        val hashes = valid.mapNotNull { it.hash }
        val mapped = valid.filter { it.mapped>0 }
        val process = readings.filter { (it.matches ?: 0)>0 && it.ticks != null && (it.tck ?: 0)>0 }
        val transition = valid.zipWithNext().lastOrNull { (a,b) -> a.hash!=b.hash }
        val summary = mutableListOf(header,
            "PF324_ANDROID_X11_OBSERVATIONS_REPORTED="+readings.size,
            "PF324_ANDROID_X11_VALID_ROOT_SAMPLES="+valid.size,
            "PF324_ANDROID_X11_MAPPED_WINDOW_SAMPLES="+mapped.size+" max="+(valid.maxOfOrNull { it.mapped } ?: 0),
            "PF324_ANDROID_X11_ROOT_DISTINCT_FINGERPRINTS="+hashes.distinct().size,
            "PF324_ANDROID_X11_ROOT_SAMPLE_TRANSITIONS="+hashes.zipWithNext().count { (a,b) -> a!=b },
            "PF324_ANDROID_COMM_MATCHED_PROCESS_SAMPLES="+process.size)
        if (process.isNotEmpty()) {
            val last=process.last()
            summary.add("PF324_ANDROID_COMM_LAST_MATCHED_TICKS="+last.ticks+" tck="+last.tck+" matches="+last.matches)
        }
        summary.add("First, first mapped, last root transition and last observations (where available):")
        val chosen = listOfNotNull(readings.firstOrNull(),mapped.firstOrNull(),transition?.first,transition?.second,readings.lastOrNull()).distinctBy { it.index }.sortedBy { it.index }
        summary.addAll(chosen.map { it.line })
        return summary.joinToString("\n")
    }
}
'''
f.write_text(s)
f=Path("android/app/src/test/java/com/playforge/playforge/FixedSessionEvidence315Test.kt")
s=f.read_text()
i=s.rfind('}')
assert i>=0
s=s[:i]+r'''
    @Test fun x11324ReportsRootChangesAndRejectsUntrustedOrInvalidSamples() {
        val h0="PF324_GUEST_X11_OBSERVATION=0 x11=ok root=1280x720 children=12 scanned=12 mapped=1 samples=576 fnv64=b2888bd28accfdb5 green=144 red=0 comm_matches=1 comm_ticks=5275 tck=100"
        val h1="PF324_GUEST_X11_OBSERVATION=1 x11=ok root=1280x720 children=12 scanned=12 mapped=1 samples=576 fnv64=a8d0770f0bcbebd5 green=0 red=144 comm_matches=1 comm_ticks=13634 tck=100"
        val s0="PF323_GUEST_OBSERVATION=0 uptime=20.00 guest_busy_ticks=1500 x11_root_children=unavailable x11_root_hash=unavailable"
        val s1=s0.replace("=0 uptime","=1 uptime").replace("20.00","36.00")
        val raw=listOf("PF324_GUEST_X11_PROBE_STAGED","PF315_GUEST_EXEC_BEGIN","PF322_GUEST_LAUNCH_PROFILE=godot-gl-compatibility",
            "PF323_GUEST_GODOT_CLIENT_POLICY=llvmpipe,threads=2,resolution=640x360,audio=Dummy",s0,h0,s1,h1,
            "PF323_GUEST_OBSERVATION_COMPLETE","PF315_GUEST_PROCESS_EXIT=124").joinToString("\n")
        val report=LibraryX11324.report(raw)
        org.junit.Assert.assertTrue(report.contains("PF324_ANDROID_X11_VALID_ROOT_SAMPLES=2"))
        org.junit.Assert.assertTrue(report.contains("PF324_ANDROID_X11_ROOT_SAMPLE_TRANSITIONS=1"))
        org.junit.Assert.assertTrue(report.contains("PF324_ANDROID_COMM_MATCHED_PROCESS_SAMPLES=2"))
        org.junit.Assert.assertTrue(report.contains("not game FPS, not Android display"))
        for (bad in listOf(raw.replace(h1,"PF318_APP_LOG: "+h1),raw.replace(h1,h0),
            raw.replace("mapped=1","mapped=13"),raw.replace("green=144","green=577"),
            raw.replace("PF324_GUEST_X11_PROBE_STAGED",""))) org.junit.Assert.assertTrue(LibraryX11324.report(bad).contains("PF324_ANDROID_X11_OBSERVATION_UNVERIFIED"))
        val failed=raw.replace(h0,"PF324_GUEST_X11_OBSERVATION=0 x11=probe-failed")
            .replace(h1,"PF324_GUEST_X11_OBSERVATION=1 x11=unavailable comm_matches=1 comm_ticks=100 tck=100")
        val noFrame=LibraryX11324.report(failed)
        org.junit.Assert.assertTrue(noFrame.contains("PF324_ANDROID_X11_VALID_ROOT_SAMPLES=0"))
        org.junit.Assert.assertTrue(noFrame.contains("PF324_ANDROID_COMM_MATCHED_PROCESS_SAMPLES=1"))
        val generic="PF324_GUEST_X11_PROBE_STAGED\nPF315_GUEST_EXEC_BEGIN\nPF322_GUEST_LAUNCH_PROFILE=generic\nPF315_GUEST_PROCESS_EXIT=0"
        org.junit.Assert.assertTrue(LibraryX11324.report(generic).contains("PF324_ANDROID_GENERIC_NO_X11_OBSERVATION_REPORTED"))
    }
'''+s[i:]
f.write_text(s)
print("PF324_REVIEWED_X11_BOOT_STAGED",len(payload),pin)
PY
git diff --check

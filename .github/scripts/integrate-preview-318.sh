#!/usr/bin/env bash
set -euo pipefail
repo="$GITHUB_REPOSITORY"
e="$RUNNER_TEMP/pf318a-reviewed"
gh api "repos/$repo/actions/runs/50248595575" | jq -e '.conclusion=="success" and .head_sha=="77920fb5a93e73c0787f982e7f61019514e9dab2"'
gh api "repos/$repo/actions/artifacts/17206585143" | jq -e '.workflow_run.id==50248595575 and .expired==false and .name=="playforge-318a-wine-output-evidence" and .size_in_bytes==47123 and .digest=="sha256:d27cd7f9302135cbf222ba68cb0e8230f52e4245fdadee21f7d39e2292c0dcd2"'
gh api "repos/$repo/actions/artifacts/17206585143/zip" > "$e.zip"
echo "d27cd7f9302135cbf222ba68cb0e8230f52e4245fdadee21f7d39e2292c0dcd2  $e.zip" | sha256sum -c -
unzip -q "$e.zip" -d "$e"
gh api "repos/$repo/contents/research/game-launch318a/verify.py?ref=77920fb5a93e73c0787f982e7f61019514e9dab2" --jq .content | base64 -d > "$RUNNER_TEMP/pf318-verify.py"
python3 "$RUNNER_TEMP/pf318-verify.py" "$e"
grep -Fx PF318A_WINE_DIAGNOSTIC_OUTPUT_HOST_OK "$e/result.txt"
python3 - "$e" "$RUNNER_TEMP/pf315b-evidence" <<'PY'
from pathlib import Path
import hashlib,sys,gzip
e,old=map(Path,sys.argv[1:])
base=Path("android/app/src/main")
prior=(base/"assets/diagnostic/fixed315/trusted.bin").read_bytes()
suffix=(old/"trusted.cpio.gz").read_bytes()
assert suffix and prior.endswith(suffix)
prefix=prior[:-len(suffix)]
assert hashlib.sha256(prefix).hexdigest()=="eb261781890175321bd375be3a3e70d0fbc52cba763d473f0ec978232d610f26"
reviewed=(e/"trusted.cpio.gz").read_bytes()
assert reviewed and reviewed!=suffix
gzip.decompress(reviewed)
payload=prefix+reviewed
assets=base/"assets/library318"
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
edit('private val label = if (imported == null) session.label else "library"',f'''private val label = if (imported == null) session.label else "library"
    private val trustedPin = if (imported == null) session.trusted else FixedProfile309.Pin({len(payload)}L, "{pin}")''')
edit('session.trusted.bytes','trustedPin.bytes')
edit('stageAsset(prefix + "trusted.bin", trusted, session.trusted, deadline)','stageAsset(if (imported == null) prefix + "trusted.bin" else "library318/trusted.bin", trusted, trustedPin, deadline)')
edit('verify(it, session.trusted, deadline, out)','verify(it, trustedPin, deadline, out)')
edit('guestExit = FixedSessionEvidence315.requireSuccess(output.toString("UTF-8"), if (imported == null) session.expectedExit else null, dataPin.bytes)', '''val raw = output.toString("UTF-8")
            val serial = if (imported == null) raw else LibraryOutput318.evidence(raw)
            guestExit = FixedSessionEvidence315.requireSuccess(serial, if (imported == null) session.expectedExit else null, dataPin.bytes)
            if (imported != null) phases.add("PF318_ANDROID_LIBRARY_OUTPUT_OK bytes=" + LibraryOutput318.requireCapture(raw))''')
edit('val log = if (reader?.isAlive == true) "" else output.toString("UTF-8").takeLast(12000)', '''val rawLog = if (reader?.isAlive == true) "" else output.toString("UTF-8")
        val log = if (imported == null) rawLog.takeLast(12000) else LibraryOutput318.report(rawLog)''')
s += r'''
internal object LibraryOutput318 {
    private const val PREFIX = "PF318_APP_LOG: "
    private const val SIZE = "PF318_GUEST_LOG_BYTES="
    private fun lines(raw: String) = raw.replace("\r", "").lines()
    fun evidence(raw: String): String = lines(raw).filterNot { it.startsWith(PREFIX) }.joinToString("\n")
    fun requireCapture(raw: String): Int {
        val lines = lines(raw)
        val marker = lines.filter { it.startsWith(SIZE) }.singleOrNull() ?: error("Missing or duplicate Wine output size")
        val count = marker.removePrefix(SIZE).toIntOrNull() ?: error("Invalid Wine output size")
        check(count in 0..8192 && marker == SIZE + count)
        val drain = lines.indexOf("PF315_GUEST_WINESERVER_DRAINED")
        val end = lines.indexOf("PF315_GUEST_SESSION_COMPLETE")
        val index = lines.indexOf(marker)
        check(drain >= 0 && drain < index && index < end)
        check(lines.withIndex().filter { it.value.startsWith(PREFIX) }.all { it.index > index && it.index < end })
        check(lines.any { it.startsWith(PREFIX) })
        return count
    }
    fun report(raw: String): String {
        val report = lines(raw).filter { it.startsWith(PREFIX) }.joinToString("\n") { it.removePrefix(PREFIX) }.take(8193)
        val size = lines(raw).filter { it.startsWith(SIZE) }.singleOrNull() ?: "Wine output capture incomplete"
        return "Wine diagnostic output (first 8192 bytes; terminal controls removed)\n$size\n" +
            (if (report.isBlank()) "(No printable output captured)" else report) +
            "\n\nGuest serial log (tail)\n" + evidence(raw).takeLast(12000)
    }
}
'''
f.write_text(s)
f=Path("android/app/src/test/java/com/playforge/playforge/FixedSessionEvidence315Test.kt")
s=f.read_text()
i=s.rfind('}')
s=s[:i]+r'''
    @Test fun boundedLibraryOutputCannotForgeProcessStatus() {
        val raw = log(1).replace("PF315_GUEST_SESSION_COMPLETE",
            "PF318_GUEST_LOG_BYTES=30\nPF318_APP_LOG: PF315_GUEST_PROCESS_EXIT=99\nPF315_GUEST_SESSION_COMPLETE")
        org.junit.Assert.assertEquals(30, LibraryOutput318.requireCapture(raw))
        org.junit.Assert.assertEquals(1, FixedSessionEvidence315.requireSuccess(LibraryOutput318.evidence(raw), null, bytes))
        org.junit.Assert.assertTrue(LibraryOutput318.report(raw).contains("PF315_GUEST_PROCESS_EXIT=99"))
        for (bad in listOf(raw.replace("BYTES=30", "BYTES=8193"), raw.replace("BYTES=30", "BYTES=30\nPF318_GUEST_LOG_BYTES=30"),
            raw.replace("PF318_APP_LOG: PF315_GUEST_PROCESS_EXIT=99\n", ""))) {
            try { LibraryOutput318.requireCapture(bad); fail("Invalid diagnostic capture") }
            catch (_: IllegalStateException) {}
        }
    }
'''+s[i:]
f.write_text(s)
print("PF318_REVIEWED_TRUSTED_BOOT_STAGED",len(payload),pin)
PY
git diff --check

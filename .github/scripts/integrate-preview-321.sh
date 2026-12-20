#!/usr/bin/env bash
set -euo pipefail
repo="$GITHUB_REPOSITORY"
e="$RUNNER_TEMP/pf321a-reviewed"
gh api "repos/$repo/actions/runs/50531325662" | jq -e '.conclusion=="success" and .head_sha=="6d1d00540667c554e4626d24ac5cdeedafe92ff1"'
gh api "repos/$repo/actions/runs/50592646277" | jq -e '.conclusion=="success" and .head_sha=="8668538a9eb14931646507cdd2dcc1df40a694b5"'
gh api "repos/$repo/actions/artifacts/17352239814" | jq -e '.workflow_run.id==50592646277 and .expired==false and .name=="playforge-321a-vulkan-shader-evidence" and .size_in_bytes==43952928 and .digest=="sha256:666cf8f0311d00197867999c8d8d3e55a2c028d16bec6388ae1f1da886e99898"'
gh api "repos/$repo/actions/artifacts/17352239814/zip" > "$e.zip"
echo "666cf8f0311d00197867999c8d8d3e55a2c028d16bec6388ae1f1da886e99898  $e.zip" | sha256sum -c -
unzip -q "$e.zip" -d "$e"
rm "$e.zip"
# Do not change the already reviewed and Android-initialized graphics payload.
cmp "$e/trusted.cpio.gz" "$RUNNER_TEMP/pf320a-reviewed/trusted.cpio.gz"
echo "749f6480a849cc10f79c37ff70d5c95fa314134f6807a3e1cca6ef8670a55fe3  $e/trusted.cpio.gz" | sha256sum -c -
python3 "$RUNNER_TEMP/pf320-bundle.py" "$e"
python3 "$RUNNER_TEMP/pf320-verify315.py" "$e"
python3 "$RUNNER_TEMP/pf320-verify318.py" "$e"
grep -Fx 'Nehalem,-vmx' "$e/cpu-model.txt"
gh api "repos/$repo/contents/research/game-launch321a/verify.py?ref=8668538a9eb14931646507cdd2dcc1df40a694b5" --jq .content | base64 -d > "$RUNNER_TEMP/pf321-verify.py"
for label in root nested; do
    python3 "$RUNNER_TEMP/pf320-verify319.py" "$e/$label.log"
    python3 "$RUNNER_TEMP/pf320-verify.py" "$e/$label.log"
    python3 "$RUNNER_TEMP/pf321-verify.py" "$e/$label.log" | tee "$RUNNER_TEMP/pf321-$label-verified.txt"
    grep -Fx PF321A_HOST_NEHALEM_VULKAN_SHADER_VERIFIED "$RUNNER_TEMP/pf321-$label-verified.txt"
done
grep -Fx PF321A_HOST_NEHALEM_SHADER_BOTH_SESSIONS_OK "$e/result.txt"
python3 - "$e" <<'PY'
from pathlib import Path
import hashlib,sys
e=Path(sys.argv[1])
base=Path("android/app/src/main")
payload=(base/"assets/library320/trusted.bin").read_bytes()
assert hashlib.sha256(payload).hexdigest()=="7dca5642fd854662b7aab0980fa6a7972695fc53bdb7972782a0179364e553da"
assert payload.endswith((e/"trusted.cpio.gz").read_bytes())
f=base/"kotlin/com/playforge/playforge/FixedSession315.kt"
s=f.read_text()
def edit(old,new):
    global s
    assert s.count(old)==1,old
    s=s.replace(old,new)
edit('            val builder = ProcessBuilder(engine.absolutePath,','''            val guestCpuModel = LibraryCpu321.model(imported != null)
            if (imported != null) phases.add("PF321_ANDROID_LIBRARY_CPU_REQUESTED=" + guestCpuModel)
            val builder = ProcessBuilder(engine.absolutePath,''')
edit('"-cpu", "max", "-smp", cpu.toString()','"-cpu", guestCpuModel, "-smp", cpu.toString()')
# This is the reviewed launch request, not a verified guest CPUID or graphics success.
s += '''
internal object LibraryCpu321 {
    fun model(imported: Boolean): String = if (imported) "Nehalem,-vmx" else "max"
}
'''
assert 'else "library320/trusted.bin"' in s
assert 'LibraryGraphics320.report(rawLog)' in s
f.write_text(s)
f=Path("android/app/src/test/java/com/playforge/playforge/FixedSessionEvidence315Test.kt")
s=f.read_text()
i=s.rfind('}')
assert i>=0
s=s[:i]+'''
    @Test fun library321UsesReviewedCpuOnlyForImportedSessions() {
        org.junit.Assert.assertEquals("Nehalem,-vmx", LibraryCpu321.model(true))
        org.junit.Assert.assertEquals("max", LibraryCpu321.model(false))
    }
'''+s[i:]
f.write_text(s)
print("PF321_LIBRARY_CPU_REQUEST_INTEGRATED", (e/"cpu-model.txt").read_text().strip())
PY
git diff --check

"""PF347: prepare a bounded online-update overlay without rebuilding an APK.

Run on an exact PF346-generated workflow. Does not publish a release, expose
a repository, change signing, install anything, or modify the input.
"""
from pathlib import Path
import argparse
import re

def replace_once(s, old, new):
    if s.count(old) != 1:
        raise AssertionError("Expected one updater anchor: " + old[:100])
    return s.replace(old, new, 1)

def transform(workflow):
    policy = "              const val MAX_BYTES = 1073741824L"
    workflow = replace_once(workflow, policy, """              // Bounded to the largest signed APK size supported by this channel.
              const val MAX_BYTES = 2147483647L
              const val MAX_NOTES = 1024
              fun validNotes(notes: String): Boolean = notes.length <= MAX_NOTES &&
                  notes.all { !it.isISOControl() || it == '\\n' || it == '\\t' }""")
    workflow = replace_once(workflow,
        "          internal data class ApprovedUpdate(val version: Long, val bytes: Long, val sha: String, val name: String)",
        """          internal data class ApprovedUpdate(val version: Long, val bytes: Long, val sha: String, val name: String, val notes: String = "") {
              fun summary(): String = String.format(java.util.Locale.US, "%.1f MB", bytes / 1000000.0) +
                  if (notes.isBlank()) "" else "\\n" + notes
          }""")
    workflow = replace_once(workflow,
        '                  val update = ApprovedUpdate(v, j.getLong("bytes"), j.getString("sha256"), j.getString("asset"))',
        """                  val notes = if (j.has("notes")) j.getString("notes") else ""
                  check(ApprovedUpdatePolicy.validNotes(notes)) { "Invalid update notes" }
                  val update = ApprovedUpdate(v, j.getLong("bytes"), j.getString("sha256"), j.getString("asset"), notes)""")
    # Re-use only the exact previously verified APK, never an unknown/corrupt partial,
    # and check free space before a new download. Other verification remains unchanged.
    workflow = replace_once(workflow,
        """                  check(dir.usableSpace > u.bytes + 67108864L) { "Not enough storage" }
                  val part = File(dir, "pending.apk")
                  val done = File(dir, "verified.apk")
                  check(part.canonicalFile.parentFile == dir.canonicalFile && done.canonicalFile.parentFile == dir.canonicalFile)
                  if (done.exists()) check(done.delete())
                  if (part.exists()) check(part.delete())""",
        """                  val part = File(dir, "pending.apk")
                  val done = File(dir, "verified.apk")
                  check(part.canonicalFile.parentFile == dir.canonicalFile && done.canonicalFile.parentFile == dir.canonicalFile)
                  check(!cancel.get())
                  if (done.exists()) {
                      val reusable = try { verify(context, done, u); true } catch (_: Exception) { false }
                      if (reusable) {
                          check(!cancel.get())
                          progress(u.bytes, u.bytes, 0L)
                          return done
                      }
                      check(done.delete())
                  }
                  if (part.exists()) check(part.delete())
                  check(dir.usableSpace > u.bytes + 67108864L) { "Not enough storage" }""")
    workflow = replace_once(workflow,
        '                          "\\n" + t("الحجم: ", "Size: ") + String.format(java.util.Locale.US,"%.1f MB",u.bytes / 1000000.0)',
        '                          "\\n" + t("الحجم: ", "Size: ") + u.summary()')
    workflow = replace_once(workflow,
        '                                      .setTitle(settingsText("يتوفر تحديث PlayForge", "PlayForge update available"))',
        '                                      .setTitle(settingsText("تحديث PlayForge جديد متاح", "New PlayForge update available"))')
    workflow = replace_once(workflow,
        '                                      .setMessage(settingsText("الإصدار المعتمد الجديد: ", "New approved build: ") + update.version)',
        '                                      .setMessage(settingsText("الإصدار المعتمد الجديد: ", "New approved build: ") + update.version + "\\n" + settingsText("الحجم: ", "Size: ") + update.summary())')
    workflow = replace_once(workflow,
        '                                      .setPositiveButton(settingsText("فتح مركز التحديثات", "Open Update Center")) { _, _ ->',
        '                                      .setPositiveButton(settingsText("تحديث الآن", "Update now")) { _, _ ->')
    workflow = replace_once(workflow,
        '                  assertFalse(ApprovedUpdatePolicy.valid(149,150,ApprovedUpdatePolicy.MAX_BYTES+1,hash,"PlayForge-preview-150.apk"))',
        """                  assertFalse(ApprovedUpdatePolicy.valid(149,150,ApprovedUpdatePolicy.MAX_BYTES+1,hash,"PlayForge-preview-150.apk"))
                  assertTrue(ApprovedUpdatePolicy.valid(346,347,1210529288L,hash,"PlayForge-preview-347.apk"))
                  assertTrue(ApprovedUpdatePolicy.validNotes(""))
                  assertTrue(ApprovedUpdatePolicy.validNotes("Fixes\\nGraphics"))
                  assertFalse(ApprovedUpdatePolicy.validNotes("a".repeat(1025)))
                  assertFalse(ApprovedUpdatePolicy.validNotes("bad\\u0000note"))""")
    return workflow

def extract(workflow, name):
    pattern = r"^          cat > [^\n]*" + re.escape(name) + r" <<'KOTLIN'\n(.*?)^          KOTLIN$"
    # xxd-free extraction, strip fixed YAML prefix from every line
    matches = re.findall(pattern, workflow, re.MULTILINE | re.DOTALL)
    if len(matches) != 1:
        raise AssertionError("Expected exactly one generated file: " + name)
    return "\n".join(line[10:] if line.startswith("          ") else line for line in matches[0].splitlines()) + "\n"

def main():
    p=argparse.ArgumentParser()
    p.add_argument("workflow",type=Path)
    p.add_argument("output",type=Path)
    args=p.parse_args()
    base=args.workflow.read_text(encoding="utf-8")
    updated=transform(base)
    args.output.mkdir(parents=True,exist_ok=False)
    (args.output/"workflow-candidate.yml").write_text(updated,encoding="utf-8")
    for name in ("ApprovedUpdatePolicy.kt","UpdateCenterActivity.kt","pf-update-startup.kt","ApprovedUpdatePolicyTest.kt"):
        (args.output/name).write_text(extract(updated,name),encoding="utf-8")
    for span in ('const val SIGNER = "6c75641d145a77a8f044322f4a1691df12deda16adfc655c8f19ad95c9e01477"',
                 "check(hex(md.digest()) == u.sha)", "archive.packageName == context.packageName",
                 "archive.longVersionCode == u.version && trusted(archive)", "canRequestPackageInstalls()",
                 "android.os.SystemClock.elapsedRealtime()", "wineCandidateBusy.get()", "linuxBootProcess"):
        assert base.count(span)==updated.count(span) and base.count(span)>0, span
    print("PF347_UPDATER_OVERLAY_STAGED: bounded APK 2147483647; manifest notes; verified cache reuse; startup summary")
    print("PF347_UPDATER_SAFETY_REVIEW: signer, SHA256, package/version, Android installer and busy-session checks retained")
    print("No APK build, publication, engine deletion, or device result.")

if __name__=="__main__":
    main()

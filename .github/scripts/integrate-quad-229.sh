set -euo pipefail
python3 - <<'PY'
from pathlib import Path
root=Path("android/app/src/main/kotlin/com/playforge/playforge")
p=root/"MainActivity.kt"
s=p.read_text()
def edit(a,b):
    global s
    assert s.count(a)==1,(a,s.count(a))
    s=s.replace(a,b)
edit('val virtio223 = call.method == "testWineGame223"','''val virtio223 = call.method == "testWineGame223"
          val optIn227 = if (virtio223) android.widget.RadioGroup(this).apply {
              orientation = android.widget.LinearLayout.VERTICAL
              for ((count, label) in listOf(
                  1 to "1 vCPU / Single TCG — نواة واحدة (90 ثانية)",
                  2 to "2 vCPU / Multi TCG — نواتان (90 ثانية)",
                  4 to "4 vCPU / Multi TCG — أربع نوى تجريبية (45 ثانية)"
              )) {
                  addView(android.widget.RadioButton(this@MainActivity).apply {
                      id = count
                      text = label
                  })
              }
              check(1)
          } else null''')
edit('.setPositiveButton(if (game221) "Start / بدء جلسة اللعب"', '.apply { optIn227?.let { setView(it) } }\n                                      .setPositiveButton(if (game221) "Start / بدء جلسة اللعب"')
edit('gameInteractive217, game221, extended222, virtio223) else null','gameInteractive217, game221, extended222, virtio223, if (virtio223) (optIn227?.checkedRadioButtonId ?: 1) else 1) else null')
edit('val extended222: Boolean = false, val virtio223: Boolean = false) {','val extended222: Boolean = false, val virtio223: Boolean = false, val requested227: Int = 1) {')
edit('check(!virtio223 || (extended222 && game221))','check(!virtio223 || (extended222 && game221))\n              val tcg227 = GameTcg227.select(gui,virtio223,live?.requested227 ?: 1)')
edit('GameNativeSession221(this@MainActivity, if (extended222) GameLimits221.EXTENDED else GameLimits221.SHORT) {','GameNativeSession221(this@MainActivity, if (virtio223 && requested227 == 4) GameLimits221.QUAD_COMPARE else if (extended222) GameLimits221.EXTENDED else GameLimits221.SHORT) {')
edit('* (if (gui) arrayOf("-accel", "tcg,thread=single") else emptyArray<String>()),','*tcg227.accelArgs(),')
edit('"-cpu", "max", "-smp", "1", "-m", "3072",','"-cpu", "max", "-smp", tcg227.cpus, "-m", "3072",')
edit('phases.add("TCG profile: " + (if (gui) "thread=single (controlled comparison; coroutine guard retained)" else "existing console default"))','phases.add("TCG profile: " + tcg227.label)\n                      phases.add("PF227_TCG_PROFILE mode=" + tcg227.name + " vcpu=" + tcg227.cpus)\n                      if (virtio223) phases.add("PF229_COMPARISON_MIN_MS=" + (if (tcg227 == GameTcg227.QUAD) 45000 else 90000))')
edit('explicit Finish and at least 90 seconds of interactive delivery. No automatic fallback. / جلسة VirtIO تجريبية بدقة HD حتى 24 حركة وإيقاف صريح وعرض 90 ثانية على الأقل.','explicit Finish, 90 seconds minimum for 1/2 vCPU or 45 seconds for experimental 4 vCPU. No automatic fallback. / جلسة VirtIO تجريبية بدقة HD حتى 24 حركة وإيقاف صريح، 90 ثانية للنواة أو النواتين و45 ثانية للأربع نوى.')
p.write_text(s)
policy=root/"GameSessionPolicy221.kt"
t=policy.read_text()
a="SHORT(12,63,15000L), EXTENDED(24,159,90000L)"
assert t.count(a)==1
policy.write_text(t.replace(a,a+", QUAD_COMPARE(24,159,45000L)"))
(root/"GameTcg227.kt").write_text('''package com.playforge.playforge

/** Fixed, manually selected diagnostic profiles. No arbitrary QEMU arguments. */
internal enum class GameTcg227(val cpus: String, val label: String) {
    CONSOLE("1","existing console default"),
    SINGLE("1","thread=single (controlled comparison; coroutine guard retained)"),
    DUAL("2","thread=multi; 2 vCPU (experimental; coroutine guard retained)"),
    QUAD("4","thread=multi; 4 vCPU (experimental; coroutine guard retained)");

    fun accelArgs(): Array<String> = when(this) {
        CONSOLE -> emptyArray()
        SINGLE -> arrayOf("-accel","tcg,thread=single")
        DUAL -> arrayOf("-accel","tcg,thread=multi")
        QUAD -> arrayOf("-accel","tcg,thread=multi")
    }
    companion object {
        fun select(gui:Boolean, virtio:Boolean, requested:Int): GameTcg227 {
            require(!virtio || gui)
            require(requested in setOf(1,2,4))
            require(requested == 1 || (gui && virtio))
            return when(requested) {
                4 -> QUAD
                2 -> DUAL
                else -> if(gui) SINGLE else CONSOLE
            }
        }
    }
}
''')
assert s.count('optIn227?.checkedRadioButtonId ?: 1')==1
assert s.index('check(1)',s.index('val optIn227')) < s.index('optIn227?.checkedRadioButtonId ?: 1')
assert 'check(memoryOkay(5368709120L))' in s and '"-nic", "none"' in s
assert 'verifyGame223Source(it)' in s and 'env["PLAYFORGE_FIXED_SYNC_IO"] = "1"' in s
PY
git diff --check
cat > "$RUNNER_TEMP/Tcg227Test.kt" <<'KT'
package com.playforge.playforge
import com.playforge.playforge.GameSessionPolicy221.Direction
fun main() {
    for(gui in listOf(false,true)) for(virtio in listOf(false,true)) for(n in listOf(-1,0,1,2,3,4,8)) {
        val result=runCatching { GameTcg227.select(gui,virtio,n) }
        val valid=(!virtio || gui) && n in setOf(1,2,4) && (n==1 || (gui && virtio))
        check(result.isSuccess==valid)
        if(valid) {
            val p=result.getOrThrow()
            check(p.cpus==n.toString())
            check(p.accelArgs().contentEquals(if(!gui) emptyArray<String>() else arrayOf("-accel",if(n>1) "tcg,thread=multi" else "tcg,thread=single")))
        }
    }
    val limits=GameLimits221.QUAD_COMPARE
    check(limits.moves==24 && limits.lastFrame==159 && limits.minSpanMs==45000L)
    check(GameLimits221.EXTENDED.minSpanMs==90000L)
    val p=GameSessionPolicy221(limits)
    p.guestReady(1)
    for(i in 0..20) {
        val r=p.frameReply(i,i*10L,false)
        check(!r.stop)
        p.frameReplyWritten(r,i*10L)
    }
    p.press(Direction.RIGHT)
    p.guestDown(1,Direction.RIGHT)
    p.release()
    p.guestUp(1,Direction.RIGHT)
    p.guestMovementComplete(1,Direction.RIGHT)
    p.guestReady(2)
    p.stopControls()
    p.guestControlStop(2)
    for(i in 21..31) {
        val r=p.frameReply(i,45199L,true)
        check(!r.stop)
        p.frameReplyWritten(r,45199L)
    }
    val r=p.frameReply(32,45200L,true)
    check(r.stop)
    p.frameReplyWritten(r,45200L)
    p.guestStreamStop(32)
    println("PLAYFORGE_229_QUAD_TCG_POLICY_OK")
}
KT
base=android/app/src/main/kotlin/com/playforge/playforge
kotlinc -jvm-target 1.8 "$base/GameTcg227.kt" "$base/GameSessionPolicy221.kt" "$RUNNER_TEMP/Tcg227Test.kt" -include-runtime -d "$RUNNER_TEMP/tcg227.jar"
java -jar "$RUNNER_TEMP/tcg227.jar"

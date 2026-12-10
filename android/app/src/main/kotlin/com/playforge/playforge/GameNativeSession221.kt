package com.playforge.playforge

import android.app.Activity
import android.app.AlertDialog
import android.graphics.Bitmap
import android.os.SystemClock
import android.view.MotionEvent
import android.widget.Button
import android.widget.ImageView
import android.widget.LinearLayout
import android.widget.TextView
import java.io.File
import java.security.MessageDigest
import java.util.concurrent.ArrayBlockingQueue
import java.util.concurrent.CountDownLatch
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicBoolean
import java.util.concurrent.atomic.AtomicReference
import com.playforge.playforge.GameSessionPolicy221.Direction

/** One manually started, offline, bounded native diagnostic session. */
internal class GameNativeSession221(
    private val activity: Activity,
    private val foreground: () -> Boolean
) {
    private enum class Edge { DOWN, UP, STOP }
    private data class Action(val edge: Edge, val direction: Direction? = null)
    private val actions = ArrayBlockingQueue<Action>(2)
    private val markers = ArrayList<String>()
    private val aborted = AtomicBoolean(false)
    private val moving = AtomicBoolean(false)
    @Volatile private var child: Process? = null
    @Volatile private var sockets: GameLocalSockets221? = null
    @Volatile private var frameDone = false
    @Volatile private var transportDone = false
    @Volatile private var frames = 0
    @Volatile private var movements = 0
    @Volatile private var overlap = 0
    @Volatile private var reason = ""
    private val directions = mutableListOf<Direction>()
    private val demoHashes = HashSet<String>()
    private val liveHashes = HashSet<String>()
    // UI fields are used only on the main thread.
    private var dialog: AlertDialog? = null
    private var image: ImageView? = null
    private var status: TextView? = null
    private var buttons = emptyList<Button>()
    private var stopButton: Button? = null
    private var armed = false
    private var held: Direction? = null
    private var heldPointer = -1
    private var heldSince = 0L
    private var closingUi = false

    fun failureDetail(): String = reason
    fun acceptedFrames(): Int = frames
    fun movementCount(): Int = movements

    private fun active(): Boolean = !aborted.get() && foreground() && child?.isAlive == true

    @Synchronized fun acceptConsole(line: String) {
        // Ignore base64 payload lines; preserve the exact small protocol markers.
        if (line.startsWith("PF") || line.startsWith("PLAYFORGE_VM_") ||
            line.contains("Kernel panic")) {
            check(markers.size < 4096 && line.length <= 1024) { "221 marker budget exceeded" }
            markers.add(line)
        }
    }

    @Synchronized private fun snapshot(): List<String> = markers.toList()
    private fun waitUntil(ms: Long, label: String, condition: () -> Boolean) {
        val deadline = SystemClock.elapsedRealtime() + ms
        while (true) {
            check(active() && SystemClock.elapsedRealtime() < deadline) { label }
            val s = snapshot()
            check(s.none { it.startsWith("PLAYFORGE_VM_WINE_FAILED") ||
                it.startsWith("PF214_STREAM_FAILED") || it.startsWith("PF198_RELEASE_FAILED_CLOSED") ||
                it.startsWith("PF198_REJECTED") || it.contains("Kernel panic") }) { "Guest rejected session" }
            if (condition()) return
            Thread.sleep(20)
        }
    }

    private fun marker(value: String, ms: Long) {
        waitUntil(ms,"Missing marker: $value") {
            val count = snapshot().count { it == value }
            check(count <= 1)
            count == 1
        }
    }

    private fun action(ms: Long): Action {
        val end = SystemClock.elapsedRealtime()+ms
        while (active() && SystemClock.elapsedRealtime()<end) {
            actions.poll(50,TimeUnit.MILLISECONDS)?.let { return it }
        }
        error("Touch input timed out or cancelled")
    }

    // Synchronous handoff only on a worker. ACK means ImageView accepted
    // the verified bitmap, not physical display scan-out or measured FPS.
    private fun ui(block: () -> Unit) {
        val done = CountDownLatch(1)
        val failure = AtomicReference<Throwable?>()
        activity.runOnUiThread {
            try { check(active()); block() }
            catch (e: Throwable) { failure.set(e) }
            finally { done.countDown() }
        }
        check(done.await(10,TimeUnit.SECONDS) && active()) { "Native UI handoff timed out" }
        failure.get()?.let { throw IllegalStateException("Native UI failed",it) }
    }

    private fun disable() {
        armed = false
        buttons.forEach { it.isEnabled = false }
        stopButton?.isEnabled = false
    }

    private fun abortFromUi(message: String) {
        disable()
        Thread { abort(message) }.apply { isDaemon = true; start() }
    }

    private fun offer(a: Action) {
        if (!actions.offer(a)) abortFromUi("Touch queue overflow")
    }

    private fun ensurePanel() {
        if (dialog != null) return
        val root = LinearLayout(activity).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(16,8,16,8)
        }
        status = TextView(activity).apply { text = "تهيئة اللعبة HD 720p / Preparing game" }
        root.addView(status)
        image = ImageView(activity).apply {
            adjustViewBounds = true
            scaleType = ImageView.ScaleType.FIT_CENTER
            minimumHeight = 160
        }
        root.addView(image,LinearLayout.LayoutParams(-1,0,1f))
        val labels = listOf("تقدم","تراجع","يسار","يمين")
        val dirs = listOf(Direction.FORWARD,Direction.BACKWARD,Direction.LEFT,Direction.RIGHT)
        val row = LinearLayout(activity).apply { orientation = LinearLayout.HORIZONTAL }
        buttons = dirs.mapIndexed { i,d ->
            Button(activity).apply {
                text = labels[i]
                isEnabled = false
                setOnTouchListener { view,e ->
                    when(e.actionMasked) {
                        MotionEvent.ACTION_DOWN -> if (armed && held == null && isEnabled && e.pointerCount == 1) {
                            armed = false
                            held = d
                            heldPointer = e.getPointerId(0)
                            heldSince = SystemClock.elapsedRealtime()
                            view.isPressed = true
                            buttons.forEachIndexed { j,b -> if(j != i) b.isEnabled = false }
                            stopButton?.isEnabled = false
                            offer(Action(Edge.DOWN,d))
                            status?.text = "حرر الزر / Release"
                        }
                        MotionEvent.ACTION_UP -> if (held == d && e.getPointerId(e.actionIndex)==heldPointer) {
                            view.isPressed = false
                            val elapsed = SystemClock.elapsedRealtime()-heldSince
                            held = null
                            heldPointer = -1
                            disable()
                            if (elapsed > 1800L) abortFromUi("Touch hold exceeded safety limit")
                            else offer(Action(Edge.UP,d))
                        } else if (held != null) abortFromUi("Touch pointer mismatch")
                        MotionEvent.ACTION_CANCEL, MotionEvent.ACTION_POINTER_DOWN, MotionEvent.ACTION_POINTER_UP ->
                            if (held != null) abortFromUi("Touch cancelled")
                    }
                    true
                }
            }.also { row.addView(it,LinearLayout.LayoutParams(0,-2,1f)) }
        }
        root.addView(row)
        stopButton = Button(activity).apply {
            text = "إنهاء جلسة اللعب / Finish"
            isEnabled = false
            setOnClickListener {
                if (armed && held == null && movements >= 1) {
                    disable()
                    status?.text = "إيقاف التحكم والعرض / Finishing"
                    offer(Action(Edge.STOP))
                }
            }
        }
        root.addView(stopButton)
        val d = AlertDialog.Builder(activity).setTitle("PlayForge — HD 720p")
            .setView(root).setCancelable(false).setNegativeButton("إلغاء / Cancel",null).create()
        d.setCanceledOnTouchOutside(false)
        d.setOnDismissListener { if (!closingUi) abortFromUi("Native panel dismissed") }
        dialog = d
        d.show()
        d.window?.setLayout(-1,-1)
        d.getButton(AlertDialog.BUTTON_NEGATIVE).setOnClickListener { abortFromUi("User cancelled") }
    }

    private fun showFrame(frame: GameFrameWire221.Frame) {
        val rgb = frame.rgb
        val pixels = IntArray(GameFrameWire221.WIDTH*GameFrameWire221.HEIGHT)
        for(i in pixels.indices) {
            val j=i*3
            pixels[i] = -0x1000000 or ((rgb[j].toInt() and 255) shl 16) or
                ((rgb[j+1].toInt() and 255) shl 8) or (rgb[j+2].toInt() and 255)
        }
        val bitmap=Bitmap.createBitmap(pixels,1280,720,Bitmap.Config.ARGB_8888)
        ui {
            ensurePanel()
            checkNotNull(image).setImageBitmap(bitmap)
            if(frame.index<20) status?.text = "عرض تجريبي HD ${frame.index+1}/20"
        }
    }

    private fun arm(step: Int) = ui {
        check(actions.isEmpty() && held == null && step in 1..13)
        ensurePanel()
        armed = true
        buttons.forEach { it.isEnabled = step <= 12 }
        stopButton?.isEnabled = step >= 2
        status?.text = if(step==13) "بلغت حد 12 حركة — أنه الجلسة" else "اختر اتجاه الحركة $step ثم حرر الزر"
    }

    fun run(process: Process, workspace: File, firstFixedFrameAccepted: () -> Boolean,
            onInitialConfirmed: () -> Unit) {
        child = process
        var frameWorker: Thread? = null
        try {
            val link = GameLocalSockets221.connect(process,workspace,::active)
            sockets = link
            marker("PF_INPUT_185_READY",210000)
            waitUntil(20000,"First diagnostic frame not accepted",firstFixedFrameAccepted)
            // This session is created only by the native explicit Start button.
            link.sendInitialClick(true,"PF_INPUT_185_READY",5000)
            marker("PF_GUI_FRAME_BEGIN 1",15000)
            link.confirmInitialClick(snapshot())
            onInitialConfirmed()
            frameWorker=Thread {
                try {
                    for(i in 0..63) {
                        val f=link.readFrame(if(i==0 || i==20) 650000 else 45000)
                        check(f.index==i)
                        val hash=MessageDigest.getInstance("SHA-256").digest(f.rgb)
                            .joinToString("") { "%02x".format(it.toInt() and 255) }
                        if(i<20) check(demoHashes.add(hash)) else liveHashes.add(hash)
                        showFrame(f)
                        link.acknowledgeDisplayed(f)
                        frames=i+1
                        if(i>=20 && moving.get()) overlap++
                        if(link.streamStopSent) {
                            marker("PF219_EXPLICIT_STREAM_STOP index=$i",45000)
                            link.guestStreamStop(i)
                            check(link.protocolComplete && demoHashes.size==20 && liveHashes.size>=2 && overlap>0)
                            frameDone=true
                            break
                        }
                    }
                    check(frameDone)
                } catch(e: Exception) { abort("Frames: "+(e.message?:e.javaClass.simpleName)) }
            }.apply { isDaemon=true; start() }
            for(step in 1..13) {
                marker("PF198_READY $step",if(step==1) 650000 else 45000)
                link.readReady(step,"PF198_READY $step",5000)
                waitUntil(if(step==1) 20000 else 4000,"Preview or next control not ready") {
                    if(step==13) link.canStopControls else link.canMove
                }
                arm(step)
                val a=action(if(step==1) 18000 else 7000)
                if(a.edge==Edge.STOP) {
                    check(step>=2 && link.canStopControls)
                    link.stopControls()
                    marker("PF220_CONTROL_STOP step=$step",10000)
                    link.guestControlStop(step)
                    link.requestStreamStop()
                    break
                }
                check(step<=12 && a.edge==Edge.DOWN)
                val direction=checkNotNull(a.direction)
                link.press(direction)
                marker("PF198_ACCEPTED $step ${direction.name}",5000)
                link.guestAccepted(step,direction)
                marker("PF198_DOWN $step ${direction.name}",5000)
                link.guestDown(step,direction)
                moving.set(true)
                val down=SystemClock.elapsedRealtime()
                val release=action(2200)
                check(release.edge==Edge.UP && release.direction==direction)
                while(SystemClock.elapsedRealtime()-down<900L) {
                    check(active())
                    Thread.sleep(10)
                }
                link.release()
                marker("PF198_UP $step ${direction.name}",5000)
                link.guestUp(step,direction)
                marker("PF198_KEY_SENT $step ${direction.name}",5000)
                link.guestMovementComplete(step,direction)
                moving.set(false)
                directions.add(direction)
                movements=step
            }
            waitUntil(200000,"Explicit HD stop not confirmed") { frameDone }
            frameWorker.join(3000)
            check(!frameWorker.isAlive && link.protocolComplete && movements in 1..12)
            transportDone=true
            link.close()
        } catch(e: Exception) {
            abort(e.message?:e.javaClass.simpleName)
        } finally {
            if(!transportDone) abort("Session incomplete")
            frameWorker?.join(3000)
            activity.runOnUiThread {
                closingUi=true
                disable()
                dialog?.dismiss()
                dialog=null
                image=null
            }
        }
    }

    fun abort(message: String) {
        if(!aborted.compareAndSet(false,true)) return
        reason=message.take(240)
        try { sockets?.abort() } finally { child?.let { if(it.isAlive) it.destroyForcibly() } }
    }

    // The outer launcher's existing disk, firmware, regression and clean-exit
    // checks remain mandatory. This verifies transport/guest markers only;
    // it does not claim independent recorded-tic analysis or free gameplay.
    fun verifyReport(exit: Int, complete: Boolean, report: String): Boolean {
        if(!transportDone || aborted.get() || exit!=0 || !complete || frames !in 32..64 ||
            movements !in 1..12 || directions.size!=movements || overlap<=0) return false
        val lines=report.lines()
        val expected=mutableListOf<String>()
        for(i in 0..19) {
            expected.add("PF189_GAME_CAPTURE index=$i")
            expected.add("PF207_BINARY_ACK_ALIVE index=$i")
        }
        expected.add("PF198_READY 1")
        expected.add("PF216_PREVIEW_STARTED")
        directions.forEachIndexed { i,d ->
            val step=i+1
            if(step>1) expected.add("PF198_READY $step")
            expected.addAll(listOf("PF198_ACCEPTED $step ${d.name}","PF198_DOWN $step ${d.name}",
                "PF198_UP $step ${d.name}","PF198_KEY_SENT $step ${d.name}"))
        }
        expected.addAll(listOf("PF198_READY ${movements+1}","PF220_CONTROL_STOP step=${movements+1}",
            "PF219_EXPLICIT_STREAM_STOP index=${frames-1}","PF214_INTERACTIVE_STREAM_COMPLETE",
            "PF191_RECORD_QUIT_KEY_SENT","PF191_RECORDER_EXIT rc=0","PF191_RECORD_FILE_READY",
            "PLAYFORGE_VM_WINE_FIXED_TESTS_OK"))
        return expected.all { e -> lines.count { it==e }==1 } &&
            expected.map { lines.indexOf(it) }.zipWithNext().all { (a,b) -> a<b } &&
            lines.none { it.startsWith("PF198_RELEASE_FAILED_CLOSED") || it.startsWith("PF214_STREAM_FAILED") ||
                it.startsWith("PF198_REJECTED") || it.startsWith("PLAYFORGE_VM_WINE_FAILED") }
    }
}

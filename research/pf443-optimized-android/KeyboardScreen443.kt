package com.playforge.playforge

import android.app.Activity
import android.app.Dialog
import android.graphics.Bitmap
import android.graphics.Color
import android.graphics.Paint
import android.graphics.RectF
import android.net.LocalServerSocket
import android.net.LocalSocket
import android.net.LocalSocketAddress
import android.os.Looper
import android.os.Process
import android.os.SystemClock
import android.system.ErrnoException
import android.system.Os
import android.system.OsConstants
import android.system.StructPollfd
import android.view.MotionEvent
import android.view.SurfaceHolder
import android.view.SurfaceView
import android.view.ViewConfiguration
import android.widget.Button
import android.widget.LinearLayout
import android.widget.TextView
import android.widget.EditText
import android.text.InputType
import android.text.InputFilter
import android.view.inputmethod.EditorInfo
import android.view.inputmethod.InputMethodManager
import android.content.Context
import android.view.View
import android.view.WindowManager
import java.io.Closeable
import java.io.File
import java.io.IOException
import java.io.InputStream
import java.io.OutputStream
import java.util.concurrent.CountDownLatch
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicBoolean
import java.util.concurrent.atomic.AtomicLong
import java.util.concurrent.atomic.AtomicReference

/** Explicit offline live-screen route. Only one authenticated selected-QEMU
 * socket and frame worker. The Surface receives actual full-resolution verified
 * guest pixels, not screenshot files or a claimed game / scan-out FPS. */
internal class KeyboardScreen443 private constructor(
    private val activity:Activity, private val socketFile:File,
    private val binding:LocalSocket, private val server:LocalServerSocket,
    private val stopSession:(LiveStopCause421)->Unit
):Closeable {
    private data class Tap(val seq:Long,val x:Int,val y:Int,val time:Long)
    private data class Size(val w:Int,val h:Int)
    // Each published object describes one valid Surface/geometry epoch.
    // Even identical dimensions on a newly created Surface need a full replay.
    private data class SurfaceEpoch424(val holder:SurfaceHolder,val geometry:Size)
    private val closed=AtomicBoolean(false)
    private val served=AtomicBoolean(false)
    private val peerOk=AtomicBoolean(false)
    private val clean=AtomicBoolean(false)
    private val stopSent=AtomicBoolean(false)
    private val verified=AtomicLong(0)
    private val submitted=AtomicLong(0)
    private val taps=AtomicLong(0)
    private val displayed=AtomicLong(0)
    private val stage=AtomicReference("BOUND")
    private val pendingTap=AtomicReference<Tap?>(null)
    private val surface=AtomicReference<SurfaceHolder?>(null)
    private val size=AtomicReference<Size?>(null)
    private val epoch424=LiveEpoch424<SurfaceEpoch424>()
    private val readVerifyNs424=AtomicLong(0)
    private val timedReads424=AtomicLong(0)
    private val convertBitmapNs424=AtomicLong(0)
    private val convertedPixels424=AtomicLong(0)
    private val bitmapRegions424=AtomicLong(0)
    private val fullUpdates424=AtomicLong(0)
    private val fallbackFull424=AtomicLong(0)
    private val dirtyUpdates424=AtomicLong(0)
    private val staticSkipped424=AtomicLong(0)
    private val canvasNs424=AtomicLong(0)
    private val ackNs424=AtomicLong(0)
    private val ackCount424=AtomicLong(0)
    private val modes435=AdaptiveScreenEvidence435.AckCounts()
    private val keyboard436=KeyboardQueue439()
    private val keyCounts436=KeyboardEvidence439.Counts()
    private val changedTiles443=AtomicLong(0)
    private val keyboardOpen436=AtomicBoolean(false)
    private val ready=CountDownLatch(1)
    private val uiFailure=AtomicBoolean(false)
    private val closingUi=AtomicBoolean(false)
    private val serial=LiveScreenExit416()
    @Volatile private var peer:LocalSocket?=null
    // These UI references are touched only on the main thread.
    private var dialog:Dialog?=null
    private var status:TextView?=null
    private var stopButton:Button?=null
    private var keyboardPanel436:LinearLayout?=null
    private var keyboardEntry436:EditText?=null
    private var keyboardHint436:TextView?=null
    private var lastStatus=0L
    // Main thread only; no Android wake lock or extra permission.
    private val awake422=LiveAwake422<SurfaceHolder>{holder,keep->holder.setKeepScreenOn(keep)}

    fun qemuArgs():List<String>{
        check(!closed.get())
        return listOf("-chardev","socket,id=pf416screen,path="+socketFile.absolutePath+",server=off",
            "-device","virtserialport,bus=pf355files.0,chardev=pf416screen,name=playforge.screen416")
    }
    fun observe(bytes:ByteArray,n:Int){serial.observe(bytes,n)}
    private fun clearKeyboard436(){
        keyboardOpen436.set(false);keyboard436.clear()
        activity.runOnUiThread{
            keyboardEntry436?.let{entry->
                entry.text.clear()
                runCatching{(activity.getSystemService(Context.INPUT_METHOD_SERVICE) as InputMethodManager).hideSoftInputFromWindow(entry.windowToken,0)}
                entry.clearFocus()
            }
            keyboardPanel436?.visibility=View.GONE
        }
    }
    private fun submitKeyboard436(text:String?,special:Int?){
        val epoch=epoch424.current()
        if(!keyboardOpen436.get()||closed.get()||closingUi.get()||stopSent.get()||displayed.get()<=0||epoch==null){
            keyboardHint436?.text="Wait for a live screen / انتظر الشاشة";return
        }
        val now=SystemClock.elapsedRealtime()
        val accepted=if(special!=null)keyboard436.offerSpecial(special,now,epoch) else text!=null&&keyboard436.offerText(text,now,epoch)
        if(accepted){keyboardEntry436?.text?.clear();keyboardHint436?.text="Queued • one key per verified frame / تم الإرسال"}
        else keyboardHint436?.text="ASCII only, max 32; wait for previous keys / أحرف إنجليزية فقط"
    }
    private fun submitEscape439(){
        val epoch=epoch424.current()
        if(closed.get()||closingUi.get()||stopSent.get()||displayed.get()<=0||epoch==null)return
        val accepted=keyboard436.offerSpecial(27,SystemClock.elapsedRealtime(),epoch)
        status?.text=if(accepted)"Esc queued / تم طلب الرجوع" else "Wait for previous keys / انتظر الأزرار السابقة"
    }
    private fun stopFromUi(){
        pendingTap.set(null)
        stopButton?.isEnabled=false
        status?.text="Stopping the offline session / إيقاف الجلسة"
        stopSession(LiveStopCause421.USER_LIVE_BUTTON);clearKeyboard436()
    }
    private fun show(guard:()->Unit){
        activity.runOnUiThread {
            try {
                check(!closed.get()&&!activity.isFinishing&&!activity.isDestroyed)
                val root=LinearLayout(activity).apply {
                    orientation=LinearLayout.VERTICAL;setBackgroundColor(Color.BLACK)
                }
                status=TextView(activity).apply {
                    setTextColor(Color.WHITE);text="Optimized PFA4 720p + Esc • waiting for guest / بانتظار الشاشة"
                    setPadding(12,8,12,8)
                };root.addView(status)
                val keyboardToggle=Button(activity).apply{
                    text="Keyboard / لوحة المفاتيح"
                    setOnClickListener{
                        if(keyboardOpen436.get())clearKeyboard436()
                        else if(displayed.get()>0&&!closed.get()&&!closingUi.get()&&!stopSent.get()){
                            keyboardOpen436.set(true);keyboardPanel436?.visibility=View.VISIBLE
                            keyboardEntry436?.let{entry->entry.requestFocus();entry.post{
                                if(keyboardOpen436.get()&&!closed.get())
                                    (activity.getSystemService(Context.INPUT_METHOD_SERVICE) as InputMethodManager).showSoftInput(entry,InputMethodManager.SHOW_IMPLICIT)
                            }}
                        }
                    }
                };root.addView(keyboardToggle)
                root.addView(Button(activity).apply{
                    text="Back / Esc • رجوع داخل اللعبة"
                    setOnClickListener{submitEscape439()}
                })
                val panel=LinearLayout(activity).apply{orientation=LinearLayout.VERTICAL;visibility=View.GONE}
                keyboardPanel436=panel
                keyboardHint436=TextView(activity).apply{setTextColor(Color.WHITE);text="ASCII 32–126 only. Do not enter passwords. / أحرف إنجليزية فقط، لا تدخل كلمات مرور"}
                panel.addView(keyboardHint436)
                keyboardEntry436=EditText(activity).apply{
                    isSingleLine=true;setTextColor(Color.WHITE);setHintTextColor(Color.LTGRAY);hint="Type then Send / اكتب ثم إرسال"
                    inputType=InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS
                    imeOptions=EditorInfo.IME_FLAG_NO_PERSONALIZED_LEARNING or EditorInfo.IME_FLAG_NO_EXTRACT_UI or EditorInfo.IME_ACTION_NONE
                    filters=arrayOf(InputFilter.LengthFilter(KeyboardQueue439.MAX))
                    isSaveEnabled=false;importantForAutofill=View.IMPORTANT_FOR_AUTOFILL_NO_EXCLUDE_DESCENDANTS
                    setOnEditorActionListener{_,_,_->true}
                };panel.addView(keyboardEntry436)
                val buttons=LinearLayout(activity).apply{orientation=LinearLayout.HORIZONTAL}
                for((label,special) in listOf("Send / إرسال" to null,"Backspace / حذف" to 8,"Enter / إدخال" to 13)){
                    buttons.addView(Button(activity).apply{
                        text=label;setOnClickListener{
                            submitKeyboard436(if(special==null)keyboardEntry436?.text?.toString() else null,special)
                        }
                    },LinearLayout.LayoutParams(0,-2,1f))
                }
                panel.addView(buttons);root.addView(panel)
                val view=SurfaceView(activity)
                view.holder.addCallback(object:SurfaceHolder.Callback {
                    override fun surfaceCreated(holder:SurfaceHolder){epoch424.clear();keyboard436.clear();surface.set(holder)}
                    override fun surfaceChanged(holder:SurfaceHolder,format:Int,w:Int,h:Int){
                        epoch424.clear();keyboard436.clear()
                        val valid=holder.surface.isValid&&w>0&&h>0
                        // SurfaceHolder's flag applies only while its Surface is displayed.
                        awake422.update(holder,valid&&!closed.get()&&!closingUi.get()&&!activity.isFinishing&&!activity.isDestroyed)
                        if(valid){
                            val geometry=Size(w,h);surface.set(holder);size.set(geometry)
                            epoch424.publish(SurfaceEpoch424(holder,geometry));ready.countDown()
                        }
                    }
                    override fun surfaceDestroyed(holder:SurfaceHolder){
                        epoch424.clear()
                        runCatching{awake422.destroyed(holder)}
                        surface.compareAndSet(holder,null);size.set(null);pendingTap.set(null);clearKeyboard436()
                        if(!closingUi.get()&&!closed.get())stopSession(LiveStopCause421.SURFACE_LOST)
                    }
                })
                var pointer=-1
                var downX=0f;var downY=0f
                val slop=ViewConfiguration.get(activity).scaledTouchSlop
                view.setOnTouchListener { v,e ->
                    when(e.actionMasked){
                        MotionEvent.ACTION_DOWN -> {
                            pointer=if(e.pointerCount==1&&displayed.get()>0&&!closed.get()&&!stopSent.get())e.getPointerId(0) else -1
                            downX=e.x;downY=e.y
                        }
                        MotionEvent.ACTION_MOVE -> if(pointer>=0&&(kotlin.math.abs(e.x-downX)>slop||kotlin.math.abs(e.y-downY)>slop))pointer=-1
                        MotionEvent.ACTION_UP -> {
                            if(pointer>=0&&e.getPointerId(e.actionIndex)==pointer&&
                                kotlin.math.abs(e.x-downX)<=slop&&kotlin.math.abs(e.y-downY)<=slop&&
                                !closed.get()&&!stopSent.get()){
                                val frame=displayed.get()
                                val mapped=LiveFrame414.mapTap(e.x.toDouble(),e.y.toDouble(),v.width,v.height)
                                val geometry=size.get()
                                if(frame>0&&mapped!=null&&geometry!=null&&v.width==geometry.w&&v.height==geometry.h){
                                    pendingTap.compareAndSet(null,Tap(frame,mapped[0],mapped[1],SystemClock.elapsedRealtime()))
                                }
                            };pointer=-1
                        }
                        MotionEvent.ACTION_CANCEL,MotionEvent.ACTION_POINTER_DOWN,MotionEvent.ACTION_POINTER_UP -> pointer=-1
                    };true
                }
                root.addView(view,LinearLayout.LayoutParams(-1,0,1f))
                stopButton=Button(activity).apply {
                    text="Stop session / إيقاف الجلسة";setOnClickListener{stopFromUi()}
                };root.addView(stopButton)
                val d=Dialog(activity,android.R.style.Theme_Material_NoActionBar_Fullscreen)
                d.setCancelable(false);d.setCanceledOnTouchOutside(false)
                d.setContentView(root);d.setOnDismissListener{
                    epoch424.clear();clearKeyboard436()
                    runCatching{awake422.clear()}
                    if(!closingUi.get()&&!closed.get())stopSession(LiveStopCause421.DIALOG_DISMISSED)
                }
                dialog=d;d.show();d.window?.setSoftInputMode(WindowManager.LayoutParams.SOFT_INPUT_ADJUST_NOTHING);d.window?.setLayout(-1,-1)
            }catch(_:Exception){uiFailure.set(true);ready.countDown()}
        }
        val end=SystemClock.elapsedRealtime()+15000L
        while(!ready.await(100,TimeUnit.MILLISECONDS)){
            guard();check(SystemClock.elapsedRealtime()<end){"Live screen surface unavailable"}
        }
        guard();check(!uiFailure.get()&&surface.get()?.surface?.isValid==true&&size.get()!=null){"Live screen surface unavailable"}
    }
    private fun updateStatus(){
        val now=SystemClock.elapsedRealtime()
        if(now-lastStatus<1500)return
        lastStatus=now
        val n=submitted.get()
        activity.runOnUiThread{
            if(!closed.get()&&!closingUi.get()&&!stopSent.get())
                status?.text="Optimized PFA4 720p + Esc • displayed updates: "+n+" / عرض مباشر"
        }
    }
    private fun requireEpoch424(epoch:SurfaceEpoch424){
        epoch424.requireCurrent(epoch){
            surface.get()===epoch.holder&&size.get()==epoch.geometry&&epoch.holder.surface.isValid
        }
    }
    private fun paint(frame:LiveDeltaEscape439.Frame,bitmap:Bitmap,pixels:IntArray,
                      previousBitmap:Long,reset:Boolean,epoch:SurfaceEpoch424){
        requireEpoch424(epoch)
        val s=epoch.holder;val geometry=epoch.geometry
        val convertStart=SystemClock.elapsedRealtimeNanos()
        val update=frame.updateArgb(pixels,previousBitmap,reset)
        check(update.regionCount()>0)
        for(i in 0 until update.regionCount()){
            val region=update.region(i)
            bitmap.setPixels(pixels,region.y*LiveDeltaEscape439.WIDTH+region.x,LiveDeltaEscape439.WIDTH,
                region.x,region.y,region.width,region.height)
        }
        convertBitmapNs424.addAndGet(SystemClock.elapsedRealtimeNanos()-convertStart)
        convertedPixels424.addAndGet(update.convertedPixels.toLong())
        bitmapRegions424.addAndGet(update.regionCount().toLong())
        if(update.full)fullUpdates424.incrementAndGet() else dirtyUpdates424.incrementAndGet()
        if(update.fallbackFull)fallbackFull424.incrementAndGet()
        requireEpoch424(epoch)
        val canvasStart=SystemClock.elapsedRealtimeNanos()
        val canvas=s.lockHardwareCanvas()
        try{
            check(canvas.width==geometry.w&&canvas.height==geometry.h){"Live screen geometry changed"}
            canvas.drawColor(Color.BLACK)
            val scale=minOf(canvas.width.toFloat()/LiveDeltaEscape439.WIDTH,canvas.height.toFloat()/LiveDeltaEscape439.HEIGHT)
            val w=LiveDeltaEscape439.WIDTH*scale;val h=LiveDeltaEscape439.HEIGHT*scale
            val left=(canvas.width-w)/2f;val top=(canvas.height-h)/2f
            canvas.drawBitmap(bitmap,null,RectF(left,top,left+w,top+h),Paint(Paint.FILTER_BITMAP_FLAG))
        }finally{s.unlockCanvasAndPost(canvas)}
        requireEpoch424(epoch)
        canvasNs424.addAndGet(SystemClock.elapsedRealtimeNanos()-canvasStart)
    }
    private fun poll(fd:java.io.FileDescriptor,event:Int,deadline:Long,guard:()->Unit){
        val p=StructPollfd().apply{this.fd=fd;events=event.toShort()}
        while(true){
            guard();check(SystemClock.elapsedRealtime()<deadline){"Live screen I/O deadline"}
            p.revents=0
            val n=try{Os.poll(arrayOf(p),250)}catch(e:ErrnoException){
                if(e.errno==OsConstants.EINTR)0 else throw IOException("Live screen poll failed",e)
            }
            if(n==0)continue
            val flags=p.revents.toInt() and 0xffff
            check(flags and (OsConstants.POLLNVAL or OsConstants.POLLERR)==0){"Live screen socket error"}
            if(flags and (event or OsConstants.POLLHUP)!=0)return
            error("Unexpected live screen poll result")
        }
    }
    /** Initial wait may span boot. Once any frame byte arrives, partial header
     * and payload must finish under one independent bounded deadline. */
    private inner class FrameInput(private val fd:java.io.FileDescriptor,initialDeadline:Long,
                                   private val guard:()->Unit):InputStream(){
        private var deadline=initialDeadline
        private var started=false
        override fun read():Int{val one=ByteArray(1);return if(read(one,0,1)<0)-1 else one[0].toInt() and 255}
        override fun read(b:ByteArray,off:Int,len:Int):Int{
            if(len==0)return 0
            while(true){
                poll(fd,OsConstants.POLLIN,deadline,guard)
                try{
                    val n=Os.read(fd,b,off,len)
                    if(n==0)return -1
                    if(!started){started=true;deadline=minOf(deadline,SystemClock.elapsedRealtime()+15000L)}
                    return n
                }catch(e:ErrnoException){
                    if(e.errno!=OsConstants.EAGAIN&&e.errno!=OsConstants.EINTR)throw IOException("Live screen read failed",e)
                }
            }
        }
    }
    private fun responseOutput(fd:java.io.FileDescriptor,deadline:Long,guard:()->Unit):OutputStream=
        object:OutputStream(){
            override fun write(b:Int){write(byteArrayOf(b.toByte()),0,1)}
            override fun write(b:ByteArray,off:Int,len:Int){
                check(off>=0&&len in 1..LiveDeltaEscape439.CONTROL&&off<=b.size-len)
                var done=0
                while(done<len){
                    poll(fd,OsConstants.POLLOUT,deadline,guard)
                    try{
                        val n=Os.write(fd,b,off+done,len-done)
                        check(n in 1..(len-done));done+=n
                    }catch(e:ErrnoException){
                        if(e.errno!=OsConstants.EAGAIN&&e.errno!=OsConstants.EINTR)throw IOException("Live screen write failed",e)
                    }
                }
            }
        }

    fun serve(pid:Int,bootDeadline:Long,checkSession:()->Unit){
        check(pid>0&&served.compareAndSet(false,true))
        val guard:()->Unit={check(!closed.get());checkSession();check(SystemClock.elapsedRealtime()<bootDeadline)}
        var bitmap:Bitmap?=null
        try{
            stage.set("WAIT_PEER")
            poll(checkNotNull(binding.fileDescriptor),OsConstants.POLLIN,minOf(bootDeadline,SystemClock.elapsedRealtime()+30000L),guard)
            val p=server.accept();peer=p
            p.use {
                val cred=p.peerCredentials
                check(cred.uid==Process.myUid()&&cred.pid==pid){"Unexpected live screen peer"}
                peerOk.set(true)
                val fd=checkNotNull(p.fileDescriptor)
                val flags=Os.fcntlInt(fd,OsConstants.F_GETFL,0)
                Os.fcntlInt(fd,OsConstants.F_SETFL,flags or OsConstants.O_NONBLOCK)
                val parser=LiveDeltaEscape439()
                bitmap=Bitmap.createBitmap(LiveDeltaEscape439.WIDTH,LiveDeltaEscape439.HEIGHT,Bitmap.Config.ARGB_8888)
                val pixels=IntArray(LiveDeltaEscape439.WIDTH*LiveDeltaEscape439.HEIGHT)
                var bitmapSeq424=0L
                var presentedEpoch424:SurfaceEpoch424?=null
                stage.set("WAIT_FIRST")
                while(true){
                    guard()
                    val first=verified.get()==0L
                    val readStart424=SystemClock.elapsedRealtimeNanos()
                    val frame=parser.read(FrameInput(fd,minOf(bootDeadline,SystemClock.elapsedRealtime()+(if(first)900000L else 15000L)),guard))
                    if(!first){
                        readVerifyNs424.addAndGet(SystemClock.elapsedRealtimeNanos()-readStart424)
                        timedReads424.incrementAndGet()
                    }
                    guard()
                    val previous=displayed.get()
                    val epoch=checkNotNull(epoch424.current()){"Live surface epoch unavailable"}
                    val reset=epoch424.needsFull(first,presentedEpoch424,epoch,bitmapSeq424,previous)
                    if(reset||frame.kind==LiveDeltaEscape439.KEY||frame.changedTiles>0){
                        paint(frame,checkNotNull(bitmap),pixels,bitmapSeq424,reset,epoch)
                        submitted.incrementAndGet();presentedEpoch424=epoch
                    }else{
                        requireEpoch424(epoch)
                        check(previous>0&&presentedEpoch424===epoch){"Previous live surface unavailable"}
                        staticSkipped424.incrementAndGet()
                    }
                    // Static verified RGB equals the prior buffer; only its
                    // logical sequence advances. Dirty/key copies were posted.
                    bitmapSeq424=frame.sequence
                    verified.incrementAndGet();displayed.set(frame.sequence)
                    stage.set("LIVE");updateStatus()
                    val tap=pendingTap.getAndSet(null)
                    val exiting=serial.exitCode()!=null
                    val validTap=!exiting&&tap!=null&&tap.seq in previous..frame.sequence&&tap.seq>0&&SystemClock.elapsedRealtime()-tap.time<=2000
                    if(exiting){keyboardOpen436.set(false);keyboard436.clear()}
                    // STOP > valid TAP > one explicitly queued KEY > ACK.
                    val key=if(!exiting&&!validTap)keyboard436.take(SystemClock.elapsedRealtime(),epoch) else -1
                    val op=if(exiting)LiveDeltaEscape439.STOP else if(validTap)LiveDeltaEscape439.TAP else if(key>=0)LiveDeltaEscape439.KEY_INPUT else LiveDeltaEscape439.ACK
                    val ackGuard424:()->Unit={guard();requireEpoch424(epoch)}
                    ackGuard424()
                    val ackStart424=SystemClock.elapsedRealtimeNanos()
                    parser.respond(responseOutput(fd,minOf(bootDeadline,SystemClock.elapsedRealtime()+5000L),ackGuard424),frame,op,
                        if(validTap)checkNotNull(tap).x else if(key>=0)key else 0,if(validTap)checkNotNull(tap).y else 0)
                    ackNs424.addAndGet(SystemClock.elapsedRealtimeNanos()-ackStart424);ackCount424.incrementAndGet()
                    modes435.accept(frame.kind,frame.changedTiles,frame.wirePayload)
                    if(frame.kind!=LiveDeltaEscape439.KEY)changedTiles443.addAndGet(frame.changedTiles.toLong())
                    if(validTap)taps.incrementAndGet()
                    if(key>=0)keyCounts436.accept(key)
                    if(exiting){
                        stopSent.set(true);stage.set("WAIT_EOF")
                        // VirtIO endpoint may stay open until the guest's normal
                        // Wine/FUSE/QEMU cleanup. No post-STOP bytes allowed.
                        val eof=FrameInput(fd,minOf(bootDeadline,SystemClock.elapsedRealtime()+120000L),guard)
                        check(eof.read()==-1){"Unexpected live screen bytes after STOP"}
                        clean.set(true);stage.set("CLEAN_EOF");break
                    }
                }
            }
        }catch(e:Exception){stage.set("FAILED_"+stage.get());throw e}
        finally{bitmap?.recycle();peer=null;finishUi()}
    }
    fun requireClean(raw:String){
        check(peerOk.get()&&clean.get()&&stopSent.get()&&verified.get()>0&&submitted.get()>0){"Live screen transport incomplete"}
        serial.verify(raw,verified.get(),taps.get())
        AdaptiveScreenEvidence435.verify(raw,verified.get(),modes435.snapshot())
        KeyboardEvidence439.verify(raw,verified.get(),taps.get(),keyCounts436.snapshot())
        RawEvidence443.verify(raw,verified.get(),modes435.snapshot(),changedTiles443.get())
    }
    fun summary():String="PF443_ANDROID_OPTIMIZED_KEYBOARD_LIVE_SCREEN stage="+stage.get()+" peer="+peerOk.get()+
        " verified_frames="+verified.get()+" surface_updates="+submitted.get()+" requested_taps="+taps.get()+
        " stop="+stopSent.get()+" eof="+clean.get()+" no_game_fps_claim=1"+
        "\n"+modes435.snapshot().report()+"\n"+keyCounts436.snapshot().report()+"\nPF424_ANDROID_LIVE_COSTS timed_reads="+timedReads424.get()+
        " read_verify_wait_us="+readVerifyNs424.get()/1000L+" convert_bitmap_us="+convertBitmapNs424.get()/1000L+
        " converted_pixels="+convertedPixels424.get()+" bitmap_regions="+bitmapRegions424.get()+
        " full_updates="+fullUpdates424.get()+" fallback_full="+fallbackFull424.get()+" dirty_updates="+dirtyUpdates424.get()+" static_skipped="+staticSkipped424.get()+
        " canvas_us="+canvasNs424.get()/1000L+" ack_us="+ackNs424.get()/1000L+" ack_count="+ackCount424.get()+
        " boot_first_read_excluded=1 no_game_fps_claim=1"
    private fun finishUi(){
        if(!closingUi.compareAndSet(false,true))return
        clearKeyboard436()
        activity.runOnUiThread{
            epoch424.clear()
            runCatching{awake422.clear()}
            runCatching{surface.get()?.setKeepScreenOn(false)}
            dialog?.dismiss();dialog=null;status=null;stopButton=null;keyboardPanel436=null;keyboardEntry436=null;keyboardHint436=null
        }
    }
    override fun close(){
        if(!closed.compareAndSet(false,true))return
        epoch424.clear()
        pendingTap.set(null);clearKeyboard436();runCatching{peer?.close()};runCatching{server.close()};runCatching{binding.close()};finishUi()
    }
    companion object{
        fun prepare(activity:Activity,work:File,stop:(LiveStopCause421)->Unit,guard:()->Unit):KeyboardScreen443{
            check(Looper.myLooper()!=Looper.getMainLooper());guard()
            check(work.isDirectory&&work.canonicalFile==work.absoluteFile)
            val path=File(work,"s436.sock")
            check(path.canonicalFile==path.absoluteFile&&!path.exists())
            require(path.absolutePath.toByteArray(Charsets.UTF_8).size<=100&&',' !in path.absolutePath)
            var b:LocalSocket?=null;var listener:LocalServerSocket?=null;var session:KeyboardScreen443?=null
            try{
                val bind=LocalSocket(LocalSocket.SOCKET_STREAM);b=bind
                bind.bind(LocalSocketAddress(path.absolutePath,LocalSocketAddress.Namespace.FILESYSTEM))
                Os.chmod(path.absolutePath,384)
                val stat=Os.lstat(path.absolutePath)
                check(OsConstants.S_ISSOCK(stat.st_mode)&&stat.st_uid==Process.myUid()&&(stat.st_mode and 511)==384)
                val listen=LocalServerSocket(bind.fileDescriptor);listener=listen
                val live=KeyboardScreen443(activity,path,bind,listen,stop);session=live
                live.show(guard);return live
            }catch(e:Exception){runCatching{session?.close()};runCatching{listener?.close()};runCatching{b?.close()};throw e}
        }
        fun displayArgs(base:List<String>):List<String>{
            check(base.count{it=="virtio-vga-gl"}==1)
            return base.map{if(it=="virtio-vga-gl")"virtio-vga-gl,xres=1280,yres=720" else it}
        }
    }
}

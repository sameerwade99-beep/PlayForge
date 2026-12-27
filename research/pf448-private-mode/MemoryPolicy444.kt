package com.playforge.playforge

import android.app.Activity
import android.app.ActivityManager
import android.os.PowerManager
import android.os.SystemClock
import android.system.Os
import android.system.ErrnoException
import android.system.StructStat
import java.io.IOException
import android.system.OsConstants
import java.io.ByteArrayOutputStream
import java.io.File
import java.nio.file.Files
import java.security.MessageDigest
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicBoolean

/** Fixed data only. Does not run Wine or any mapped bytes, or change security policy. */
internal object MemoryPolicy444 {
    private const val NAME = "synthetic-memory-policy.bin"
    private val cases = listOf("FILE_CLEAN_R_TO_RX","FILE_DIRTY_RW_TO_RX","ANON_DIRTY_RW_TO_RX")
    private fun sha(file:File):String = file.inputStream().use { input ->
        val md=MessageDigest.getInstance("SHA-256")
        val bytes=ByteArray(8192)
        var total=0L
        while(true){val r=input.read(bytes);if(r<0)break;total+=r;check(total<=1048576L);md.update(bytes,0,r)}
        check(total==file.length())
        md.digest().joinToString(""){"%02x".format(it.toInt() and 255)}
    }
    internal fun validate(report:String,uid:Int):Boolean {
        val lines=report.lineSequence().filter{it.isNotEmpty()}.toList()
        if(lines.size!=18||lines.any{it.length>240})return false
        val head=Regex("PF444_POLICY_RESEARCH_ONLY_NO_WINE_NO_MAPPED_BYTE_EXECUTION page=([0-9]+) bytes=([0-9]+) uid=([0-9]+)").matchEntire(lines[0])?:return false
        val page=head.groupValues[1].toLongOrNull()?:return false
        val size=head.groupValues[2].toLongOrNull()?:return false
        if(page !in 4096L..65536L||(page and (page-1L))!=0L||size!=((0x72000L+page-1L) and (page-1L).inv())||head.groupValues[3].toIntOrNull()!=uid)return false
        if(!Regex("PF444_CONTEXT status=(unavailable|observed value=[a-zA-Z0-9_:,.-]{1,159})").matches(lines[1]))return false
        if(!Regex("PF444_FILE_METADATA (dev_major=[0-9a-f]+ dev_minor=[0-9a-f]+ inode=[0-9]+ mode=0600 noexec=[01]|status=unavailable errno=[0-9]+)").matches(lines[2]))return false
        for((i,c) in cases.withIndex()){
            val p=3+4*i
            val before=if(i==0)"r--p" else "rw-p"
            val row=Regex("PF444_CASE name=${c} mmap_rc=0 mmap_errno=0 mprotect_rc=(0|-1) mprotect_errno=([0-9]+) bytes_never_executed=1").matchEntire(lines[p+1])?:return false
            val permitted=row.groupValues[1]=="0";val errno=row.groupValues[2].toIntOrNull()?:return false
            if(permitted!=(errno==0))return false
            fun map(phase:String,perm:String,value:String):Boolean =
                Regex("PF444_MAP case=${c} phase=${phase} status=(observed permissions=${Regex.escape(perm)} may_exec=[01]|unavailable|incomplete_or_ambiguous)").matches(value)
            if(!map("before",before,lines[p])||!map("after",if(permitted)"r-xp" else before,lines[p+2]))return false
            if(lines[p+3]!="PF444_UNMAP case=${c} rc=0 errno=0")return false
        }
        return lines.takeLast(3)==listOf("PF444_SYNTHETIC_FILE_BYTES_UNCHANGED","PF444_SYNTHETIC_FILE_REMOVED","PF444_POLICY_CLASSIFICATION_COMPLETE_NOT_GAME_OR_SELINUX_ATTRIBUTION")
    }
    internal enum class Stage { TARGET, RESOURCES, NATIVE_PATH, PIN_READ, PIN_VERIFY, CACHE_SPACE, TEMP_CREATE, TEMP_PATH, TEMP_MODE, TEMP_OPEN, TEMP_NORMALIZE, TEMP_VERIFY, PROCESS_BUILD, PROCESS_START, STDIN_CLOSE, READER_START, WAIT, TERMINATE, READER_JOIN, OUTPUT_VALIDATE, TERMINAL, COMPLETE, CLEANUP }
    internal fun errorCategory(e:Throwable):String = when(e) {
        is ErrnoException -> "ERRNO"
        is SecurityException -> "SECURITY"
        is IOException -> "IO"
        is InterruptedException -> "INTERRUPTED"
        is IllegalStateException -> "INVARIANT"
        is IllegalArgumentException -> "ARGUMENT"
        is UnsupportedOperationException -> "UNSUPPORTED"
        else -> "OTHER"
    }
    internal fun safeErrno(value:Int?):String = if(value!=null&&value in 1..4095)value.toString() else "unavailable"
    internal fun errnoOf(e:Throwable):Int? {
        var x:Throwable?=e
        repeat(4){
            val current=x ?: return null
            if(current is ErrnoException)return current.errno.takeIf{it in 1..4095}
            val next=current.cause
            if(next===current)return null
            x=next
        }
        return null
    }
    internal fun failureLine(stage:Stage, e:Throwable):String =
        "PF447_ANDROID_FAILURE stage="+stage.name+" category="+errorCategory(e)+" errno="+safeErrno(errnoOf(e))
    internal fun composeReport(summary:String,failure:String?,cleanupFailure:String?,childReport:String,clean:Boolean):String =
        listOfNotNull(summary,failure,cleanupFailure,childReport.ifBlank{"PF447_ANDROID_NO_CHILD_REPORT"},"PF444_ANDROID_PRIVATE_TEMP_CLEANUP="+clean).joinToString("\n")
    // Accept only owner-only 0700 and inherited 02700. The native helper
    // still requires exact 0700, so the single SGID bit is cleared via the
    // verified descriptor of the newly created scratch directory only.
    internal fun privateModeAccepted(mode:Int,directory:Boolean,owner:Boolean,identity:Boolean):Boolean =
        directory&&owner&&identity&&(mode==448||mode==1472)
    internal fun normalizedModeAccepted(mode:Int,directory:Boolean,owner:Boolean,identity:Boolean):Boolean =
        directory&&owner&&identity&&mode==448
    internal fun clearInheritedSetgid(mode:Int):Boolean = mode==1472
    private fun sameDirectory(a:StructStat,b:StructStat):Boolean =
        OsConstants.S_ISDIR(a.st_mode)&&OsConstants.S_ISDIR(b.st_mode)&&a.st_dev==b.st_dev&&a.st_ino==b.st_ino&&a.st_uid==b.st_uid&&a.st_gid==b.st_gid
    internal fun targetAccepted(target:Int):Boolean = target==36
    internal fun shouldContinue(now:Long,deadline:Long,foreground:Boolean,lowMemory:Boolean,avail:Long,thermal:Int):Boolean =
        now<deadline&&foreground&&!lowMemory&&avail>=268435456L&&thermal<3
    internal fun terminalOkay(done:Boolean,exit:Int,readerAlive:Boolean,incomplete:Boolean,verified:Boolean,tempEmpty:Boolean):Boolean =
        done&&exit==0&&!readerAlive&&!incomplete&&verified&&tempEmpty
    internal fun partialReport(raw:String,exit:Int?):String {
        val safe=Regex("PF444_CASE name=(FILE_CLEAN_R_TO_RX|FILE_DIRTY_RW_TO_RX|ANON_DIRTY_RW_TO_RX) (mmap_rc=-1 mmap_errno=[0-9]{1,10} mprotect=not_attempted|mmap_rc=0 mmap_errno=0 mprotect_rc=(0|-1) mprotect_errno=[0-9]{1,10} bytes_never_executed=1)")
        val partial=raw.lineSequence().mapNotNull{line->safe.matchEntire(line)?.let{it.groupValues[1] to line}}
            .take(12).toList().groupBy{it.first}.values.filter{it.size==1}.map{it.single().second}.take(3).joinToString("\n")
        return "PF445_ANDROID_CHILD_REPORT_INCOMPLETE_OR_UNRECOGNIZED; raw output withheld.\nPF445_ANDROID_CHILD_EXIT="+(exit?.toString() ?: "unavailable")+"\n"+partial
    }
    fun run(activity:Activity,foreground:()->Boolean,start:(ProcessBuilder)->Process,release:(Process)->Unit):Map<String,Any>{
        var dir:File?=null;var workspaceIdentity:StructStat?=null;var child:Process?=null;var reader:Thread?=null
        var report="PF447_ANDROID_NO_CHILD_REPORT";var status="memory_policy_incomplete";var clean=false
        var stage=Stage.TARGET
        var failure:String?=null;var cleanupFailure:String?=null
        var foregroundSeen:Boolean?=null;var lowMemorySeen:Boolean?=null;var memoryOkay:Boolean?=null;var thermalSeen:Int?=null
        var nativeOkay:Boolean?=null;var hashOkay:Boolean?=null;var cacheOkay:Boolean?=null
        var tempMode:Int?=null;var finalTempMode:Int?=null;var tempOwnerOkay:Boolean?=null;var setgidCleared=false;var childStarted=false;var readerStarted=false
        var exit:Int?=null;var waitOutcome="NOT_STARTED";var readerIncomplete:Boolean?=null
        try{
            fun resources():Boolean {
                val info=ActivityManager.MemoryInfo()
                (activity.getSystemService(Activity.ACTIVITY_SERVICE) as ActivityManager).getMemoryInfo(info)
                foregroundSeen=foreground()
                lowMemorySeen=info.lowMemory
                memoryOkay=info.availMem>=268435456L
                val thermal=(activity.getSystemService(Activity.POWER_SERVICE) as PowerManager).currentThermalStatus
                thermalSeen=thermal.takeIf{it in 0..6}
                return shouldContinue(SystemClock.elapsedRealtime(),Long.MAX_VALUE,foregroundSeen==true,info.lowMemory,info.availMem,thermal)
            }
            check(targetAccepted(activity.applicationInfo.targetSdkVersion))
            stage=Stage.RESOURCES
            check(resources())
            stage=Stage.NATIVE_PATH
            val native=File(activity.applicationInfo.nativeLibraryDir).canonicalFile
            val exe=File(native,"libplayforge_memory_policy444.so")
            nativeOkay=exe.isFile&&exe.canonicalFile==exe.absoluteFile&&exe.parentFile==native&&exe.length() in 1L..1048576L
            check(nativeOkay==true)
            stage=Stage.PIN_READ
            val pin=activity.assets.open("diagnostic/memory-policy444.sha256").bufferedReader().use{it.readText().trim()}
            stage=Stage.PIN_VERIFY
            hashOkay=pin.matches(Regex("[0-9a-f]{64}"))&&sha(exe)==pin
            check(hashOkay==true)
            stage=Stage.CACHE_SPACE
            val cache=activity.cacheDir.canonicalFile
            cacheOkay=cache.usableSpace>=16777216L
            check(cacheOkay==true)
            stage=Stage.TEMP_CREATE
            val work=Files.createTempDirectory(cache.toPath(),"pf444-memory-policy-").toFile()
            dir=work
            stage=Stage.TEMP_PATH
            check(work.canonicalFile==work.absoluteFile&&work.parentFile==cache)
            stage=Stage.TEMP_MODE
            val st=Os.lstat(work.absolutePath)
            tempMode=st.st_mode and 4095
            tempOwnerOkay=st.st_uid==android.os.Process.myUid()
            check(privateModeAccepted(st.st_mode and 4095,OsConstants.S_ISDIR(st.st_mode),tempOwnerOkay==true,true))
            workspaceIdentity=st
            stage=Stage.TEMP_OPEN
            val fd=Os.open(work.absolutePath,OsConstants.O_RDONLY or OsConstants.O_DIRECTORY or OsConstants.O_NOFOLLOW or OsConstants.O_CLOEXEC,0)
            try{
                val before=Os.fstat(fd)
                check(sameDirectory(st,before)&&(before.st_mode and 4095)==tempMode)
                stage=Stage.TEMP_NORMALIZE
                if(clearInheritedSetgid(before.st_mode and 4095)){
                    // Descriptor is the unique new private directory, never an existing user path.
                    // 02700 -> 0700 removes only inherited group inheritance, no read/write/execute bit added.
                    Os.fchmod(fd,448)
                    setgidCleared=true
                }
                stage=Stage.TEMP_VERIFY
                val after=Os.fstat(fd)
                finalTempMode=after.st_mode and 4095
                check(normalizedModeAccepted(after.st_mode and 4095,OsConstants.S_ISDIR(after.st_mode),after.st_uid==android.os.Process.myUid(),sameDirectory(st,after)))
                val actual=Os.lstat(work.absolutePath)
                check(normalizedModeAccepted(actual.st_mode and 4095,OsConstants.S_ISDIR(actual.st_mode),actual.st_uid==android.os.Process.myUid(),sameDirectory(after,actual)))
                workspaceIdentity=after
            }finally{Os.close(fd)}
            stage=Stage.PROCESS_BUILD
            val pb=ProcessBuilder(exe.absolutePath).directory(work).redirectErrorStream(true)
            pb.environment().clear()
            stage=Stage.TEMP_VERIFY
            val pinnedBeforeStart=checkNotNull(workspaceIdentity)
            val finalPathCheck=Os.lstat(work.absolutePath)
            check(work.canonicalFile==work.absoluteFile&&work.parentFile==cache&&normalizedModeAccepted(finalPathCheck.st_mode and 4095,OsConstants.S_ISDIR(finalPathCheck.st_mode),finalPathCheck.st_uid==android.os.Process.myUid(),sameDirectory(pinnedBeforeStart,finalPathCheck)))
            stage=Stage.PROCESS_START
            val p=start(pb);child=p;childStarted=true
            stage=Stage.STDIN_CLOSE
            p.outputStream.close()
            val output=ByteArrayOutputStream()
            val incomplete=AtomicBoolean(false)
            val r=Thread{
                try{p.inputStream.use{input->
                    val b=ByteArray(1024)
                    while(true){val n=input.read(b);if(n<0)break
                        if(output.size()+n>8192){incomplete.set(true);p.destroyForcibly();break}
                        output.write(b,0,n)
                    }
                }}catch(_:Exception){incomplete.set(true)}
            }
            stage=Stage.READER_START
            r.isDaemon=true;reader=r;r.start();readerStarted=true
            stage=Stage.WAIT
            val deadline=SystemClock.elapsedRealtime()+5000L
            var done=false
            while(SystemClock.elapsedRealtime()<deadline&&resources()){
                if(p.waitFor(100,TimeUnit.MILLISECONDS)){done=true;break}
            }
            waitOutcome=if(done)"EXITED" else if(SystemClock.elapsedRealtime()>=deadline)"DEADLINE" else "RESOURCE_OR_FOREGROUND"
            if(!done){stage=Stage.TERMINATE;p.destroyForcibly();check(p.waitFor(1500,TimeUnit.MILLISECONDS))}
            exit=p.exitValue()
            stage=Stage.READER_JOIN
            r.join(1500)
            readerIncomplete=r.isAlive||incomplete.get()
            check(readerIncomplete==false)
            stage=Stage.OUTPUT_VALIDATE
            val raw=output.toString("UTF-8").trimEnd()
            val valid=validate(raw,android.os.Process.myUid())
            report=if(valid)raw else partialReport(raw,exit)
            stage=Stage.TERMINAL
            check(terminalOkay(done,p.exitValue(),r.isAlive,incomplete.get(),valid,work.list()?.isEmpty()==true))
            stage=Stage.COMPLETE
            status="memory_policy_observed_not_game"
        }catch(e:Exception){
            failure=failureLine(stage,e)
            status="memory_policy_incomplete"
        }finally{
            try{
                val p=child
                if(p!=null){
                    if(p.isAlive){p.destroyForcibly();p.waitFor(1500,TimeUnit.MILLISECONDS)}
                    if(!p.isAlive){
                        reader?.join(1500)
                        if(reader?.isAlive==true){p.inputStream.close();reader?.join(500)}
                    }
                }
                if(p==null||!p.isAlive){
                    val work=dir
                    if(work!=null){
                        val pinned=workspaceIdentity
                        val actual=Os.lstat(work.absolutePath)
                        val workspaceOkay=pinned!=null&&work.canonicalFile==work.absoluteFile&&work.parentFile==activity.cacheDir.canonicalFile&&
                            privateModeAccepted(actual.st_mode and 4095,OsConstants.S_ISDIR(actual.st_mode),actual.st_uid==android.os.Process.myUid(),sameDirectory(pinned,actual))
                        val entries=if(workspaceOkay)work.listFiles() else null
                        if(entries!=null&&entries.all{it.name==NAME}){
                            for(f in entries){
                                val st=Os.lstat(f.absolutePath)
                                if(OsConstants.S_ISREG(st.st_mode)&&st.st_uid==android.os.Process.myUid()&&(st.st_mode and 4095)==384)f.delete()
                            }
                            clean=work.list()?.isEmpty()==true&&work.delete()
                        }
                    }else clean=true
                }
            }catch(e:Exception){clean=false;cleanupFailure=failureLine(Stage.CLEANUP,e)}finally{
                try{child?.let{ if(!it.isAlive)release(it) }}catch(e:Exception){clean=false;cleanupFailure=failureLine(Stage.CLEANUP,e)}
            }
        }
        if(!clean)status="memory_policy_incomplete"
        val summary="PF447_ANDROID_CHECKPOINT stage="+stage.name+" status="+status+
            " foreground="+foregroundSeen+" low_memory="+lowMemorySeen+" memory_ok="+memoryOkay+" thermal="+thermalSeen+
            " native_ok="+nativeOkay+" hash_ok="+hashOkay+" cache_ok="+cacheOkay+" private_mode="+(tempMode?.toString(8)?:"unavailable")+
            " final_private_mode="+(finalTempMode?.toString(8)?:"unavailable")+" setgid_cleared="+setgidCleared+" owner_ok="+tempOwnerOkay+" child_started="+childStarted+" reader_started="+readerStarted+" reader_incomplete="+readerIncomplete+" wait="+waitOutcome+" exit="+(exit?.toString()?:"unavailable")
        val detail=composeReport(summary,failure,cleanupFailure,report,clean)
        return mapOf("status" to status,"message" to ("Android Memory Policy — research only, not game compatibility or SELinux attribution.\nTarget SDK: "+activity.applicationInfo.targetSdkVersion+"\n"+detail))
    }
}

package com.playforge.playforge

import android.app.Activity
import android.app.ActivityManager
import android.os.PowerManager
import android.os.SystemClock
import android.system.Os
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
        var dir:File?=null;var child:Process?=null;var reader:Thread?=null
        var report="";var status="memory_policy_incomplete";var clean=false
        try{
            fun resources():Boolean {
                val info=ActivityManager.MemoryInfo()
                (activity.getSystemService(Activity.ACTIVITY_SERVICE) as ActivityManager).getMemoryInfo(info)
                return shouldContinue(SystemClock.elapsedRealtime(),Long.MAX_VALUE,foreground(),info.lowMemory,info.availMem,
                    (activity.getSystemService(Activity.POWER_SERVICE) as PowerManager).currentThermalStatus)
            }
            check(targetAccepted(activity.applicationInfo.targetSdkVersion)&&resources())
            val native=File(activity.applicationInfo.nativeLibraryDir).canonicalFile
            val exe=File(native,"libplayforge_memory_policy444.so")
            check(exe.isFile&&exe.canonicalFile==exe.absoluteFile&&exe.parentFile==native&&exe.length() in 1L..1048576L)
            val pin=activity.assets.open("diagnostic/memory-policy444.sha256").bufferedReader().use{it.readText().trim()}
            check(pin.matches(Regex("[0-9a-f]{64}"))&&sha(exe)==pin)
            val cache=activity.cacheDir.canonicalFile
            check(cache.usableSpace>=16777216L)
            val work=Files.createTempDirectory(cache.toPath(),"pf444-memory-policy-").toFile()
            dir=work
            check(work.canonicalFile==work.absoluteFile&&work.parentFile==cache)
            val st=Os.lstat(work.absolutePath)
            check(OsConstants.S_ISDIR(st.st_mode)&&st.st_uid==android.os.Process.myUid()&&(st.st_mode and 4095)==448)
            val pb=ProcessBuilder(exe.absolutePath).directory(work).redirectErrorStream(true)
            pb.environment().clear()
            val p=start(pb);child=p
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
            r.isDaemon=true;reader=r;r.start()
            val deadline=SystemClock.elapsedRealtime()+5000L
            var done=false
            while(SystemClock.elapsedRealtime()<deadline&&resources()){
                if(p.waitFor(100,TimeUnit.MILLISECONDS)){done=true;break}
            }
            if(!done){p.destroyForcibly();check(p.waitFor(1500,TimeUnit.MILLISECONDS))}
            r.join(1500)
            check(!r.isAlive&&!incomplete.get())
            val raw=output.toString("UTF-8").trimEnd()
            val valid=validate(raw,android.os.Process.myUid())
            report=if(valid)raw else partialReport(raw,if(done)p.exitValue() else null)
            check(terminalOkay(done,p.exitValue(),r.isAlive,incomplete.get(),valid,work.list()?.isEmpty()==true))
            status="memory_policy_observed_not_game"
        }catch(_:Exception){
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
                        val entries=work.listFiles()
                        if(entries!=null&&entries.all{it.name==NAME}){
                            for(f in entries){
                                val st=Os.lstat(f.absolutePath)
                                if(OsConstants.S_ISREG(st.st_mode)&&st.st_uid==android.os.Process.myUid()&&(st.st_mode and 4095)==384)f.delete()
                            }
                            clean=work.list()?.isEmpty()==true&&work.delete()
                        }
                    }else clean=true
                }
            }catch(_:Exception){clean=false}finally{
                child?.let{ if(!it.isAlive)release(it) }
            }
        }
        if(!clean)status="memory_policy_incomplete"
        return mapOf("status" to status,"message" to ("Android Memory Policy — research only, not game compatibility or SELinux attribution.\nTarget SDK: "+activity.applicationInfo.targetSdkVersion+"\n"+report+"\nPF444_ANDROID_PRIVATE_TEMP_CLEANUP="+clean))
    }
}

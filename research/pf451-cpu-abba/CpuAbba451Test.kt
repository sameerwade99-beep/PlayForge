package com.playforge.playforge

import java.io.ByteArrayInputStream
import java.io.File
import java.util.zip.GZIPInputStream
import org.junit.Assert.*
import org.junit.Test

class CpuAbba451Test {
    val sha="a".repeat(64)
    val sums=listOf("Direct3D.exe","fixture.dat","pf355-manifest.tsv","pf355-entry.txt").joinToString("\n",postfix="\n"){ "$sha  $it" }
    val bytes=67109376L
    fun deny(f:()->Unit){try{f();fail("Accepted invalid diagnostic input")}catch(e:Exception){/* expected */}}
    fun raw(b:ByteArray)=GZIPInputStream(ByteArrayInputStream(b)).use{it.readBytes()}
    @Test fun onlyCpuByteChanges(){
        val old=DirectConfig355.write(bytes,sha,sums)
        assertArrayEquals(old,CpuAbba451.config(CpuAbba451.Arm.A1,old,bytes,sha,sums))
        val a=raw(old);val b=raw(CpuAbba451.config(CpuAbba451.Arm.B1,old,bytes,sha,sums))
        assertEquals(a.size,b.size)
        val diff=a.indices.filter{a[it]!=b[it]};assertEquals(listOf(248),diff)
        assertEquals('8'.code.toByte(),a[248]);assertEquals('4'.code.toByte(),b[248])
    }
    @Test fun changedProfileDenied(){
        val old=DirectConfig355.write(bytes,sha,sums)
        val changed=CpuAbba451.config(CpuAbba451.Arm.B1,old,bytes,sha,sums)
        deny{CpuAbba451.config(CpuAbba451.Arm.B1,changed,bytes,sha,sums)}
        deny{CpuAbba451.config(CpuAbba451.Arm.B1,old,bytes,"b".repeat(64),sums)}
    }
    @Test fun fixedFixture(){
        val f=File(checkNotNull(System.getenv("PF451_FIXED_PE")));assertEquals(CpuAbba451.SIZE.toLong(),f.length())
        CpuAbba451.manifest({f.inputStream()}){}.use{assertEquals(listOf(CpuAbba451.ENTRY),it.files().map{e->e.path})}
        val wrong=f.readBytes();wrong[0]=(wrong[0].toInt() xor 1).toByte()
        deny{CpuAbba451.manifest({ByteArrayInputStream(wrong)}){}}
        deny{CpuAbba451.manifest({ByteArrayInputStream(wrong.copyOf(wrong.size-1))}){}}
        deny{CpuAbba451.manifest({ByteArrayInputStream(wrong+0.toByte())}){}}
    }
    @Test fun denyNonfixedProfile(){
        val arm=CpuAbba451.Arm.B1
        CpuAbba451.requireAdmission(arm,true,true,4096,3221225472L,4,"Nehalem,-vmx","tcg,thread=multi")
        deny{CpuAbba451.requireAdmission(arm,false,true,4096,3221225472L,4,"Nehalem,-vmx","tcg,thread=multi")}
        deny{CpuAbba451.requireAdmission(arm,true,false,4096,3221225472L,4,"Nehalem,-vmx","tcg,thread=multi")}
        deny{CpuAbba451.requireAdmission(arm,true,true,3072,3221225472L,4,"Nehalem,-vmx","tcg,thread=multi")}
        deny{CpuAbba451.requireAdmission(arm,true,true,4096,3221225472L,2,"Nehalem,-vmx","tcg,thread=multi")}
        deny{CpuAbba451.requireAdmission(arm,true,true,4096,3221225472L,4,"host","tcg,thread=multi")}
        deny{CpuAbba451.requireAdmission(arm,true,true,4096,3221225472L,4,"Nehalem,-vmx","tcg,thread=single")}
    }
    @Test fun commandStrict(){
        fun args(cpu:String)=listOf("-machine","pc","-smp",cpu,"-m","4096","-cpu","Nehalem,-vmx","-accel","tcg,thread=multi","-nic","none")
        val a=args("8");val b=args("4")
        CpuAbba451.requireCommand(CpuAbba451.Arm.A1,a);CpuAbba451.requireCommand(CpuAbba451.Arm.B1,b)
        assertEquals(listOf(3),a.indices.filter{a[it]!=b[it]})
        deny{CpuAbba451.requireCommand(CpuAbba451.Arm.B1,a)}
        deny{CpuAbba451.requireCommand(CpuAbba451.Arm.B1,b+listOf("-nic","user"))}
    }
    fun evidence(cpu:Int):String{
        val work="hash=73a565af87967ad7 fp=1024539309"
        val output=listOf("PF444_WINDOWS_X64_CPU_BEGIN","PF444_CPU_UNTIMED_WORK_OK $work","PF444_QPC_FREQUENCY=10000000")+
            (1..3).flatMap{listOf("PF444_CPU_TIMED_ROUND_BEGIN=$it","PF396_CPU round=$it $work elapsed_ns=${it*100}")}+listOf("PF444_WINDOWS_X64_CPU_COMPLETE_NO_GAME_OR_FPS")
        return "smp: Brought up 1 node, $cpu CPUs\nsmpboot: Total of $cpu processors activated\nPF309_GUEST_PROFILE_OK\nPF435_CAPTURE_PACING frames=277 min_start_gap_ns=50178944 backend=shm\n"+output.joinToString("\n"){"PF318_APP_LOG: $it"}
    }
    @Test fun actualCpuAndExactWorkload(){
        val arm=CpuAbba451.Arm.B1;val proof=evidence(4)
        val m=CpuAbba451.measured(arm,proof,20);assertEquals(200L,m.median)
        deny{CpuAbba451.measured(arm,evidence(8),20)}
        deny{CpuAbba451.measured(arm,proof.replace("fp=1024539309","fp=0"),20)}
        deny{CpuAbba451.measured(arm,proof.replace("PF444_QPC_FREQUENCY=10000000","PF444_QPC_FREQUENCY=10000001"),20)}
        deny{CpuAbba451.measured(arm,proof.replace("min_start_gap_ns=50178944","min_start_gap_ns=49999999"),20)}
        deny{CpuAbba451.measured(arm,proof.replace("PF444_CPU_TIMED_ROUND_BEGIN=3","PF444_CPU_TIMED_ROUND_BEGIN=2"),20)}
        deny{CpuAbba451.measured(arm,proof+"\nPF309_GUEST_PROFILE_OK",20)}
    }
    @Test fun abbaOnlySignal(){
        fun m(a:CpuAbba451.Arm,n:Long)=CpuAbba451.Measurement(a,listOf(n,n,n),10000000,20,277,50178944)
        val v=listOf(m(CpuAbba451.Arm.A1,100),m(CpuAbba451.Arm.B1,80),m(CpuAbba451.Arm.B2,85),m(CpuAbba451.Arm.A2,101))
        assertTrue(CpuAbba451.decision(v).contains("signal=true"))
        assertTrue(CpuAbba451.decision(v.map{if(it.arm==CpuAbba451.Arm.B2)m(it.arm,101) else it}).contains("signal=false"))
        deny{CpuAbba451.decision(v.reversed())}
        deny{CpuAbba451.decision(v.take(3))}
    }
}

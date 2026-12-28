package com.playforge.playforge

import java.io.ByteArrayInputStream
import java.io.ByteArrayOutputStream
import java.io.InputStream
import java.security.MessageDigest
import java.util.zip.GZIPInputStream
import java.util.zip.GZIPOutputStream

/** Fixed offline synthetic diagnostic. No user-selected source or arbitrary CPU setting. */
internal object CpuAbba451 {
    const val ENTRY="PF444-CPU.exe"
    const val SHA="00d04c9f5d885243c122b0425cf053f26e8416acab8720dbcf8ba346369188d7"
    const val SIZE=252082
    enum class Arm(val cpu:Int) { A1(8), B1(4), B2(4), A2(8) }
    fun requireAdmission(arm:Arm,fixture:Boolean,optimized:Boolean,ram:Int,scratch:Long,workers:Int,model:String,accel:String) {
        check(fixture&&optimized&&ram==4096&&scratch==3221225472L&&workers==4&&model=="Nehalem,-vmx"&&accel=="tcg,thread=multi")
        check(arm.cpu==8||arm.cpu==4)
    }
    fun manifest(open:()->InputStream,guard:()->Unit):DirectGameManifest355 {
        val bytes=ByteArray(SIZE)
        open().use { input ->
            var offset=0
            while(offset<bytes.size){guard();val n=input.read(bytes,offset,minOf(65536,bytes.size-offset));check(n>0);offset+=n}
            guard();check(input.read()==-1)
        }
        check(MessageDigest.getInstance("SHA-256").digest(bytes).joinToString(""){"%02x".format(it.toInt() and 255)}==SHA)
        val identity=DirectGameSource355.Identity(SIZE.toLong(),"PF451_FIXED:"+SHA)
        return DirectGameManifest355.build(listOf(DirectGameManifest355.Candidate(ENTRY,SIZE.toLong()){
            object:DirectGameSource355.Source {
                private var closed=false
                override fun identity():DirectGameSource355.Identity {check(!closed);return identity}
                override fun readAt(offset:Long,target:ByteArray,start:Int,count:Int):Int{
                    check(!closed);require(offset>=0&&offset<=bytes.size&&start>=0&&count>=0&&start<=target.size-count&&count.toLong()<=bytes.size-offset)
                    bytes.copyInto(target,start,offset.toInt(),offset.toInt()+count);return count
                }
                override fun close(){closed=true}
            }
        }),guard)
    }
    // Caller can only supply the exact trusted DirectConfig355 output; compare fresh
    // regeneration, parse the full member order and validate both CPU/RAM fields.
    fun config(arm:Arm,original:ByteArray,diskBytes:Long,diskSha:String,sums:String):ByteArray {
        val expected=DirectConfig355.write(diskBytes,diskSha,sums)
        check(original.contentEquals(expected)){"Unexpected original direct control profile"}
        val raw=GZIPInputStream(ByteArrayInputStream(original)).use{it.readBytes()}
        check(raw.size in 1..17*1024*1024)
        fun align(n:Int)=(n+3) and -4
        fun field(at:Int)=String(raw,at,8,Charsets.US_ASCII).toInt(16)
        val names=mutableListOf<String>();var at=0;var cpuAt=-1;var trailer=false
        while(at<raw.size){
            check(at<=raw.size-110&&String(raw,at,6,Charsets.US_ASCII)=="070701")
            val size=field(at+54);val n=field(at+94)
            check(size>=0&&n in 2..128&&at+110+n<=raw.size)
            val name=String(raw,at+110,n-1,Charsets.US_ASCII)
            check(raw[at+110+n-1]==0.toByte())
            val data=align(at+110+n);check(data<=raw.size-size)
            names.add(name)
            if(name=="cpu"){check(size==2&&String(raw,data,size,Charsets.US_ASCII)=="8\n");cpuAt=data}
            if(name=="ram")check(size==5&&String(raw,data,size,Charsets.US_ASCII)=="4096\n")
            at=align(data+size)
            if(name=="TRAILER!!!"){check(size==0&&at<=raw.size&&raw.copyOfRange(at,raw.size).all{it==0.toByte()});trailer=true;break}
        }
        check(trailer&&cpuAt>=0&&names==listOf("entry","cpu","ram","disk.bytes","disk.sha256","scratch.bytes","expected.sha256","TRAILER!!!"))
        if(arm.cpu==8)return original
        raw[cpuAt]='4'.code.toByte()
        return ByteArrayOutputStream().also{out->GZIPOutputStream(out).use{it.write(raw)}}.toByteArray()
    }
    fun requireCommand(arm:Arm,args:List<String>) {
        fun exact(key:String,value:String){val pos=args.indices.filter{args[it]==key}.single();check(args.getOrNull(pos+1)==value)}
        exact("-smp",arm.cpu.toString());exact("-m","4096");exact("-cpu","Nehalem,-vmx")
        exact("-accel","tcg,thread=multi");exact("-machine","pc");exact("-nic","none")
    }
    data class Measurement(val arm:Arm,val rounds:List<Long>,val frequency:Long,val wallMs:Long,val frames:Long,val minGapNs:Long) {
        val median:Long get()=rounds.sorted()[1]
        fun report()="PF451_ARM ${arm.name} vcpu=${arm.cpu} rounds_ns=${rounds.joinToString(",")} median_ns=$median qpc_hz=$frequency wall_ms=$wallMs capture_frames=$frames min_capture_gap_ns=$minGapNs"
    }
    fun measured(arm:Arm,raw:String,wallMs:Long):Measurement {
        check(wallMs>0)
        fun countPattern(expr:String,value:String){check(Regex(expr).findAll(raw).map{it.groupValues[1]}.toList()==listOf(value))}
        countPattern("smp: Brought up 1 node, (\\d+) CPUs",arm.cpu.toString())
        countPattern("smpboot: Total of (\\d+) processors activated",arm.cpu.toString())
        check(raw.replace("\r","").lines().count{it=="PF309_GUEST_PROFILE_OK"}==1)
        // The Wine output capture is exact (no truncation, unrecognized fields, or duplicate rounds).
        val lines=raw.replace("\r","").lines().filter{it.startsWith("PF318_APP_LOG: ")}.map{it.removePrefix("PF318_APP_LOG: ")}
        val work="hash=73a565af87967ad7 fp=1024539309"
        check(lines.size==10&&lines[0]=="PF444_WINDOWS_X64_CPU_BEGIN"&&lines[1]=="PF444_CPU_UNTIMED_WORK_OK $work")
        val f=Regex("PF444_QPC_FREQUENCY=([0-9]+)").matchEntire(lines[2])!!.groupValues[1].toLong();check(f==10000000L)
        val rounds=(1..3).map{i->
            check(lines[3+(i-1)*2]=="PF444_CPU_TIMED_ROUND_BEGIN=$i")
            val n=Regex("PF396_CPU round=$i $work elapsed_ns=([0-9]+)").matchEntire(lines[4+(i-1)*2])!!.groupValues[1].toLong()
            check(n in 1..61000000000L);n
        }
        check(lines[9]=="PF444_WINDOWS_X64_CPU_COMPLETE_NO_GAME_OR_FPS")
        val pace=Regex("PF435_CAPTURE_PACING frames=([0-9]{1,7}) min_start_gap_ns=([0-9]{1,19}) backend=shm").findAll(raw).toList().single()
        val frames=pace.groupValues[1].toLong();val gap=pace.groupValues[2].toLong()
        check(frames>=2&&gap>=50000000L)
        return Measurement(arm,rounds,f,wallMs,frames,gap)
    }
    fun decision(values:List<Measurement>):String {
        check(values.map{it.arm}==Arm.values().toList())
        val a=values.filter{it.arm.cpu==8}.map{it.median}; val b=values.filter{it.arm.cpu==4}.map{it.median}
        val am=a.average(); val bm=b.average()
        val signal=bm<am*0.9&&b.maxOrNull()!!<a.minOrNull()!!
        return "PF451_DECISION median8_ns=${am.toLong()} median4_ns=${bm.toLong()} min8_ns=${a.minOrNull()} max8_ns=${a.maxOrNull()} min4_ns=${b.minOrNull()} max4_ns=${b.maxOrNull()} signal=$signal no_game_fps_claim=1"
    }
}

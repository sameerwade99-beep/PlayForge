#!/usr/bin/env python3
"""PF452 strict terminal blank record and bounded fixed-diagnostic gate telemetry.
Apply only over exact compiled PF451 Kotlin sources; no production control change."""
import hashlib,pathlib,sys
k,t=map(pathlib.Path,sys.argv[1:3])
pins={'MainActivity.kt':'f028db9d59535a1ecffd5c9f6870b371cef373d0b2208db6f80d5c5d6c5fbace','FixedSession315.kt':'385e5d33fc21f5e60734c08033f88234377184ac8f66c2518d405e4478017db5','CpuAbba451.kt':'a33cad8c6c98d8bd08fa8c979b02828f79ee76883067e46ee0943062f1543f5a'}
for n,h in pins.items():assert hashlib.sha256((k/n).read_bytes()).hexdigest()==h,n
assert hashlib.sha256((t/'CpuAbba451Test.kt').read_bytes()).hexdigest()=='b1c0ca6db3ba4f1917ae322830804f47c18d0197c08baf1e818f2e386fc394af'
def rep(s,a,b):
    assert s.count(a)==1,(a[:100],s.count(a));return s.replace(a,b)
def edit(path,changes):
    s=path.read_text()
    for a,b in changes:s=rep(s,a,b)
    path.write_text(s)
p=k/'CpuAbba451.kt';s=p.read_text()
a=s.index('    fun measured(arm:Arm,raw:String,wallMs:Long):Measurement {')
b=s.index('    fun decision(',a)
s=s[:a]+'''    enum class Gate {
        BEGIN, RESOURCE_BEFORE, SESSION_BEGIN, MODULE, ROOT, CONTROL, SESSION,
        ADMISSION, RESOURCES, INPUTS, STAGE, CONFIG, COMMAND, BOOT, PROCESS,
        TRANSPORT, CPU_EVIDENCE, WALL, CPU_COUNTS, CAPTURE_RECORDS, WORKLOAD,
        QPC, PACING, VERIFY, TERMINAL, CLEANUP, RESOURCE_AFTER, DECISION
    }
    class EvidenceFailure(val gate:Gate):IllegalStateException("Fixed CPU evidence rejected")
    private fun requireEvidence(ok:Boolean,gate:Gate){if(!ok)throw EvidenceFailure(gate)}
    fun measured(arm:Arm,raw:String,wallMs:Long):Measurement {
        requireEvidence(wallMs>0,Gate.WALL)
        fun countPattern(expr:String,value:String){requireEvidence(Regex(expr).findAll(raw).map{it.groupValues[1]}.toList()==listOf(value),Gate.CPU_COUNTS)}
        countPattern("smp: Brought up 1 node, (\\\\d+) CPUs",arm.cpu.toString())
        countPattern("smpboot: Total of (\\\\d+) processors activated",arm.cpu.toString())
        requireEvidence(raw.replace("\\r","").lines().count{it=="PF309_GUEST_PROFILE_OK"}==1,Gate.CPU_COUNTS)
        // Pinned guest emitter appends one newline before sed prefixing.
        // Exact PF444 ends with a newline; its 10 records are followed by exactly
        // one empty terminal PF318_APP_LOG record. Never trim/filter arbitrary empties.
        val capture=raw.replace("\\r","").lines().filter{it.startsWith("PF318_APP_LOG:")}
        requireEvidence(capture.size==11&&capture.all{it.startsWith("PF318_APP_LOG: ")},Gate.CAPTURE_RECORDS)
        val lines=capture.map{it.removePrefix("PF318_APP_LOG: ")}
        requireEvidence(lines.last().isEmpty()&&lines.take(10).none{it.isEmpty()},Gate.CAPTURE_RECORDS)
        val work="hash=73a565af87967ad7 fp=1024539309"
        requireEvidence(lines[0]=="PF444_WINDOWS_X64_CPU_BEGIN"&&lines[1]=="PF444_CPU_UNTIMED_WORK_OK $work",Gate.WORKLOAD)
        val f=Regex("PF444_QPC_FREQUENCY=([0-9]+)").matchEntire(lines[2])?.groupValues?.get(1)?.toLongOrNull()
        requireEvidence(f==10000000L,Gate.QPC)
        val rounds=(1..3).map{i->
            requireEvidence(lines[3+(i-1)*2]=="PF444_CPU_TIMED_ROUND_BEGIN=$i",Gate.WORKLOAD)
            val n=Regex("PF396_CPU round=$i $work elapsed_ns=([0-9]+)").matchEntire(lines[4+(i-1)*2])?.groupValues?.get(1)?.toLongOrNull()
            requireEvidence(n!=null&&n in 1..61000000000L,Gate.WORKLOAD)
            checkNotNull(n)
        }
        requireEvidence(lines[9]=="PF444_WINDOWS_X64_CPU_COMPLETE_NO_GAME_OR_FPS",Gate.WORKLOAD)
        val pace=Regex("PF435_CAPTURE_PACING frames=([0-9]{1,7}) min_start_gap_ns=([0-9]{1,19}) backend=shm").findAll(raw).toList().singleOrNull()
            ?:throw EvidenceFailure(Gate.PACING)
        val frames=pace.groupValues[1].toLongOrNull();val gap=pace.groupValues[2].toLongOrNull()
        requireEvidence(frames!=null&&gap!=null&&frames>=2&&gap>=50000000L,Gate.PACING)
        return Measurement(arm,rounds,checkNotNull(f),wallMs,checkNotNull(frames),checkNotNull(gap))
    }
'''+s[b:];p.write_text(s)

p=k/'FixedSession315.kt'
edit(p,[
 ('        var bootStart451=0L','        var bootStart451=0L\n        var cpuStage452=CpuAbba451.Gate.ADMISSION\n        var cpuFailure452:CpuAbba451.Gate?=null'),
 ('            val bootMemory355 =','            if(cpu451!=null)cpuStage452=CpuAbba451.Gate.RESOURCES\n            val bootMemory355 ='),
 ('            verifyReviewedInputs()\n            val deadline =','            if(cpu451!=null)cpuStage452=CpuAbba451.Gate.INPUTS\n            verifyReviewedInputs()\n            val deadline ='),
 ('            selected395?.phase(SelectedDesktopSession395.Phase.MODULE)','            if(cpu451!=null)cpuStage452=CpuAbba451.Gate.MODULE\n            selected395?.phase(SelectedDesktopSession395.Phase.MODULE)'),
 ('            selected395?.phase(SelectedDesktopSession395.Phase.STAGE)','            if(cpu451!=null)cpuStage452=CpuAbba451.Gate.STAGE\n            selected395?.phase(SelectedDesktopSession395.Phase.STAGE)'),
 ('            val actual = if (direct355 == null)','            if(cpu451!=null)cpuStage452=CpuAbba451.Gate.CONFIG\n            val actual = if (direct355 == null)'),
 ('            if(cpu451!=null){CpuAbba451.requireCommand(cpu451,builder.command().toList());bootStart451=SystemClock.elapsedRealtime()}','            if(cpu451!=null){cpuStage452=CpuAbba451.Gate.COMMAND;CpuAbba451.requireCommand(cpu451,builder.command().toList());bootStart451=SystemClock.elapsedRealtime();cpuStage452=CpuAbba451.Gate.BOOT}'),
 ('            while (!process.waitFor(200, TimeUnit.MILLISECONDS))','            if(cpu451!=null)cpuStage452=CpuAbba451.Gate.PROCESS\n            while (!process.waitFor(200, TimeUnit.MILLISECONDS))'),
 ('            val wall451=if(cpu451!=null)','            if(cpu451!=null)cpuStage452=CpuAbba451.Gate.TRANSPORT\n            val wall451=if(cpu451!=null)'),
 ('            if(cpu451!=null){\n                check(guestExit==0)','            if(cpu451!=null){\n                cpuStage452=CpuAbba451.Gate.CPU_EVIDENCE\n                check(guestExit==0)'),
 ('            val finalDeadline =','            if(cpu451!=null)cpuStage452=CpuAbba451.Gate.VERIFY\n            val finalDeadline ='),
 ('            ok = true\n        } catch (e: Exception) {\n            stop421?.failure("MAIN",e)','            if(cpu451!=null)cpuStage452=CpuAbba451.Gate.TERMINAL\n            ok = true\n        } catch (e: Exception) {\n            if(cpu451!=null)cpuFailure452=(e as? CpuAbba451.EvidenceFailure)?.gate?:cpuStage452\n            stop421?.failure("MAIN",e)'),
 ('if((perf426!=null||adaptiveScreen435!=null||keyboardScreen436!=null||optimizedScreen443!=null)&&stop421?.snapshot()?.fault!=null){ok=false;reason="Fixed diagnostic cleanup or transport incomplete"}','if((perf426!=null||adaptiveScreen435!=null||keyboardScreen436!=null||optimizedScreen443!=null)&&stop421?.snapshot()?.fault!=null){ok=false;reason="Fixed diagnostic cleanup or transport incomplete";if(cpu451!=null&&cpuFailure452==null)cpuFailure452=CpuAbba451.Gate.CLEANUP}'),
 ('else {ok=false;measurement451=null;reason="PF451 diagnostic proof incomplete"}','else {ok=false;measurement451=null;reason="PF451 diagnostic proof incomplete";if(cpuFailure452==null)cpuFailure452=CpuAbba451.Gate.TERMINAL;phases.add("PF452_SESSION_FAILURE gate="+checkNotNull(cpuFailure452).name)}'),
 ('(measurement451?.let{mapOf("cpu451Measurement" to it)}?:emptyMap<String,Any>())','(measurement451?.let{mapOf("cpu451Measurement" to it)}?:emptyMap<String,Any>()) + (cpuFailure452?.let{mapOf("cpu452FailureGate" to it)}?:emptyMap<String,Any>())')
])

# Scope MainActivity changes to the existing diagnostic function only.
p=k/'MainActivity.kt';s=p.read_text()
a=s.index('    private fun runCpuAbba451():String {');b=s.index('    private fun runDirectGame355(',a);x=s[a:b]
changes=[
 ('"PF451_FIXED_CPU_ABBA_RESEARCH_ONLY_NO_GAME_OR_FPS", "PF451_FIXTURE','"PF451_FIXED_CPU_ABBA_RESEARCH_ONLY_NO_GAME_OR_FPS", "PF452_REPORT_SCHEMA=EXACT_TERMINAL_SENTINEL_AND_FIXED_GATES", "PF451_FIXTURE'),
 ('        var stage="BEGIN"','        var stage="BEGIN"\n        var gate452=CpuAbba451.Gate.BEGIN\n        var failureGate452:CpuAbba451.Gate?=null\n        var cleanupFailed452=false'),
 ('                stage=arm.name\n                resource','                stage=arm.name\n                gate452=CpuAbba451.Gate.RESOURCE_BEFORE;failureGate452=null;cleanupFailed452=false\n                resource'),
 ('                    val s=SelectedDesktopSession395.begin','                    gate452=CpuAbba451.Gate.SESSION_BEGIN\n                    val s=SelectedDesktopSession395.begin'),
 ('                    s.phase(SelectedDesktopSession395.Phase.MODULE)','                    gate452=CpuAbba451.Gate.MODULE\n                    s.phase(SelectedDesktopSession395.Phase.MODULE)'),
 ('                    s.phase(SelectedDesktopSession395.Phase.ROOT)','                    gate452=CpuAbba451.Gate.ROOT\n                    s.phase(SelectedDesktopSession395.Phase.ROOT)'),
 ('                    s.phase(SelectedDesktopSession395.Phase.CONTROL)','                    gate452=CpuAbba451.Gate.CONTROL\n                    s.phase(SelectedDesktopSession395.Phase.CONTROL)'),
 ('                    val r=FixedSession315','                    gate452=CpuAbba451.Gate.SESSION\n                    val r=FixedSession315'),
 ('                    check(r["status"]=="library_session_complete"&&r["exitCode"]==0)','                    if(r["status"]!="library_session_complete"||r["exitCode"]!=0){\n                        failureGate452=(r["cpu452FailureGate"] as? CpuAbba451.Gate)?:gate452\n                        error("Fixed CPU session incomplete")\n                    }\n                    gate452=CpuAbba451.Gate.TERMINAL'),
 ('                    outcome=r\n                }finally{','                    outcome=r\n                }catch(e:Exception){\n                    if(failureGate452==null)failureGate452=(e as? CpuAbba451.EvidenceFailure)?.gate?:gate452\n                    throw e\n                }finally{\n                    gate452=CpuAbba451.Gate.CLEANUP'),
 ('                    }catch(e:Exception){\n                        outcome=null','                    }catch(e:Exception){\n                        cleanupFailed452=true;if(failureGate452==null)failureGate452=CpuAbba451.Gate.CLEANUP\n                        outcome=null'),
 ('                    }finally{state?.let{SelectedDesktopSession395.end(it)}}','                    }finally{try{state?.let{SelectedDesktopSession395.end(it)}}catch(e:Exception){\n                        cleanupFailed452=true;if(failureGate452==null)failureGate452=CpuAbba451.Gate.CLEANUP;throw e\n                    }}'),
 ('                val r=checkNotNull(outcome);val m=','                gate452=CpuAbba451.Gate.TERMINAL\n                val r=checkNotNull(outcome);val m='),
 ('                lines.addAll(selected);resource(arm,"AFTER",true)','                lines.addAll(selected);gate452=CpuAbba451.Gate.RESOURCE_AFTER;resource(arm,"AFTER",true)'),
 ('            lines.add(CpuAbba451.decision(results))','            gate452=CpuAbba451.Gate.DECISION\n            lines.add(CpuAbba451.decision(results))'),
 ('lines.add("PF451_INCOMPLETE arm=$stage completed=${results.size} category=${e.javaClass.simpleName} no_decision=1")','lines.add("PF451_INCOMPLETE arm=$stage gate=${(failureGate452?:gate452).name} outer_cleanup_failure=$cleanupFailed452 completed=${results.size} category=${e.javaClass.simpleName} no_decision=1")')
]
for old,new in changes:x=rep(x,old,new)
p.write_text(s[:a]+x+s[b:])

# Existing synthetic tests now model the real emitter; append authentic raw and
# specific-negative tests without replacing the earlier positive gates.
p=t/'CpuAbba451Test.kt';s=p.read_text()
s=rep(s,'+output.joinToString("\\n"){"PF318_APP_LOG: $it"}','+output.joinToString("\\n"){"PF318_APP_LOG: $it"}+"\\nPF318_APP_LOG: "')
s=rep(s,'    @Test fun abbaOnlySignal(){','''    private fun rejected(gate:CpuAbba451.Gate,raw:String,wall:Long=20) {
        val e=runCatching{CpuAbba451.measured(CpuAbba451.Arm.B1,raw,wall)}.exceptionOrNull()
        assertTrue("Expected exact bounded gate",e is CpuAbba451.EvidenceFailure)
        assertEquals(gate,(e as CpuAbba451.EvidenceFailure).gate)
    }
    @Test fun terminalSentinelOnly(){
        val proof=evidence(4);val gate=CpuAbba451.Gate.CAPTURE_RECORDS
        rejected(gate,proof.removeSuffix("\\nPF318_APP_LOG: "))
        rejected(gate,proof+"\\nPF318_APP_LOG: ")
        rejected(gate,proof+"\\nPF318_APP_LOG:malformed")
        rejected(gate,proof.removeSuffix(" ")+" x")
        rejected(gate,proof.replace("PF318_APP_LOG: PF444_CPU_TIMED_ROUND_BEGIN=1","PF318_APP_LOG: "))
        rejected(gate,proof.replace("PF318_APP_LOG: PF444_CPU_TIMED_ROUND_BEGIN=1","PF318_APP_LOG: \\nPF318_APP_LOG: PF444_CPU_TIMED_ROUND_BEGIN=1"))
        val m=CpuAbba451.measured(CpuAbba451.Arm.B1,proof,20);assertEquals(200L,m.median)
    }
    @Test fun typedGateFailures(){
        val proof=evidence(4)
        rejected(CpuAbba451.Gate.WALL,proof,0)
        rejected(CpuAbba451.Gate.CPU_COUNTS,proof.replace("4 CPUs","8 CPUs"))
        rejected(CpuAbba451.Gate.WORKLOAD,proof.replace("fp=1024539309","fp=0"))
        rejected(CpuAbba451.Gate.QPC,proof.replace("PF444_QPC_FREQUENCY=10000000","PF444_QPC_FREQUENCY=0"))
        rejected(CpuAbba451.Gate.PACING,proof.replace("min_start_gap_ns=50178944","min_start_gap_ns=49999999"))
        rejected(CpuAbba451.Gate.WORKLOAD,proof.replace("PF444_WINDOWS_X64_CPU_COMPLETE_NO_GAME_OR_FPS","PF444_WRONG"))
    }
    @Test fun authenticRetainedRawBothCpuProfiles(){
        val a=File(checkNotNull(System.getenv("PF452_HOST8_GUEST_LOG"))).readText()
        val b=File(checkNotNull(System.getenv("PF452_HOST4_GUEST_LOG"))).readText()
        val x=CpuAbba451.measured(CpuAbba451.Arm.A1,a,20)
        val y=CpuAbba451.measured(CpuAbba451.Arm.B1,b,20)
        assertEquals(listOf(180400800L,179253100L,166395200L),x.rounds)
        assertEquals(listOf(166447500L,179867000L,167997600L),y.rounds)
        assertEquals(179253100L,x.median);assertEquals(167997600L,y.median)
        assertEquals(148L,x.frames);assertEquals(157L,y.frames)
        assertEquals(50113696L,x.minGapNs);assertEquals(50078849L,y.minGapNs)
        assertEquals(10000000L,x.frequency);assertEquals(10000000L,y.frequency)
        rejected(CpuAbba451.Gate.CAPTURE_RECORDS,b.replace("\\r","").replace("PF318_APP_LOG: \\n",""))
    }
    @Test fun abbaOnlySignal(){''')
p.write_text(s)
print("PF452_NARROW_EXACT_PF451_PARSER_AND_SAFE_FIXED_DIAGNOSTIC_GATES")

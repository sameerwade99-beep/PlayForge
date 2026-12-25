#!/usr/bin/env python3
"""Prepare separate PF398 diagnostic from reviewed PF397 Java behavior.
Only native input pins, fixed freestanding fixture and real supervisor reporting change."""
import pathlib,sys,subprocess
base,prep397,helper,out=map(pathlib.Path,sys.argv[1:])
out.mkdir(exist_ok=True)
p=out/"ProbeActivity.java"
subprocess.run([sys.executable,"-B",str(prep397),str(base),str(p)],check=True)
s=p.read_text()
def once(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
once("package com.playforge.diagnostics.box396;","package com.playforge.diagnostics.box398;")
once("PlayForge | Box64 Android 397","PlayForge | Box64 Android 398")
once("PF397_ANDROID_BIONIC_BOX64_FIXED_DIAGNOSTIC","PF398_ANDROID_BIONIC_BOX64_DUAL_ENTRYPOINT_DIAGNOSTIC")
once('private static final String BOX_SHA="4ee6cb1356c038002e79f13760243ec6ed9c8d223a7ee2d5a908c80de853a46c";','private static final String BOX_SHA=FixturePins.BOX_SHA;')
once("private Result run(File box,File dir,File fixture,File arg,int seconds)","private Result run(File supervisor,File box,File dir,File fixture,File arg,int seconds)")
once("ArrayList<String> cmd=new ArrayList<>();cmd.add(box.getAbsolutePath());","ArrayList<String> cmd=new ArrayList<>();cmd.add(supervisor.getAbsolutePath());cmd.add(box.getAbsolutePath());")
once('    private void bench(Result r){','''    private boolean supervised(Result r){
        int count=0;boolean matched=false;
        for(String l:lines(r.output)){
            String q=l.trim();
            if(q.matches("PF398_SUPERVISOR_CHILD_EXIT=[0-9]{1,3}")){
                count++;matched=Integer.parseInt(q.substring(q.indexOf('=')+1))==r.exit;add(q);
            }else if(q.matches("PF398_SUPERVISOR_CHILD_SIGNAL=[0-9]{1,2}")){
                count++;matched=128+Integer.parseInt(q.substring(q.indexOf('=')+1))==r.exit;add(q);
            }
        }
        if(count!=1||!matched){add("PF398_SUPERVISOR_STATUS_UNAVAILABLE_OR_CONFLICTING");return false;}
        return true;
    }
    private void bench(Result r){''')
once('        add("PF396_ANDROID_BENCH_EXIT="+r.exit+" wall_ms="+r.ms+" dynarec_log="+dynarec(r.output));','''        add("PF398_ANDROID_BENCH_EXIT="+r.exit+" wall_ms="+r.ms+" dynarec_log="+dynarec(r.output));
        boolean supervised=supervised(r);int stage=0;boolean invalidStage=false;
        String[] stages={"PF398_FREESTANDING_ENTRY_OK","PF398_FREESTANDING_UNTIMED_WORK_BEGIN","PF398_FREESTANDING_UNTIMED_WORK_OK hash=73a565af87967ad7 fp=1024539309","PF398_FREESTANDING_CLOCK_BEGIN","PF398_FREESTANDING_CLOCK_OK","PF398_FREESTANDING_COMPLETE"};
        for(String l:lines(r.output)){String q=l.trim();for(String m:stages)if(m.equals(q)){if(stage>=stages.length||!stages[stage].equals(q))invalidStage=true;else stage++;add(q);break;}}''')
once('if(r.exit==0&&samples.size()==3&&dynarec(r.output))','if(r.exit==0&&samples.size()==3&&dynarec(r.output)&&supervised&&stage==stages.length&&!invalidStage)')
once('        add("PF396_ANDROID_DYNAMIC_EXIT="+r.exit+" wall_ms="+r.ms+" dynarec_log="+dynarec(r.output));','''        add("PF398_ANDROID_DYNAMIC_EXIT="+r.exit+" wall_ms="+r.ms+" dynarec_log="+dynarec(r.output));
        boolean supervised=supervised(r);''')
once('if(r.exit==0&&n==DYN.length&&!invalid&&dynarec(r.output))','if(r.exit==0&&n==DYN.length&&!invalid&&dynarec(r.output)&&supervised)')
once('''            if(!box.isFile()||!box.getCanonicalPath().equals(box.getAbsolutePath())||box.length()!=27513208L||!sha(box).equals(BOX_SHA)||!box.canExecute())throw new IOException("exact installed Box64 identity mismatch");
            add("PF396_ANDROID_EXACT_ORIGINAL_SIGNER_AND_BOX64_SHA_OK");''','''            if(!box.isFile()||!box.getCanonicalPath().equals(box.getAbsolutePath())||box.length()!=FixturePins.BOX_BYTES||!sha(box).equals(BOX_SHA)||!box.canExecute())throw new IOException("exact candidate Box64 identity mismatch");
            File supervisor=new File(getApplicationInfo().nativeLibraryDir,"libpf398-supervisor.so");
            if(!supervisor.isFile()||!supervisor.getCanonicalPath().equals(supervisor.getAbsolutePath())||supervisor.length()!=FixturePins.SUP_BYTES||!sha(supervisor).equals(FixturePins.SUP_SHA)||!supervisor.canExecute())throw new IOException("exact supervisor identity mismatch");
            add("PF398_ANDROID_EXACT_ORIGINAL_SIGNER_BOX64_AND_SUPERVISOR_SHA_OK");''')
once('stage(dir,"bench.elf",FixturePins.BENCH_BYTES,FixturePins.BENCH_SHA)','stage(dir,"bench398.elf",FixturePins.BENCH_BYTES,FixturePins.BENCH_SHA)')
once('bench(run(box,dir,cpu,null,30))','bench(run(supervisor,box,dir,cpu,null,30))')
once('dynamic(run(box,dir,de,so,30))','dynamic(run(supervisor,box,dir,de,so,30))')
once('if(!sha(box).equals(BOX_SHA)||!sha(cpu).equals(FixturePins.BENCH_SHA)','if(!sha(box).equals(BOX_SHA)||!sha(supervisor).equals(FixturePins.SUP_SHA)||!sha(cpu).equals(FixturePins.BENCH_SHA)')
p.write_text(s)
h=helper.read_text()
assert h.count("package com.playforge.diagnostics.box396;")==1 and h.count('"bench.elf"')==1
(out/"StageTarget397.java").write_text(h.replace("package com.playforge.diagnostics.box396;","package com.playforge.diagnostics.box398;").replace('"bench.elf"','"bench398.elf"').replace('"pf397-fixed-"','"pf398-fixed-"'))
print("PF398_SEPARATE_FIXED_SUPERVISED_JAVA_SOURCE_PREPARED")

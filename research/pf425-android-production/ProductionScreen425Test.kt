package com.playforge.playforge

import org.junit.Assert.*
import org.junit.Test
import java.io.File

class ProductionScreen425Test {
    private fun raw():String {
        val path=checkNotNull(System.getenv("PF425_HOST_GUEST_LOG"))
        return File(path).readText()
    }
    private fun reject(s:String,frames:Long=171L){
        try{ProductionScreen425.verify(s,frames);fail("Accepted malformed aggregate")}catch(_:IllegalStateException){}
    }
    @Test fun actualAuthenticatedHostAggregate(){ProductionScreen425.verify(raw(),171L)}
    @Test fun rejectsCountMismatch(){reject(raw().replace("fresh=146 reused_zero=25","fresh=145 reused_zero=26"))}
    @Test fun rejectsDirtyBucketMismatch(){reject(raw().replace("row64_127=139","row64_127=138"))}
    @Test fun rejectsMissingAndDuplicateStage(){
        val r=raw();val l=r.lines().single{it.startsWith("PF425_STAGE ack ")}
        reject(r.replace(l,""));reject(r.replace(l,l+"\n"+l))
    }
    @Test fun rejectsExtraStage(){reject(raw().replace("PF425_STAGE ack ","PF425_STAGE unknown n=1 sum_ns=1 min_ns=1 max_ns=1\nPF425_STAGE ack "))}
    @Test fun rejectsUncheckedTiming(){reject(raw().replace("max_ns=55905212","max_ns=9999999999999"));reject(raw().replace("sum_ns=3312467357","sum_ns=1"))}
    @Test fun rejectsTimingCount(){reject(raw().replace("PF425_STAGE pace n=170","PF425_STAGE pace n=171"))}
    @Test fun rejectsHashReconciliation(){reject(raw().replace("sum_ns=9898763080","sum_ns=9898763081"))}
    @Test fun rejectsOldSecurityGates(){reject(raw().replace("mode=0600","mode=0666"));reject(raw().replace("PF418_ROOT_SHM_ID_GONE","PF418_ROOT_SHM_ID_UNKNOWN"))}
    @Test fun rejectsReorderedStats(){val r=raw();val l=r.lines().single{it.startsWith("PF425_STAGE pace ")};reject(r.replace(l,"").replace("PF425_STAGE capture ",l+"\nPF425_STAGE capture "))}
}

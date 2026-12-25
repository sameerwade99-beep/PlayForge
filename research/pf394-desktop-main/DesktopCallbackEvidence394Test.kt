package com.playforge.playforge
import org.junit.Assert.*
import org.junit.Test
class DesktopCallbackEvidence394Test {
    private val good="""PF394_DESKTOP_OWNER_BOUND tid=30011 api=0x30a2
PF394_DESKTOP_VIRGL_INIT_BEGIN tid=30011
PF394_DESKTOP_CREATE_BEGIN seq=1 major=4 minor=6 allowed=1 owner=30011 current=30011
PF394_DESKTOP_CREATE_RESULT seq=1 result=1 egl=0x3000
PF394_DESKTOP_CURRENT_BEGIN seq=1 nonnull=1 owner=30011 current=30011
PF394_DESKTOP_CURRENT_RESULT seq=1 ret=0 matches=1 desktop=1 gl=46
PF394_DESKTOP_CREATE_BEGIN seq=2 major=4 minor=6 allowed=1 owner=30011 current=30011
PF394_DESKTOP_CREATE_RESULT seq=2 result=1 egl=0x3000
PF394_DESKTOP_CURRENT_BEGIN seq=2 nonnull=1 owner=30011 current=30011
PF394_DESKTOP_CURRENT_RESULT seq=2 ret=0 matches=1 desktop=1 gl=46
PF394_DESKTOP_VIRGL_INIT_RETURN ret=0 tid=30011
"""
    private fun reject(s:String){assertThrows(IllegalStateException::class.java){DesktopCallbackEvidence394.requireProof(s)}}
    @Test fun twoActualContexts(){DesktopCallbackEvidence394.requireProof(good)}
    @Test fun legitimateFirstFallback(){
        val s=good.replace("PF394_DESKTOP_CREATE_RESULT seq=1 result=1 egl=0x3000",
            "PF394_DESKTOP_CREATE_RESULT seq=1 result=0 egl=0x3009\nPF394_DESKTOP_CREATE_BEGIN seq=2 major=4 minor=5 allowed=1 owner=30011 current=30011\nPF394_DESKTOP_CREATE_RESULT seq=2 result=1 egl=0x3000")
            .replace("PF394_DESKTOP_CREATE_BEGIN seq=2 major=4 minor=6","PF394_DESKTOP_CREATE_BEGIN seq=3 major=4 minor=6")
            .replace("PF394_DESKTOP_CREATE_RESULT seq=2 result=1 egl=0x3000\nPF394_DESKTOP_CURRENT_BEGIN seq=2","PF394_DESKTOP_CREATE_RESULT seq=3 result=1 egl=0x3000\nPF394_DESKTOP_CURRENT_BEGIN seq=2")
        DesktopCallbackEvidence394.requireProof(s)
    }
    @Test fun oldSecondContextFailureNotPass(){reject(good.replace("PF394_DESKTOP_CREATE_RESULT seq=2 result=1 egl=0x3000","PF394_DESKTOP_CREATE_RESULT seq=2 result=0 egl=0x3009"))}
    @Test fun wrongThreadApiAndNullReject(){reject(good.replace("current=30011","current=30012"));reject(good.replace("api=0x30a2","api=0x30a0"));reject(good.replace("nonnull=1","nonnull=0"))}
    @Test fun noCurrentOrInvalidGLReject(){reject(good.replace("ret=0 matches=1 desktop=1 gl=46","ret=-1 matches=0 desktop=1 gl=46"));reject(good.replace("desktop=1 gl=46","desktop=1 gl=32"))}
    @Test fun noCapabilityClaimWhenInitMissing(){reject(good.replace("PF394_DESKTOP_VIRGL_INIT_RETURN ret=0 tid=30011",""));reject(good+"PF394_DESKTOP_INIT_NO_VALID_CONTEXT_REJECTED\n")}
    @Test fun falseVersionPolicyAndDuplicateReject(){reject(good.replace("minor=6 allowed=1","minor=7 allowed=1"));reject(good+"PF394_DESKTOP_OWNER_BOUND tid=30011 api=0x30a2\n")}
}

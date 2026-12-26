package com.playforge.playforge

import org.junit.Assert.*
import org.junit.Test

class LiveEpoch424Test {
    private data class Epoch(val width:Int=1280,val height:Int=720)
    @Test fun firstAndChangedIdentityRequireFull(){
        val state=LiveEpoch424<Epoch>();val a=Epoch();val b=Epoch()
        assertEquals(a,b);assertNotSame(a,b)
        state.publish(a)
        assertTrue(state.needsFull(true,null,a,0,0))
        assertFalse(state.needsFull(false,a,a,10,10))
        state.publish(b)
        assertTrue(state.needsFull(false,a,b,10,10))
    }
    @Test fun missingBitmapBaseRequiresFull(){
        val state=LiveEpoch424<Epoch>();val a=Epoch()
        state.publish(a)
        assertTrue(state.needsFull(false,a,a,9,10))
    }
    @Test fun staleEpochRejectedBeforeAndAfterSurfaceLoss(){
        val state=LiveEpoch424<Epoch>();val a=Epoch();val b=Epoch()
        state.publish(a);state.requireCurrent(a){true}
        state.clear();assertNull(state.current())
        assertTrue(runCatching{state.requireCurrent(a){true}}.isFailure)
        state.publish(b)
        assertTrue(runCatching{state.requireCurrent(a){true}}.isFailure)
        state.requireCurrent(b){true}
    }
    @Test fun invalidSurfaceRejectsEvenMatchingEpoch(){
        val state=LiveEpoch424<Epoch>();val a=Epoch();state.publish(a)
        assertTrue(runCatching{state.requireCurrent(a){false}}.isFailure)
    }
    @Test fun epochChangeDuringValidityCheckRejected(){
        val state=LiveEpoch424<Epoch>();val a=Epoch();val b=Epoch();state.publish(a)
        assertTrue(runCatching{state.requireCurrent(a){state.publish(b);true}}.isFailure)
        assertSame(b,state.current())
    }
    @Test fun clearDuringValidityCheckRejected(){
        val state=LiveEpoch424<Epoch>();val a=Epoch();state.publish(a)
        assertTrue(runCatching{state.requireCurrent(a){state.clear();true}}.isFailure)
        assertNull(state.current())
    }
}

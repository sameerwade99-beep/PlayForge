package com.playforge.playforge

import java.io.ByteArrayInputStream
import java.io.ByteArrayOutputStream
import java.io.File
import java.io.IOException
import org.junit.Assert.*
import org.junit.Test

class SyntheticFixture390Test {
    private fun actual():ByteArray=File(checkNotNull(System.getenv("PF390_FIXED_PE"))).readBytes()
    private fun manifest()=SyntheticFixture390.manifest({ByteArrayInputStream(actual())})
    @Test fun exactReviewedOnlyOneLogicalFile() {
        val original=actual()
        manifest().use { m->
            val rows=m.files()
            assertEquals(1,rows.size)
            assertEquals(SyntheticFixture390.ENTRY,rows.single().path)
            assertEquals(DirectControl355.FIXTURE_BYTES,rows.single().bytes)
            assertArrayEquals(original,m.read(1,0,original.size))
        }
    }
    @Test fun modifiedFixedFixtureRejected() {
        val broken=actual();broken[0]=(broken[0].toInt() xor 1).toByte()
        assertThrows(IllegalStateException::class.java){SyntheticFixture390.manifest({ByteArrayInputStream(broken)})}
    }
    @Test fun shortAndOversizedFixtureRejected() {
        val data=actual()
        assertThrows(IllegalStateException::class.java){SyntheticFixture390.manifest({ByteArrayInputStream(data.copyOf(data.size-1))})}
        assertThrows(IllegalStateException::class.java){SyntheticFixture390.manifest({ByteArrayInputStream(data.copyOf(data.size+1))})}
    }
    @Test fun cancellationBeforeFixtureReads() {
        assertThrows(IOException::class.java){SyntheticFixture390.manifest({ByteArrayInputStream(actual())}){throw IOException("cancel")}}
    }
    @Test fun syntheticTransportCleanEofNoRequests() {
        var headers=0;val output=ByteArrayOutputStream()
        val outcome=GuestRead355.serveManifestWithHeaderWait(ByteArrayInputStream(byteArrayOf()),output,manifest(),1,{}, {headers++;throw IOException("synthetic reads forbidden")},{})
        assertEquals(GuestRead355.Outcome.CLEAN_EOF,outcome)
        assertEquals(0,headers);assertEquals(0,output.size())
    }
    @Test fun syntheticTransportRejectsBeforeAnyRequestPayload() {
        var headers=0;val output=ByteArrayOutputStream()
        assertThrows(IOException::class.java){
            GuestRead355.serveManifestWithHeaderWait(ByteArrayInputStream(byteArrayOf(0x50,0x46,0x35,0x35)),output,manifest(),1,{}, {headers++;throw IOException("synthetic reads forbidden")},{})
        }
        assertEquals(1,headers);assertEquals(0,output.size())
    }
    @Test fun realPreviewTokenStopsBeforeGuestAttachWithoutFakeFrames() {
        val live=LibraryLive328.attach()
        try {
            val map=live.poll(0,0)
            assertEquals(false,map["ready"]);assertEquals(0,map["frames"])
            assertFalse(live.stop(live.token+1))
            assertTrue(live.stop(live.token));assertTrue(live.stopRequested)
            assertEquals(null,live.command(1))
        }finally{LibraryLive328.detach(live)}
        assertNull(LibraryLive328.active())
    }
    @Test fun syntheticDeadlinesExplicitAndBounded() {
        assertEquals(180000L,SyntheticSession390.PREP_MS)
        assertEquals(600000L,SyntheticSession390.BOOT_MS)
        assertEquals(1080000L,SyntheticSession390.OVERALL_MS)
        assertTrue(SyntheticSession390.PREP_MS+SyntheticSession390.BOOT_MS<SyntheticSession390.OVERALL_MS)
    }
}

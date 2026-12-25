package com.playforge.playforge
import org.junit.Assert.*
import org.junit.Test
class DirectChoiceStyle394Test {
    @Test fun opaquePaletteAndReadableText(){val p=DirectChoiceStyle394
        assertEquals(255,p.background ushr 24);assertEquals(255,p.foreground ushr 24)
        assertTrue(p.contrast(p.foreground,p.background)>=7.0)
    }
    @Test fun allRadioStatesVisible(){val p=DirectChoiceStyle394
        for(c in listOf(p.selected,p.unselected,p.disabled)){
            assertEquals(255,c ushr 24);assertTrue(p.contrast(c,p.background)>=4.5)
        }
        assertNotEquals(p.selected,p.unselected)
    }
}

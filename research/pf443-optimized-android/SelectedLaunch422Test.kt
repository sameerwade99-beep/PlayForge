package com.playforge.playforge

import org.junit.Assert.*
import org.junit.Test

class SelectedLaunch422Test {
    @Test fun basenameOnlyPreservesExactVisibleName(){
        assertEquals("GTA5.exe",SelectedLaunch422.basename("PrivateFolder/bin/GTA5.exe"))
        assertEquals("اللعبة.EXE",SelectedLaunch422.basename("مجلد/اللعبة.EXE"))
        assertEquals("Game 🎮.exe",SelectedLaunch422.basename("bin/Game 🎮.exe"))
    }
    @Test fun invisibleCharactersEscapedNeverRewrittenForExecution(){
        assertEquals("GTA[U+202E]5.exe",SelectedLaunch422.basename("private/GTA\u202e5.exe"))
        assertEquals("Game[U+200B].exe",SelectedLaunch422.basename("private/Game\u200b.exe"))
    }
    @Test fun invalidPathAndNonExeReject(){
        for(p in listOf("/private/GTA5.exe","../GTA5.exe","C:\\Game\\GTA5.exe","a//GTA5.exe","Game.dll","Game.exe/")){
            assertTrue(p,runCatching{SelectedLaunch422.basename(p)}.isFailure)
        }
    }
    @Test fun allTenModesExactLegacyFlags(){
        val ids=listOf(11,22,33,44,55,66,77,88,99,100)
        val expected=listOf(
            listOf(false,false,false,false),listOf(true,false,false,false),
            listOf(true,true,false,false),listOf(true,false,true,false),
            listOf(false,false,true,false),listOf(false,false,true,true),listOf(false,false,true,true),listOf(false,false,true,true),listOf(false,false,true,true),listOf(false,false,true,true)
        )
        for((i,id) in ids.withIndex()){
            val m=checkNotNull(SelectedLaunch422.mode(id,ids))
            assertEquals(expected[i],listOf(m.graphicsOnly,m.zinkOnly,m.desktopOnly,m.liveOnly))
            assertEquals(i,m.ordinal)
            assertEquals(i>=6,m.adaptive435)
            assertEquals(i>=7,m.keyboard436)
            assertEquals(i>=8,m.privateUser438)
            assertEquals(i==9,m.optimized443)
            assertTrue(m.button().contains(if(m.graphicsOnly)"graphics test only" else "selected game"))
        }
    }
    @Test fun unknownOrAmbiguousChoiceFailsClosed(){
        assertNull(SelectedLaunch422.mode(-1,listOf(11,22,33,44,55,66,77,88,99,100)))
        assertTrue(runCatching{SelectedLaunch422.mode(1,listOf(1,1,2,3,4,5,6,7,8,9))}.isFailure)
    }
    @Test fun diagnosticClearlyNotGameAndNoSelectedBasename(){
        val n="GTA5.exe"
        for(m in SelectedLaunch422.Mode.entries){
            val d=m.detail(n)
            if(m.graphicsOnly){assertTrue(d.contains("will NOT run"));assertFalse(d.contains(n))}
            else assertTrue(d.endsWith(n))
        }
    }
    @Test fun visibleHolderKeepOnAndTeardown(){
        val h=Any();val changes=mutableListOf<Pair<Any,Boolean>>()
        val a=LiveAwake422<Any>{x,b->changes.add(x to b)}
        a.update(h,true);a.update(h,true);a.clear();a.clear()
        assertEquals(listOf(h to true,h to false),changes)
    }
    @Test fun replacementClearsPriorBeforeSettingNext(){
        val h=Any();val h2=Any();val changes=mutableListOf<Pair<Any,Boolean>>()
        val a=LiveAwake422<Any>{x,b->changes.add(x to b)}
        a.update(h,true);a.update(h2,true);a.destroyed(h);a.clear()
        assertEquals(listOf(h to true,h to false,h2 to true,h to false,h2 to false),changes)
    }
    @Test fun invalidOrClosingSurfaceNeverKeepsAwake(){
        val h=Any();val changes=mutableListOf<Pair<Any,Boolean>>()
        val a=LiveAwake422<Any>{x,b->changes.add(x to b)}
        a.update(h,false);a.update(h,true);a.update(h,false);a.update(h,false)
        assertEquals(listOf(h to true,h to false),changes)
    }
    @Test fun surfaceDestroyedExplicitlyClearsEvenUntrackedHolder(){
        val h=Any();val changes=mutableListOf<Pair<Any,Boolean>>()
        val a=LiveAwake422<Any>{x,b->changes.add(x to b)}
        a.destroyed(h);a.update(h,true);a.destroyed(h);a.clear()
        assertEquals(listOf(h to false,h to true,h to false),changes)
    }
}

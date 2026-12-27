package com.playforge.playforge
import org.junit.Assert.*
import org.junit.Test
class PrivateUser438Test {
    private val good="""PF355_DIRECT_SOURCE_MOUNT_READY
PF438_SOURCE_USER_VIEW_ABSENT
PF438_PRIVATE_LOOP_CAP_OK backing=8388608 filesystem=6746112
PF438_RO_PROJECTION_READY source_binds=2 user_only_rw=1
PF416_SELECTED_WINE_EXEC_READY
PF315_GUEST_WINESERVER_DRAINED
PF438_PROJECTION_IDENTITIES_CAP_OK
PF438_PROJECTION_ALL_MOUNTS_AND_LOOP_CLEAN
PF355_DIRECT_SOURCE_UNMOUNTED"""
    @Test fun exactEmptyAndAbsentOnly(){PrivateUser438.requireScannedPath("user",true);PrivateUser438.requireScannedPath("data/user/file",false);assertEquals(2,PrivateUser438.rootCount("game.exe",listOf("game.exe","data/x")))}
    @Test fun caseFileNonemptyRejected(){for((p,d) in listOf("User" to true,"USER" to true,"user" to false,"user/file" to false,"user/sub" to true))assertTrue(runCatching{PrivateUser438.requireScannedPath(p,d)}.isFailure)}
    @Test fun nestedEntryAndUnsupportedRootsRejected(){for(p in listOf("bin/game.exe","bad name.exe","game.dll"))assertTrue(runCatching{PrivateUser438.requireRootEntry(p)}.isFailure);assertTrue(runCatching{PrivateUser438.rootCount("game.exe",listOf("game.exe","data/a","DATA/b"))}.isFailure);assertTrue(runCatching{PrivateUser438.rootCount("game.exe",listOf("game.exe","space dir/a"))}.isFailure)}
    @Test fun boundAndExactSelectedExe(){assertTrue(runCatching{PrivateUser438.rootCount("game.exe",listOf("other.exe"))}.isFailure);assertTrue(runCatching{PrivateUser438.rootCount("game.exe",listOf("game.exe")+(1..128).map{"d$it/file"})}.isFailure)}
    @Test fun exactTerminalPass(){PrivateUser438.verify(good,2)}
    @Test fun terminalNegatives(){for(s in listOf(good.replace("6746112","8388609"),good.replace("6746112","0"),good.replace("source_binds=2","source_binds=1"),good.replace("user_only_rw=1","user_only_rw=0"),good.replace("PF438_PROJECTION_ALL_MOUNTS_AND_LOOP_CLEAN",""),good+"\nPF438_PROJECTION_IDENTITIES_CAP_OK",good+"\nPF438_USER_PATH_COLLISION_REJECTED",good.replace("PF315_GUEST_WINESERVER_DRAINED","PF438_PROJECTION_IDENTITIES_CAP_OK")))assertTrue(runCatching{PrivateUser438.verify(s,2)}.isFailure)}
}

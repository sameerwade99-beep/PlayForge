package com.playforge.playforge;

import org.junit.Test;
import static org.junit.Assert.*;

public class WineVirtualLinksTest {
    private static final String A="arm64/a_arm64.deb", B="arm64/b_arm64.deb", X="amd64/x_amd64.deb";
    @Test public void resolvesRelativeAbsoluteAndDirectoryAliases() throws Exception {
        WineVirtualLinks v=new WineVirtualLinks();
        v.add(A,"usr/lib/aarch64-linux-gnu/libfoo.so.2","file","digest",183);
        v.add(B,"lib","symlink_metadata","usr/lib",0);
        v.add(B,"usr/lib/aarch64-linux-gnu/libfoo.so.1","symlink_metadata","libfoo.so.2",0);
        v.add(B,"usr/lib/alias.so","symlink_metadata","/lib/aarch64-linux-gnu/libfoo.so.1",0);
        assertTrue(v.resolvedNames(183).contains("libfoo.so.1"));
        assertTrue(v.resolvedNames(183).contains("alias.so"));
        assertTrue(v.interpreterPresent(183,"/lib/aarch64-linux-gnu/libfoo.so.2"));
        assertFalse(v.interpreterPresent(62,"/lib/aarch64-linux-gnu/libfoo.so.2"));
    }
    @Test public void rejectsEscapesCyclesAndCrossArchitectureTargets() throws Exception {
        WineVirtualLinks v=new WineVirtualLinks();
        v.add(A,"a","symlink_metadata","b",0);
        v.add(A,"b","symlink_metadata","a",0);
        v.add(A,"escape","symlink_metadata","../../etc/passwd",0);
        v.add(A,"wrong","symlink_metadata","/usr/lib/only-x.so",0);
        v.add(X,"usr/lib/only-x.so","file","digest",62);
        assertTrue(v.resolvedNames(183).isEmpty());
        assertEquals(4,v.unresolvedLinks(183));
        assertEquals(4,v.unresolvedDetails(183).size());
        assertTrue(v.unresolvedDetails(183).stream().anyMatch(x->x.contains("/escape -> ../../etc/passwd")));
        assertTrue(v.unresolvedDetails(62).isEmpty());
    }
    @Test public void hardlinksMustTargetRegularFileInSameArchive() throws Exception {
        WineVirtualLinks v=new WineVirtualLinks();
        v.add(A,"usr/lib/libfoo.so.2","file","digest",183);
        v.add(A,"usr/lib/hard.so","hardlink_metadata","./usr/lib/libfoo.so.2",0);
        v.add(B,"usr/lib/other.so","hardlink_metadata","usr/lib/libfoo.so.2",0);
        assertTrue(v.resolvedNames(183).contains("hard.so"));
        assertFalse(v.resolvedNames(183).contains("other.so"));
    }
    @Test public void rejectsConflictingLogicalTargets() throws Exception {
        WineVirtualLinks v=new WineVirtualLinks();
        v.add(A,"libfoo.so","file","digest1",183);
        v.add(B,"libfoo.so","file","digest2",183);
        v.add(B,"alias.so","symlink_metadata","libfoo.so",0);
        assertFalse(v.resolvedNames(183).contains("alias.so"));
        assertEquals(1,v.conflicts(183));
    }
}

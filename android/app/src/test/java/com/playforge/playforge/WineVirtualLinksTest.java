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

    @Test public void layoutExcludesOnlyKnownDocLinksAndIsDeterministic() throws Exception {
        WineVirtualLinks v=new WineVirtualLinks(),w=new WineVirtualLinks();
        v.add(A,"usr/share/doc/libgcc-s1","symlink_metadata","gcc-12-base",0);
        v.add(A,"usr/lib/libfoo.so","file","digest",183);
        w.add(A,"usr/lib/libfoo.so","file","digest",183);
        w.add(A,"usr/share/doc/libgcc-s1","symlink_metadata","gcc-12-base",0);
        WineVirtualLinks.Layout p=v.plan(183);
        assertEquals(1,p.excludedDocs);assertEquals(1,p.files);assertTrue(p.issues.isEmpty());
        assertEquals(p.sha256,w.plan(183).sha256);
        v.add(A,"usr/share/doc/other","symlink_metadata","missing",0);
        assertEquals(1,v.plan(183).issues.size());
    }
    @Test public void layoutRejectsWritingThroughLinkParents() throws Exception {
        WineVirtualLinks v=new WineVirtualLinks();
        v.add(A,"lib","symlink_metadata","usr/lib",0);
        v.add(A,"usr/lib","directory","",0);
        v.add(A,"lib/foo.so","file","digest",183);
        assertTrue(v.plan(183).issues.stream().anyMatch(x->x.contains("Non-directory ancestor")));
    }
    @Test public void searchesOnlyOwnArchitectureAndExplicitPaths() throws Exception {
        WineVirtualLinks v=new WineVirtualLinks();
        v.add(X,"wine-wow64/lib/libfoo.so","file","abc",62);
        v.add(A,"usr/lib/aarch64-linux-gnu/libbar.so","file","def",183);
        WineLinkAudit.Elf e=new WineLinkAudit.Elf();e.path="/wine-wow64/bin/wine";e.machine=62;
        e.hasRunpath=true;e.runpath="$ORIGIN/../lib";e.needed.add("libfoo.so");e.needed.add("libbar.so");
        WineLinkAudit.SearchReview r=WineLinkAudit.reviewPaths(62,java.util.Collections.singletonList(e),v);
        assertEquals(2,r.checked);assertEquals(1,r.matched);
        assertTrue(r.unresolved.contains("/wine-wow64/bin/wine -> libbar.so"));
    }
}

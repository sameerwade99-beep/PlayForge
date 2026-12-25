#!/usr/bin/env python3
import pathlib,sys
src,dst=map(pathlib.Path,sys.argv[1:])
a=src.read_text()
def once(s,x,y):
    assert s.count(x)==1, x
    return s.replace(x,y)
s=a
s=once(s,'title.setText("PlayForge | Box64 Android 396")','title.setText("PlayForge | Box64 Android 397")')
s=once(s,'report.setText("PF396_ANDROID_BIONIC_BOX64_FIXED_DIAGNOSTIC\\n")','report.setText("PF397_ANDROID_BIONIC_BOX64_FIXED_DIAGNOSTIC\\n")')
s=once(s,'''        check();File f=new File(dir,name);
        if(!f.getCanonicalPath().equals(f.getAbsolutePath())||!f.createNewFile())throw new IOException("asset target rejected");
        try(InputStream in=getAssets().open(name);OutputStream out=new FileOutputStream(f)){''',
'''        check();add("PF397_ANDROID_ASSET_STAGE_BEGIN="+name);
        File f=StageTarget397.target(dir,name);
        try(InputStream in=getAssets().open(name);OutputStream out=StageTarget397.openNew(dir,name)){''')
s=once(s,'''        if(!sha(f).equals(digest))throw new IOException("asset hash mismatch");''',
'''        if(!java.nio.file.Files.isRegularFile(f.toPath(),java.nio.file.LinkOption.NOFOLLOW_LINKS)||!sha(f).equals(digest))throw new IOException("asset hash or identity mismatch");''')
s=once(s,'''        return f;
    }
    private void begin(){''',
'''        add("PF397_ANDROID_ASSET_STAGE_OK="+name);
        return f;
    }
    private void begin(){''')
s=once(s,'''            dir=java.nio.file.Files.createTempDirectory(getCacheDir().toPath(),"pf396-fixed-").toFile();''',
'''            dir=StageTarget397.freshWorkspace(getCacheDir());
            add("PF397_ANDROID_CANONICAL_PRIVATE_WORKSPACE_OK");''')
assert s!=a
dst.write_text(s)
print("PF397_EXACT_SELECTED_JAVA_STAGING_PATCH_ONLY")

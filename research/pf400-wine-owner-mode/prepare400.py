#!/usr/bin/env python3
"""PF400: exact retained PF399 Java source plus guest mode fix; no native changes."""
import pathlib,sys,subprocess
base,out=map(pathlib.Path,sys.argv[1:])
assert subprocess.check_output(["git","hash-object",str(base)],text=True).strip()=="b52c38bc35038027093b2805806e1cc037c88351"
s=base.read_text()
def once(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
once("PlayForge | Wine 11 version diagnostic 399","PlayForge | Wine 11 version diagnostic 400")
once("info.getLongVersionCode()==399","info.getLongVersionCode()==400")
once('Os.chmod(f.getPath(),0600);require(f.length()==size&&sha(f).equals(hash),"asset SHA");return f;',
'''try{
            Os.chmod(f.getPath(),StageTarget399.requiredMode(name));
            verifyMode(f,name);
        }catch(Exception denied){add("PF400_GUEST_MODE_REJECTED");throw new IOException("guest owner mode rejected",denied);}
        require(f.length()==size&&sha(f).equals(hash),"asset SHA");return f;''')
once("    private static boolean remove(File f)throws IOException{",'''    private static void verifyMode(File f,String name)throws Exception{
        android.system.StructStat st=Os.lstat(f.getPath());
        require(f.getCanonicalFile().equals(f.getAbsoluteFile())&&StageTarget399.modeMatches(name,st.st_mode,st.st_uid==android.os.Process.myUid(),android.system.OsConstants.S_ISREG(st.st_mode)),"exact guest owner mode");
    }
    private static boolean remove(File f)throws IOException{''')
once('add("PF399_EXACT_PRIVATE_VERSION_PAYLOAD_STAGED");','add("PF399_EXACT_PRIVATE_VERSION_PAYLOAD_STAGED");\n            add("PF400_EXACT_OWNER_MODE_3_EXEC_3_DATA_OK");')
once('for(int i=0;i<staged.size();i++)require(sha(staged.get(i)).equals(Pins399.SHA[i]),"staged content changed");','for(int i=0;i<staged.size();i++){verifyMode(staged.get(i),Pins399.PATH[i]);require(sha(staged.get(i)).equals(Pins399.SHA[i]),"staged content changed");}')
once('add("PF399_ANDROID_WINE11_VERSION_ONLY");','add("PF400_ANDROID_WINE11_VERSION_ONLY_OWNER_MODE_REPAIR");')
once('add("PF399_ANDROID_VERSION_RESULT="+','add("PF400_ANDROID_VERSION_RESULT="+')
out.write_text(s)
print("PF400_EXACT_PRIOR_JAVA_ONLY_OWNER_MODE_REPAIR")

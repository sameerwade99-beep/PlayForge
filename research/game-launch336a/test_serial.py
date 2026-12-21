"""Stress the exact C record writer and shell lock on a real PTY.
No Wine, Android or FPS claim is made by this test.
"""
import errno, os, pathlib, pty, subprocess, tempfile, tty, unittest
from adapt import live

class SerialTest(unittest.TestCase):
    def test_concurrent_record_writers(self):
        src=pathlib.Path("research/game-launch330a/live.c")
        if not src.exists():
            src=pathlib.Path(__file__).with_name("330-live-reference.c")
        modified=live(src.read_text())
        helpers=modified[modified.index("static void serial_lock"):modified.index("enum { W=256")]
        with tempfile.TemporaryDirectory() as tmp:
            d=pathlib.Path(tmp)
            c=d/"writer.c"
            c.write_text('''#include <stdio.h>
#include <stdlib.h>
#include <stdarg.h>
#include <errno.h>
#include <sys/file.h>
#include <unistd.h>
'''+helpers+'''
int main(void) {
    setvbuf(stdout,NULL,_IOLBF,0);
    for(int j=0;j<576;j++) {
        if(printf("LIVE:%03d:%01024d\\n",j,j)<0) return 2;
    }
    return puts("LIVE:DONE")<0;
}
''')
            exe=d/"writer"
            subprocess.run(["cc","-O2","-Wall","-Wextra","-Werror",str(c),"-o",str(exe)],check=True)
            lock=d/"lock"
            lock.touch(mode=0o600)
            payload="".join(f"OBS:{i:03d}:"+"a"*512+"\n" for i in range(288))
            data=d/"obs"
            data.write_text(payload)
            # Monitor uses an independently opened fd and a lock spanning multiple rows.
            monitor='flock -x 7 || exit 74; cat "$1"; flock -u 7 || exit 74'
            master,slave=pty.openpty()
            tty.setraw(slave)
            producers=[]
            try:
                producers.append(subprocess.Popen(["sh","-c",'exec "$1" 7<"$2"',"sh",str(exe),str(lock)],stdout=slave,stderr=slave))
                producers.append(subprocess.Popen(["sh","-c",'exec 7<"$2"; '+monitor,"sh",str(data),str(lock)],stdout=slave,stderr=slave))
                os.close(slave);slave=-1
                chunks=[]
                while True:
                    try:
                        chunk=os.read(master,997)
                    except OSError as exc:
                        if exc.errno==errno.EIO:break
                        raise
                    if not chunk:break
                    chunks.append(chunk)
                for p in producers:self.assertEqual(p.wait(timeout=10),0)
                lines=b"".join(chunks).decode("ascii").splitlines()
                expected=[f"LIVE:{j:03d}:{j:01024d}" for j in range(576)]+["LIVE:DONE"]+payload.splitlines()
                self.assertCountEqual(lines,expected)
                self.assertEqual([l for l in lines if l.startswith("LIVE:")],expected[:577])
                self.assertEqual([l for l in lines if l.startswith("OBS:")],payload.splitlines())
                # A mixed/split marker like the Android report is not accepted.
                broken=lines[:]
                k=next(i for i,l in enumerate(broken) if l.startswith("OBS:"))
                old=broken.pop(k)
                broken.insert(k,old[:8]+"LIVE:999:"+old[8:])
                self.assertNotEqual(sorted(broken),sorted(expected))
            finally:
                if slave!=-1:os.close(slave)
                os.close(master)
                for p in producers:
                    if p.poll() is None:p.kill();p.wait()
        print("PF336A_PTY_LOCKED_RECORDS_OK=865")

if __name__=="__main__":unittest.main()

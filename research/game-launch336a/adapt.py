"""PF336A: serialize trusted guest serial records, retaining PF330 grammar."""
from pathlib import Path
import sys

def once(s, old, new):
    assert s.count(old) == 1, old
    return s.replace(old, new)

def guest(s):
    s=once(s, '    echo PF323_GUEST_GODOT_CLIENT_POLICY=llvmpipe,threads=4,resolution=640x360,audio=Dummy', '''    # Private, root-owned lock. Open each writer's descriptor independently.
    command -v flock >/dev/null
    (umask 077; : > "$capture/pf336.serial.lock")
    pf336_emit() {
      flock -x 7 || return 74
      "$@"
      result336=$?
      flock -u 7 || return 74
      return "$result336"
    }
    echo PF323_GUEST_GODOT_CLIENT_POLICY=llvmpipe,threads=4,resolution=640x360,audio=Dummy''')
    for marker in ('PF323_GUEST_OBSERVATION=', 'PF324_GUEST_X11_OBSERVATION=%s %s', 'PF324_GUEST_X11_OBSERVATION=%s x11=probe-failed'):
        lines=[line for line in s.splitlines() if "printf '" + marker in line]
        assert len(lines)==1, marker
        line=lines[0]
        s=once(s,line,line.replace('printf ', 'pf336_emit printf ',1)+' || exit 74')
    s=once(s,'    ) &\n    monitor=$!', '    ) 7<"$capture/pf336.serial.lock" &\n    monitor=$!')
    s=once(s,'/pf326-live-probe < /dev/ttyS0 &','/pf326-live-probe < /dev/ttyS0 7<"$capture/pf336.serial.lock" &')
    for marker in ('PF326_GUEST_LIVE_FAILURE=tty-setup','PF325_GUEST_DIAGNOSTIC_POLICY=timeout:2400,verbose:yes,winedebug:+timestamp,+loaddll','PF326_GUEST_LIVE_STOPPED'):
        lines=[line for line in s.splitlines() if line.strip()=='echo '+marker]
        assert len(lines)==1, marker
        line=lines[0]
        s=once(s,line,line.replace('echo ', 'pf336_emit echo ',1)+' 7<"$capture/pf336.serial.lock" || exit 74')
    return s

def live(s):
    s=once(s,'#include <unistd.h>','#include <unistd.h>\n#include <stdarg.h>\n#include <sys/file.h>\n#include <fcntl.h>')
    s=once(s,'enum { W=256, H=144, LIMIT=4096 };', '''/* fd 7 is a separate open description of the root-owned private lock.
 * Never hold a lock while awaiting a serial command or X11 response.
 * Each fflush finishes the entire record before another writer enters. */
static void serial_lock(int op) {
    while (flock(7,op) != 0) {
        if(errno != EINTR) _exit(74);
    }
}
static int serial_printf(const char *fmt, ...) {
    serial_lock(LOCK_EX);
    va_list ap;
    va_start(ap,fmt);
    int n=vprintf(fmt,ap);
    va_end(ap);
    if(n<0 || fflush(stdout)!=0) _exit(74);
    serial_lock(LOCK_UN);
    return n;
}
static int serial_puts(const char *line) {
    return serial_printf("%s\\n",line);
}
#define printf serial_printf
#define puts serial_puts

enum { W=256, H=144, LIMIT=4096 };''')
    s=once(s,'    setvbuf(stdout,NULL,_IOLBF,0);','''    if(fcntl(7,F_GETFD)<0 || fcntl(7,F_SETFD,FD_CLOEXEC)<0) return 74;
    setvbuf(stdout,NULL,_IOLBF,0);''')
    return s

if __name__=='__main__':
    mode, source, dest=sys.argv[1:]
    p=Path(source)
    Path(dest).write_text({'guest':guest,'live':live}[mode](p.read_text()))

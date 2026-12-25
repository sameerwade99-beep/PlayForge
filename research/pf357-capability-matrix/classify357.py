"""Bounded PF357 report classification; no game or credential data returned."""
import re
EXACT_DIALOG=re.compile(r'^PF354_WINE_DIALOG: \d+\.\d+:\w+:trace:msgbox:MSGBOX_OnInit L"Please run Grand Theft Auto V using Rockstar Games Launcher\.\\n"$')
TRANSPORT=re.compile(r'^PF356_ANDROID_DIRECT_TRANSPORT stage=CLEAN_EOF peer=verified headers=([1-9]\d*) guard=not_rejected$')
CONTEXT=re.compile(r"^PF354_GRAPHICS_ERROR: \d+\.\d+:\w+:warn:d3d:wined3d_adapter_gl_init Couldn't create an OpenGL (\d+\.\d+) context, trying fallback to a lower version\.$")
EGL=re.compile(r"^PF354_GRAPHICS_ERROR: \d+\.\d+:\w+:warn:wgl:egldrv_context_create Context creation failed \(error 0x3009\)\.$")
VERSION=re.compile(r"^OpenGL version string: (\d+\.\d+) Mesa [\w.~-]+$")
def classify(report):
    if len(report)>4*1024*1024:raise ValueError("report exceeds bounded size")
    lines=report.replace("\r\n","\n").split("\n")
    if any(len(line)>32768 for line in lines):raise ValueError("report line exceeds bounded size")
    lines=[line for line in lines if len(line)<=512]
    sources=[TRANSPORT.fullmatch(line) for line in lines if line.startswith("PF356_ANDROID_DIRECT_TRANSPORT ")]
    stages=("PF355_CONTROL_METADATA_ONLY","PF355_DIRECT_SOURCE_MOUNT_READY","PF355_DIRECT_ENTRY_READY","PF355_DIRECT_SOURCE_UNMOUNTED")
    clean=bool(sources and len(sources)==1 and sources[0] and all(lines.count(stage)==1 for stage in stages))
    if clean:clean=[lines.index(x) for x in stages]==sorted(lines.index(x) for x in stages)
    failed_contexts=sorted({m[1] for line in lines if (m:=CONTEXT.fullmatch(line))})
    versions=sorted({m[1] for line in lines if (m:=VERSION.fullmatch(line))})
    return {"direct_source_ordered_clean":bool(clean),
            "launcher_required_dialog_observed":any(EXACT_DIALOG.fullmatch(line) for line in lines),
            "egl_bad_match_observed":any(EGL.fullmatch(line) for line in lines),
            "failed_desktop_context_versions":failed_contexts,
            "guest_gl_version":versions[0] if len(versions)==1 else None,
            "gameplay_certified":False}

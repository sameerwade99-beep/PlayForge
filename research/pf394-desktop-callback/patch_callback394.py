"""PF394 exact PF392 desktop callback correction. Never alters existing GLES policy or guards."""
import hashlib,pathlib,sys,json
q=pathlib.Path(sys.argv[1]);out=pathlib.Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
pins={"ui/egl-headless.c":"8d01c594b8a1bdcfac9844aa5322e2761e0940589c73e272acef36833b6f4a46",
      "hw/display/virtio-gpu-virgl.c":"751cb6c7098c7772563ec492ceb735c2c7999bd72f025f9808af5736f7b6702c"}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def tree():return {p.relative_to(q).as_posix():sha(p) for p in q.rglob("*") if p.is_file() and not p.is_symlink()}
old=tree();assert all(old[k]==v for k,v in pins.items()),pins
def once(s,a,b):
    assert s.count(a)==1,(a,s.count(a));return s.replace(a,b)
p=q/"ui/egl-headless.c";s=p.read_text()
# Explicit owner for only private desktop context; original GLES code unchanged.
s=once(s,"static EGLSurface pf251_surface = EGL_NO_SURFACE;","""static EGLSurface pf251_surface = EGL_NO_SURFACE;
static pid_t pf394_desktop_owner_tid;
static unsigned pf394_create_count, pf394_current_count;

static bool pf394_desktop_version_allowed(int major, int minor)
{
    return (major == 3 && minor == 3) ||
           (major == 4 && minor >= 0 && minor <= 6);
}

static void pf394_desktop_require_owner(const char *stage)
{
    pid_t tid = gettid();
    if (!pf394_desktop_owner_tid || tid != pf394_desktop_owner_tid ||
        eglQueryAPI() != EGL_OPENGL_API) {
        error_report("PF394_DESKTOP_CALLBACK_REJECT stage=%s owner=%d current=%d api=0x%x",
                     stage, (int)pf394_desktop_owner_tid, (int)tid, eglQueryAPI());
        exit(1);
    }
}""")
s=once(s,"    qemu_egl_mode = DISPLAY_GL_MODE_CORE;","""    qemu_egl_mode = DISPLAY_GL_MODE_CORE;
    pf394_desktop_owner_tid = gettid();
    fprintf(stderr, "PF394_DESKTOP_OWNER_BOUND tid=%d api=0x%x\\n",
            (int)pf394_desktop_owner_tid, eglQueryAPI());""")
old_ctx='''#ifdef __ANDROID__
    if (params->major_ver < 2 || params->major_ver > 3 ||
        (params->major_ver == 3 && params->minor_ver > 2)) {
        return NULL;
    }
#endif
    return qemu_egl_create_context(dgc, params, qemu_egl_rn_ctx);'''
new_ctx='''#ifdef __ANDROID__
    if (qemu_egl_mode == DISPLAY_GL_MODE_CORE) {
        bool allowed = pf394_desktop_version_allowed(params->major_ver, params->minor_ver);
        unsigned seq = ++pf394_create_count;
        pf394_desktop_require_owner("create");
        if (seq <= 32) {
            fprintf(stderr, "PF394_DESKTOP_CREATE_BEGIN seq=%u major=%d minor=%d allowed=%d owner=%d current=%d\\n",
                    seq, params->major_ver, params->minor_ver, allowed,
                    (int)pf394_desktop_owner_tid, (int)gettid());
        }
        if (!allowed) {
            return NULL;
        }
        QEMUGLContext ctx = qemu_egl_create_context(dgc, params, qemu_egl_rn_ctx);
        EGLint err = eglGetError();
        if (seq <= 32 || !ctx) {
            fprintf(stderr, "PF394_DESKTOP_CREATE_RESULT seq=%u result=%d egl=0x%x\\n",
                    seq, ctx != NULL, err);
        }
        return ctx;
    }
    if (params->major_ver < 2 || params->major_ver > 3 ||
        (params->major_ver == 3 && params->minor_ver > 2)) {
        return NULL;
    }
#endif
    return qemu_egl_create_context(dgc, params, qemu_egl_rn_ctx);'''
s=once(s,old_ctx,new_ctx)
# Select a desktop-aware wrapper only; old implementation stays intact.
marker='static const DisplayGLCtxOps eglctx_ops = {'
wrapper='''#ifdef __ANDROID__
static int pf394_make_current(DisplayGLCtx *dgc, QEMUGLContext ctx)
{
    if (qemu_egl_mode != DISPLAY_GL_MODE_CORE) {
        return pf251_make_current(dgc, ctx);
    }
    unsigned seq = ++pf394_current_count;
    pf394_desktop_require_owner("make-current");
    if (seq <= 32) {
        fprintf(stderr, "PF394_DESKTOP_CURRENT_BEGIN seq=%u nonnull=%d owner=%d current=%d\\n",
                seq, ctx != NULL, (int)pf394_desktop_owner_tid, (int)gettid());
    }
    int ret = pf251_make_current(dgc, ctx);
    bool matches = eglGetCurrentContext() == (ctx ? ctx : EGL_NO_CONTEXT);
    if (ret || !matches || (ctx && eglGetCurrentDisplay() != qemu_egl_display)) {
        error_report("PF394_DESKTOP_CURRENT_REJECT seq=%u ret=%d matches=%d", seq, ret, matches);
        exit(1);
    }
    if (ctx && seq <= 32) {
        /* Current verified first: never query epoxy on absent/failed context. */
        int version = epoxy_gl_version();
        bool desktop = epoxy_is_desktop_gl();
        const GLubyte *renderer = glGetString(GL_RENDERER);
        if (!desktop || version < 33 || !renderer ||
            strcmp((const char *)renderer, "zink Vulkan 1.3(Adreno (TM) 830 (QUALCOMM_PROPRIETARY))")) {
            error_report("PF394_DESKTOP_CURRENT_IDENTITY_REJECT seq=%u desktop=%d version=%d", seq, desktop, version);
            exit(1);
        }
        fprintf(stderr, "PF394_DESKTOP_CURRENT_RESULT seq=%u ret=0 matches=1 desktop=1 gl=%d\\n", seq, version);
    } else if (seq <= 32) {
        fprintf(stderr, "PF394_DESKTOP_CURRENT_RESULT seq=%u ret=0 matches=1 released=1\\n", seq);
    }
    return 0;
}
#endif

'''
s=once(s,marker,wrapper+marker)
s=once(s,".dpy_gl_ctx_make_current = pf251_make_current,", ".dpy_gl_ctx_make_current = pf394_make_current,")
p.write_text(s)
p=q/"hw/display/virtio-gpu-virgl.c";s=p.read_text()
marker='static virgl_renderer_gl_context\nvirgl_create_context('
s=once(s,marker,'''#ifdef __ANDROID__
static bool pf394_desktop_initializing;
#endif

'''+marker)
a='''    return qemu_console_gl_ctx_make_current(g->parent_obj.scanout[scanout_idx].con, qctx);'''
b='''#ifdef __ANDROID__
    if (pf394_desktop_initializing && !qctx) {
        error_report("PF394_DESKTOP_INIT_NO_VALID_CONTEXT_REJECTED");
        exit(1);
    }
#endif
    int ret = qemu_console_gl_ctx_make_current(g->parent_obj.scanout[scanout_idx].con, qctx);
#ifdef __ANDROID__
    if (pf394_desktop_initializing && ret) {
        error_report("PF394_DESKTOP_INIT_MAKE_CURRENT_REJECTED ret=%d", ret);
        exit(1);
    }
#endif
    return ret;'''
s=once(s,a,b)
a='''    ret = virgl_renderer_init(g, flags, &virtio_gpu_3d_cbs);'''
b='''#ifdef __ANDROID__
    pf394_desktop_initializing = qemu_egl_mode == DISPLAY_GL_MODE_CORE;
    if (pf394_desktop_initializing) {
        fprintf(stderr, "PF394_DESKTOP_VIRGL_INIT_BEGIN tid=%d\\n", (int)gettid());
    }
#endif
    ret = virgl_renderer_init(g, flags, &virtio_gpu_3d_cbs);
#ifdef __ANDROID__
    if (pf394_desktop_initializing) {
        fprintf(stderr, "PF394_DESKTOP_VIRGL_INIT_RETURN ret=%d tid=%d\\n", ret, (int)gettid());
        pf394_desktop_initializing = false;
    }
#endif'''
s=once(s,a,b)
p.write_text(s)
now=tree();assert old.keys()==now.keys()
changed={n for n in old if old[n]!=now[n]};assert changed==set(pins),changed
critical=("block/file-posix.c","util/coroutine-sigaltstack.c","ui/egl-context.c","ui/egl-helpers.c")
assert all(old[n]==now[n] for n in critical)
assert "PLAYFORGE_CONTEXT_OWNERSHIP_REJECTED" in (q/"util/coroutine-sigaltstack.c").read_text()
assert "PLAYFORGE_FIXED_SYNC_IO_ACTIVE" in (q/"block/file-posix.c").read_text()
report={"changed":{n:{"old":old[n],"new":now[n]} for n in sorted(changed)},"unchanged":len(old)-len(changed),
"protected_guards":{n:now[n] for n in critical},"scope":"separate desktop callback fix, original GLES code and renderer assets unchanged; device proof pending"}
(out/"source-delta394.json").write_text(json.dumps(report,indent=2)+"\n")
print("PF394_EXACT_DESKTOP_CALLBACK_ONLY_SOURCE_DELTA",json.dumps(report))

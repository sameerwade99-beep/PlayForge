"""PF392 separate reviewed desktop engine variant; exact PF353 source only.
Keep original GLES entry and context ownership/fixed sync code untouched.
No forced capability bits: actual private Zink desktop EGL and derivative pixel readback."""
import hashlib,pathlib,sys,json,difflib
q=pathlib.Path(sys.argv[1]);out=pathlib.Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
pins={"ui/egl-headless.c":"56a2709215805647429c0456609d73d71153665487868557df87dd6fef182b2f",
      "hw/display/virtio-gpu-virgl.c":"ebc34ababf951a2b13e1e3ac331dc5f3e9d0f01f9a7ebf97cdf44b97babf24f9"}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def tree():return {p.relative_to(q).as_posix():sha(p) for p in q.rglob("*") if p.is_file() and not p.is_symlink()}
old=tree();assert all(old[k]==v for k,v in pins.items()),pins
for critical in ("block/file-posix.c","util/coroutine-sigaltstack.c","ui/egl-context.c","ui/egl-helpers.c"):
    assert critical in old
assert "PLAYFORGE_CONTEXT_OWNERSHIP_REJECTED" in (q/"util/coroutine-sigaltstack.c").read_text()
assert "PLAYFORGE_FIXED_SYNC_IO_ACTIVE" in (q/"block/file-posix.c").read_text()
def once(s,a,b):
    assert s.count(a)==1,(a,s.count(a));return s.replace(a,b)
p=q/"ui/egl-headless.c";s=p.read_text()
desktop=r'''
/* PF392 desktop mode is a separate explicitly reviewed route. The old
 * pf251_egl_init, context ownership and make_current remain byte-identical.
 * Never advertise features: test actual Adreno-backed private EGL, GL and pixels. */
static GLuint pf392_compile_shader(GLenum type, const char *source)
{
    GLint ok = GL_FALSE;
    GLuint shader = glCreateShader(type);
    if (!shader) {
        pf251_egl_fail("desktop synthetic shader allocation");
    }
    glShaderSource(shader, 1, &source, NULL);
    glCompileShader(shader);
    glGetShaderiv(shader, GL_COMPILE_STATUS, &ok);
    if (ok != GL_TRUE) {
        pf251_egl_fail("desktop derivative shader compile");
    }
    return shader;
}

static void pf392_derivative_pixels(void)
{
    static const char *vs =
        "#version 450 core\n"
        "void main(){ vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2);"
        "gl_Position=vec4(p*2.0-1.0,0,1); }\n";
    static const char *fs =
        "#version 450 core\n"
        "layout(location=0) out vec4 color;\n"
        "void main(){ float x=gl_FragCoord.x,y=gl_FragCoord.y;"
        "float f=2.0*x+3.0*y,g=x*y;"
        "bool ok=abs(dFdxFine(f)-2.0)<0.01 && abs(dFdyFine(f)-3.0)<0.01"
        "&& abs(dFdxCoarse(f)-2.0)<0.01 && abs(dFdyCoarse(f)-3.0)<0.01"
        "&& abs(dFdxFine(g)-y)<0.01 && abs(dFdyFine(g)-x)<0.01"
        "&& abs(dFdxCoarse(g)-y)<1.01 && abs(dFdyCoarse(g)-x)<1.01;"
        "color=ok?vec4(0,1,0,1):vec4(1,0,0,1); }\n";
    GLuint vao = 0, program = glCreateProgram();
    GLint ok = GL_FALSE;
    unsigned char rgba[16 * 16 * 4] = {0};
    int green = 0;
    GLuint vert = pf392_compile_shader(GL_VERTEX_SHADER, vs);
    GLuint frag = pf392_compile_shader(GL_FRAGMENT_SHADER, fs);
    if (!program) {
        pf251_egl_fail("desktop synthetic program allocation");
    }
    glAttachShader(program, vert);
    glAttachShader(program, frag);
    glLinkProgram(program);
    glGetProgramiv(program, GL_LINK_STATUS, &ok);
    if (ok != GL_TRUE) {
        pf251_egl_fail("desktop derivative shader link");
    }
    glGenVertexArrays(1, &vao);
    if (!vao) {
        pf251_egl_fail("desktop synthetic vertex array");
    }
    glBindVertexArray(vao);
    glViewport(0, 0, 16, 16);
    glClearColor(1, 0, 0, 1);
    glClear(GL_COLOR_BUFFER_BIT);
    glUseProgram(program);
    glDrawArrays(GL_TRIANGLES, 0, 3);
    glReadPixels(0, 0, 16, 16, GL_RGBA, GL_UNSIGNED_BYTE, rgba);
    if (glGetError() != GL_NO_ERROR) {
        pf251_egl_fail("desktop derivative draw/readback");
    }
    for (int y = 1; y < 15; y++) {
        for (int x = 1; x < 15; x++) {
            const unsigned char *p = rgba + (y * 16 + x) * 4;
            if (p[0] == 0 && p[1] == 255 && p[2] == 0 && p[3] == 255) {
                green++;
            }
        }
    }
    glUseProgram(0);
    glBindVertexArray(0);
    glDeleteVertexArrays(1, &vao);
    glDeleteProgram(program);
    glDeleteShader(vert);
    glDeleteShader(frag);
    if (green != 196 || glGetError() != GL_NO_ERROR) {
        pf251_egl_fail("desktop derivative pixel mismatch");
    }
    fprintf(stderr, "PF392_ANDROID_DESKTOP_DERIVATIVE_PIXEL_OK green=196 other=0\n");
}

static void pf392_egl_init(void)
{
    const EGLint cfg[] = {
        EGL_SURFACE_TYPE, EGL_PBUFFER_BIT, EGL_RENDERABLE_TYPE, EGL_OPENGL_BIT,
        EGL_RED_SIZE, 8, EGL_GREEN_SIZE, 8,
        EGL_BLUE_SIZE, 8, EGL_ALPHA_SIZE, 8, EGL_NONE
    };
    const EGLint sa[] = { EGL_WIDTH, 16, EGL_HEIGHT, 16, EGL_NONE };
    const EGLint ca[] = {
        EGL_CONTEXT_MAJOR_VERSION_KHR, 4, EGL_CONTEXT_MINOR_VERSION_KHR, 6,
        EGL_CONTEXT_OPENGL_PROFILE_MASK_KHR, EGL_CONTEXT_OPENGL_CORE_PROFILE_BIT_KHR,
        EGL_NONE
    };
    EGLint n = 0;
    unsigned char rgba[4] = {0};
    qemu_egl_display = eglGetDisplay(EGL_DEFAULT_DISPLAY);
    if (qemu_egl_display == EGL_NO_DISPLAY ||
        !eglInitialize(qemu_egl_display, NULL, NULL) ||
        !eglBindAPI(EGL_OPENGL_API) || eglQueryAPI() != EGL_OPENGL_API) {
        pf251_egl_fail("desktop private EGL API");
    }
    if (!eglChooseConfig(qemu_egl_display, cfg, &qemu_egl_config, 1, &n) || n != 1) {
        pf251_egl_fail("desktop pbuffer config");
    }
    pf251_surface = eglCreatePbufferSurface(qemu_egl_display, qemu_egl_config, sa);
    if (pf251_surface == EGL_NO_SURFACE) {
        pf251_egl_fail("desktop pbuffer");
    }
    qemu_egl_rn_ctx = eglCreateContext(qemu_egl_display, qemu_egl_config, EGL_NO_CONTEXT, ca);
    if (qemu_egl_rn_ctx == EGL_NO_CONTEXT ||
        pf251_make_current(NULL, qemu_egl_rn_ctx)) {
        pf251_egl_fail("desktop context");
    }
    qemu_egl_mode = DISPLAY_GL_MODE_CORE;
    const GLubyte *renderer = glGetString(GL_RENDERER);
    const GLubyte *version = glGetString(GL_VERSION);
    const GLubyte *glsl = glGetString(GL_SHADING_LANGUAGE_VERSION);
    GLint profile = 0, draw_buffers = 0, attachments = 0, dual_buffers = 0;
    glGetIntegerv(GL_CONTEXT_PROFILE_MASK, &profile);
    if (!renderer || !version || !glsl ||
        strcmp((const char *)renderer, "zink Vulkan 1.3(Adreno (TM) 830 (QUALCOMM_PROPRIETARY))") ||
        !strstr((const char *)version, "Mesa 25.2.8") ||
        strncmp((const char *)version, "4.6 (Core Profile)", 18) ||
        strcmp((const char *)glsl, "4.60") ||
        !epoxy_is_desktop_gl() || epoxy_gl_version() < 46 ||
        !(profile & GL_CONTEXT_CORE_PROFILE_BIT) ||
        !epoxy_has_gl_extension("GL_ARB_derivative_control") ||
        glGetError() != GL_NO_ERROR) {
        pf251_egl_fail("desktop actual private Zink Adreno identity/capability");
    }
    fprintf(stderr, "PF251_ANDROID_QEMU_RENDERER=%s\n", renderer);
    fprintf(stderr, "PF251_ANDROID_QEMU_GL_VERSION=%s\n", version);
    fprintf(stderr, "PF392_ANDROID_DESKTOP_GL_VERIFIED glsl=%s profile=core actual_arb_derivative=1\n", glsl);
    glGetIntegerv(GL_MAX_DRAW_BUFFERS, &draw_buffers);
    glGetIntegerv(GL_MAX_COLOR_ATTACHMENTS, &attachments);
    bool dual_ext = epoxy_has_gl_extension("GL_ARB_blend_func_extended");
    if (dual_ext) {
        glGetIntegerv(GL_MAX_DUAL_SOURCE_DRAW_BUFFERS, &dual_buffers);
    }
    if (draw_buffers < 8 || attachments < 8 || !dual_ext || dual_buffers < 1 ||
        glGetError() != GL_NO_ERROR) {
        pf251_egl_fail("desktop actual GL limits");
    }
    fprintf(stderr, "PF256B_NATIVE_CAPABILITY_POLICY=upstream_no_forced_bits\n");
    fprintf(stderr, "PF252A_ANDROID_GL_LIMITS draw_buffers=%d color_attachments=%d dual_ext=%d dual_buffers=%d\n",
            draw_buffers, attachments, dual_ext, dual_buffers);
    glClearColor(0, 1, 0, 1);
    glClear(GL_COLOR_BUFFER_BIT);
    glReadPixels(0, 0, 1, 1, GL_RGBA, GL_UNSIGNED_BYTE, rgba);
    if (glGetError() != GL_NO_ERROR || rgba[0] != 0 ||
        rgba[1] != 255 || rgba[2] != 0 || rgba[3] != 255) {
        pf251_egl_fail("desktop original green pixel");
    }
    fprintf(stderr, "PF251_ANDROID_QEMU_EGL_PIXEL_OK\n");
    pf392_derivative_pixels();
    display_opengl = 1;
}
'''
# Insert desktop implementation separately, after unchanged GLES function.
marker='    fprintf(stderr, "PF251_ANDROID_QEMU_EGL_PIXEL_OK\\n");\n}\n#endif'
s=once(s,marker,marker[:-len("#endif")]+desktop+"#endif")
old_branch='''    if (mode != DISPLAY_GL_MODE_ES || opts->u.egl_headless.rendernode) {
        error_report("Android research requires egl-headless,gl=es and no rendernode");
        exit(1);
    }
    pf251_egl_init();'''
new_branch='''    if (opts->u.egl_headless.rendernode) {
        error_report("Android research requires no rendernode");
        exit(1);
    }
    if (mode == DISPLAY_GL_MODE_ES) {
        pf251_egl_init();
    } else if (mode == DISPLAY_GL_MODE_CORE) {
        pf392_egl_init();
    } else {
        error_report("Android research requires explicit egl-headless,gl=es or separately reviewed gl=core");
        exit(1);
    }'''
s=once(s,old_branch,new_branch);p.write_text(s)
p=q/"hw/display/virtio-gpu-virgl.c";s=p.read_text()
if '#include <epoxy/gl.h>' not in s:
    s=once(s,'#include "qemu/osdep.h"','#include "qemu/osdep.h"\n#ifdef __ANDROID__\n#include <epoxy/gl.h>\n#endif')
a='''    if (qemu_egl_mode != DISPLAY_GL_MODE_ES) {
        error_report("PF251_ANDROID_VIRGL_REQUIRES_GLES");
        return -EINVAL;
    }
    flags |= VIRGL_RENDERER_USE_GLES;'''
b='''    if (qemu_egl_mode == DISPLAY_GL_MODE_ES) {
        flags |= VIRGL_RENDERER_USE_GLES;
    } else if (qemu_egl_mode == DISPLAY_GL_MODE_CORE &&
               epoxy_is_desktop_gl() && epoxy_gl_version() >= 46 &&
               epoxy_has_gl_extension("GL_ARB_derivative_control")) {
        /* Actual desktop context: upstream discovers its true capabilities.
         * Never set a forced feature bit or claim desktop as GLES. */
        fprintf(stderr, "PF392_ANDROID_VIRGL_DESKTOP_CALLBACK_SELECTED\\n");
    } else {
        error_report("PF251_ANDROID_VIRGL_REQUIRES_GLES or reviewed desktop core");
        return -EINVAL;
    }'''
# C newline escape required in generated source.
b=b.replace('SELECTED\\\\n','SELECTED\\n')
s=once(s,a,b);p.write_text(s)
now=tree();assert old.keys()==now.keys()
changed={n for n in old if old[n]!=now[n]};assert changed==set(pins),changed
report={"changed":{n:{"old":old[n],"new":now[n]} for n in sorted(changed)},"unchanged":len(old)-len(changed),
        "protected_guards":{n:now[n] for n in ("block/file-posix.c","util/coroutine-sigaltstack.c","ui/egl-context.c","ui/egl-helpers.c")},
        "scope":"separate Android desktop engine variant, original engine unchanged, not device-proven"}
(out/"source-delta392.json").write_text(json.dumps(report,indent=2)+"\n")
print("PF392_EXACT_TWO_FILE_DESKTOP_VARIANT_SOURCE_DELTA",json.dumps(report))

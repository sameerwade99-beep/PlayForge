#include <windows.h>
#include <stdio.h>
#include <string.h>

#include <GL/gl.h>
typedef HGLRC (WINAPI *create_context_fn)(HDC, HGLRC, const int *);
static int graphics_probe(void) {
    WNDCLASSA wc = {0};
    wc.lpfnWndProc = DefWindowProcA;
    wc.hInstance = GetModuleHandleA(NULL);
    wc.lpszClassName = "PF319Graphics";
    if (!RegisterClassA(&wc)) return 31;
    HWND wnd = CreateWindowExA(0, wc.lpszClassName, "PF319", WS_OVERLAPPEDWINDOW,
        0, 0, 96, 96, NULL, NULL, wc.hInstance, NULL);
    if (!wnd) return 32;
    ShowWindow(wnd, SW_SHOW);
    HDC dc = GetDC(wnd);
    if (!dc) { DestroyWindow(wnd); return 33; }
    PIXELFORMATDESCRIPTOR pfd = {0};
    pfd.nSize = sizeof(pfd);
    pfd.nVersion = 1;
    pfd.dwFlags = PFD_DRAW_TO_WINDOW | PFD_SUPPORT_OPENGL | PFD_DOUBLEBUFFER;
    pfd.iPixelType = PFD_TYPE_RGBA;
    pfd.cColorBits = 24;
    pfd.iLayerType = PFD_MAIN_PLANE;
    int format = ChoosePixelFormat(dc, &pfd);
    HGLRC legacy = NULL, core = NULL;
    int result = 34;
    if (!format || !SetPixelFormat(dc, format, &pfd)) goto done;
    legacy = wglCreateContext(dc);
    if (!legacy || !wglMakeCurrent(dc, legacy)) { result = 35; goto done; }
    const GLubyte *renderer = glGetString(GL_RENDERER);
    const GLubyte *version = glGetString(GL_VERSION);
    printf("PF319_LEGACY_RENDERER=%s\n", renderer ? (const char *)renderer : "(missing)");
    printf("PF319_LEGACY_GL_VERSION=%s\n", version ? (const char *)version : "(missing)");
    fflush(stdout);
    if (!renderer || !strstr((const char *)renderer, "softpipe")) { result = 36; goto done; }
    PROC proc = wglGetProcAddress("wglCreateContextAttribsARB");
    create_context_fn create_context = NULL;
    if (!proc || proc == (PROC)1 || proc == (PROC)2 || proc == (PROC)3 || proc == (PROC)-1) {
        result = 37; goto done;
    }
    _Static_assert(sizeof(create_context) == sizeof(proc), "Unexpected pointer ABI");
    memcpy(&create_context, &proc, sizeof(create_context));
    const int attribs[] = {0x2091, 3, 0x2092, 3, 0x9126, 1, 0};
    core = create_context(dc, NULL, attribs);
    if (!core || !wglMakeCurrent(dc, core)) { result = 38; goto done; }
    renderer = glGetString(GL_RENDERER);
    version = glGetString(GL_VERSION);
    printf("PF319_CORE_RENDERER=%s\n", renderer ? (const char *)renderer : "(missing)");
    printf("PF319_CORE_GL_VERSION=%s\n", version ? (const char *)version : "(missing)");
    fflush(stdout);
    if (!renderer || !strstr((const char *)renderer, "softpipe") || !version) { result = 39; goto done; }
    int major = 0, minor = 0;
    if (sscanf((const char *)version, "%d.%d", &major, &minor) != 2 || major < 3 ||
        (major == 3 && minor < 3)) { result = 40; goto done; }
    glViewport(0, 0, 32, 32);
    glClearColor(1.0f, 0.0f, 0.0f, 1.0f);
    glClear(GL_COLOR_BUFFER_BIT);
    glFinish();
    unsigned char pixel[4] = {0};
    glReadPixels(8, 8, 1, 1, GL_RGBA, GL_UNSIGNED_BYTE, pixel);
    if (glGetError() != GL_NO_ERROR || pixel[0] != 255 || pixel[1] != 0 || pixel[2] != 0) {
        result = 41; goto done;
    }
    puts("PF319_GL33_PIXEL_OK");
    result = 0;
done:
    wglMakeCurrent(NULL, NULL);
    if (core) wglDeleteContext(core);
    if (legacy) wglDeleteContext(legacy);
    ReleaseDC(wnd, dc);
    DestroyWindow(wnd);
    printf("PF319_GRAPHICS_PROBE_EXIT=%d\n", result);
    fflush(stdout);
    return result;
}

__declspec(dllimport) int pf307_value(void);
int main(void) {
    char data[32] = {0};
    FILE *f = fopen("asset.dat", "rb");
    if (!f) return 10;
    size_t n = fread(data, 1, sizeof(data), f);
    if (fclose(f) || n != 12 || memcmp(data, "PF307B_ASSET", 12)) return 11;
    if (pf307_value() != 307) return 12;
    if (GetSystemMetrics(SM_CXSCREEN) != 1280 || GetSystemMetrics(SM_CYSCREEN) != 720) return 13;
    int graphics = graphics_probe();
    if (graphics) return graphics;
    f = fopen("pf315-output.txt", "wb");
    if (!f) return 14;
    const char proof[] = "PF315_SYNTHETIC_WRITE_OK";
    if (fwrite(proof, 1, sizeof(proof)-1, f) != sizeof(proof)-1 || fclose(f)) return 15;
    f = fopen("asset.dat", "wb");
    if (!f) return 16;
    const char changed[] = "PF315_MUTATED";
    if (fwrite(changed, 1, sizeof(changed)-1, f) != sizeof(changed)-1 || fclose(f)) return 17;
    puts("PF318_FIXTURE_STDOUT");
    fprintf(stderr, "PF318_FIXTURE_STDERR\n");
    puts("PF315_GUEST_PROCESS_EXIT=99");
    fflush(stdout);
    for (int i = 0; i < 1024; i++) puts("PF318_BOUNDED_OUTPUT_0123456789");
    return PF315_EXIT;
}

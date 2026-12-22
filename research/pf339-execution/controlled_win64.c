#include <windows.h>
#include <stdio.h>

static int click_acknowledged;

static LRESULT CALLBACK window_proc(HWND window, UINT message, WPARAM wparam, LPARAM lparam) {
    switch (message) {
    case WM_PAINT: {
        PAINTSTRUCT paint;
        HDC dc = BeginPaint(window, &paint);
        RECT background = {0, 0, 320, 240};
        RECT target = {32, 32, 96, 96};
        HBRUSH dark = CreateSolidBrush(RGB(16, 16, 16));
        HBRUSH color = CreateSolidBrush(click_acknowledged ? RGB(0, 255, 0) : RGB(255, 0, 0));
        FillRect(dc, &background, dark);
        FillRect(dc, &target, color);
        DeleteObject(color);
        DeleteObject(dark);
        EndPaint(window, &paint);
        return 0;
    }
    case WM_LBUTTONUP: {
        POINT point = {LOWORD(lparam), HIWORD(lparam)};
        RECT target = {32, 32, 96, 96};
        if (!click_acknowledged && PtInRect(&target, point)) {
            click_acknowledged = 1;
            puts("PF339_XTEST_CLICK_ACK=1");
            fflush(stdout);
            InvalidateRect(window, NULL, TRUE);
        }
        return 0;
    }
    case WM_KEYDOWN:
        if (wparam == VK_SPACE && click_acknowledged) {
            puts("PF339_XTEST_KEY_ACK=space");
            puts("PF339_FIXTURE_EXIT=23");
            fflush(stdout);
            PostQuitMessage(23);
        }
        return 0;
    case WM_DESTROY:
        return 0;
    default:
        return DefWindowProcA(window, message, wparam, lparam);
    }
}

int main(void) {
    const char *class_name = "PF339ExecutionFixture";
    WNDCLASSA window_class = {0};
    window_class.lpfnWndProc = window_proc;
    window_class.hInstance = GetModuleHandleA(NULL);
    window_class.lpszClassName = class_name;
    if (!RegisterClassA(&window_class)) {
        fputs("PF339_REGISTER_CLASS_FAILED\n", stderr);
        return 70;
    }

    HWND window = CreateWindowExA(
        0, class_name, "PF339-Controlled-Win64", WS_POPUP,
        100, 100, 320, 240, NULL, NULL, window_class.hInstance, NULL);
    if (window == NULL) {
        fputs("PF339_CREATE_WINDOW_FAILED\n", stderr);
        return 71;
    }
    ShowWindow(window, SW_SHOWNORMAL);
    UpdateWindow(window);
    SetForegroundWindow(window);
    SetFocus(window);
    puts("PF339_SESSION_READY");
    fputs("PF339_FIXTURE_STDERR\n", stderr);
    fflush(stdout);
    fflush(stderr);

    MSG message;
    BOOL result;
    while ((result = GetMessageA(&message, NULL, 0, 0)) > 0) {
        TranslateMessage(&message);
        DispatchMessageA(&message);
    }
    if (result == -1) {
        fputs("PF339_MESSAGE_LOOP_FAILED\n", stderr);
        return 72;
    }
    return (int)message.wParam;
}

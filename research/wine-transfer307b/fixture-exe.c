#include <windows.h>
#include <stdio.h>
#include <string.h>
__declspec(dllimport) int pf307_value(void);
int main(void) {
    char data[32] = {0};
    FILE *f = fopen("asset.dat", "rb");
    if (!f) return 10;
    size_t n = fread(data, 1, sizeof(data), f);
    if (fclose(f) || n != 12 || memcmp(data, "PF307B_ASSET", 12)) return 11;
    if (pf307_value() != 307) return 12;
    if (GetSystemMetrics(SM_CXSCREEN) != 1280 || GetSystemMetrics(SM_CYSCREEN) != 720) return 13;
    f = fopen("result.txt", "wb");
    if (!f) return 14;
    const char proof[] = "PF307B_WINE_EXTERNAL_OK";
    if (fwrite(proof, 1, sizeof(proof)-1, f) != sizeof(proof)-1 || fclose(f)) return 15;
    puts(proof);
    return 0;
}

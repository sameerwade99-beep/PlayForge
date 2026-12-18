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

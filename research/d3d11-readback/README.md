Standalone Windows x64 D3D11 API readback test. No Android integration, no changes to production signing or runtime security policies. The ordinary Windows APIs request HARDWARE and WARP separately and check three 64x64 RGBA8 clears (12288 pixels per successful path). A HARDWARE request alone does not prove physical GPU acceleration. WARP may be unavailable. Runtime execution is not yet verified. Exit code: 0 both pass, 1 hardware fails, 2 WARP fails, 3 both fail.

Build with LLVM on a compatible build host:
```sh
lld-link /lib /def:kernel32.def /machine:x64 /out:kernel32.lib
lld-link /lib /def:d3d11.def /machine:x64 /out:d3d11.lib
clang --target=x86_64-pc-windows-msvc -std=c11 -O2 -Wall -Wextra -Werror -ffreestanding -fno-stack-protector -c pf_d3d11_probe.c -o pf_d3d11_probe.obj
lld-link /entry:mainCRTStartup /subsystem:console /machine:x64 /nodefaultlib /out:PlayForge-D3D11-Probe.exe pf_d3d11_probe.obj kernel32.lib d3d11.lib
```
Run only using an ordinary supported Windows/Wine application launch facility. This is not an APK and existing fixed Android diagnostic modes may not support external EXEs. Record the actual console output and process exit code. No workflow changes are included.

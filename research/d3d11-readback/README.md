Standalone Windows x64 D3D11 API readback test. No Android integration, no changes to production signing or runtime security policies. The ordinary Windows APIs request HARDWARE and WARP separately and check three 64x64 RGBA8 clears (12288 pixels per successful path). A HARDWARE request alone does not prove physical GPU acceleration. WARP may be unavailable. Runtime execution is not yet verified. Exit code: 0 both pass, 1 hardware fails, 2 WARP fails, 3 both fail.

Build with LLVM on a compatible build host:
```sh
lld-link /lib /def:kernel32.def /machine:x64 /out:kernel32.lib
lld-link /lib /def:d3d11.def /machine:x64 /out:d3d11.lib
clang --target=x86_64-pc-windows-msvc -std=c11 -O2 -Wall -Wextra -Werror -ffreestanding -fno-stack-protector -c pf_d3d11_probe.c -o pf_d3d11_probe.obj
lld-link /entry:mainCRTStartup /subsystem:console /machine:x64 /nodefaultlib /out:PlayForge-D3D11-Probe.exe pf_d3d11_probe.obj kernel32.lib d3d11.lib
```
Run only using an ordinary supported Windows/Wine application launch facility. This is not an APK and existing fixed Android diagnostic modes may not support external EXEs. Record the actual console output and process exit code. No workflow changes are included.

## WineD3D and VirGL evidence

Keep the reported on-device success of 249 as the baseline. The separate host
artifact checked by gate-d3d11-249.sh does not identify the device renderer.
For a supported Wine installation using its built-in WineD3D OpenGL backend
and Mesa's virgl driver, capture one run at a time. The guest requires a
3D-capable virtio-gpu and a compatible host virglrenderer. No DLL overrides,
Android settings changes or replacement drivers are required by the probe.

Script usage with an existing diagnostic log from the same process

    python3 verify_runtime.py stdout.txt --exit-code 2 --wine-stderr stderr.txt

Replace 2 with the actual exit status. The runner also reads stderr directly.
Wine 11 logs GL_RENDERER on the d3d trace channel in
[adapter_gl.c](https://github.com/wine-mirror/wine/blob/wine-11.0/dlls/wined3d/adapter_gl.c).
Tracing is optional and verbose. Keep logs local. Missing lines yield UNKNOWN,
multiple distinct renderers yield MIXED. VIRGL identifies a session observation
only. It cannot associate a context with HARDWARE versus WARP or prove host
GPU acceleration. Inspect HARDWARE readback and feature level independently.
Only 0xb000 indicates level 11_0 in this probe. Levels 10_0 and 10_1 can pass
the D3D11 API test. This test does not cover shaders or presentation.

## Android report review (265 research)

The supplied 264 device log confirms software test 249 (1352 green pixels,
guest readback, exit 0 and 60/60 frames delivered). Its guest lacked /dev/dri.
The separate 264A log confirms inert data readiness only. Neither log identifies
a VirGL context. Keep 249 as the software control.

Use the existing manual Wine VirGL 255 (FL10_1) diagnostic in preview 264.
Save one complete result and run `python3 review_android.py report.txt`.
The 255 script pinned by the 264A workflow at commit
52de3e9ba95f14c15715952823bab7685dda9ca3 matches the reviewed source.
The script checks Adreno specifically. Other renderers need separate review.
A nonzero exit means the supplied text cannot establish a consistent 255
success. Android retains only the tail of the engine log, so missing lines
can reflect truncation. The tool cannot authenticate logs or recheck raw
pixels. Even a consistent report covers an offscreen D3D11 draw at feature
level 10_1 only. Presentation, game FPS and level 11_0 remain untested.

## Isolated feature level 9_3 experiment

Preview 265 reported successful D3D11 device creation for 9_3, 9_2 and 9_1.
Requests for 10_0, 10_1 and 11_0 failed with E_FAIL on that VirGL session.
The 10_1 draw stopped at D3D11CreateDevice. The earlier triangle belongs
to the software control. No VirGL pixels were verified.

Run `python3 build_probe.py` to build both profiles. On a supported Wine
host use `python3 run_probe.py --fl93` for the separate build/fl93 probe,
or `python3 verify_runtime.py --fl93 stdout.txt --exit-code 0` with the
observed exit code. Default validation rejects the FL93 header. This checks
three clear colors and staging readback only. The 255 triangle uses SM4.1
shaders and requires its own 10_1 test. No Android payloads are replaced.

## Preview 267 Android integration

The separate 267 button runs an offline hardware request at FL9_3, with no
WARP fallback. The Android variant sends raw tightly packed RGBA8 to stdout
and diagnostics to stderr. The original standalone profiles remain unchanged.
The signed build checks the existing 255C artifact, builds the fixed x64 PE
twice, checks its imports and appends a Linux newc overlay to a private copy
of the bootstrap. It retains the 249 control before starting the RGB probe.
The 255 button still requests FL10_1. Only the isolated 267 guest runs the
new executable. No external executable, path or launch argument is accepted.

The expected payload is 49,152 bytes (three 64 by 64 RGBA images, in red,
green, blue order). Run `bash check267.sh` with Kotlin on PATH to test the
verifier against synthetic serial output. A device pass requires the complete
ordered markers, matching renderers, all 12,288 pixels, intact source disk,
and a clean shutdown. This is a clear and readback test, not a shader test.

## Preview 268 triangle

The 267 device report confirmed three FL9_3 clears on VirGL (Adreno 830),
49,152 bytes and zero mismatches. Keep that button as the readback control.

The new triangle uses the same 64 by 64 target and geometry as 249. It uses
a POSITION vertex buffer and Windows SDK FXC profiles vs_4_0_level_9_3 and
ps_4_0_level_9_3. Windows workflow 49526707998 checked a separate WARP
control against the pinned 249 image. Only the hardware build is installed
in the new guest. The Android build checks the control, archive, executable
imports and original bootstrap before preparing the isolated payload.

Run `bash check268.sh` with Kotlin on PATH for the synthetic verifier tests.
The test computes coverage at pixel centers and checks its SHA-256 against
249. A device pass requires ordered shader and draw markers, the Adreno
VirGL renderer, 16,384 RGBA bytes, 1,352 green pixels and no differences
from the pinned reference. Offscreen readback does not measure presentation
or game performance. Keep the original 267 and 255 results separate.

## Preview 269 motion

The device report for 268 confirmed FL9_3 shaders, draw and readback on
VirGL (Adreno 830). All 4096 pixels matched 249 including 1352 green pixels.

269 keeps the original tests and draws eight 64 × 64 frames at horizontal
offsets 0, 3, 6, 4, 1, -2, -5, -3 pixels. Each offset stays within the
blue margin. The Windows WARP control (run 49534241178) checks the complete
131072-byte stream against the rasterized geometry. Android compares each
frame to the shifted pinned 249 image before returning any PNGs to Flutter.
Run bash check269.sh with Kotlin on PATH to test order, corruption, missing
markers and split serial reads with synthetic data.

The guest counter sums clear, draw, copy and blocking map intervals. The
Android counter measures the serial receive window between the data markers
including Base64 transport and scheduling. It excludes PNG preparation and
Flutter replay. The two clocks are independent. Neither interval is FPS.

## Preview 270 progressive delivery

269 device baseline on VirGL (Adreno 830) matched all eight frames with zero
differences. Guest clear/draw/copy/map totaled 544140 us and serial reception
took 436861 us. These are separate intervals, not measured display FPS.

270 uses the identical Windows executable and streams stdout through Base64
while the fixed Wine command is running. Linux and Wine may buffer writes.
Android validates each full frame against the pinned 249 reference before
PNG encoding. Flutter acknowledges the frame index after image precaching
and an end-of-frame callback. The native callback checks foreground state
and QEMU liveness. Eight acknowledgments, full independent pixel comparison,
renderer evidence, unchanged source disk and clean shutdown are all needed.
The marker window includes Wine startup, buffering and acknowledgment time,
so it cannot be compared directly with the 269 transfer-only interval.
Actual physical scan-out and Wine liveness at each acknowledgment are not
measured. Keep the 270 card visible during the test. Replay uses the existing
269 viewer after success. Run bash check270.sh with Kotlin on PATH for
synthetic incremental decoding and acknowledgment tests.

## Preview 271 Flutter paint

The supplied 270 device log on VirGL (Adreno 830) confirms eight exact
frames and eight Flutter acknowledgments during QEMU. The first-to-last
acknowledgment span was 721706 us for seven intervals. The 22218486 us
stream window includes guest setup. The screenshot shows the smaller
post-run replay under 269 and cannot establish when each frame was painted.

271 adds a separate button using WineVirgl270.run and its pinned assets.
The client decodes the 64 by 64 PNG and paints it into a 256 logical pixel
square. Keep the test card in view. Flutter returns an index only after the
corresponding paint callback with an overlapping clip and end of frame.
The native side checks the returned index, foreground state and QEMU liveness.
Each reported round trip includes messaging, decode, scheduling and painting.
The callback proves that Flutter issued a draw command. Compositor output,
physical scan-out and game frame rate remain unmeasured. A completed 271 run
places replay directly in the 271 card. Preview 270 remains available.

PF444 — fixed CPU comparison (Windows x64, no game)

Unzip. The folder PF444-CPU contains only PF444-CPU.exe.
In PlayForge PF443 select that folder, choose PF444-CPU.exe, and use the same existing direct-folder route (option 10). Wait for its natural exit and copy the report. No keyboard, Internet, game assets, settings change or APK update required.

Expected output: three PF396_CPU round= lines, hash=73a565af87967ad7 fp=1024539309. The elapsed_ns values measure only the deterministic CPU workload after one untimed warmup. They do not measure total boot time, GPU/game FPS, or real display speed.

Comparison reference: previous PF398 Box64 standalone on tablet, median 40.900677 ms, same workload but ELF/Linux clock versus PE/Windows QPC through Wine. The new PE result includes the current QEMU/Wine environment; it is not a pure translator-only comparison.

تعليمات: فك الضغط، اختار المجلد PF444-CPU وملف PF444-CPU.exe من PlayForge، شغّل الخيار 10 الموجود، واستنى انتهاء الاختبار لحاله. بعدها ابعث التقرير. لا تغيّر الإعدادات ولا تثبّت تحديث. هذا اختبار سرعة المعالج فقط، مش لعبة ولا FPS.

Winlator: use the same extracted EXE in its Command Prompt. Example if the folder is mapped to D: run D:\PF444-CPU\PF444-CPU.exe; or use cmd.exe /k "D:\PF444-CPU\PF444-CPU.exe" to retain console output (replace drive/path with its actual mapped location). Copy/screenshot three PF396_CPU lines. No writes required.

#!/usr/bin/env python3
"""PF396 Dart-only historical replay 223 -> 268.

Replays only original Flutter source excerpts from the successful-source PF355
generation job 159783373331, never original mixed/native shell scripts.
Run after original 223 source patch, before recursive 269+ source patch.
The input is a disposable full historical Flutter checkout, not base-only.
"""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess

RUNTIME = "lib/features/runtime/presentation/runtime_tools_screen.dart"
ORIGINAL_JOB = 159783373331
ORIGINAL_GENERATION = 51688934205
ORIGINAL_HEAD = "e13caf29592f0a538c320c12bdd104e1dc8a796f"
FRAGMENTS = json.loads(r'''[{"id":"228","origin":{"job":159783373331,"timestamp":"2026-12-24T23:53:16.3713276Z"},"body":"ui=Path(\"lib/features/runtime/presentation/runtime_tools_screen.dart\")\nd=ui.read_text().replace(\"gui223-virtio-gzip3-bootstrap.cpio.gz\",\"gui228-guest-profile-bootstrap.cpio.gz\").replace(\"استيراد ملف VirtIO المحسن 223\",\"استيراد ملف قياس Linux 228\").replace(\"Import optimized VirtIO 223 bootstrap\",\"Import guest profile 228 bootstrap\").replace(\"جلسة اللعب المحسنة VirtIO HD 223\",\"جلسة قياس Linux VirtIO HD 228\").replace(\"Optimized VirtIO HD game session 223\",\"VirtIO HD guest profiling session 228\")\nd=d.replace(\"اختبار تجريبي حتى 24 حركة وعرض 90 ثانية على الأقل.\",\"اختبار حتى 24 حركة؛ 90 ثانية للنواة أو النواتين و45 ثانية للأربع نوى.\").replace(\"Experimental: up to 24 movements and at least 90 seconds of interactive delivery.\",\"Up to 24 movements; 90-second minimum for 1/2 vCPU, 45 for 4 vCPU.\")\nassert \"gui228-guest-profile-bootstrap.cpio.gz\" in d\nui.write_text(d)\n","fmt":false},{"id":"integrate-raw-241:2","origin":{"path":".github/scripts/integrate-raw-241.sh","ref":"cf93518ab4336d6544ffed507e0a29bb7fa9c6a3","blob":"bed5d6e2180cd1d10be1380885cf8a200944381e","heredocLine":2},"body":"ui=Path(\"lib/features/runtime/presentation/runtime_tools_screen.dart\")\nanchor=\"onTap: _busy ? null : () => _x11('importGame223'),\\n          )),\"\nedit(ui,anchor,anchor+\"\"\"\n          Card(child: ListTile(\n            title: Text(t('استيراد ملف الالتقاط الموحد 241', 'Import fused RAW 241 bootstrap')),\n            subtitle: const Text('gui241-fused-raw-bootstrap.cpio.gz'),\n            onTap: _busy ? null : () => _x11('importGame234'),\n          )),\"\"\")\n","fmt":false},{"id":"integrate-raw-241:231","origin":{"path":".github/scripts/integrate-raw-241.sh","ref":"cf93518ab4336d6544ffed507e0a29bb7fa9c6a3","blob":"bed5d6e2180cd1d10be1380885cf8a200944381e","heredocLine":231},"body":"ui=Path(\"lib/features/runtime/presentation/runtime_tools_screen.dart\")\nanchor=\"onTap: _busy ? null : () => _x11('importGame234'),\\n          )),\"\nedit(ui,anchor,anchor+\"\"\"\n          Card(child: ListTile(\n            title: Text(t('فحص ملف لعبة EXE (دون تشغيل)', 'Inspect game EXE (no execution)')),\n            subtitle: Text(t('فحص PE ومعمارية x86/x64 وبصمة SHA-256؛ ليس اختبار توافق التشغيل.', 'Check PE, x86/x64 architecture and SHA-256; not a runtime compatibility test.')),\n            onTap: _busy ? null : () => _x11('inspectGameExe235'),\n          )),\"\"\")\nd=ui.read_text().replace(\"اختبار حتى 24 حركة؛ 90 ثانية للنواة أو النواتين و45 ثانية للأربع نوى.\",\"حتى 24 حركة؛ 45 ثانية للنقل الخام أو أربع نوى، وإلا 90 ثانية.\").replace(\"Up to 24 movements; 90-second minimum for 1/2 vCPU, 45 for 4 vCPU.\",\"Up to 24 movements; 45 seconds for Raw XWD or 4 vCPU, otherwise 90.\")\nui.write_text(d)\n","fmt":false},{"id":"integrate-async-247:59","origin":{"path":".github/scripts/integrate-async-247.sh","ref":"4acb14fc756ad133448d6b004f14383824bc21de","blob":"518e0f75f9e320b1d7d148bfba37cf17416de008","heredocLine":59},"body":"ui=Path(\"lib/features/runtime/presentation/runtime_tools_screen.dart\")\na=\"onTap: _busy ? null : () => _x11('inspectGameExe235'),\\n          )),\"\nedit(ui,a,a+\"\"\"\n          Card(child: ListTile(\n            title: Text(t('اختبار HardwareBuffer / EGL 236', 'HardwareBuffer / EGL test 236')),\n            subtitle: Text(t('12 إطارا اصطناعيا HD؛ اختبار مستقل للعرض', '12 synthetic HD frames; independent display diagnostic')),\n            onTap: _busy ? null : () => _x11('testHardwareBuffer236'),\n          )),\"\"\")\n","fmt":false},{"id":"integrate-async-247:688","origin":{"path":".github/scripts/integrate-async-247.sh","ref":"4acb14fc756ad133448d6b004f14383824bc21de","blob":"518e0f75f9e320b1d7d148bfba37cf17416de008","heredocLine":688},"body":"ui=Path(\"lib/features/runtime/presentation/runtime_tools_screen.dart\")\na=\"onTap: _busy ? null : () => _x11('importGame234'),\\n          )),\"\nedit(ui,a,a+\"\"\"\n          Card(child: ListTile(\n            title: Text(t('استيراد ملف Full HD 242', 'Import Full HD 242 bootstrap')),\n            subtitle: const Text('gui242-fullhd-octa-bootstrap.cpio.gz'),\n            onTap: _busy ? null : () => _x11('importGame242'),\n          )),\"\"\")\n","fmt":false},{"id":"integrate-async-247:846","origin":{"path":".github/scripts/integrate-async-247.sh","ref":"4acb14fc756ad133448d6b004f14383824bc21de","blob":"518e0f75f9e320b1d7d148bfba37cf17416de008","heredocLine":846},"body":"ui=Path(\"lib/features/runtime/presentation/runtime_tools_screen.dart\")\na=\"onTap: _busy ? null : () => _x11('importGame242'),\\n          )),\"\nedit(ui,a,a+\"\"\"\n          Card(child: ListTile(\n            title: Text(t('استيراد ملف الالتقاط المستمر 243', 'Import continuous fused 243 bootstrap')),\n            subtitle: const Text('gui243-continuous-fused-bootstrap.cpio.gz'),\n            onTap: _busy ? null : () => _x11('importGame243'),\n          )),\"\"\")\n","fmt":false},{"id":"integrate-async-247:934","origin":{"path":".github/scripts/integrate-async-247.sh","ref":"4acb14fc756ad133448d6b004f14383824bc21de","blob":"518e0f75f9e320b1d7d148bfba37cf17416de008","heredocLine":934},"body":"ui=Path(\"lib/features/runtime/presentation/runtime_tools_screen.dart\")\na=\"onTap: _busy ? null : () => _x11('importGame243'),\\n          )),\"\nedit(ui,a,a+\"\"\"\n          Card(child: ListTile(\n            title: Text(t('استيراد ملف النقل الجزئي 245', 'Import persistent delta 245 bootstrap')),\n            subtitle: const Text('gui245-persistent-delta-bootstrap.cpio.gz'),\n            onTap: _busy ? null : () => _x11('importGame245'),\n          )),\"\"\")\n","fmt":false},{"id":"integrate-async-247:1154","origin":{"path":".github/scripts/integrate-async-247.sh","ref":"4acb14fc756ad133448d6b004f14383824bc21de","blob":"518e0f75f9e320b1d7d148bfba37cf17416de008","heredocLine":1154},"body":"ui=Path(\"lib/features/runtime/presentation/runtime_tools_screen.dart\")\na=\"onTap: _busy ? null : () => _x11('importGame245'),\\n          )),\"\nedit(ui,a,a+\"\"\"\n          Card(child: ListTile(\n            title: Text(t('استيراد ملف النقل المحسن 246', 'Import optimized delta 246 bootstrap')),\n            subtitle: const Text('gui246-optimized-delta-bootstrap.cpio.gz'),\n            onTap: _busy ? null : () => _x11('importGame246'),\n          )),\"\"\")\n","fmt":false},{"id":"integrate-async-247:1277","origin":{"path":".github/scripts/integrate-async-247.sh","ref":"4acb14fc756ad133448d6b004f14383824bc21de","blob":"518e0f75f9e320b1d7d148bfba37cf17416de008","heredocLine":1277},"body":"ui=Path(\"lib/features/runtime/presentation/runtime_tools_screen.dart\")\na=\"onTap: _busy ? null : () => _x11('importGame246'),\\n          )),\"\nedit(ui,a,a+\"\"\"\n          Card(child: ListTile(\n            title: Text(t('استيراد ملف الحفظ المتوازي 247', 'Import async evidence 247 bootstrap')),\n            subtitle: const Text('gui247-async-evidence-bootstrap.cpio.gz'),\n            onTap: _busy ? null : () => _x11('importGame247'),\n          )),\"\"\")\n","fmt":false},{"id":"192-brace-and-format","special":"format_brace"},{"id":"integrate-external-game-248.sh","origin":{"path":".github/scripts/integrate-external-game-248.sh","ref":"8116f47bf9c622a2396fe96430ded60639010c75","blob":"ef5de7b19e5251b3d1b1d44888f5c392c02e2be1","heredocLine":20},"body":"ui=Path(\"lib/features/runtime/presentation/runtime_tools_screen.dart\")\nd=ui.read_text()\nold=\"Test actual 7-Zip x64\"\nassert d.count(old)==1\nd=d.replace(old,\"Test 7-Zip + external game directory 248\")\nd=d.replace(\"تجربة 7-Zip x64 الحقيقي\",\"اختبار مجلد لعبة Windows 248 و7-Zip\")\nui.write_text(d)\n","fmt":false},{"id":"integrate-d3d11-249.py","origin":{"path":".github/scripts/integrate-d3d11-249.py","ref":"52584ce88d0846d5613561abb1c10d374d065182","blob":"26b9a79da210b86e33962e5573fb3f53e703aa3d","sourceLine":100},"body":"ui=Path(\"lib/features/runtime/presentation/runtime_tools_screen.dart\")\nd = replace_once(ui.read_text(), \"Test 7-Zip + external game directory 248\",\n                 \"Test D3D11 software rendering 249 + 248 regression\")\nd = replace_once(d, \"اختبار مجلد لعبة Windows 248 و7-Zip\",\n                 \"اختبار DirectX 11 البرمجي 249\")\nui.write_text(d)\n","fmt":false},{"id":"integrate-native-virgl-250.sh","origin":{"path":".github/scripts/integrate-native-virgl-250.sh","ref":"14702d870363c47d9da5ad45ee0252e40115d3f3","blob":"2e562e1c34b51f0bb75e45f946e3816069cf3bc1","heredocLine":49},"body":"ui=Path(\"lib/features/runtime/presentation/runtime_tools_screen.dart\")\ns=ui.read_text()\nanchor=\"_quickEnginePanel(),\"\ncard=\"\"\"Card(\n            child: ListTile(\n              leading: const Icon(Icons.memory),\n              title: Text(t('اختبار VirGL الأصلي 250', 'Test native VirGL 250')),\n              subtitle: Text(t('اختبار EGL وVirGL على الجهاز فقط وليس تسريع Wine',\n                  'Native EGL and VirGL capability probe only; not guest GPU acceleration')),\n              onTap: _busy ? null : () => _x11('testNativeVirgl250'),\n            ),\n          ),\n          \"\"\"\nui.write_text(one(s,anchor,anchor+\"\\n          \"+card.rstrip()))\n","fmt":true},{"id":"integrate-qemu-virgl-253.sh","origin":{"path":".github/scripts/integrate-qemu-virgl-253.sh","ref":"858cf96da20ae07166ec866bf1a47d1bd88551c1","blob":"43dd96ca658863d0cb274453686a63b21bbd046e","heredocLine":96},"body":"p=Path(\"lib/features/runtime/presentation/runtime_tools_screen.dart\")\ns=p.read_text()\nanchor=\"_quickEnginePanel(),\"\ncard=\"\"\"Card(\n            child: ListTile(\n              leading: const Icon(Icons.memory),\n              title: Text(t('اختبار QEMU VirGL 253', 'Test QEMU VirGL 253')),\n              subtitle: Text(t('رسم Linux ضيف عبر Adreno؛ اختبار مستقل دون Wine',\n                  'Fixed Linux guest shader readback through Android EGL; no Wine or games')),\n              onTap: _busy ? null : () => _x11('testQemuVirgl253'),\n            ),\n          ),\"\"\"\np.write_text(one(s,anchor,anchor+\"\\n          \"+card))\n","fmt":true},{"id":"integrate-wine-virgl-254.sh","origin":{"path":".github/scripts/integrate-wine-virgl-254.sh","ref":"66ea9b7cc98abf91a2be4eadf1c2bf0d96e3113f","blob":"f3cb5d9493ffbbbf0bfef182e8a794fbc71ab9e6","heredocLine":228},"body":"p=Path(\"lib/features/runtime/presentation/runtime_tools_screen.dart\")\ns=p.read_text()\nanchor=\"_quickEnginePanel(),\"\ncard=\"\"\"Card(\n            child: ListTile(\n              leading: const Icon(Icons.memory),\n              title: Text(t('اختبار Wine D3D11 VirGL 254', 'Test Wine D3D11 VirGL 254')),\n              subtitle: Text(t('اختبار يدوي دون اتصال؛ 10 GiB مساحة و6 GiB ذاكرة متاحة',\n                  'Manual offline fixed Wine D3D11 probe; 10 GiB free disk, 6 GiB available RAM')),\n              onTap: _busy ? null : () => _x11('testWineVirgl254'),\n            ),\n          ),\"\"\"\np.write_text(one(s,anchor,anchor+\"\\n          \"+card))\n","fmt":true},{"id":"integrate-wine-virgl-255.sh","origin":{"path":".github/scripts/integrate-wine-virgl-255.sh","ref":"4b39472417d698d2af4d950401311db9eca034b8","blob":"6d388043cc2b306542093e3aa2c40616dce98d3b","heredocLine":278},"body":"p=Path(\"lib/features/runtime/presentation/runtime_tools_screen.dart\")\ns=p.read_text()\nanchor=\"_quickEnginePanel(),\"\ncard=\"\"\"Card(\n            child: ListTile(\n              leading: const Icon(Icons.memory),\n              title: Text(t('اختبار Wine VirGL 255 (FL10_1)', 'Test Wine VirGL 255 (FL10_1)')),\n              subtitle: Text(t('اختبار يدوي دون اتصال؛ 10 GiB مساحة و6 GiB ذاكرة متاحة',\n                  'Manual offline fixed Wine D3D11 probe; 10 GiB free disk, 6 GiB available RAM')),\n              onTap: _busy ? null : () => _x11('testWineVirgl255'),\n            ),\n          ),\"\"\"\np.write_text(one(s,anchor,anchor+\"\\n          \"+card))\n","fmt":true},{"id":"integrate-wine-virgl-256.sh","origin":{"path":".github/scripts/integrate-wine-virgl-256.sh","ref":"089b350ddbb559049d567aa60ac6b914332dad0e","blob":"b9277134efd524c1b5c97b6ff9147aaa4c624feb","heredocLine":92},"body":"p=Path(\"lib/features/runtime/presentation/runtime_tools_screen.dart\")\ns=p.read_text()\nanchor=\"_quickEnginePanel(),\"\ncard=\"\"\"Card(\n            child: ListTile(\n              leading: const Icon(Icons.memory),\n              title: Text(t('اختبار Wine VirGL 256 (FL10_1)', 'Test Wine VirGL 256 (FL10_1)')),\n              subtitle: Text(t('اختبار يدوي دون اتصال؛ 10 GiB مساحة و6 GiB ذاكرة متاحة',\n                  'Manual offline fixed Wine D3D11 probe; 10 GiB free disk, 6 GiB available RAM')),\n              onTap: _busy ? null : () => _x11('testWineVirgl256'),\n            ),\n          ),\"\"\"\np.write_text(one(s,anchor,anchor+\"\\n          \"+card))\n","fmt":true},{"id":"integrate-reviewed-vulkan-258.sh","origin":{"path":".github/scripts/integrate-reviewed-vulkan-258.sh","ref":"57c01b2aad3a42a00a4c298fb112ba582f987ca4","blob":"0f6795e80bf8d98e06bec23dd9789af929287b03","heredocLine":14},"body":"p=Path(\"lib/features/runtime/presentation/runtime_tools_screen.dart\")\ns=p.read_text()\n# Remove only the old card containing the exact diagnostic title and callback.\ni=s.index(\"'Vulkan execution test'\")\nassert s.count(\"'Vulkan execution test'\")==1\nmatches=list(re.finditer(r'(?m)^[ \\t]*Card\\(',s[:i]))\nstart=matches[-1].start()\nend=i+re.search(r'(?m)^[ \\t]*Card\\(',s[i:]).start()\nold=s[start:end]\nassert old.count(\"_x11('testAndroidVulkan')\")==1\nassert \"Wine, audio and display\" not in old\ns=s[:start]+s[end:]\na=\"_quickEnginePanel(),\"\nassert s.count(a)==1\ncard=\"\"\"          Card(child: ListTile(\n            leading: const Icon(Icons.memory),\n            title: Text(t('اختبار Vulkan 258', 'Vulkan execution test 258')),\n            subtitle: Text(t('فحص Vulkan الأصلي والذاكرة الخارجية؛ دون Wine أو ألعاب', 'Reviewed native Vulkan inventory and triangle; no Wine or games')),\n            trailing: _x11Operation == 'testAndroidVulkan' ? const CircularProgressIndicator() : const Icon(Icons.play_arrow),\n            onTap: _busy ? null : () => _x11('testAndroidVulkan'),\n          )),\"\"\"\ns=s.replace(a,a+\"\\n\"+card)\nassert s.count(\"_x11('testAndroidVulkan')\")==1\np.write_text(s)\n","fmt":true},{"id":"integrate-anonymous-memory-259b.sh","origin":{"path":".github/scripts/integrate-anonymous-memory-259b.sh","ref":"b5acf37c27791081f5651f76c13fc9fb80307a62","blob":"8918b340131c07979250b1ec75fb2d9ad0fa50c0","heredocLine":59},"body":"p=Path(\"lib/features/runtime/presentation/runtime_tools_screen.dart\")\ns=p.read_text()\na=\"_quickEnginePanel(),\"\ncard=\"\"\"          Card(child: ListTile(\n            leading: const Icon(Icons.verified_user),\n            title: Text(t('اختبار ذاكرة ARM64 المجهولة 259B', 'Test anonymous ARM64 memory 259B')),\n            subtitle: Text(t('دالة ثابتة فقط؛ دون تهيئة Windows أو تغيير الحماية', 'Fixed internal function only; no WineBoot or security policy changes')),\n            trailing: _x11Operation == 'testAnonMemory259' ? const CircularProgressIndicator() : const Icon(Icons.play_arrow),\n            onTap: _busy ? null : () => _x11('testAnonMemory259'),\n          )),\"\"\"\np.write_text(one(s,a,a+\"\\n\"+card))\n","fmt":true},{"id":"integrate-native-loader-260b.sh","origin":{"path":".github/scripts/integrate-native-loader-260b.sh","ref":"bc2a8239126f7649507a3d5282d9edc914fa2ec3","blob":"e36eb7119c0b2a42fb45237749b5741d66b568a8","heredocLine":5},"body":"p=Path(\"lib/features/runtime/presentation/runtime_tools_screen.dart\")\ns=p.read_text()\na=\"_quickEnginePanel(),\"\ncard=\"\"\"          Card(child: ListTile(\n            leading: const Icon(Icons.verified_user),\n            title: Text(t('اختبار محمل Wine الجديد 260B', 'Test native Wine loader 260B')),\n            subtitle: Text(t('عرض الإصدار فقط دون WineBoot أو تشغيل PE', 'Reviewed candidate version only; no WineBoot or PE execution')),\n            trailing: _x11Operation == 'testNativeWine260Version' ? const CircularProgressIndicator() : const Icon(Icons.play_arrow),\n            onTap: _busy ? null : () => _x11('testNativeWine260Version'),\n          )),\"\"\"\np.write_text(one(s,a,a+\"\\n\"+card))\n","fmt":true},{"id":"integrate-wine-runtime-263a.sh","origin":{"path":".github/scripts/integrate-wine-runtime-263a.sh","ref":"29cef9a915a0f954a10981eaf866d1b471cd0e69","blob":"fdeba78743796481dd002a3ce6744a2dd31b4eea","heredocLine":49},"body":"p=Path(\"lib/features/runtime/presentation/runtime_tools_screen.dart\")\ns=p.read_text()\ns=one(s,\"Test native Wine loader 260B\",\"Test native Wine loader (updated candidate)\")\ns=one(s,\"اختبار محمل Wine الجديد 260B\",\"اختبار إصدار محمل Wine المعدّل\")\ncard=\"\"\"          Card(child: ListTile(\n            leading: const Icon(Icons.verified_user),\n            title: Text(t('اختبار ربط مكتبات Wine 263A', 'Test Wine native linkage 263A')),\n            subtitle: Text(t('فحص البصمات والتحميل الديناميكي فقط', 'Verify bundled hashes and fixed native library loading; no WineBoot')),\n            trailing: _x11Operation == 'testWine263Linkage' ? const CircularProgressIndicator() : const Icon(Icons.play_arrow),\n            onTap: _busy ? null : () => _x11('testWine263Linkage'),\n          )),\"\"\"\np.write_text(one(s,\"_quickEnginePanel(),\",\"_quickEnginePanel(),\\n\"+card))\n","fmt":true},{"id":"integrate-wine-data-264a.sh","origin":{"path":".github/scripts/integrate-wine-data-264a.sh","ref":"6b598fbfb6d94b4f59c06b22a6667076b838c27a","blob":"45662ccaa3d602ee78e1e161b69ab7968f2297cc","heredocLine":3},"body":"p=Path(\"lib/features/runtime/presentation/runtime_tools_screen.dart\")\ns=p.read_text()\ncard=\"\"\"          Card(child: ListTile(\n            leading: const Icon(Icons.verified_user),\n            title: Text(t('تجهيز بيانات Windows 264A', 'Stage reviewed Windows data 264A')),\n            subtitle: Text(t('تحقق وتجهيز آمن للملفات فقط؛ لا تشغيل', 'Verify and stage bundled Windows data; no execution')),\n            trailing: _x11Operation == 'stageWine264Data' ? const CircularProgressIndicator() : const Icon(Icons.play_arrow),\n            onTap: _busy ? null : () => _x11('stageWine264Data'),\n          )),\"\"\"\np.write_text(one(s,\"_quickEnginePanel(),\",\"_quickEnginePanel(),\\n\"+card))\n","fmt":true},{"id":"integrate267.py","origin":{"path":"research/d3d11-readback/integrate267.py","ref":"44e5add8c2941de2f34cf1b1b6dc7e0a0dc5b242","blob":"708b008f65e3cbe96fb7f59193fb6ba4f8c96b9d","sourceLine":62},"body":"def apply_fragment():\n    screen = Path('lib/features/runtime/presentation/runtime_tools_screen.dart')\n    anchor = '_quickEnginePanel(),'\n    screen.write_text(once(screen.read_text(), anchor, anchor + \"\"\"\n          Card(child: ListTile(\n            leading: const Icon(Icons.palette),\n            title: Text(t('اختبار ألوان VirGL 267 (FL9_3)', 'VirGL color test 267 (FL9_3)')),\n            subtitle: Text(t('ثلاثة ألوان دون اتصال، 10 GiB مساحة و6 GiB ذاكرة متاحة',\n                'Offline RGB readback, 10 GiB disk and 6 GiB available RAM')),\n            onTap: _busy ? null : () => _x11('testWineVirgl267'),\n          )),\"\"\"))\napply_fragment()\n","fmt":false},{"id":"integrate268.py","origin":{"path":"research/d3d11-readback/integrate268.py","ref":"2536a016e206a33a6822f3ad75e850f8aa6d4352","blob":"1b81f7fc6139c754fc7036aecf65f3e7df9b464b","sourceLine":62},"body":"def apply_fragment():\n    screen = Path('lib/features/runtime/presentation/runtime_tools_screen.dart')\n    anchor = '_quickEnginePanel(),'\n    screen.write_text(once(screen.read_text(), anchor, anchor + \"\"\"\n          Card(child: ListTile(\n            leading: const Icon(Icons.change_history),\n            title: Text(t('اختبار مثلث VirGL 268 (FL9_3)', 'VirGL triangle test 268 (FL9_3)')),\n            subtitle: Text(t('رسم مثلث دون اتصال، 10 GiB مساحة و6 GiB ذاكرة متاحة',\n                'Offline triangle readback, 10 GiB disk and 6 GiB available RAM')),\n            onTap: _busy ? null : () => _x11('testWineVirgl268'),\n          )),\"\"\"))\napply_fragment()\n","fmt":false}]''')
NATIVE_ONLY = json.loads(r'''[{"path":".github/scripts/integrate-quad-229.sh","ref":"634ed4b11815db62529bdd7947d9066bec094585","blob":"2b75e91b36b056a1f795c2e2e1f92298f6b4b301","reason":"No Dart path, write or formatter; native-only."},{"path":".github/scripts/integrate-vulkan-host-inventory-257.sh","ref":"946b85ba0338c70b36d80cf9fdaa69cf07203fd8","blob":"d6015a8924e9e9d6b08f6a442542204834abefc1","reason":"No Dart path, write or formatter; native-only."},{"path":".github/scripts/restore-expired338.sh","ref":"07062a364cdfc9b327e533e92cdf26d9d4db2cfa","blob":"317629817ffd79c683f013fd0e4c50d77ea494a5","reason":"No Dart path, write or formatter; recovery of reviewed native assets only, inspected recovery snapshot."}]''')

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def one(s,a,b):
    if s.count(a)!=1:
        raise ValueError(f"Expected one historical source anchor (got {s.count(a)}): {a[:160]}")
    return s.replace(a,b,1)

def edit(p,a,b):
    p.write_text(one(p.read_text(),a,b))

def check_fragments():
    if not __debug__:
        raise ValueError("Do not run with Python optimization: reviewed source assertions required")
    for f in FRAGMENTS:
        if f.get("special"):
            continue
        tree=ast.parse(f["body"], filename=f["id"])
        for node in ast.walk(tree):
            if isinstance(node,(ast.Import,ast.ImportFrom,ast.Delete,ast.Global,ast.Nonlocal)):
                raise ValueError(f"Unexpected code in {f['id']}")
            if isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and node.func.id=="Path":
                if len(node.args)!=1 or not isinstance(node.args[0],ast.Constant) or node.args[0].value!=RUNTIME:
                    raise ValueError(f"Unexpected path in {f['id']}")
        compile(tree,f["id"],"exec")

def run(root,dart):
    root=Path(root).resolve(strict=True)
    runtime=root/RUNTIME
    if not runtime.is_file() or runtime.resolve()!=runtime:
        raise ValueError("Missing or symlinked historical runtime source")
    if not (root/".dart_tool/package_config.json").is_file():
        raise ValueError("Run pinned Flutter 3.50.2 pub get first, as original workflow did before first format")
    dart=shutil.which(str(dart))
    if not dart:
        raise ValueError("Pinned Dart executable missing")
    check_fragments()

    def scoped_path(p):
        if p != RUNTIME:
            raise ValueError("Out-of-scope path in historical excerpt")
        return runtime

    def digest_map():
        return {
            p.relative_to(root).as_posix():sha(p)
            for folder in (root/"lib",root/"test")
            for p in sorted(folder.rglob("*.dart"))
        }

    def fmt(*args):
        subprocess.run([dart,"format",*args],cwd=root,check=True)

    audit=[]
    for f in FRAGMENTS:
        old=sha(runtime)
        if f.get("special")=="format_brace":
            # Original 23:55:47 step: dart format ., then exactly one pair
            # of braces applied to the stop-test exception handling (job logs).
            fmt("lib","test")
            old_formatted=runtime.read_text()
            pre=digest_map()
            anchor="                                ? 'cancelWineGui180Live'\n                                : 'cancelFixedVmLiveBoot');\n                          } catch (error) {\n                            if (mounted)\n                              setState(() => _error = error.toString());\n                          }\n                        },\n                        child: Text(t('إيقاف الاختبار', 'Stop test'))),"
            replacement="                                ? 'cancelWineGui180Live'\n                                : 'cancelFixedVmLiveBoot');\n                          } catch (error) {\n                            if (mounted) {\n                              setState(() => _error = error.toString());\n                            }\n                          }\n                        },\n                        child: Text(t('إيقاف الاختبار', 'Stop test'))),"
            # Exact original unified-diff context; no fuzzy anchor.
            updated=one(old_formatted,anchor,replacement)
            assert re.sub(r"[\s{}]","",old_formatted)==re.sub(r"[\s{}]","",updated)
            assert updated.count("{")==old_formatted.count("{")+1
            assert updated.count("}")==old_formatted.count("}")+1
            runtime.write_text(updated)
            post=digest_map()
            assert pre.keys()==post.keys()
            assert [k for k in pre if pre[k]!=post[k]]==[RUNTIME]
            fmt(RUNTIME)
            audit.append({"id":f["id"],"before":old,"after":sha(runtime),"dart_files":digest_map()})
            continue
        # Only whitelisted path + literal historical transforms; original
        # native source assertions do not run because no native bytes are edited.
        env={"__builtins__":{"list":list},
             "Path":scoped_path,"one":one,"edit":edit,"once":one,
             "replace_once":one,"re":re}
        exec(compile(f["body"],f["id"],"exec"),env,env)
        if f.get("fmt"):
            fmt(RUNTIME)
        new=sha(runtime)
        if new==old:
            raise ValueError(f"{f['id']} did not change runtime source")
        audit.append({"id":f["id"],"origin":f["origin"],
                      "fragment_sha256":hashlib.sha256(f["body"].encode()).hexdigest(),
                      "before":old,"after":new,"formatted":f.get("fmt",False)})
    result={"job":ORIGINAL_JOB,"run":ORIGINAL_GENERATION,"head":ORIGINAL_HEAD,
            "scope":"Dart-only 228–268, not a full source replay or APK proof",
            "steps":audit,"native_only_exclusions":NATIVE_ONLY}
    print(json.dumps(result,ensure_ascii=False,indent=2))
    return result

def main():
    p=argparse.ArgumentParser()
    p.add_argument("root",type=Path,nargs="?")
    p.add_argument("--dart",default="dart")
    p.add_argument("--self-test",action="store_true")
    a=p.parse_args()
    if a.self_test:
        check_fragments()
        print("PF396_REPLAY_MID_FRAGMENTS_SYNTAX_OK",len(FRAGMENTS))
        return
    if a.root is None:
        p.error("historical source checkout required")
    run(a.root,a.dart)

if __name__=="__main__":
    main()

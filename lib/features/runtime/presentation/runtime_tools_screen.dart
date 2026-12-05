import 'package:material_ui/material_ui.dart';
import 'package:flutter/services.dart' show Clipboard, ClipboardData;
import '../../../core/runtime/runtime_bridge.dart';
import '../../../l10n/app_strings.dart';
import 'graphics_compatibility_screen.dart';

class RuntimeToolsScreen extends StatefulWidget {
  const RuntimeToolsScreen({super.key, required this.locale});
  final Locale locale;

  @override
  State<RuntimeToolsScreen> createState() => _RuntimeToolsScreenState();
}

class _RuntimeToolsScreenState extends State<RuntimeToolsScreen> {
  Map<String, dynamic>? _deviceInfo;
  Map<String, dynamic>? _box64Result;
  bool _loading = false;
  bool _testingWineVersion = false;
  String? _wineVersionResult;

  Future<void> _testWineVersion() async {
    if (_busy) return;
    setState(() {
      _testingWineVersion = true;
      _wineVersionResult = null;
    });
    try {
      final result = await RuntimeBridge.testWineVersionProbe();
      if (mounted) {
        setState(() => _wineVersionResult = result);
      }
    } catch (error) {
      if (mounted) {
        setState(() => _wineVersionResult = error.toString());
      }
    } finally {
      if (mounted) {
        setState(() => _testingWineVersion = false);
      }
    }
  }

  bool _testingX86 = false;
  String? _x86Result;

  Future<void> _testX86() async {
    if (_busy) return;
    setState(() { _testingX86 = true; _x86Result = null; });
    try {
      final result = await RuntimeBridge.testX86Probe();
      if (mounted) {
        setState(() => _x86Result = "${result['status']} | Exit: ${result['exitCode']}\n${result['output']}");
      }
    } catch (error) {
      if (mounted) {
        setState(() => _x86Result = error.toString());
      }
    } finally {
      if (mounted) {
        setState(() => _testingX86 = false);
      }
    }
  }

  bool _testingDebian = false;
  String? _debianResult;

  Future<void> _testDebian() async {
    if (_busy) return;
    setState(() { _testingDebian = true; _debianResult = null; });
    try {
      final result = await RuntimeBridge.testDebianProbe();
      if (mounted) {
        setState(() => _debianResult = result);
      }
    } catch (error) {
      if (mounted) {
        setState(() => _debianResult = error.toString());
      }
    } finally {
      if (mounted) {
        setState(() => _testingDebian = false);
      }
    }
  }
  bool _installingBox64 = false;
  bool _testingBox64 = false;
  Map<String, dynamic>? _box64TestResult;
  String? _error;
  bool _testingTools = false;
  List<Map<String, dynamic>> _toolResults = [];

  bool _downloadingWine = false;
  String? _wineOperation;
  Map<String, dynamic>? _wineResult;

  Future<void> _downloadWine({bool extract = false, bool test = false}) async {
    if (_busy) return;
    setState(() {
      _downloadingWine = true;
      _wineOperation = test ? "test" : extract ? "extract" : "download";
      _error = null;
      _wineResult = null;
    });
    try {
      final result = test ? await RuntimeBridge.testWine() : extract ? await RuntimeBridge.extractWine() : await RuntimeBridge.downloadWine();
      if (mounted) {
        setState(() => _wineResult = result);
      }
    } catch (error) {
      if (mounted) {
        setState(() => _error = error.toString());
      }
    } finally {
      if (mounted) {
        setState(() {
          _downloadingWine = false;
          _wineOperation = null;
        });
      }
    }
  }

  String? _x11Operation;
  Map<String, dynamic>? _x11Result;
  Duration? _lastDiagnosticDuration;
  bool get _busy => _x11Operation != null || _loading || _testingWineVersion || _testingX86 || _testingDebian || _installingBox64 || _testingBox64 || _testingTools || _downloadingWine;

  Future<void> _x11(String operation) async {
    if (_busy) return;
    final stopwatch = Stopwatch()..start();
    setState(() {
      _lastDiagnosticDuration = null;
      _x11Operation = operation;
      _x11Result = null;
      _error = null;
    });
    try {
      final result = await RuntimeBridge.x11(operation);
      if (mounted) {
        setState(() => _x11Result = result);
      }
    } catch (error) {
      if (mounted) {
        setState(() => _error = error.toString());
      }
    } finally {
      if (mounted) {
        stopwatch.stop();
        setState(() {
          _x11Operation = null;
          _lastDiagnosticDuration = stopwatch.elapsed;
        });
      }
    }
  }

  Future<void> _testTools() async {
    if (_busy) return;
    setState(() {
      _testingTools = true;
      _error = null;
      _toolResults = [];
    });
    try {
      final results = await RuntimeBridge.testRuntimeTools();
      if (mounted) {
        setState(() => _toolResults = results);
      }
    } catch (error) {
      if (mounted) {
        setState(() => _error = error.toString());
      }
    } finally {
      if (mounted) {
        setState(() => _testingTools = false);
      }
    }
  }

  String t(String ar, String en) => AppStrings.text(widget.locale, ar, en);

  Future<void> _inspectDevice() async {
    if (_busy) return;
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final info = await RuntimeBridge.getDeviceInfo();
      if (!mounted) return;
      setState(() => _deviceInfo = info);
    } catch (error) {
      if (!mounted) return;
      setState(() => _error = error.toString());
    } finally {
      if (mounted) {
        setState(() => _loading = false);
      }
    }
  }

  Future<void> _installBox64() async {
    if (_busy) return;
    setState(() {
      _installingBox64 = true;
      _error = null;
      _box64Result = null;
    });
    try {
      final result = await RuntimeBridge.installBox64();
      if (!mounted) return;
      setState(() => _box64Result = result);
    } catch (error) {
      if (!mounted) return;
      setState(() => _error = error.toString());
    } finally {
      if (mounted) {
        setState(() => _installingBox64 = false);
      }
    }
  }

  Future<void> _testBox64() async {
    if (_busy) return;
    setState(() {
      _testingBox64 = true;
      _error = null;
      _box64TestResult = null;
    });
    try {
      final result = await RuntimeBridge.testBox64();
      if (!mounted) return;
      setState(() => _box64TestResult = result);
    } catch (error) {
      if (!mounted) return;
      setState(() => _error = error.toString());
    } finally {
      if (mounted) {
        setState(() => _testingBox64 = false);
      }
    }
  }

  @override
  Widget build(BuildContext context) => ListView(
        padding: const EdgeInsets.all(18),
        children: [
          Text(t('مركز المحركات', 'Runtime center'),
              style: const TextStyle(fontSize: 24, fontWeight: FontWeight.bold)),
          const SizedBox(height: 8),
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(t('PlayForge Preview — وضع التطوير', 'PlayForge Preview — development mode'),
                      style: const TextStyle(fontSize: 17, fontWeight: FontWeight.bold)),
                  const SizedBox(height: 8),
                  Text(t('تشغيل الألعاب غير متاح بعد. اختبارات المحركات يدوية ومحدودة، ولا تعني نجاح توافق الألعاب.', 'Games are not available yet. Engine diagnostics are manual and limited; passing them does not establish game compatibility.')),
                  if (_busy) ...[
                    const SizedBox(height: 12),
                    const LinearProgressIndicator(),
                    const SizedBox(height: 8),
                    Text(t('عملية قيد التنفيذ. لا تبدأ اختباراً آخر. لإيقاف اختبار VM غادر التطبيق.', 'Operation running. Do not start another test. To stop the VM test, leave the app.')),
                  ],
                ],
              ),
            ),
          ),
          if (_x11Result != null) _diagnosticReport(),
          if (_error != null) Card(child: ListTile(
            leading: const Icon(Icons.error_outline, color: Colors.red),
            title: Text(t('تعذر تنفيذ العملية', 'Operation failed')),
            subtitle: SelectableText(_error!),
          )),
          const SizedBox(height: 12),
          Text(t('مسار Linux وWine التجريبي', 'Linux and Wine experimental path'),
              style: const TextStyle(fontSize: 18, fontWeight: FontWeight.bold)),
          Card(child: ListTile(
            leading: const Icon(Icons.folder_open),
            title: Text(t('استيراد حزمة اختبار Linux', 'Import Linux guest review archive')),
            subtitle: Text(t('اختر android-linux-guest-review.zip الأصلي دون فك الضغط. تحقق وحفظ فقط.', 'Select the original android-linux-guest-review.zip without unpacking. Verify and retain only.')),
            trailing: _x11Operation == 'importLinuxGuestReview' ? const CircularProgressIndicator() : const Icon(Icons.chevron_right),
            onTap: _busy ? null : () => _x11('importLinuxGuestReview'),
          )),
          Card(child: ListTile(
            leading: const Icon(Icons.verified_user),
            title: Text(t('فحص حزمة Linux المحفوظة', 'Verify retained Linux guest archive')),
            subtitle: Text(t('مطابقة بصمة الحزمة والنواة وملفات الإقلاع دون استخراج أو تشغيل.', 'Verify archive, kernel and firmware hashes without extraction or execution.')),
            trailing: _x11Operation == 'verifyLinuxGuestReview' ? const CircularProgressIndicator() : const Icon(Icons.search),
            onTap: _busy ? null : () => _x11('verifyLinuxGuestReview'),
          )),
          Card(child: ListTile(
            leading: const Icon(Icons.folder_copy),
            title: Text(t('تجهيز ملفات إقلاع Linux', 'Stage Linux guest boot files')),
            subtitle: Text(t('استخراج خمسة ملفات محددة وفحصها داخل مجلد خاص دون إقلاع أو تشغيل.', 'Extract five pinned files and verify them in private storage without booting or execution.')),
            trailing: _x11Operation == 'stageLinuxGuestReview' ? const CircularProgressIndicator() : const Icon(Icons.chevron_right),
            onTap: _busy ? null : () => _x11('stageLinuxGuestReview'),
          )),
          Card(child: ListTile(
            leading: const Icon(Icons.verified_user),
            title: Text(t('فحص جاهزية إقلاع Linux', 'Audit Linux guest boot readiness')),
            subtitle: Text(t('فحص النواة والمحرك والذاكرة والمساحة دون تشغيل النظام.', 'Verify kernel, engine, memory and storage without booting.')),
            trailing: _x11Operation == 'auditLinuxGuestReadiness' ? const CircularProgressIndicator() : const Icon(Icons.search),
            onTap: _busy ? null : () => _x11('auditLinuxGuestReadiness'),
          )),
          Card(child: ListTile(
            leading: const Icon(Icons.play_arrow),
            title: Text(t('اختبار إقلاع Linux الفعلي (يدوي)', 'Fixed Linux guest boot (manual)')),
            subtitle: Text(t('اختبار معزول بعد التأكيد، 512 MiB ودون قرص أو شبكة أو Wine. يتوقف عند مغادرة التطبيق.', 'Confirmed offline test, 512 MiB, no disk, network or Wine. Stops when leaving the app.')),
            trailing: _x11Operation == 'testFixedLinuxGuestBoot' ? const CircularProgressIndicator() : const Icon(Icons.play_arrow),
            onTap: _busy ? null : () => _x11('testFixedLinuxGuestBoot'),
          )),
          Card(child: ListTile(
            leading: const Icon(Icons.folder_open),
            title: Text(t('استيراد وتجهيز حزمة Wine VM', 'Import and stage Wine VM archive')),
            subtitle: Text(t('اختر fixed-wine-baseline.zip الأصلي. تحقق وتجهيز فقط.', 'Select the original fixed-wine-baseline.zip. Verify and stage only.')),
            trailing: _x11Operation == 'importVmWineReview' ? const CircularProgressIndicator() : const Icon(Icons.chevron_right),
            onTap: _busy ? null : () => _x11('importVmWineReview'),
          )),
          Card(child: ListTile(
            leading: const Icon(Icons.storage_outlined),
            title: Text(t('اختبار قرص Linux المباشر', 'Test direct Linux disk')),
            subtitle: Text(t('مسار Linux المثبت مرجعياً، قرص اختبار 1 MiB وذاكرة ضيف 512 MiB. تشغيل يدوي فقط.', 'Reference-tested Linux path, fixed 1 MiB disk and 512 MiB guest RAM. Manual only.')),
            trailing: _x11Operation == 'testFixedLinuxDiskBoot' ? const CircularProgressIndicator() : const Icon(Icons.play_arrow),
            onTap: _busy ? null : () => _x11('testFixedLinuxDiskBoot'),
          )),
          Card(child: ListTile(
            leading: const Icon(Icons.storage),
            title: Text(t('اختبار القرص الافتراضي الجديد', 'Test virtual disk snapshot')),
            subtitle: Text(t('فصل تنفيذ ROM عن قراءة BIOS وكتابة Snapshot. ملفات اختبار ثابتة، ويتوقف عند أول خطأ.', 'Isolate ROM execution, BIOS reads and snapshot writes. Fixed fixtures only; stops on first failure.')),
            trailing: _x11Operation == 'testFixedQemuDiskSnapshot' ? const CircularProgressIndicator() : const Icon(Icons.play_arrow),
            onTap: _busy ? null : () => _x11('testFixedQemuDiskSnapshot'),
          )),
          Card(child: ListTile(
            leading: const Icon(Icons.play_arrow),
            title: Text(t('اختبار تشغيل Wine وWindows CMD داخل Linux', 'Test Wine and Windows CMD inside Linux')),
            subtitle: Text(t('اختبار يدوي طويل، 5 GiB للضيف، دون شبكة أو قرص. توقف بمغادرة التطبيق.', 'Long manual offline test, 5 GiB guest RAM, no disk or network. Leave app to stop.')),
            trailing: _x11Operation == 'testFixedVmWineBoot' ? const CircularProgressIndicator() : const Icon(Icons.play_arrow),
            onTap: _busy ? null : () => _x11('testFixedVmWineBoot'),
          )),
          const SizedBox(height: 12),
          Card(child: ExpansionTile(
            leading: const Icon(Icons.build),
            title: Text(t('أدوات التشخيص المتقدمة', 'Advanced diagnostics')),
            subtitle: Text(t('المحركات والرسوميات والحزم القديمة', 'Engines, graphics and legacy packages')),
            maintainState: true,
            children: [
          Card(child: ListTile(
            leading: const Icon(Icons.verified_user),
            title: Text(t('اختبار إصدار Box64 المعتمد', 'Test pinned Box64 version')),
            subtitle: Text(t('اختبار يدوي للإصدار فقط، دون تشغيل Wine أو PRoot أو X11. الحماية تبقى مفعلة.', 'Manual version-only probe. No Wine, PRoot or X11 execution. Security remains enabled.')),
            trailing: _x11Operation == 'testPinnedBox64Version' ? const CircularProgressIndicator() : const Icon(Icons.play_arrow),
            onTap: _busy ? null : () => _x11('testPinnedBox64Version'),
          )),
          Card(child: ListTile(
            leading: const Icon(Icons.verified_user),
            title: Text(t('اختبار إصدار PRoot المعتمد', 'Test pinned PRoot version')),
            subtitle: Text(t('اختبار إصدار فقط مع التحقق من بصمة المحرك والمحمل؛ دون تشغيل نظام ضيف.', 'Version-only test with binary and loader hash verification; no guest execution.')),
            trailing: _x11Operation == 'testPinnedPRootVersion' ? const CircularProgressIndicator() : const Icon(Icons.play_arrow),
            onTap: _busy ? null : () => _x11('testPinnedPRootVersion'),
          )),
          Card(child: ListTile(
            leading: const Icon(Icons.verified_user),
            title: Text(t('اختبار Debian 12 المصغر المعتمد', 'Test pinned minimal Debian 12')),
            subtitle: Text(t('اختبار معماريّة النظام وإصداره من ملفات مرجعية؛ دون تشغيل Wine أو X11.', 'Verify architecture and Debian version from pinned files; no Wine or X11 execution.')),
            trailing: _x11Operation == 'testPinnedDebianProbe' ? const CircularProgressIndicator() : const Icon(Icons.play_arrow),
            onTap: _busy ? null : () => _x11('testPinnedDebianProbe'),
          )),
          Card(child: ListTile(
            leading: const Icon(Icons.verified_user),
            title: Text(t('اختبار تنفيذ x86_64 المعتمد', 'Test pinned x86_64 execution')),
            subtitle: Text(t('برنامج حسابي ثابت عبر Box64؛ دون تشغيل Wine أو X11.', 'Fixed arithmetic program via Box64; no Wine or X11 execution.')),
            trailing: _x11Operation == 'testPinnedX86Guest' ? const CircularProgressIndicator() : const Icon(Icons.play_arrow),
            onTap: _busy ? null : () => _x11('testPinnedX86Guest'),
          )),
          Card(child: ListTile(
            leading: const Icon(Icons.search),
            title: Text(t('تقرير جاهزية دمج Wine 11.0', 'Wine 11.0 integration inventory')),
            subtitle: Text(t('فحص وجود ملفات المسارين وتحديد الخطوة التالية دون تشغيل Wine أو تعديل الملفات.', 'Check both paths and identify the next step without executing Wine or modifying files.')),
            trailing: _x11Operation == 'auditWineIntegration' ? const CircularProgressIndicator() : const Icon(Icons.chevron_right),
            onTap: _busy ? null : () => _x11('auditWineIntegration'),
          )),
          Card(child: ListTile(
            leading: const Icon(Icons.verified_user),
            title: Text(t('اختبار الربط الديناميكي وإصدار Wine 11.0', 'Test dynamic bridge and Wine 11.0 version')),
            subtitle: Text(t('نسخة اختبار مستقلة من المكتبات المعتمدة؛ لا تهيئة Windows ولا X11.', 'Separate verified diagnostic workspace; no Windows initialization or X11.')),
            trailing: _x11Operation == 'testWine11VersionBridge' ? const CircularProgressIndicator() : const Icon(Icons.play_arrow),
            onTap: _busy ? null : () => _x11('testWine11VersionBridge'),
          )),
          Card(child: ListTile(
            leading: const Icon(Icons.verified_user),
            title: Text(t('اختبار تهيئة Windows عبر Wine 11.0', 'Test Wine 11.0 Windows prefix')),
            subtitle: Text(t('يفحص توافق الذاكرة أولاً. عند نجاحه فقط يجهز بيئة Windows جديدة (3.5 GiB مساحة حرة).', 'Checks memory compatibility first. Stages a fresh Windows workspace only if permitted (3.5 GiB free).')),
            trailing: _x11Operation == 'testWine11HeadlessPrefix' ? const CircularProgressIndicator() : const Icon(Icons.play_arrow),
            onTap: _busy ? null : () => _x11('testWine11HeadlessPrefix'),
          )),
          Card(child: ListTile(
            leading: const Icon(Icons.verified_user),
            title: Text(t('فحص ذاكرة Windows وسبب فشل ntdll', 'Audit Windows memory and ntdll failure')),
            subtitle: Text(t('فحص مساحة الذاكرة والملفات الموجودة دون إعادة التهيئة أو تشغيل Wine.', 'Inspect memory page size and existing files without reinitializing or running Wine.')),
            trailing: _x11Operation == 'auditWine11PrefixMemory' ? const CircularProgressIndicator() : const Icon(Icons.search),
            onTap: _busy ? null : () => _x11('auditWine11PrefixMemory'),
          )),
          Card(child: ListTile(
            leading: const Icon(Icons.verified_user),
            title: Text(t('فحص mprotect داخل Box64 وPRoot', 'Audit guest mprotect through Box64 and PRoot')),
            subtitle: Text(t('اختبار ذاكرة مصغر دون تشغيل Wine أو تغيير إعدادات الحماية.', 'Small memory diagnostic without running Wine or changing security settings.')),
            trailing: _x11Operation == 'auditWine11GuestMemory' ? const CircularProgressIndicator() : const Icon(Icons.search),
            onTap: _busy ? null : () => _x11('auditWine11GuestMemory'),
          )),
          Card(child: ListTile(
            leading: const Icon(Icons.verified_user),
            title: Text(t('اختبار WineServer الأصلي لأندرويد', 'Test native Android WineServer')),
            subtitle: Text(t('عرض الإصدار فقط عبر Android Bionic دون Box64 أو PRoot أو تهيئة Windows.', 'Version only via Android Bionic; no Box64, PRoot or Windows initialization.')),
            trailing: _x11Operation == 'testNativeWineServerVersion' ? const CircularProgressIndicator() : const Icon(Icons.play_arrow),
            onTap: _busy ? null : () => _x11('testNativeWineServerVersion'),
          )),
          Card(child: ListTile(
            leading: const Icon(Icons.verified_user),
            title: Text(t('اختبار Wine Loader الأصلي لأندرويد', 'Test native Android Wine loader')),
            subtitle: Text(t('فحص ربط ntdll وعرض الإصدار فقط دون تهيئة Windows.', 'Verify ntdll loading and version only; no Windows initialization.')),
            trailing: _x11Operation == 'testNativeWineLoaderVersion' ? const CircularProgressIndicator() : const Icon(Icons.play_arrow),
            onTap: _busy ? null : () => _x11('testNativeWineLoaderVersion'),
          )),
          Card(child: ListTile(
            leading: const Icon(Icons.folder_open),
            title: Text(t('استيراد حزمة Windows ARM64 الأصلية', 'Import native ARM64 Windows data')),
            subtitle: Text(t('اختر ملف ZIP المراجع. حفظ وفحص فقط دون استخراج أو تهيئة.', 'Select the reviewed ZIP. Retain and verify only; no extraction or initialization.')),
            trailing: _x11Operation == 'importNativePrefixData' ? const CircularProgressIndicator() : const Icon(Icons.chevron_right),
            onTap: _busy ? null : () => _x11('importNativePrefixData'),
          )),
          Card(child: ListTile(
            leading: const Icon(Icons.verified_user),
            title: Text(t('فحص حزمة Windows ARM64 المحفوظة', 'Verify retained ARM64 Windows data')),
            subtitle: Text(t('مطابقة بصمة الحزمة وملفاتها دون تشغيلها.', 'Verify archive and member hashes without execution.')),
            trailing: _x11Operation == 'verifyNativePrefixData' ? const CircularProgressIndicator() : const Icon(Icons.search),
            onTap: _busy ? null : () => _x11('verifyNativePrefixData'),
          )),
          Card(child: ListTile(
            leading: const Icon(Icons.folder_copy),
            title: Text(t('تجهيز ملفات Windows ARM64 الأصلية', 'Stage native ARM64 Windows data')),
            subtitle: Text(t('نسخ وفحص معزول؛ يحتاج نحو 1.2 غيغابايت حرة. لا تهيئة أو تشغيل.', 'Inert copy and verification; allow about 1.2 GB free. No initialization or execution.')),
            trailing: _x11Operation == 'stageNativePrefixData' ? const CircularProgressIndicator() : const Icon(Icons.chevron_right),
            onTap: _busy ? null : () => _x11('stageNativePrefixData'),
          )),
          Card(child: ListTile(
            leading: const Icon(Icons.verified_user),
            title: Text(t('فحص جاهزية Windows بالمحرك الأصلي', 'Native Windows readiness preflight')),
            subtitle: Text(t('فحص الملفات وتوافق الذاكرة مباشرة عبر Android Bionic دون تهيئة Windows.', 'Verify staged files and native Bionic memory compatibility without Windows initialization.')),
            trailing: _x11Operation == 'auditNativePrefixReadiness' ? const CircularProgressIndicator() : const Icon(Icons.search),
            onTap: _busy ? null : () => _x11('auditNativePrefixReadiness'),
          )),
          Card(child: ListTile(
            leading: const Icon(Icons.memory),
            title: Text(t('فحص إصدار QEMU TCI الأصلي', 'Native QEMU TCI version check')),
            subtitle: Text(t('فحص المحرك المراجع دون إقلاع أي نظام ضيف.', 'Reviewed engine version only; no guest boot.')),
            trailing: _x11Operation == 'testQemuTciVersion' ? const CircularProgressIndicator() : const Icon(Icons.search),
            onTap: _busy ? null : () => _x11('testQemuTciVersion'),
          )),
          Card(child: ListTile(
            leading: const Icon(Icons.calculate),
            title: Text(t('اختبار محاكاة تعليمات x86', 'QEMU TCI x86 arithmetic test')),
            subtitle: Text(t('اختبار حسابي ثابت ومعزول دون Windows أو شبكة.', 'Fixed offline arithmetic test; no Windows or network.')),
            trailing: _x11Operation == 'testQemuTciArithmetic' ? const CircularProgressIndicator() : const Icon(Icons.play_arrow),
            onTap: _busy ? null : () => _x11('testQemuTciArithmetic'),
          )),
          Card(child: ListTile(
            leading: const Icon(Icons.memory),
            title: Text(t('اختبار محاكاة x86 وx64', 'QEMU TCI 16/32/64-bit guest modes')),
            subtitle: Text(t('اختبار الأوضاع والذاكرة وإدارة مراجع وحدات DLL المدمجة.', 'Fixed guest modes, memory and embedded DLL module reference tests.')),
            trailing: _x11Operation == 'testQemuTciModes' ? const CircularProgressIndicator() : const Icon(Icons.play_arrow),
            onTap: _busy ? null : () => _x11('testQemuTciModes'),
          )),
          Card(child: ListTile(
            leading: const Icon(Icons.settings),
            title: Text(t('توافق الرسوميات والمحركات', 'Graphics and engine compatibility')),
            subtitle: Text(t('عرض التعريف النشط والمرشحين وحالة التوافق', 'View active driver, candidates and compatibility status')),
            trailing: const Icon(Icons.chevron_right),
            onTap: _busy ? null : () {
              final report = _x11Result?['message']?.toString();
              Navigator.of(context).push(MaterialPageRoute<void>(
                builder: (_) => GraphicsCompatibilityScreen(
                  locale: widget.locale,
                  nativeReport: report != null && report.startsWith('ANDROID VULKAN BASELINE') ? report : null,
                ),
              ));
            },
          )),
          Card(
            child: Column(
              children: [
                ListTile(
                  leading: const Icon(Icons.download),
                  title: Text(t('تنزيل حزمة Wine 11.0', 'Download Wine 11.0 candidate')),
                  subtitle: Text(t('596 ميغابايت تقريباً؛ يفتح GitHub وقد يتطلب تسجيل الدخول', 'About 596 MB; opens GitHub and may require sign-in')),
                  onTap: _busy ? null : () => _x11('openWine11CandidateDownload'),
                ),
                ListTile(
                  leading: const Icon(Icons.folder_open),
                  title: Text(t('استيراد حزمة Wine 11.0', 'Import Wine 11.0 candidate')),
                  subtitle: Text(t('اختر ملف ZIP الأصلي دون فك الضغط. تحقق من البصمة وحفظ مستقل فقط.', 'Select the original ZIP without unpacking. Verification and separate storage only.')),
                  trailing: _x11Operation == 'importWine11Candidate' ? const CircularProgressIndicator() : const Icon(Icons.chevron_right),
                  onTap: _busy ? null : () => _x11('importWine11Candidate'),
                ),
                ListTile(
                  leading: const Icon(Icons.verified_user),
                  title: Text(t('التحقق من حزمة Wine 11.0 المحفوظة', 'Verify stored Wine 11.0 candidate')),
                  subtitle: Text(t('لا استخراج أو تفعيل أو تشغيل للمحرك الجديد', 'No extraction, activation or execution of the new engine')),
                  trailing: _x11Operation == 'verifyWine11Candidate' ? const CircularProgressIndicator() : const Icon(Icons.chevron_right),
                  onTap: _busy ? null : () => _x11('verifyWine11Candidate'),
                ),
                ListTile(
                  leading: const Icon(Icons.inventory_2),
                  title: Text(t('استخراج وفحص مكونات Wine 11.0', 'Stage and verify Wine 11.0 components')),
                  subtitle: Text(t('فك ZIP الخارجي والتحقق من المكونات دون تثبيت أو تشغيل. يحتاج مساحة إضافية.', 'Unpack the outer ZIP and verify components without installing or running. Requires extra storage.')),
                  trailing: _x11Operation == 'stageWine11Candidate' ? const CircularProgressIndicator() : const Icon(Icons.chevron_right),
                  onTap: _busy ? null : () => _x11('stageWine11Candidate'),
                ),
                ListTile(
                  leading: const Icon(Icons.archive_outlined),
                  title: Text(t('استخراج وفحص الملفات الداخلية لـ Wine 11.0', 'Review Wine 11.0 internal files')),
                  subtitle: Text(t('استخراج غير تنفيذي منفصل وفحص ELF وPE. يحتاج عدة غيغابايت إضافية.', 'Inert separate extraction and ELF/PE inspection. Requires several extra GB.')),
                  trailing: _x11Operation == 'reviewWine11Nested' ? const CircularProgressIndicator() : const Icon(Icons.chevron_right),
                  onTap: _busy ? null : () => _x11('reviewWine11Nested'),
                ),
                ListTile(
                  leading: const Icon(Icons.fact_check_outlined),
                  title: Text(t('فحص روابط واعتماديات Wine 11.0', 'Audit Wine 11.0 virtual links and ELF dependencies')),
                  subtitle: Text(t('فحص SHA256 والروابط الافتراضية واعتماديات ELF دون إنشاء روابط أو تشغيل.', 'Recheck SHA256, virtual links and ELF names without creating links or executing.')),
                  trailing: _x11Operation == 'auditWine11Links' ? const CircularProgressIndicator() : const Icon(Icons.chevron_right),
                  onTap: _busy ? null : () => _x11('auditWine11Links'),
                ),
                ListTile(
                  leading: const Icon(Icons.folder_open),
                  title: Text(t('استيراد حزمة المكتبات الإضافية Wine 11.0', 'Import Wine 11.0 base supplement')),
                  subtitle: Text(t('اختر ملف ZIP الأصلي ARM64 ثم AMD64 دون فك الضغط. حفظ معزول فقط.', 'Select original ARM64 then AMD64 ZIP without unpacking. Quarantine only.')),
                  trailing: _x11Operation == 'importWine11Supplement' ? const CircularProgressIndicator() : const Icon(Icons.chevron_right),
                  onTap: _busy ? null : () => _x11('importWine11Supplement'),
                ),
                ListTile(
                  leading: const Icon(Icons.fact_check_outlined),
                  title: Text(t('فحص خطة بيئة Wine 11.0 وGLIBC', 'Audit Wine 11.0 layout plan and GLIBC')),
                  subtitle: Text(t('فحص خطة المسارات والمكتبات والرموز دون إنشاء بيئة تنفيذية.', 'Read-only layout, dependency and GNU version inspection.')),
                  trailing: _x11Operation == 'auditWine11Combined' ? const CircularProgressIndicator() : const Icon(Icons.chevron_right),
                  onTap: _busy ? null : () => _x11('auditWine11Combined'),
                ),
                ListTile(
                  leading: const Icon(Icons.inventory_2),
                  title: Text(t('تجهيز نسخة ملفات Wine 11.0 المعزولة', 'Stage inert Wine 11.0 file layout')),
                  subtitle: Text(t('نسخ معزول بلا صلاحيات تنفيذ أو روابط؛ يحتاج نحو 2.6 غيغابايت مساحة إضافية.', 'Separate non-executable copy; no links. Requires about 2.6 GB additional space.')),
                  trailing: _x11Operation == 'stageWine11InertLayout' ? const CircularProgressIndicator() : const Icon(Icons.chevron_right),
                  onTap: _busy ? null : () => _x11('stageWine11InertLayout'),
                ),
              ],
            ),
          ),
          Card(child: ListTile(
            leading: const Icon(Icons.speed),
            title: Text(t('اختبار رسوميات Android', 'Android graphics test')),
            subtitle: Text(t('اختبار OpenGL ES وقراءة دعم Vulkan دون تشغيل X11', 'OpenGL ES pixel test and advertised Vulkan support; no X11')),
            trailing: _x11Operation == 'testAndroidGraphics' ? const CircularProgressIndicator() : const Icon(Icons.play_arrow),
            onTap: _busy ? null : () => _x11('testAndroidGraphics'),
          )),
          Card(child: ListTile(
            leading: const Icon(Icons.memory),
            title: Text(t('اختبار Vulkan الفعلي', 'Vulkan execution test')),
            subtitle: Text(t('رسم مثلث واختبار قدرات Vulkan دون X11', 'Render a triangle and inspect Vulkan capabilities; no X11')),
            trailing: _x11Operation == 'testAndroidVulkan' ? const CircularProgressIndicator() : const Icon(Icons.play_arrow),
            onTap: _busy ? null : () => _x11('testAndroidVulkan'),
          )),
          Card(child: ListTile(
            leading: const Icon(Icons.inventory_2),
            title: Text(t('فحص مكتبات Wine والصوت والعرض', 'Wine, audio and display library inventory')),
            subtitle: Text(t('قراءة الملفات الموجودة دون تشغيل المحركات', 'Inspect library presence without guest execution')),
            trailing: _x11Operation == 'reviewWineLibraries' ? const CircularProgressIndicator() : const Icon(Icons.chevron_right),
            onTap: _busy ? null : () => _x11('reviewWineLibraries'),
          )),
          Card(
            child: ListTile(
              leading: const Icon(Icons.play_circle_outline),
              title: Text(t('اختبار Wine وWineServer', 'Wine and WineServer version probes')),
              subtitle: SelectableText(_wineVersionResult ?? t('اختبار المحرك والخادم دون تهيئة Windows', 'Test Wine and server without prefix initialization')),
              trailing: _testingWineVersion ? const CircularProgressIndicator() : const Icon(Icons.play_arrow),
              onTap: _busy ? null : _testWineVersion,
            ),
          ),
          Card(
            child: ListTile(
              leading: const Icon(Icons.play_circle_outline),
              title: Text(t('اختبار تنفيذ x86_64', 'x86_64 execution probe')),
              subtitle: SelectableText(_x86Result ?? t('برنامج تشخيصي ثابت — رمز الخروج المتوقع 42', 'Fixed diagnostic — expected exit 42')),
              trailing: _testingX86 ? const CircularProgressIndicator() : const Icon(Icons.play_arrow),
              onTap: _busy ? null : _testX86,
            ),
          ),
          Card(
            child: ListTile(
              leading: const Icon(Icons.play_circle_outline),
              title: Text(t('اختبار تشغيل Debian 12', 'Debian 12 execution probe')),
              subtitle: SelectableText(_debianResult ?? t('اختبار البيئة الموجودة دون إعادة تنزيل', 'Test existing rootfs without downloading')),
              trailing: _testingDebian ? const CircularProgressIndicator() : const Icon(Icons.play_arrow),
              onTap: _busy ? null : _testDebian,
            ),
          ),
          Card(
            child: ListTile(
              leading: const Icon(Icons.phone_android),
              title: Text(t('فحص توافق الجهاز', 'Inspect device compatibility')),
              subtitle: Text(t('قراءة معمارية المعالج وإصدار أندرويد ومسارات التطبيق',
                  'Read CPU ABI, Android version, and app runtime paths')),
              trailing: _loading
                  ? const SizedBox(width: 22, height: 22,
                      child: CircularProgressIndicator(strokeWidth: 2))
                  : const Icon(Icons.chevron_right),
              onTap: _busy ? null : _inspectDevice,
            ),
          ),
          Card(
            child: ListTile(
              leading: const Icon(Icons.memory),
              title: const Text('Box64'),
              subtitle: Text(t('تنزيل وتثبيت حزمة Android ARM64 والتحقق من سلامتها',
                  'Download and checksum-verify the Android ARM64 package')),
              trailing: _installingBox64
                  ? const SizedBox(width: 22, height: 22,
                      child: CircularProgressIndicator(strokeWidth: 2))
                  : const Icon(Icons.download),
              onTap: _busy ? null : _installBox64,
            ),
          ),
          Card(
            child: ListTile(
              leading: const Icon(Icons.play_circle_outline),
              title: Text(t('اختبار تشغيل Box64', 'Test Box64 execution')),
              subtitle: Text(t(
                'تشغيل Box64 بالأمر --version والتحقق من نتيجة التنفيذ',
                'Run Box64 with --version and inspect the execution result',
              )),
              trailing: _testingBox64
                  ? const SizedBox(width: 22, height: 22,
                      child: CircularProgressIndicator(strokeWidth: 2))
                  : const Icon(Icons.play_arrow),
              onTap: _busy ? null : _testBox64,
            ),
          ),
          Card(
            child: ListTile(
              leading: const Icon(Icons.play_circle_outline),
              title: Text(t('اختبار PRoot وZstandard', 'Test PRoot and Zstandard')),
              subtitle: Text(t('فحص تشغيل الأدوات وإصداراتها', 'Check tool execution and versions')),
              trailing: _testingTools
                  ? const SizedBox(width: 22, height: 22, child: CircularProgressIndicator(strokeWidth: 2))
                  : const Icon(Icons.play_arrow),
              onTap: _busy ? null : _testTools,
            ),
          ),
          for (final result in _toolResults)
            Card(
              child: ListTile(
                title: Text(result['name'].toString()),
                subtitle: SelectableText("${result['status']} | Exit: ${result['exitCode']}\n${result['output']}"),
              ),
            ),
          if (_box64TestResult != null)
            Card(
              child: ListTile(
                leading: Icon(
                  _box64TestResult!['status'] == 'success'
                      ? Icons.check_circle
                      : Icons.error_outline,
                  color: _box64TestResult!['status'] == 'success'
                      ? Colors.green
                      : Colors.red,
                ),
                title: Text(t('نتيجة اختبار Box64', 'Box64 test result')),
                subtitle: SelectableText(
                  "${_box64TestResult!['message']}\nStatus: ${_box64TestResult!['status']}\nExit code: ${_box64TestResult!['exitCode']}\n${_box64TestResult!['output'] ?? ''}",
                ),
              ),
            ),
          if (_box64Result != null)
            Card(
              child: ListTile(
                leading: const Icon(Icons.verified_outlined, color: Colors.green),
                title: Text(t('تم تثبيت ملفات Box64 والتحقق منها',
                    'Box64 files installed and verified')),
                subtitle: SelectableText(
                    '${_box64Result!['message']}\n${_box64Result!['path']}'),
              ),
            ),
          if (_deviceInfo != null) ...[
            const SizedBox(height: 8),
            Text(t('معلومات الجهاز', 'Device information'),
                style: const TextStyle(fontSize: 18, fontWeight: FontWeight.bold)),
            _detail(t('اختبار NDK', 'NDK probe'),
                _deviceInfo!['nativeProbe']?.toString() ?? '-'),
            _detail(t('اختبار العملية الأصلية', 'Native process probe'),
                _deviceInfo!['processProbe']?.toString() ?? '-'),
            _detail(t('اختبار إصدار PRoot', 'PRoot version probe'),
                _deviceInfo!['prootVersionProbe']?.toString() ?? '-'),
            _detail(t('اختبار إصدار Box64', 'Box64 version probe'),
                _deviceInfo!['box64VersionProbe']?.toString() ?? '-'),
            _detail(t('الشركة', 'Manufacturer'),
                _deviceInfo!['manufacturer']?.toString() ?? '-'),
            _detail(t('الجهاز', 'Model'), _deviceInfo!['model']?.toString() ?? '-'),
            _detail(t('إصدار أندرويد', 'Android version'),
                '${_deviceInfo!['androidVersion']} (API ${_deviceInfo!['sdkInt']})'),
            _detail(t('المعمارية الأساسية', 'Primary ABI'),
                _deviceInfo!['primaryAbi']?.toString() ?? '-'),
            _detail(t('المعماريات المدعومة', 'Supported ABIs'),
                (_deviceInfo!['supportedAbis'] as List<dynamic>).join(', ')),
            _detail(t('مسار المكتبات', 'Native library path'),
                _deviceInfo!['nativeLibraryDir']?.toString() ?? '-'),
            _detail(t('مسار بيانات التطبيق', 'App data path'),
                _deviceInfo!['filesDir']?.toString() ?? '-'),
          ],
          const SizedBox(height: 12),
          Card(
            child: ListTile(
              leading: const Icon(Icons.window),
              title: Text(t('تنزيل Wine وDebian 12', 'Download Wine and Debian 12')),
              subtitle: Text(t('حزمة 251 ميغابايت مع التحقق من سلامتها', '251 MB checksum-verified archive')),
              trailing: _wineOperation == "download"
                  ? const CircularProgressIndicator()
                  : const Icon(Icons.download),
              onTap: _busy ? null : () => _downloadWine(),
            ),
          ),
          Card(
            child: ListTile(
              leading: const Icon(Icons.inventory_2),
              title: Text(t('استخراج Wine وDebian', 'Extract Wine and Debian')),
              subtitle: Text(t('استخدام الحزمة المحفوظة دون إعادة تنزيل', 'Reuse the verified local archive')),
              trailing: _wineOperation == 'extract' ? const CircularProgressIndicator() : null,
              onTap: _busy ? null : () => _downloadWine(extract: true),
            ),
          ),
          Card(
            child: ListTile(
              leading: const Icon(Icons.play_circle_outline),
              title: Text(t('اختبار تشغيل Wine', 'Test Wine execution')),
              subtitle: Text(t('اختبار WineServer وتهيئة Windows وقد يستغرق عدة دقائق', 'Test WineServer and initialize Windows; may take several minutes')),
              trailing: _wineOperation == 'test' ? const CircularProgressIndicator() : null,
              onTap: _busy ? null : () => _downloadWine(test: true),
            ),
          ),
          if (_wineResult != null)
            Card(child: ListTile(
              title: Text(_wineResult!['status'].toString()),
              subtitle: SelectableText(_wineResult!['message'].toString()),
            )),
          Card(child: ListTile(
            leading: const Icon(Icons.security),
            title: Text(t('فحص سلامة الحزم دون تشغيلها', 'Read-only runtime integrity audit')),
            trailing: _x11Operation == 'auditRuntime' ? const CircularProgressIndicator() : null,
            onTap: _busy ? null : () => _x11('auditRuntime'),
          )),
          for (final operation in ['downloadX11', 'extractX11', 'testX11'])
            Card(child: ListTile(
              leading: const Icon(Icons.window),
              title: Text(operation == 'downloadX11' ? t('تنزيل X11 (633 ميغابايت)', 'Download X11 (633 MB)') : operation == 'extractX11' ? t('استخراج X11', 'Extract X11') : t('اختبار خادم X11', 'Test X11 server')),
              trailing: _x11Operation == operation ? const CircularProgressIndicator() : null,
              onTap: _busy ? null : () => _x11(operation),
            )),
            ],
          )),
          _item(Icons.inventory_2, t('الحاويات — غير متاحة بعد', 'Containers — not available yet'),
              t('بيئة مستقلة لكل لعبة — قيد التطوير', 'Per-game isolation — planned')),
          _item(Icons.speed, t('ملفات الأداء — غير متاحة بعد', 'Performance profiles — not available yet'),
              t('تتطلب محرك ألعاب مستقراً وقياسات فعلية', 'Requires a stable game engine and real measurements')),
        ],
      );

  Widget _diagnosticReport() {
    final report = _x11Result!['message']?.toString() ?? _x11Result.toString();
    final elapsed = _lastDiagnosticDuration;
    return Card(child: Padding(
      padding: const EdgeInsets.all(16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(t('آخر تقرير تشخيصي', 'Latest diagnostic report'),
              style: const TextStyle(fontSize: 17, fontWeight: FontWeight.bold)),
          if (elapsed != null)
            Text('${t('مدة العملية', 'Operation duration')}: ${elapsed.inSeconds} s'),
          TextButton.icon(
            onPressed: () async {
              await Clipboard.setData(ClipboardData(text: report));
              if (!mounted) return;
              ScaffoldMessenger.of(context).showSnackBar(SnackBar(
                content: Text(t('تم نسخ التقرير', 'Report copied')),
              ));
            },
            icon: const Icon(Icons.copy),
            label: Text(t('نسخ التقرير كاملاً', 'Copy full report')),
          ),
          ExpansionTile(
            title: Text(t('عرض التقرير', 'View report')),
            children: [Padding(
              padding: const EdgeInsets.all(8),
              child: SelectableText(report),
            )],
          ),
        ],
      ),
    ));
  }

  Widget _detail(String title, String value) => Card(
        child: ListTile(dense: true, title: Text(title), subtitle: SelectableText(value)),
      );

  Widget _item(IconData icon, String title, String subtitle) => Card(
        child: ListTile(leading: Icon(icon), title: Text(title), subtitle: Text(subtitle)),
      );
}

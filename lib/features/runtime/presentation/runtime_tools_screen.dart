import 'package:material_ui/material_ui.dart';
import '../../../core/runtime/runtime_bridge.dart';
import '../../../l10n/app_strings.dart';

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
  bool _installingBox64 = false;
  String? _error;

  String t(String ar, String en) => AppStrings.text(widget.locale, ar, en);

  Future<void> _inspectDevice() async {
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
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _installBox64() async {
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
      if (mounted) setState(() => _installingBox64 = false);
    }
  }

  @override
  Widget build(BuildContext context) => ListView(
        padding: const EdgeInsets.all(18),
        children: [
          Text(t('بيئة التشغيل', 'Runtime environment'),
              style: const TextStyle(fontSize: 22, fontWeight: FontWeight.bold)),
          const SizedBox(height: 12),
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
              onTap: _loading ? null : _inspectDevice,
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
              onTap: _installingBox64 ? null : _installBox64,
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
          if (_error != null)
            Card(
              child: ListTile(
                leading: const Icon(Icons.error_outline, color: Colors.red),
                title: Text(t('تعذر تنفيذ العملية', 'Operation failed')),
                subtitle: SelectableText(_error!),
              ),
            ),
          if (_deviceInfo != null) ...[
            const SizedBox(height: 8),
            Text(t('معلومات الجهاز', 'Device information'),
                style: const TextStyle(fontSize: 18, fontWeight: FontWeight.bold)),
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
          _item(Icons.window, 'Wine',
              t('طبقة توافق لتطبيقات Windows', 'Windows compatibility layer')),
          _item(Icons.inventory_2, t('الحاويات', 'Containers'),
              t('بيئة مستقلة لكل لعبة', 'Isolated environment per game')),
          _item(Icons.speed, t('الأداء', 'Performance'),
              t('ملفات إعدادات لكل لعبة', 'Per-game configuration profiles')),
          Card(
            child: ListTile(
              leading: const Icon(Icons.info_outline, color: Colors.amber),
              title: Text(t('اختبار تشغيل Box64 لم يكتمل بعد',
                  'Box64 execution test is not complete yet')),
              subtitle: Text(t(
                'هذه الخطوة تثبت الملفات وتتحقق من SHA-256 فقط. لم نثبت بعد أن Android يسمح بتشغيل الملف التنفيذي.',
                'This step installs files and verifies SHA-256 only. Android execution permission has not yet been proven.',
              )),
            ),
          ),
        ],
      );

  Widget _detail(String title, String value) => Card(
        child: ListTile(dense: true, title: Text(title), subtitle: SelectableText(value)),
      );

  Widget _item(IconData icon, String title, String subtitle) => Card(
        child: ListTile(leading: Icon(icon), title: Text(title), subtitle: Text(subtitle)),
      );
}

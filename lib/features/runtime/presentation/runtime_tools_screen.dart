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
  bool _loading = false;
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

  @override
  Widget build(BuildContext context) => ListView(
        padding: const EdgeInsets.all(18),
        children: [
          Text(
            t('بيئة التشغيل', 'Runtime environment'),
            style: const TextStyle(fontSize: 22, fontWeight: FontWeight.bold),
          ),
          const SizedBox(height: 12),
          Card(
            child: ListTile(
              leading: const Icon(Icons.phone_android),
              title: Text(t('فحص توافق الجهاز', 'Inspect device compatibility')),
              subtitle: Text(t(
                'قراءة معمارية المعالج وإصدار أندرويد ومسارات التطبيق',
                'Read CPU ABI, Android version, and app runtime paths',
              )),
              trailing: _loading
                  ? const SizedBox(
                      width: 22,
                      height: 22,
                      child: CircularProgressIndicator(strokeWidth: 2),
                    )
                  : const Icon(Icons.chevron_right),
              onTap: _loading ? null : _inspectDevice,
            ),
          ),
          if (_error != null)
            Card(
              child: ListTile(
                leading: const Icon(Icons.error_outline, color: Colors.red),
                title: Text(t('تعذر فحص الجهاز', 'Device inspection failed')),
                subtitle: Text(_error!),
              ),
            ),
          if (_deviceInfo != null) ...[
            const SizedBox(height: 8),
            Text(
              t('معلومات الجهاز', 'Device information'),
              style: const TextStyle(fontSize: 18, fontWeight: FontWeight.bold),
            ),
            _detail(t('الشركة', 'Manufacturer'),
                _deviceInfo!['manufacturer']?.toString() ?? '-'),
            _detail(t('الجهاز', 'Model'),
                _deviceInfo!['model']?.toString() ?? '-'),
            _detail(t('إصدار أندرويد', 'Android version'),
                '${_deviceInfo!['androidVersion']} (API ${_deviceInfo!['sdkInt']})'),
            _detail(t('المعمارية الأساسية', 'Primary ABI'),
                _deviceInfo!['primaryAbi']?.toString() ?? '-'),
            _detail(
              t('المعماريات المدعومة', 'Supported ABIs'),
              (_deviceInfo!['supportedAbis'] as List<dynamic>).join(', '),
            ),
            _detail(t('مسار المكتبات', 'Native library path'),
                _deviceInfo!['nativeLibraryDir']?.toString() ?? '-'),
            _detail(t('مسار بيانات التطبيق', 'App data path'),
                _deviceInfo!['filesDir']?.toString() ?? '-'),
          ],
          const SizedBox(height: 12),
          _item(Icons.memory, 'Box64',
              t('طبقة توافق لمعالجات x86_64', 'x86_64 compatibility layer')),
          _item(Icons.window, 'Wine',
              t('طبقة توافق لتطبيقات Windows', 'Windows compatibility layer')),
          _item(Icons.inventory_2, t('الحاويات', 'Containers'),
              t('بيئة مستقلة لكل لعبة', 'Isolated environment per game')),
          _item(Icons.speed, t('الأداء', 'Performance'),
              t('ملفات إعدادات لكل لعبة', 'Per-game configuration profiles')),
          Card(
            child: ListTile(
              leading: const Icon(Icons.info_outline, color: Colors.amber),
              title: Text(t('محركات التشغيل غير مدمجة بعد', 'Runtime engines not integrated yet')),
              subtitle: Text(t(
                'هذا الفحص يقرأ معلومات أندرويد فقط. لم يتم تضمين Box64 أو Wine بعد.',
                'This check reads Android information only. Box64 and Wine are not bundled yet.',
              )),
            ),
          ),
        ],
      );

  Widget _detail(String title, String value) => Card(
        child: ListTile(
          dense: true,
          title: Text(title),
          subtitle: SelectableText(value),
        ),
      );

  Widget _item(IconData icon, String title, String subtitle) => Card(
        child: ListTile(
          leading: Icon(icon),
          title: Text(title),
          subtitle: Text(subtitle),
        ),
      );
}

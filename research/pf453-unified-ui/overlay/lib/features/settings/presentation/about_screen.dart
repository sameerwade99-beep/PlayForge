import 'package:flutter/services.dart';
import 'package:material_ui/material_ui.dart';

import '../../../l10n/app_strings.dart';

class AboutScreen extends StatefulWidget {
  const AboutScreen({super.key, required this.locale});
  final Locale locale;
  @override
  State<AboutScreen> createState() => _AboutScreenState();
}

class _AboutScreenState extends State<AboutScreen> {
  static const _channel = MethodChannel('com.playforge/settings');
  String? _version;

  String t(String ar, String en) => AppStrings.text(widget.locale, ar, en);

  @override
  void initState() {
    super.initState();
    _readVersion();
  }

  Future<void> _readVersion() async {
    try {
      final info = await _channel.invokeMapMethod<String, dynamic>('getInstalledVersion');
      final name = info?['name'], code = info?['code'];
      if (mounted && name is String && name.isNotEmpty && code is int && code > 0) {
        setState(() => _version = '$name • $code');
      }
    } catch (_) {}
  }

  Future<void> _open(String id) async {
    var opened = false;
    try {
      opened = await _channel.invokeMethod<bool>('openDeveloperLink', id) == true;
    } catch (_) {}
    if (!opened && mounted) {
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(t('تعذر فتح الرابط الخارجي.', 'Could not open external link.'))));
    }
  }

  @override
  Widget build(BuildContext context) => Directionality(
    textDirection: widget.locale.languageCode == 'ar' ? TextDirection.rtl : TextDirection.ltr,
    child: Scaffold(
      key: const ValueKey('about-page'),
      appBar: AppBar(title: Text(t('حول التطبيق', 'About PlayForge'))),
      body: ListView(padding: const EdgeInsets.all(16), children: [
        Card(child: Padding(padding: const EdgeInsets.all(16), child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text('PlayForge', style: TextStyle(fontSize: 25, fontWeight: FontWeight.bold)),
            Text(_version ?? t('الإصدار غير متاح', 'Version unavailable'), key: const ValueKey('about-version')),
            const SizedBox(height: 12),
            Text(t('المطور: أحمد القطيشات', 'Developer: Ahmed Qteshat'), style: Theme.of(context).textTheme.titleLarge),
            Text(t('Ahmed Qteshat', 'أحمد القطيشات')),
            const SizedBox(height: 12),
            Wrap(spacing: 8, runSpacing: 8, children: [
              OutlinedButton.icon(key: const ValueKey('about-instagram'), onPressed: () => _open('instagram'), icon: const Icon(Icons.camera_alt_outlined), label: const Text('Instagram')),
              OutlinedButton.icon(key: const ValueKey('about-facebook'), onPressed: () => _open('facebook'), icon: const Icon(Icons.people_alt_outlined), label: const Text('Facebook')),
            ]),
          ],
        ))),
        Card(child: Padding(padding: const EdgeInsets.all(16), child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Text(t('سجل التغييرات', 'Changelog'), style: Theme.of(context).textTheme.titleLarge),
          const SizedBox(height: 8),
          Text(t('PF453: واجهة ومكتبة ألعاب وتنظيم الفحوصات؛ لا تغيير في محرك التشغيل.', 'PF453: Interface, game library and diagnostic organization; no runtime engine change.')),
          Text(t('PF452: تصحيح قراءة تقرير قياس المعالج.', 'PF452: CPU benchmark report parsing correction.')),
        ]))),
        Card(child: Padding(padding: const EdgeInsets.all(16), child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Text(t('المصادر المفتوحة', 'Open-source components'), style: Theme.of(context).textTheme.titleLarge),
          const SizedBox(height: 8),
          const Text('QEMU • Wine • Linux • Mesa • VirGL • Box64 • PRoot • Flutter'),
          Text(t('تُحفظ إشعارات المكونات الأصلية ضمن حزمة التطبيق. يمكن عرض تراخيص Flutter ومكتبات Dart أدناه.', 'Native component notices are retained in the application bundle. View Flutter and Dart package licenses below.')),
          TextButton(onPressed: () => showLicensePage(context: context, applicationName: 'PlayForge', applicationVersion: _version), child: Text(t('تراخيص Flutter وDart', 'Flutter and Dart licenses'))),
        ]))),
      ]),
    ),
  );
}

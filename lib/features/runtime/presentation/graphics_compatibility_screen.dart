import 'package:material_ui/material_ui.dart';
import '../../../l10n/app_strings.dart';

/// Only reports validated or candidate paths. No guest runtime activation.
class GraphicsCompatibilityScreen extends StatelessWidget {
  const GraphicsCompatibilityScreen({
    super.key,
    required this.locale,
    required this.nativeReport,
  });

  final Locale locale;
  final String? nativeReport;

  String t(String ar, String en) => AppStrings.text(locale, ar, en);

  bool get nativePassed =>
      nativeReport?.contains('PLAYFORGE_ANDROID_VULKAN_OK') == true &&
      nativeReport?.contains('PLAYFORGE_VULKAN_TRIANGLE_OK') == true &&
      RegExp(r'Exit: 0\s*$').hasMatch(nativeReport ?? '');

  Widget entry(String name, String description, IconData icon) => Card(
        child: ListTile(
          leading: Icon(icon),
          title: Text(name),
          subtitle: Text(description),
        ),
      );

  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(title: Text(t('توافق الرسوميات', 'Graphics compatibility'))),
        body: ListView(
          padding: const EdgeInsets.all(18),
          children: [
            Text(t('التعريف النشط', 'Active driver'),
                style: const TextStyle(fontSize: 20, fontWeight: FontWeight.bold)),
            entry(
              'Android / Qualcomm Vulkan',
              nativePassed
                  ? t('نجح اختبار Vulkan والرسم الأصلي في هذه الجلسة',
                      'Native Vulkan and triangle tests passed in this session')
                  : t('تعريف النظام؛ نفذ اختبار Vulkan لعرض نتيجة هذه الجلسة',
                      'System driver; run the Vulkan test to see this session result'),
              nativePassed ? Icons.check_circle : Icons.info_outline,
            ),
            entry('Mesa Turnip / Adreno A8xx',
                t('مرشح قيد المراجعة؛ غير مثبت وغير قابل للتفعيل حالياً',
                  'Candidate under review; not installed or selectable'),
                Icons.lock_outline),
            const SizedBox(height: 12),
            Text(t('طبقات الترجمة والعرض', 'Translation and display layers'),
                style: const TextStyle(fontSize: 20, fontWeight: FontWeight.bold)),
            entry('DXVK 2.3.1',
                t('مرشح Direct3D 9/10/11؛ اختبار Linux منفصل عن Android',
                  'Direct3D 9/10/11 candidate; Linux tests are separate from Android'),
                Icons.science),
            entry('WineD3D',
                t('مسار OpenGL لبرامج Windows؛ لم يعتمد على Android',
                  'Windows OpenGL path; not validated on Android'),
                Icons.lock_outline),
            entry('VKD3D-Proton',
                t('Direct3D 12؛ غير مدمج بعد', 'Direct3D 12; not integrated'),
                Icons.lock_outline),
            entry('Zink',
                t('OpenGL عبر Vulkan؛ غير مدمج بعد', 'OpenGL over Vulkan; not integrated'),
                Icons.lock_outline),
            entry('X11 / Wayland',
                t('تشغيل الضيف معلق لحين مراجعة سبب التحذير الأمني',
                  'Guest execution remains suspended pending security review'),
                Icons.lock_outline),
            if (nativeReport != null) ...[
              const SizedBox(height: 12),
              Text(t('نتيجة اختبار Vulkan الحالية', 'Current Vulkan test result')),
              SelectableText(nativeReport!),
            ],
            const SizedBox(height: 12),
            Text(t('هذه الصفحة للتشخيص وعرض التوافق فقط. لا تثبت تعريفات أو تغير إعدادات النظام.',
              'This page reports compatibility only. It installs no drivers and changes no system settings.')),
          ],
        ),
      );
}

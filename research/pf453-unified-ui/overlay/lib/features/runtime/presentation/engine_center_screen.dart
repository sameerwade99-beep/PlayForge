import 'package:material_ui/material_ui.dart';
import '../../../l10n/app_strings.dart';
import 'runtime_tools_screen.dart';

class EngineCenterScreen extends StatefulWidget {
  const EngineCenterScreen({super.key, required this.locale});
  final Locale locale;
  @override
  State<EngineCenterScreen> createState() => EngineCenterScreenState();
}

class EngineCenterScreenState extends State<EngineCenterScreen> {
  bool _advanced = false;
  void openAdvanced() => setState(() => _advanced = true);
  String t(String ar, String en) => AppStrings.text(widget.locale, ar, en);

  Widget _engine(IconData icon, String title, String description) =>
      Card(child: ListTile(leading: Icon(icon), title: Text(title), subtitle: Text(description)));

  @override
  Widget build(BuildContext context) => IndexedStack(index: _advanced ? 1 : 0, children: [
    ListView(padding: const EdgeInsets.all(16), children: [
      Text(t('مركز المحركات', 'Engine center'), style: Theme.of(context).textTheme.headlineSmall),
      const SizedBox(height: 8),
      Text(t('معلومات الحزمة المراجعة، وليست فحصًا لحظيًا أو ضمانًا لتشغيل الألعاب.', 'Reviewed package information, not a live health check or game compatibility guarantee.')),
      const SizedBox(height: 12),
      _engine(Icons.memory, 'QEMU / TCG + Wine 11', t('مسار التشغيل التجريبي؛ يتطلب وحدة سطح المكتب والجذر المراجعين. التحقق الفعلي عند التشغيل.', 'Experimental launch route; requires the reviewed desktop module and root. Verified by the launcher.')),
      _engine(Icons.view_in_ar, 'VirGL / Zink', t('مسار الرسوميات التجريبي؛ مكتبة QEMU VirGL المضمنة: 68,304,384 بايت؛ ليست دليل تشغيل.', 'Experimental graphics route; bundled QEMU VirGL binary: 68,304,384 bytes; not execution evidence.')),
      _engine(Icons.code, 'Box64 v0.4.5 (50da984f1)', t('ملف مضمّن تمت مراجعته: 27,513,208 بايت. ليس مسار Wine النشط المعتمد.', 'Reviewed bundled binary: 27,513,208 bytes. Not the active validated Wine route.')),
      _engine(Icons.folder_special, 'PRoot', t('ملف مضمّن تمت مراجعته: 213,368 بايت. لم يُفحص التشغيل هنا.', 'Reviewed bundled binary: 213,368 bytes. Execution not checked here.')),
      const SizedBox(height: 12),
      FilledButton.icon(key: const ValueKey('engine-advanced'), onPressed: openAdvanced, icon: const Icon(Icons.science_outlined), label: Text(t('اختبارات المحرك وتقاريره', 'Engine tests and reports'))),
      Text(t('تتضمن الأدوات المتقدمة فحص سلامة المكونات للقراءة فقط.', 'Advanced tools include the read-only component integrity audit.')),
    ]),
    Column(children: [
      ListTile(leading: IconButton(onPressed: () => setState(() => _advanced = false), icon: const Icon(Icons.arrow_back)), title: Text(t('اختبارات المحرك وتقاريره', 'Engine tests and reports'))),
      Expanded(child: RuntimeToolsScreen(locale: widget.locale)),
    ]),
  ]);
}

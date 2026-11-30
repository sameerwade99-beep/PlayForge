import 'package:material_ui/material_ui.dart';
import '../../../l10n/app_strings.dart';

class RuntimeToolsScreen extends StatelessWidget {
  const RuntimeToolsScreen({super.key, required this.locale});
  final Locale locale;

  String t(String ar, String en) => AppStrings.text(locale, ar, en);

  @override
  Widget build(BuildContext context) => ListView(
        padding: const EdgeInsets.all(18),
        children: [
          Text(
            t('بيئة التشغيل', 'Runtime environment'),
            style: const TextStyle(fontSize: 22, fontWeight: FontWeight.bold),
          ),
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
              title: Text(t('غير مدمج بعد', 'Not integrated yet')),
              subtitle: Text(t(
                'هذه وحدات مخططة وليست محركات تشغيل عاملة في هذه النسخة.',
                'These are planned modules, not working runtime engines in this build.',
              )),
            ),
          ),
        ],
      );

  Widget _item(IconData icon, String title, String subtitle) => Card(
        child: ListTile(
          leading: Icon(icon),
          title: Text(title),
          subtitle: Text(subtitle),
        ),
      );
}

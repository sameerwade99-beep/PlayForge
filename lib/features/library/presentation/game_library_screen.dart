import 'package:material_ui/material_ui.dart';
import '../../../l10n/app_strings.dart';

class GameLibraryScreen extends StatelessWidget {
  const GameLibraryScreen({super.key, required this.locale});
  final Locale locale;

  String t(String ar, String en) => AppStrings.text(locale, ar, en);

  @override
  Widget build(BuildContext context) => ListView(
        padding: const EdgeInsets.all(18),
        children: [
          Text(
            t('مكتبة الألعاب', 'Game library'),
            style: const TextStyle(fontSize: 22, fontWeight: FontWeight.bold),
          ),
          const SizedBox(height: 12),
          Card(
            child: ListTile(
              leading: const Icon(Icons.add_circle_outline),
              title: Text(t('إضافة لعبة', 'Add a game')),
              subtitle: Text(t(
                'سيتم تفعيل استيراد الألعاب في مرحلة لاحقة.',
                'Game import will be implemented in a later phase.',
              )),
            ),
          ),
          Card(
            child: ListTile(
              leading: const Icon(Icons.sports_esports),
              title: Text(t('مكتبتك فارغة حالياً', 'Your library is empty')),
              subtitle: Text(t(
                'ستظهر الألعاب التي تضيفها هنا.',
                'Games you add will appear here.',
              )),
            ),
          ),
        ],
      );
}

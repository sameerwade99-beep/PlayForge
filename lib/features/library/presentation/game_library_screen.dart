import 'package:material_ui/material_ui.dart';
import '../../../l10n/app_strings.dart';

class GameLibraryScreen extends StatefulWidget {
  const GameLibraryScreen({super.key, required this.locale});
  final Locale locale;

  @override
  State<GameLibraryScreen> createState() => _GameLibraryScreenState();
}

class _GameLibraryScreenState extends State<GameLibraryScreen> {
  final List<String> _games = [];

  String t(String ar, String en) => AppStrings.text(widget.locale, ar, en);

  Future<void> _addGame() async {
    final controller = TextEditingController();
    final name = await showDialog<String>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: Text(t('إضافة لعبة', 'Add a game')),
        content: TextField(
          controller: controller,
          autofocus: true,
          decoration: InputDecoration(
            labelText: t('اسم اللعبة أو مسار الملف', 'Game name or file path'),
            hintText: 'game.pce',
          ),
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx), child: Text(t('إلغاء', 'Cancel'))),
          FilledButton(onPressed: () => Navigator.pop(ctx, controller.text.trim()), child: Text(t('إضافة', 'Add'))),
        ],
      ),
    );
    controller.dispose();
    if (!mounted || name == null || name.isEmpty) return;
    setState(() => _games.add(name));
  }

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
              onTap: _addGame,
              leading: const Icon(Icons.add_circle_outline),
              title: Text(t('إضافة لعبة', 'Add a game')),
              subtitle: Text(t('أضف اسم اللعبة أو مسار ملفها.', 'Add a game name or file path.')),
            ),
          ),
          if (_games.isEmpty) Card(
            child: ListTile(
              leading: const Icon(Icons.sports_esports),
              title: Text(t('مكتبتك فارغة حالياً', 'Your library is empty')),
              subtitle: Text(t(
                'ستظهر الألعاب التي تضيفها هنا.',
                'Games you add will appear here.',
              )),
            ),
          ),
          ..._games.map((game) => Card(
                child: ListTile(
                  leading: const Icon(Icons.sports_esports),
                  title: Text(game),
                  subtitle: Text(t('تمت الإضافة إلى المكتبة', 'Added to library')),
                ),
              )),
        ],
      );
}

import 'package:material_ui/material_ui.dart';
import '../../../l10n/app_strings.dart';
import '../../library/presentation/game_library_screen.dart';
import '../../runtime/presentation/runtime_tools_screen.dart';
import '../../settings/presentation/settings_screen.dart';
import '../widgets/feature_card.dart';

class HomeScreen extends StatefulWidget {
  const HomeScreen({
    super.key,
    required this.locale,
    required this.onLocaleChanged,
  });

  final Locale locale;
  final ValueChanged<Locale> onLocaleChanged;

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  int _index = 0;
  int _previousIndex = 0;

  void _toggleSettings() => setState(() {
    if (_index == 3) {
      _index = _previousIndex;
    } else {
      _previousIndex = _index;
      _index = 3;
    }
  });

  String t(String ar, String en) =>
      AppStrings.text(widget.locale, ar, en);

  @override
  Widget build(BuildContext context) {
    final pages = [
      _dashboard(),
      GameLibraryScreen(locale: widget.locale),
      RuntimeToolsScreen(locale: widget.locale),
      if (_index == 3) SettingsScreen(
        onClose: _toggleSettings,
        onEngines: () => setState(() => _index = 2),
        locale: widget.locale,
        onLocaleChanged: widget.onLocaleChanged,
      ),
    ];
    final labels = [
      t('الرئيسية', 'Home'),
      t('الألعاب', 'Games'),
      t('المحركات', 'Engines'),
    ];

    return Directionality(
      textDirection: widget.locale.languageCode == 'ar'
          ? TextDirection.rtl
          : TextDirection.ltr,
      child: Scaffold(
        backgroundColor: _index == 3 ? const Color(0xff141416) : null,
        appBar: _index == 3 ? null : AppBar(
          title: const Text(
            'PLAYFORGE',
            style: TextStyle(fontWeight: FontWeight.w900, letterSpacing: 2),
          ),
          actions: [
            IconButton(
              tooltip: t('الإعدادات', 'Settings'),
              onPressed: _toggleSettings,
              icon: const Icon(Icons.settings_outlined),
            ),
          ],
        ),
        body: IndexedStack(index: _index, children: pages),
        bottomNavigationBar: _index == 3 ? null : NavigationBar(
          selectedIndex: _index,
          onDestinationSelected: (value) => setState(() => _index = value),
          destinations: [
            NavigationDestination(
              icon: const Icon(Icons.home_outlined),
              selectedIcon: const Icon(Icons.home),
              label: labels[0],
            ),
            NavigationDestination(
              icon: const Icon(Icons.grid_view),
              label: labels[1],
            ),
            NavigationDestination(
              icon: const Icon(Icons.tune),
              label: labels[2],
            ),
          ],
        ),
      ),
    );
  }

  Widget _dashboard() => ListView(
        padding: const EdgeInsets.all(18),
        children: [
          Container(
            padding: const EdgeInsets.all(22),
            decoration: BoxDecoration(
              borderRadius: BorderRadius.circular(24),
              gradient: const LinearGradient(
                colors: [
                  Color(0xFF673AB7),
                  Color(0xFF2456B8),
                  Color(0xFF087E8B),
                ],
              ),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  t('مرحباً بك في PlayForge', 'Welcome to PlayForge'),
                  style: const TextStyle(
                    fontSize: 23,
                    fontWeight: FontWeight.bold,
                  ),
                ),
                const SizedBox(height: 8),
                Text(t('مركز ألعابك على أندرويد', 'Your gaming hub on Android')),
              ],
            ),
          ),
          const SizedBox(height: 22),
          Text(
            t('ابدأ من هنا', 'Get started'),
            style: const TextStyle(fontSize: 19, fontWeight: FontWeight.bold),
          ),
          const SizedBox(height: 10),
          FeatureCard(
            icon: Icons.sports_esports,
            title: t('مكتبة الألعاب', 'Game library'),
            subtitle: t('ألعابك في مكان واحد', 'Your games in one place'),
            onTap: () => setState(() => _index = 1),
          ),
          FeatureCard(
            icon: Icons.memory,
            title: t('بيئة التشغيل', 'Runtime environment'),
            subtitle: t('إدارة المحركات واختبارات التوافق', 'Manage engines and compatibility diagnostics'),
            onTap: () => setState(() => _index = 2),
          ),
          const SizedBox(height: 12),
          Card(
            child: ListTile(
              leading: const Icon(Icons.info_outline),
              title: Text(t('نسخة معاينة — المحركات التجريبية', 'Preview — experimental engines')),
              subtitle: Text(t(
                'تتوفر اختبارات Linux وWine المحدودة. تشغيل الألعاب غير متاح بعد.',
                'Limited Linux and Wine diagnostics are available. Games are not available yet.',
              )),
            ),
          ),
        ],
      );
}

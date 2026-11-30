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

  String t(String ar, String en) =>
      AppStrings.text(widget.locale, ar, en);

  @override
  Widget build(BuildContext context) {
    final pages = [
      _dashboard(),
      GameLibraryScreen(locale: widget.locale),
      RuntimeToolsScreen(locale: widget.locale),
      SettingsScreen(
        locale: widget.locale,
        onLocaleChanged: widget.onLocaleChanged,
      ),
    ];
    final labels = [
      t('الرئيسية', 'Home'),
      t('الألعاب', 'Games'),
      t('الأدوات', 'Tools'),
      t('الإعدادات', 'Settings'),
    ];

    return Directionality(
      textDirection: widget.locale.languageCode == 'ar'
          ? TextDirection.rtl
          : TextDirection.ltr,
      child: Scaffold(
        appBar: AppBar(
          title: const Text(
            'PLAYFORGE',
            style: TextStyle(fontWeight: FontWeight.w900, letterSpacing: 2),
          ),
          actions: [
            IconButton(
              tooltip: t('تغيير اللغة', 'Change language'),
              onPressed: () => widget.onLocaleChanged(
                widget.locale.languageCode == 'ar'
                    ? const Locale('en')
                    : const Locale('ar'),
              ),
              icon: const Icon(Icons.translate),
            ),
          ],
        ),
        body: IndexedStack(index: _index, children: pages),
        bottomNavigationBar: NavigationBar(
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
            NavigationDestination(
              icon: const Icon(Icons.settings_outlined),
              label: labels[3],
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
          ),
          FeatureCard(
            icon: Icons.memory,
            title: t('بيئة التشغيل', 'Runtime environment'),
            subtitle: t('إدارة مكونات التشغيل والحاويات', 'Manage runtimes and containers'),
          ),
          const SizedBox(height: 12),
          Card(
            child: ListTile(
              leading: const Icon(Icons.info_outline),
              title: Text(t('نسخة تأسيسية مستقلة', 'Independent foundation build')),
              subtitle: Text(t(
                'هذه واجهة تأسيسية جديدة. لم يتم دمج محركات تشغيل الألعاب بعد.',
                'This is a new foundation UI. Game runtime engines are not integrated yet.',
              )),
            ),
          ),
        ],
      );
}

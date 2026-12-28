import 'dart:math' as math;

import 'package:flutter/services.dart';
import 'package:material_ui/material_ui.dart';

import '../../../l10n/app_strings.dart';
import '../../library/presentation/game_library_screen.dart';
import '../../runtime/presentation/engine_center_screen.dart';
import '../../settings/presentation/about_screen.dart';
import '../../settings/presentation/settings_screen.dart';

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
  int _settingsSection = 0;
  final _library = GlobalKey<GameLibraryScreenState>();
  final _engines = GlobalKey<EngineCenterScreenState>();
  List<String> _recent = const [];
  bool _libraryBusy = true, _libraryUnavailable = false;

  void _snapshot(List<String> names, bool busy, bool unavailable) {
    if (!mounted) return;
    setState(() {
      _recent = names;
      _libraryBusy = busy;
      _libraryUnavailable = unavailable;
    });
  }

  void _addFromHome() {
    if (_libraryBusy) return;
    setState(() => _index = 1);
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (mounted && _index == 1) _library.currentState?.addFolderFromHome();
    });
  }

  void _about() => Navigator.of(context).push(MaterialPageRoute<void>(
    builder: (_) => AboutScreen(locale: widget.locale),
  ));

  void _engineDiagnostics() {
    setState(() => _index = 2);
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (mounted) _engines.currentState?.openAdvanced();
    });
  }

  void _fixedDiagnostics() => _library.currentState?.openFixedDiagnostics();

  Future<void> _checkUpdate() async {
    bool opened = false;
    try {
      opened =
          await const MethodChannel('com.playforge/settings')
              .invokeMethod<bool>('openUpdateCenter') ==
          true;
    } catch (_) {}
    if (!opened && mounted) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(
            t(
              'تعذر فتح مركز التحديثات. حاول مجددًا.',
              'Could not open Update Center. Please try again.',
            ),
          ),
        ),
      );
    }
  }

  void _toggleSettings() => setState(() {
    if (_index == 3) {
      _index = _previousIndex;
    } else {
      _previousIndex = _index;
      _settingsSection = 0;
      _index = 3;
    }
  });

  String t(String ar, String en) => AppStrings.text(widget.locale, ar, en);

  @override
  Widget build(BuildContext context) {
    final pages = [
      _dashboard(),
      GameLibraryScreen(
        key: _library,
        locale: widget.locale,
        onSnapshot: _snapshot,
      ),
      EngineCenterScreen(key: _engines, locale: widget.locale),
      if (_index == 3)
        SettingsScreen(
          initialSection: _settingsSection,
          onClose: _toggleSettings,
          onEngines: () => setState(() => _index = 2),
          onAbout: _about,
          onFixedDiagnostics: _fixedDiagnostics,
          onEngineDiagnostics: _engineDiagnostics,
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
        backgroundColor: _index == 3 ? const Color(0xff141827) : null,
        appBar: _index == 3
            ? null
            : AppBar(
                title: const Text(
                  'PLAYFORGE',
                  style: TextStyle(
                    fontWeight: FontWeight.w900,
                    letterSpacing: 2,
                  ),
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
        bottomNavigationBar: _index == 3
            ? null
            : NavigationBar(
                selectedIndex: _index,
                onDestinationSelected: (value) =>
                    setState(() => _index = value),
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

  Widget _action(Key key, IconData icon, String label, VoidCallback? onTap) =>
      Card(
        child: ListTile(
          key: key,
          leading: Icon(icon),
          title: Text(label, maxLines: 2, overflow: TextOverflow.ellipsis),
          onTap: onTap,
        ),
      );

  Widget _dashboard() => LayoutBuilder(
    builder: (context, bounds) {
      final wide = bounds.maxWidth >= 620;
      final headerHeight = math.min(92.0, bounds.maxHeight * 0.20);
      final actions = <Widget>[
        _action(
          const ValueKey('home-library'),
          Icons.sports_esports,
          t('مكتبة الألعاب', 'Game library'),
          () => setState(() => _index = 1),
        ),
        _action(
          const ValueKey('home-add'),
          Icons.add_circle_outline,
          t('إضافة مجلد لعبة', 'Add game folder'),
          _libraryBusy ? null : _addFromHome,
        ),
        _action(
          const ValueKey('home-engines'),
          Icons.memory,
          t('بيئة التشغيل', 'Runtime environment'),
          () => setState(() => _index = 2),
        ),
        _action(
          const ValueKey('home-update'),
          Icons.system_update,
          t('التحقق من التحديث', 'Check Update'),
          _checkUpdate,
        ),
        _action(
          const ValueKey('home-about'),
          Icons.info_outline,
          t('حول التطبيق', 'About PlayForge'),
          _about,
        ),
      ];
      return ListView(
        key: const ValueKey('playforge-home-list'),
        padding: const EdgeInsets.all(12),
        children: [
          SizedBox(
            key: const ValueKey('home-compact-header'),
            height: headerHeight,
            child: DecoratedBox(
              decoration: BoxDecoration(
                borderRadius: BorderRadius.circular(16),
                gradient: const LinearGradient(colors: [Color(0xff233e82), Color(0xff56358d)]),
              ),
              child: Row(
                children: [
                  ClipRRect(
                    borderRadius: BorderRadius.circular(12),
                    child: SizedBox(
                      width: math.min(bounds.maxWidth * 0.34, headerHeight * 2),
                      height: headerHeight,
                      child: Image.asset(
                        'assets/branding/cover.png',
                        fit: BoxFit.contain,
                        semanticLabel: t('غلاف PlayForge', 'PlayForge cover'),
                      ),
                    ),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Text(
                      t('مرحباً بك في PlayForge', 'Welcome to PlayForge'),
                      maxLines: 2,
                      overflow: TextOverflow.ellipsis,
                      style: Theme.of(context).textTheme.titleLarge,
                    ),
                  ),
                  const SizedBox(width: 8),
                ],
              ),
            ),
          ),
          const SizedBox(height: 10),
          if (wide)
            Wrap(
              children: [
                for (final action in actions)
                  SizedBox(width: (bounds.maxWidth - 24) / 2, child: action),
              ],
            )
          else
            ...actions,
          const SizedBox(height: 12),
          Text(
            t('المضافة مؤخرًا', 'Recently added'),
            style: Theme.of(context).textTheme.titleLarge,
          ),
          if (_libraryBusy || _libraryUnavailable)
            Padding(
              padding: const EdgeInsets.symmetric(vertical: 8),
              child: Text(
                _libraryBusy
                    ? t(
                        'المكتبة مشغولة — آخر قائمة مؤكدة',
                        'Library busy — last confirmed list',
                      )
                    : t(
                        'تعذر تحديث المكتبة — آخر قائمة مؤكدة',
                        'Library unavailable — last confirmed list',
                      ),
              ),
            ),
          if (_recent.isEmpty && !_libraryBusy && !_libraryUnavailable)
            Padding(
              padding: const EdgeInsets.symmetric(vertical: 8),
              child: Text(t('لا توجد ألعاب مضافة بعد', 'No games added yet')),
            ),
          for (final name in _recent)
            Card(
              child: ListTile(
                leading: const Icon(Icons.sports_esports_outlined),
                title: Text(name, maxLines: 2, overflow: TextOverflow.ellipsis),
                onTap: () => setState(() => _index = 1),
              ),
            ),
          const SizedBox(height: 8),
          Card(
            child: ListTile(
              leading: const Icon(Icons.info_outline),
              title: Text(t('نسخة معاينة تجريبية', 'Experimental preview')),
              subtitle: Text(
                t(
                  'اختبارات المحركات والتشغيل التجريبي لا تعني اعتماد الألعاب أو الأداء.',
                  'Engine diagnostics and experimental launch do not certify games or performance.',
                ),
              ),
            ),
          ),
        ],
      );
    },
  );
}

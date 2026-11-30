import 'package:material_ui/material_ui.dart';
import '../core/theme/app_theme.dart';
import '../features/home/presentation/home_screen.dart';
import '../l10n/app_strings.dart';

class PlayForgeApp extends StatefulWidget {
  const PlayForgeApp({super.key});

  @override
  State<PlayForgeApp> createState() => _PlayForgeAppState();
}

class _PlayForgeAppState extends State<PlayForgeApp> {
  Locale _locale = const Locale('ar');

  void _changeLocale(Locale locale) => setState(() => _locale = locale);

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'PlayForge',
      debugShowCheckedModeBanner: false,
      locale: _locale,
      supportedLocales: AppStrings.supportedLocales,
      localizationsDelegates: GlobalMaterialLocalizations.delegates,
      theme: AppTheme.dark,
      home: HomeScreen(locale: _locale, onLocaleChanged: _changeLocale),
    );
  }
}

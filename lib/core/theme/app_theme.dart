import 'package:material_ui/material_ui.dart';

class AppTheme {
  static ThemeData get dark {
    const seed = Color(0xFF7954FF);
    return ThemeData(
      useMaterial3: true,
      brightness: Brightness.dark,
      scaffoldBackgroundColor: const Color(0xFF0B0D16),
      colorScheme: ColorScheme.fromSeed(
        seedColor: seed,
        brightness: Brightness.dark,
        surface: const Color(0xFF151827),
      ),
      cardTheme: CardThemeData(
        color: const Color(0xFF171B2B),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(18)),
      ),
    );
  }
}

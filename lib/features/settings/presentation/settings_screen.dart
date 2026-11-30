import 'package:flutter/material.dart';
import '../../../l10n/app_strings.dart';

class SettingsScreen extends StatelessWidget {
  const SettingsScreen({
    super.key,
    required this.locale,
    required this.onLocaleChanged,
  });

  final Locale locale;
  final ValueChanged<Locale> onLocaleChanged;

  String t(String ar, String en) => AppStrings.text(locale, ar, en);

  @override
  Widget build(BuildContext context) => ListView(
        padding: const EdgeInsets.all(18),
        children: [
          Text(
            t('الإعدادات', 'Settings'),
            style: const TextStyle(fontSize: 22, fontWeight: FontWeight.bold),
          ),
          Card(
            child: ListTile(
              leading: const Icon(Icons.language),
              title: Text(t('لغة التطبيق', 'App language')),
              subtitle: Text(locale.languageCode == 'ar' ? 'العربية' : 'English'),
              trailing: SegmentedButton<String>(
                segments: const [
                  ButtonSegment(value: 'ar', label: Text('عربي')),
                  ButtonSegment(value: 'en', label: Text('EN')),
                ],
                selected: {locale.languageCode},
                onSelectionChanged: (values) =>
                    onLocaleChanged(Locale(values.first)),
              ),
            ),
          ),
          Card(
            child: ListTile(
              leading: const Icon(Icons.info_outline),
              title: const Text('PlayForge'),
              subtitle: const Text('0.1.0 • Independent foundation'),
            ),
          ),
        ],
      );
}

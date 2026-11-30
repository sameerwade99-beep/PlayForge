import 'package:flutter/widgets.dart';

class AppStrings {
  static const supportedLocales = [Locale('ar'), Locale('en')];

  static String text(Locale locale, String ar, String en) =>
      locale.languageCode == 'ar' ? ar : en;
}

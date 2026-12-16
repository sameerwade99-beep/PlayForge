import 'package:flutter/services.dart';
import 'package:material_ui/material_ui.dart';

import '../../runtime/presentation/graphics_compatibility_screen.dart';
import '../../../l10n/app_strings.dart';

const _surface = Color(0xff202022);
const _active = Color(0xff313133);
const _lime = Color(0xffd3fa43);
const _muted = Color(0xffa2a2a6);
const _channel = MethodChannel('com.playforge/engine-options');
const _settings = MethodChannel('com.playforge/settings');

// Bits shared with the local Android input preview store.
const _compat = 1, _virtual = 2, _mirror = 4, _large = 8;

class SettingsScreen extends StatefulWidget {
  const SettingsScreen({
    super.key,
    required this.locale,
    required this.onLocaleChanged,
    required this.onClose,
    required this.onEngines,
  });
  final Locale locale;
  final ValueChanged<Locale> onLocaleChanged;
  final VoidCallback onClose;
  final VoidCallback onEngines;

  @override
  State<SettingsScreen> createState() => _SettingsScreenState();
}

class _SettingsScreenState extends State<SettingsScreen>
    with WidgetsBindingObserver {
  int section = 0;
  int layout = 0;
  bool busy = true, failed = false, preview = false;
  List<int> history = [];
  Map<String, dynamic> device = {};
  String? pressed;

  String t(String ar, String en) => AppStrings.text(widget.locale, ar, en);
  bool enabled(int bit) => layout & bit != 0;
  List<String> get pads => List<String>.from(device['pads'] ?? const []);
  List<String> get labels => [
        t('الإدخال', 'Input'),
        t('عام', 'General'),
        t('الحاوية', 'Container'),
        t('الرسوميات', 'Graphics'),
        t('التوافق', 'Compatibility'),
        t('الإضافات', 'Extensions'),
        t('سجل الحفظ', 'Save History'),
        t('المكونات', 'Components'),
        t('خيارات المطوّر', 'Developer options'),
      ];
  static const icons = [
    Icons.gamepad,
    Icons.settings,
    Icons.folder,
    Icons.image,
    Icons.apps,
    Icons.extension,
    Icons.restore,
    Icons.download,
    Icons.info,
  ];

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    _readDevice();
    _store();
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    super.dispose();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed) _readDevice();
  }

  Future<void> _readDevice() async {
    try {
      final data = await _channel.invokeMapMethod<String, dynamic>('device');
      if (mounted && data != null) setState(() => device = data);
    } on PlatformException {
      if (mounted) setState(() => device = {});
    } on MissingPluginException {
      if (mounted) setState(() => device = {});
    }
  }

  Future<void> _store([int? value]) async {
    if (value != null && (busy || failed)) return;
    setState(() => busy = true);
    try {
      final data = await _channel.invokeMapMethod<String, dynamic>(
        value == null ? 'load' : 'save',
        value,
      );
      if (!mounted) return;
      if (data == null) throw const FormatException();
      setState(() {
        layout = data['layout'] as int;
        history = List<int>.from(data['history']);
        failed = false;
        pressed = null;
      });
    } catch (_) {
      if (mounted) setState(() => failed = true);
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  Future<void> _appAction(bool update) async {
    var ok = false;
    try {
      ok = await _settings.invokeMethod<bool>(
            update ? 'openUpdateCenter' : 'requestPermissions',
            update ? null : false,
          ) ==
          true;
    } on PlatformException {
      ok = false;
    } on MissingPluginException {
      ok = false;
    }
    if (!ok && mounted) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(
            t(
              'تعذر فتح الخيار. حاول مجددًا.',
              'Could not open this option. Please try again.',
            ),
          ),
        ),
      );
    }
  }

  Future<void> _confirm(int value, String title) async {
    final apply = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        backgroundColor: _surface,
        title: Text(title),
        content: Text(_description(value)),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(ctx, false),
            child: Text(t('إلغاء', 'Cancel')),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(ctx, true),
            child: Text(t('تطبيق', 'Apply')),
          ),
        ],
      ),
    );
    if (mounted && apply == true) {
      await _store(value);
      if (mounted && !failed) _select(0);
    }
  }

  String _description(int bits) => [
        bits & _virtual != 0
            ? t('الأزرار مفعّلة', 'Buttons on')
            : t('الأزرار متوقفة', 'Buttons off'),
        bits & _compat != 0
            ? t('وضع التوافق', 'Compatibility mode')
            : t('إدخال قياسي', 'Standard input'),
        bits & _mirror != 0
            ? t('اليد اليسرى', 'Left handed')
            : t('اليد اليمنى', 'Right handed'),
        bits & _large != 0
            ? t('أزرار كبيرة', 'Large buttons')
            : t('حجم عادي', 'Regular size'),
      ].join('  ·  ');

  void _select(int index) {
    setState(() {
      section = index;
      preview = false;
      pressed = null;
    });
    if (index == 0 || index == 2 || index == 5) _readDevice();
  }

  void _back() {
    if (preview) {
      setState(() {
        preview = false;
        pressed = null;
      });
    } else {
      widget.onClose();
    }
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return PopScope(
      canPop: false,
      onPopInvokedWithResult: (didPop, _) {
        if (!didPop) _back();
      },
      child: Theme(
        data: theme.copyWith(
          colorScheme: theme.colorScheme.copyWith(
            primary: _lime,
            onPrimary: Colors.black,
            surface: _surface,
            onSurface: Colors.white,
          ),
          dividerColor: const Color(0xff2a2a2c),
        ),
        child: Material(
          color: const Color(0xff141416),
          child: SafeArea(
            child: DefaultTextStyle(
              style: const TextStyle(
                color: Color(0xfff5f5f6),
                fontSize: 14,
                height: 1.35,
              ),
              child: LayoutBuilder(
                builder: (context, bounds) {
                  final wide = bounds.maxWidth >= 680 &&
                      MediaQuery.textScalerOf(context).scale(14) <= 23;
                  final margin =
                      wide ? (bounds.maxWidth * .046).clamp(20.0, 80.0) : 16.0;
                  return Padding(
                    padding: EdgeInsets.symmetric(horizontal: margin),
                    child: Column(
                      children: [
                        _header(),
                        if (!wide) _mobileNav(),
                        Expanded(
                          child: wide
                              ? Row(
                                  crossAxisAlignment: CrossAxisAlignment.start,
                                  children: [
                                    SizedBox(
                                      width: ((bounds.maxWidth - 2 * margin) *
                                              .342)
                                          .clamp(210.0, 420.0),
                                      child: SingleChildScrollView(
                                        primary: false,
                                        padding: const EdgeInsets.only(
                                          bottom: 24,
                                        ),
                                        child: Column(
                                          children: [
                                            _navGroup(0, 1),
                                            const SizedBox(height: 12),
                                            _navGroup(1, 6),
                                            const SizedBox(height: 12),
                                            _navGroup(6, 9),
                                          ],
                                        ),
                                      ),
                                    ),
                                    SizedBox(
                                      width: bounds.maxWidth < 900 ? 16 : 24,
                                    ),
                                    Expanded(child: _details()),
                                  ],
                                )
                              : _details(),
                        ),
                      ],
                    ),
                  );
                },
              ),
            ),
          ),
        ),
      ),
    );
  }

  Widget _header() => ConstrainedBox(
        constraints: const BoxConstraints(minHeight: 56),
        child: Row(
          children: [
            Expanded(
              child: Align(
                alignment: AlignmentDirectional.centerStart,
                child: Tooltip(
                  message: preview
                      ? t('رجوع', 'Back')
                      : t('إغلاق الإعدادات', 'Close settings'),
                  child: InkWell(
                    onTap: _back,
                    borderRadius: BorderRadius.circular(16),
                    child: ConstrainedBox(
                      constraints: const BoxConstraints(minHeight: 48),
                      child: Row(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          const Icon(
                            Icons.arrow_back_ios_new_rounded,
                            size: 18,
                            color: Colors.white,
                          ),
                          const SizedBox(width: 8),
                          Flexible(
                            child: Text(
                              t('محرك الكمبيوتر', 'PC Engine'),
                              style: const TextStyle(
                                fontWeight: FontWeight.w600,
                                fontSize: 21,
                              ),
                            ),
                          ),
                        ],
                      ),
                    ),
                  ),
                ),
              ),
            ),
            const SizedBox(width: 6),
            Flexible(
              flex: 0,
              child: TextButton(
                style: TextButton.styleFrom(
                  backgroundColor: Colors.white,
                  foregroundColor: Colors.black,
                  minimumSize: const Size(0, 32),
                  padding:
                      const EdgeInsets.symmetric(horizontal: 20, vertical: 6),
                  textStyle: const TextStyle(
                    fontSize: 14,
                    fontWeight: FontWeight.w600,
                  ),
                ),
                onPressed: busy || failed
                    ? null
                    : () => _confirm(
                          0,
                          t(
                            'إعدادات الإدخال الموصى بها',
                            'Recommended input settings',
                          ),
                        ),
                child: Text(t('موصى به', 'Recommended')),
              ),
            ),
          ],
        ),
      );

  Widget _plate(Widget child, {Color color = _surface}) => Material(
        color: color,
        borderRadius: BorderRadius.circular(18),
        clipBehavior: Clip.antiAlias,
        child: DefaultTextStyle.merge(
          style: const TextStyle(
            fontSize: 14,
            color: Color(0xfff4f4f5),
            height: 1.35,
          ),
          child: child,
        ),
      );

  Widget _symbol(
    IconData icon, {
    bool selected = false,
    bool big = false,
    bool dim = false,
  }) =>
      Container(
        width: big ? 40 : 30,
        height: big ? 40 : 30,
        decoration: BoxDecoration(
          color: selected ? const Color(0xff464b2c) : const Color(0xff2e2e30),
          borderRadius: BorderRadius.circular(big ? 12 : 9),
          border: Border.all(
            color: selected ? const Color(0xff646c34) : const Color(0x09ffffff),
          ),
        ),
        child: Icon(
          icon,
          size: big ? 22 : 17,
          color: selected
              ? _lime
              : dim
                  ? const Color(0xff777779)
                  : const Color(0xffe1e1e3),
        ),
      );

  Widget _bar(double height) => Container(
        height: height,
        width: 3,
        decoration: BoxDecoration(
          color: _lime,
          borderRadius: BorderRadius.circular(3),
        ),
      );

  Widget _navGroup(int start, int end) => _plate(
        Column(
          children: [
            for (var i = start; i < end; i++) ...[
              if (i != start) _divider(),
              Semantics(
                selected: i == section,
                button: true,
                child: Ink(
                  color: i == section ? _active : _surface,
                  child: InkWell(
                    onTap: () => _select(i),
                    child: ConstrainedBox(
                      constraints: const BoxConstraints(minHeight: 55),
                      child: Padding(
                        padding:
                            const EdgeInsetsDirectional.fromSTEB(4, 8, 16, 8),
                        child: Row(
                          children: [
                            if (i == section)
                              _bar(18)
                            else
                              const SizedBox(width: 3),
                            const SizedBox(width: 11),
                            _symbol(icons[i], selected: i == section),
                            const SizedBox(width: 13),
                            Expanded(child: Text(labels[i])),
                            const Icon(
                              Icons.chevron_right,
                              size: 19,
                              color: Color(0xff656568),
                            ),
                          ],
                        ),
                      ),
                    ),
                  ),
                ),
              ),
            ],
          ],
        ),
      );

  Widget _divider() => const Divider(
        height: 1,
        thickness: 1,
        indent: 18,
        endIndent: 18,
        color: Color(0xff29292b),
      );

  Widget _mobileNav() => Padding(
        padding: const EdgeInsets.only(bottom: 12),
        child: _plate(
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 14),
            child: DropdownButtonHideUnderline(
              child: DropdownButton<int>(
                value: section,
                isExpanded: true,
                dropdownColor: _surface,
                borderRadius: BorderRadius.circular(16),
                onChanged: (i) {
                  if (i != null) _select(i);
                },
                items: [
                  for (var i = 0; i < labels.length; i++)
                    DropdownMenuItem(
                      value: i,
                      child: Row(
                        children: [
                          _symbol(icons[i], selected: i == section),
                          const SizedBox(width: 12),
                          Expanded(
                            child: Text(labels[i],
                                overflow: TextOverflow.ellipsis),
                          ),
                        ],
                      ),
                    ),
                ],
              ),
            ),
          ),
        ),
      );

  Widget _title(String title) => Padding(
        padding: const EdgeInsets.only(bottom: 10),
        child: Row(
          children: [
            _bar(13),
            const SizedBox(width: 8),
            Expanded(
              child: Text(
                title,
                style:
                    const TextStyle(fontSize: 21, fontWeight: FontWeight.w600),
              ),
            ),
          ],
        ),
      );

  Widget _entry(
    String text, {
    IconData? icon,
    String? note,
    VoidCallback? action,
    Widget? trailing,
  }) =>
      InkWell(
        onTap: action,
        child: ConstrainedBox(
          constraints: BoxConstraints(minHeight: icon == null ? 48 : 64),
          child: Padding(
            padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
            child: Row(
              children: [
                if (icon != null) ...[_symbol(icon), const SizedBox(width: 13)],
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(text),
                      if (note != null)
                        Text(
                          note,
                          style: const TextStyle(color: _muted, fontSize: 13),
                        ),
                    ],
                  ),
                ),
                if (trailing != null) ...[
                  const SizedBox(width: 8),
                  trailing,
                ] else if (action != null)
                  const Icon(Icons.chevron_right, color: _muted, size: 20),
              ],
            ),
          ),
        ),
      );

  Widget _switch(String label, int bit) {
    final value = enabled(bit);
    final change = busy || failed ? null : () => _store(layout ^ bit);
    return MergeSemantics(
      child: Semantics(
        toggled: value,
        enabled: change != null,
        child: _entry(
          label,
          action: change,
          trailing: AnimatedContainer(
            duration: const Duration(milliseconds: 140),
            width: 36,
            height: 20,
            padding: const EdgeInsets.all(2),
            decoration: BoxDecoration(
              color: value ? _lime : const Color(0xff424245),
              borderRadius: BorderRadius.circular(14),
            ),
            child: AnimatedAlign(
              duration: const Duration(milliseconds: 140),
              alignment: value
                  ? AlignmentDirectional.centerEnd
                  : AlignmentDirectional.centerStart,
              child: DecoratedBox(
                decoration: BoxDecoration(
                  shape: BoxShape.circle,
                  color: value ? Colors.black : Colors.white,
                ),
                child: const SizedBox.square(dimension: 16),
              ),
            ),
          ),
        ),
      ),
    );
  }

  Widget _details() => SingleChildScrollView(
        key: ValueKey((section, preview)),
        primary: false,
        padding: const EdgeInsets.only(bottom: 32),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            if (failed) ...[
              _plate(
                _entry(
                  t(
                    'تعذّر الوصول إلى إعدادات الإدخال. أعد المحاولة',
                    'Input settings unavailable. Retry',
                  ),
                  icon: Icons.refresh,
                  action: () => _store(),
                ),
              ),
              const SizedBox(height: 12),
            ],
            if (section == 0 && !preview)
              ..._input()
            else if (preview)
              ..._layout()
            else ...[
              _title(labels[section]),
              ..._category(),
            ],
          ],
        ),
      );

  String get _buttons => t('الأزرار الافتراضية', 'Virtual buttons');
  String get _layoutTitle => t('الأزرار والتخطيط', 'Buttons and layout');
  String get _mode =>
      t('وضع توافق وحدة التحكم', 'Controller compatibility mode');
  String get _enable => t('تفعيل الأزرار الافتراضية', 'Enable virtual buttons');

  void _showPreview() => setState(() => preview = true);

  List<Widget> _input() => [
        _title(_buttons),
        _plate(
          Column(
            children: [
              _switch(_mode, _compat),
              _divider(),
              _switch(_enable, _virtual),
            ],
          ),
        ),
        const SizedBox(height: 12),
        _plate(
          InkWell(
            onTap: _showPreview,
            child: ConstrainedBox(
              constraints: const BoxConstraints(minHeight: 64),
              child: Padding(
                padding: const EdgeInsets.all(12),
                child: Row(
                  children: [
                    _symbol(Icons.touch_app, big: true),
                    const SizedBox(width: 14),
                    Expanded(child: Text(_layoutTitle)),
                    const CircleAvatar(
                      radius: 17,
                      backgroundColor: Colors.white,
                      child: Icon(
                        Icons.arrow_forward_rounded,
                        size: 19,
                        color: Colors.black,
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ),
        ),
        const SizedBox(height: 15),
        _title(t('قائمة أجهزة الإدخال', 'Input device list')),
        _plate(
          Column(
            children: [
              InkWell(
                onTap: _showPreview,
                child: Padding(
                  padding: const EdgeInsetsDirectional.only(start: 17, end: 6),
                  child: ConstrainedBox(
                    constraints: const BoxConstraints(minHeight: 64),
                    child: Row(
                      children: [
                        _symbol(
                          enabled(_virtual)
                              ? Icons.sports_esports
                              : Icons.link_off_rounded,
                          selected: enabled(_virtual),
                          dim: !enabled(_virtual),
                        ),
                        const SizedBox(width: 13),
                        Expanded(
                          child: Text(
                            _buttons,
                            style: TextStyle(
                              color: enabled(_virtual) ? Colors.white : _muted,
                            ),
                          ),
                        ),
                        PopupMenuButton<int>(
                          icon: const Icon(
                            Icons.more_horiz,
                            color: _muted,
                            size: 20,
                          ),
                          onSelected: (i) {
                            if (i == 0) {
                              _showPreview();
                            } else {
                              _readDevice();
                            }
                          },
                          itemBuilder: (_) => [
                            PopupMenuItem(value: 0, child: Text(_layoutTitle)),
                            PopupMenuItem(
                              value: 1,
                              child:
                                  Text(t('تحديث الأجهزة', 'Refresh devices')),
                            ),
                          ],
                        ),
                      ],
                    ),
                  ),
                ),
              ),
              for (final pad in pads) ...[
                _divider(),
                _entry(pad, icon: Icons.sports_esports, action: _showPreview),
              ],
            ],
          ),
        ),
      ];

  void _key(KeyEvent event) {
    if (event is! KeyDownEvent) return;
    final key = event.logicalKey;
    final keys = {
      LogicalKeyboardKey.gameButtonA: 'A',
      LogicalKeyboardKey.gameButtonB: 'B',
      LogicalKeyboardKey.gameButtonX: 'X',
      LogicalKeyboardKey.gameButtonY: 'Y',
      LogicalKeyboardKey.arrowUp: '↑',
      LogicalKeyboardKey.arrowDown: '↓',
      LogicalKeyboardKey.arrowLeft: '←',
      LogicalKeyboardKey.arrowRight: '→',
      if (enabled(_compat)) ...{
        LogicalKeyboardKey.enter: 'A',
        LogicalKeyboardKey.space: 'B',
        LogicalKeyboardKey.keyX: 'X',
        LogicalKeyboardKey.keyY: 'Y',
        LogicalKeyboardKey.keyW: '↑',
        LogicalKeyboardKey.keyS: '↓',
        LogicalKeyboardKey.keyA: '←',
        LogicalKeyboardKey.keyD: '→',
      },
    };
    if (keys.containsKey(key)) setState(() => pressed = keys[key]);
  }

  Widget _pad(List<String> names) {
    final size = enabled(_large) ? 55.0 : 44.0;
    Widget button(String name) => SizedBox.square(
          dimension: size,
          child: Material(
            color: pressed == name ? _lime : _active,
            shape: const CircleBorder(),
            child: InkWell(
              customBorder: const CircleBorder(),
              onTap: () => setState(() => pressed = name),
              child: Center(
                child: Text(
                  name,
                  style: TextStyle(
                    fontSize: 18,
                    fontWeight: FontWeight.bold,
                    color: pressed == name ? Colors.black : Colors.white,
                  ),
                ),
              ),
            ),
          ),
        );
    return SizedBox(
      width: size * 3,
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          button(names[0]),
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [button(names[1]), button(names[2])],
          ),
          button(names[3]),
        ],
      ),
    );
  }

  List<Widget> _layout() => [
        _title(_layoutTitle),
        _plate(
          Column(
            children: [
              _switch(_enable, _virtual),
              _divider(),
              _switch(
                t('تبديل الجانبين لليد اليسرى', 'Left-handed layout'),
                _mirror,
              ),
              _divider(),
              _switch(t('أزرار كبيرة', 'Large buttons'), _large),
              _divider(),
              _switch(_mode, _compat),
            ],
          ),
        ),
        const SizedBox(height: 16),
        _title(t('معاينة الإدخال', 'Input preview')),
        _plate(
          Focus(
            autofocus: true,
            onKeyEvent: (_, event) {
              _key(event);
              return KeyEventResult.ignored;
            },
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                children: [
                  Text(
                    t(
                      'اختبر الأزرار هنا فقط. لا يتم إرسال الإدخال إلى الألعاب.',
                      'Test controls here. Input stays in this preview.',
                    ),
                  ),
                  if (enabled(_compat))
                    Text(
                      t(
                        'استخدم WASD وEnter والمسافة و X و Y.',
                        'WASD, Enter, Space, X and Y are also supported.',
                      ),
                      style: const TextStyle(color: _muted),
                    ),
                  const SizedBox(height: 12),
                  Text(
                    pressed ?? '—',
                    style: const TextStyle(
                      color: _lime,
                      fontSize: 24,
                      fontWeight: FontWeight.bold,
                    ),
                  ),
                  if (enabled(_virtual))
                    Directionality(
                      textDirection: TextDirection.ltr,
                      child: Row(
                        children: [
                          for (final direction in [
                            !enabled(_mirror),
                            enabled(_mirror),
                          ])
                            Expanded(
                              child: Center(
                                child: FittedBox(
                                  fit: BoxFit.scaleDown,
                                  child: _pad(
                                    direction
                                        ? ['↑', '←', '→', '↓']
                                        : ['Y', 'X', 'B', 'A'],
                                  ),
                                ),
                              ),
                            ),
                        ],
                      ),
                    ),
                ],
              ),
            ),
          ),
        ),
        const SizedBox(height: 12),
        _plate(
          _entry(
            t('العودة إلى الإدخال', 'Back to input'),
            icon: Icons.arrow_back,
            action: _back,
          ),
        ),
      ];

  void _graphics() => Navigator.of(context).push(
        MaterialPageRoute<void>(
          builder: (_) => GraphicsCompatibilityScreen(
            locale: widget.locale,
            nativeReport: null,
          ),
        ),
      );

  Widget _engines() => _entry(
        t('فتح مركز المحركات', 'Open engine center'),
        icon: Icons.tune,
        action: widget.onEngines,
      );

  List<Widget> _category() {
    final yes = t('مدعوم', 'Supported');
    final no = t('غير متاح', 'Unavailable');
    final free = device['free'] as int?;
    switch (section) {
      case 1:
        return [
          _plate(
            Column(
              children: [
                _entry(
                  t('لغة التطبيق', 'App language'),
                  icon: Icons.language,
                  note: widget.locale.languageCode == 'ar'
                      ? 'العربية'
                      : 'English',
                  trailing: DropdownButtonHideUnderline(
                    child: DropdownButton<String>(
                      value: widget.locale.languageCode,
                      isDense: true,
                      dropdownColor: _surface,
                      items: const [
                        DropdownMenuItem(value: 'ar', child: Text('عربي')),
                        DropdownMenuItem(value: 'en', child: Text('EN')),
                      ],
                      onChanged: (code) {
                        if (code != null) widget.onLocaleChanged(Locale(code));
                      },
                    ),
                  ),
                ),
                _divider(),
                _entry(
                  t('صلاحيات التطبيق', 'App permissions'),
                  icon: Icons.folder_open,
                  note: t(
                    'الإشعارات ومجلد الألعاب',
                    'Notifications and games folder',
                  ),
                  action: () => _appAction(false),
                ),
                _divider(),
                _entry(
                  t('مركز التحديثات', 'Update Center'),
                  icon: Icons.system_update,
                  action: () => _appAction(true),
                ),
                _divider(),
                _entry(
                  'PlayForge',
                  icon: Icons.info_outline,
                  note: '0.1.0 • 301',
                ),
              ],
            ),
          ),
        ];
      case 2:
        return [
          _plate(
            Column(
              children: [
                _entry(
                  t('المساحة المتاحة للتطبيق', 'Available app storage'),
                  icon: Icons.storage,
                  note: free == null
                      ? '—'
                      : '${(free / 1073741824).toStringAsFixed(2)} GiB',
                  action: _readDevice,
                ),
                _divider(),
                _entry(
                  t('معماريات الجهاز', 'Device architectures'),
                  icon: Icons.memory,
                  note: device['abi'] ?? '—',
                ),
                _divider(),
                _engines(),
              ],
            ),
          ),
        ];
      case 3:
        return [
          _plate(
            Column(
              children: [
                _entry(
                  t(
                    'توافق الرسوميات والمحركات',
                    'Graphics and engine compatibility',
                  ),
                  icon: Icons.image,
                  note: 'Vulkan · WineD3D · DXVK',
                  action: _graphics,
                ),
                _divider(),
                _engines(),
              ],
            ),
          ),
        ];
      case 4:
        return [
          _plate(
            Column(
              children: [
                _entry(
                  device['model'] ?? 'Android',
                  icon: Icons.phone_android,
                  note: 'Android API ${device['api'] ?? '—'}',
                ),
                _divider(),
                _switch(_mode, _compat),
                _divider(),
                _entry(
                  t('توافق طبقات التشغيل', 'Runtime compatibility'),
                  icon: Icons.layers,
                  action: _graphics,
                ),
              ],
            ),
          ),
        ];
      case 5:
        final features = List<bool>.from(device['features'] ?? const []);
        final names = [
          'USB Host',
          'Bluetooth',
          t('اللمس المتعدد', 'Multi-touch'),
          'Vulkan',
        ];
        return [
          _plate(
            Column(
              children: [
                _entry(
                  t('دعم الجهاز', 'Device support'),
                  icon: Icons.refresh,
                  action: _readDevice,
                ),
                for (int i = 0; i < names.length; i++) ...[
                  _divider(),
                  _entry(
                    names[i],
                    trailing: Text(
                      i >= features.length
                          ? '—'
                          : features[i]
                              ? yes
                              : no,
                      style: const TextStyle(color: _muted),
                    ),
                  ),
                ],
              ],
            ),
          ),
        ];
      case 6:
        return [
          _plate(
            Column(
              children: [
                _entry(
                  t('تخطيطات الإدخال السابقة', 'Previous input layouts'),
                  icon: Icons.history,
                  note: history.isEmpty
                      ? t('لا توجد تغييرات محفوظة بعد', 'No saved changes yet')
                      : t(
                          'اختر تخطيطًا لاستعادته',
                          'Select a layout to restore it',
                        ),
                ),
                for (int i = 0; i < history.length; i++) ...[
                  _divider(),
                  _entry(
                    _description(history[i]),
                    action: busy || failed
                        ? null
                        : () => _confirm(
                              history[i],
                              t('استعادة التخطيط؟', 'Restore layout?'),
                            ),
                  ),
                ],
              ],
            ),
          ),
        ];
      case 7:
        return [
          _plate(
            Column(
              children: [
                _entry(
                  t('مركز التحديثات', 'Update Center'),
                  icon: Icons.system_update,
                  action: () => _appAction(true),
                ),
                _divider(),
                _entry(
                  t('مكونات المحرك', 'Engine components'),
                  icon: Icons.inventory_2,
                  note: 'Wine · Box64 · PRoot',
                  action: widget.onEngines,
                ),
              ],
            ),
          ),
        ];
      default:
        return [
          _plate(
            Column(
              children: [
                _entry(
                  t('اختبارات المحرك وتقاريره', 'Engine tests and reports'),
                  icon: Icons.developer_mode,
                  note: 'VirGL · QEMU · Wine',
                  action: widget.onEngines,
                ),
                _divider(),
                _entry(
                  t('اختبار الإدخال', 'Test input'),
                  icon: Icons.sports_esports,
                  action: () {
                    _select(0);
                    _showPreview();
                  },
                ),
              ],
            ),
          ),
        ];
    }
  }
}

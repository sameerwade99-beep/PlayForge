import 'package:material_ui/material_ui.dart';
import 'package:flutter/services.dart';
import '../../../l10n/app_strings.dart';

class GameLibraryScreen extends StatefulWidget {
  const GameLibraryScreen({super.key, required this.locale});
  final Locale locale;

  @override
  State<GameLibraryScreen> createState() => _GameLibraryScreenState();
}

class _GameLibraryScreenState extends State<GameLibraryScreen> {
  static const _channel = MethodChannel('com.playforge/library301');
  List<Map<String, dynamic>> _games = [];
  bool _busy = true;
  String? _error;
  String t(String ar, String en) => AppStrings.text(widget.locale, ar, en);

  @override
  void initState() {
    super.initState();
    _run(_reload);
  }

  Future<void> _reload() async {
    final records = await _channel.invokeListMethod<dynamic>('list')
        .timeout(const Duration(seconds: 10)) ?? [];
    if (!mounted) return;
    setState(() {
      _games = records.map((e) => Map<String, dynamic>.from(e as Map)).toList();
    });
  }

  Future<void> _run(Future<void> Function() operation) async {
    if (!mounted) return;
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      await operation();
    } on PlatformException catch (e) {
      if (mounted) setState(() => _error = '${e.code}: ${e.message ?? ""}');
    } on MissingPluginException {
      if (mounted) {
        setState(() => _error = t('مكتبة Android غير متوفرة في هذا البناء.',
            'Android library is unavailable in this build.'));
      }
    } catch (e) {
      if (mounted) setState(() => _error = e.toString());
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _add(bool folder) async {
    final paths = await _channel.invokeListMethod<String>(
        folder ? 'pickFolder' : 'pickExe');
    if (!mounted || paths == null || paths.isEmpty) return;
    try {
      final selected = await showDialog<int>(
        context: context,
        builder: (context) => AlertDialog(
          title: Text(t('اختر ملف التشغيل', 'Choose game executable')),
          content: SizedBox(
            width: 480,
            height: (paths.length > 5 ? 280 : paths.length * 56).toDouble(),
            child: ListView.builder(
              itemCount: paths.length,
              itemBuilder: (_, i) => ListTile(
                leading: const Icon(Icons.insert_drive_file_outlined),
                title: Text(paths[i]),
                onTap: () => Navigator.pop(context, i),
              ),
            ),
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(context),
              child: Text(t('إلغاء', 'Cancel')),
            ),
          ],
        ),
      );
      if (selected == null) return;
      await _channel.invokeMethod<dynamic>('add', {'index': selected});
      await _reload();
    } finally {
      await _channel.invokeMethod<void>('cancelSelection');
    }
  }

  Future<void> _settings(Map<String, dynamic> game) async {
    final name = TextEditingController(text: game['name'] as String);
    var cpu = game['cpu'] as int;
    var ram = game['ram'] as int;
    var resolution = game['resolution'] as String;
    try {
      final result = await showDialog<Map<String, dynamic>>(
        context: context,
        builder: (context) => StatefulBuilder(
          builder: (context, setDialogState) => AlertDialog(
            title: Text(t('إعدادات اللعبة', 'Game settings')),
            content: SingleChildScrollView(
              child: Column(
                mainAxisSize: MainAxisSize.min,
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  TextField(
                    controller: name,
                    maxLength: 120,
                    decoration: InputDecoration(labelText: t('الاسم', 'Name')),
                  ),
                  const SizedBox(height: 12),
                  Text(t(
                      'يتم حفظ تفضيلات المحرك فقط. لن تطبق حتى يتم اعتماد تشغيل الألعاب الخارجية.',
                      'Engine preferences are saved only, not applied until external game execution is validated.')),
                  const SizedBox(height: 8),
                  DropdownButtonFormField<int>(
                    initialValue: cpu,
                    decoration: const InputDecoration(labelText: 'vCPU'),
                    items: [2, 4, 8].map((v) => DropdownMenuItem(value: v, child: Text('$v'))).toList(),
                    onChanged: (v) => setDialogState(() => cpu = v!),
                  ),
                  DropdownButtonFormField<int>(
                    initialValue: ram,
                    decoration: const InputDecoration(labelText: 'RAM (MiB)'),
                    items: [2048, 3072, 4096].map((v) => DropdownMenuItem(value: v, child: Text('$v'))).toList(),
                    onChanged: (v) => setDialogState(() => ram = v!),
                  ),
                  DropdownButtonFormField<String>(
                    initialValue: resolution,
                    decoration: InputDecoration(labelText: t('الدقة', 'Resolution')),
                    items: ['960x540', '1280x720', '1920x1080'].map((v) => DropdownMenuItem(value: v, child: Text(v))).toList(),
                    onChanged: (v) => setDialogState(() => resolution = v!),
                  ),
                ],
              ),
            ),
            actions: [
              TextButton(onPressed: () => Navigator.pop(context), child: Text(t('إلغاء', 'Cancel'))),
              FilledButton(
                onPressed: () {
                  if (name.text.trim().isEmpty) return;
                  Navigator.pop(context, {
                    'id': game['id'], 'name': name.text.trim(),
                    'cpu': cpu, 'ram': ram, 'resolution': resolution,
                  });
                },
                child: Text(t('حفظ', 'Save')),
              ),
            ],
          ),
        ),
      );
      if (result != null) {
        await _channel.invokeMethod<dynamic>('settings', result);
        await _reload();
      }
    } finally {
      name.dispose();
    }
  }

  Future<void> _remove(Map<String, dynamic> game) async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: Text(t('إزالة من المكتبة؟', 'Remove from library?')),
        content: Text(t('لن تحذف ملفات اللعبة الأصلية.', 'Original game files will not be deleted.')),
        actions: [
          TextButton(onPressed: () => Navigator.pop(context, false), child: Text(t('إلغاء', 'Cancel'))),
          TextButton(onPressed: () => Navigator.pop(context, true), child: Text(t('إزالة', 'Remove'))),
        ],
      ),
    );
    if (confirmed != true) return;
    await _channel.invokeMethod<void>('remove', {'id': game['id']});
    await _reload();
  }

  Future<void> _verify(Map<String, dynamic> game) async {
    final result = await _channel.invokeMapMethod<String, dynamic>('verify', {'id': game['id']});
    if (!mounted) return;
    if (result?['status'] != 'verified_header') {
      throw StateError('Executable verification failed');
    }
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(t(
        'تم التحقق من الوصول وترويسة EXE فقط. لم تشغل اللعبة.',
        'File access and EXE header verified only. Game not run.'))));
  }

  Future<void> _prepare(Map<String, dynamic> game) async {
    final result = await _channel.invokeMapMethod<String, dynamic>('prepare', {'id': game['id']});
    if (!mounted) return;
    if (result == null || result['status'] != 'staged_not_executed') {
      throw StateError('Game staging failed');
    }
    final report = result;
    final mib = (report['bytes'] as int) / (1024 * 1024);
    await showDialog<void>(
      context: context,
      builder: (context) => AlertDialog(
        title: Text(t('اكتمل تجهيز ملفات اللعبة', 'Game files staged')),
        content: Text(
          '${t('الملفات', 'Files')}: ${report['files']}\n'
          '${t('الحجم', 'Size')}: ${mib.toStringAsFixed(1)} MiB\n'
          'vCPU: ${report['cpu']} | RAM: ${report['ram']} MiB\n'
          '${t('الدقة', 'Resolution')}: ${report['resolution']}\n\n'
          '${t('نسخة مؤقتة خاصة بالتطبيق. لم تبدأ Wine ولم تطبق الإعدادات على المحرك.', 'Private temporary copy. Wine has not started and settings are not applied to the engine.')}',
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(context), child: Text(t('إغلاق', 'Close'))),
        ],
      ),
    );
  }

  Future<void> _buildGuestDisk(Map<String, dynamic> game) async {
    final report = await _channel.invokeMapMethod<String, dynamic>('buildGuestDisk', {'id': game['id']});
    if (!mounted) return;
    if (report == null || report['status'] != 'disk_not_executed') {
      throw StateError('Guest disk generation failed');
    }
    final mib = (report['bytes'] as int) / (1024 * 1024);
    await showDialog<void>(
      context: context,
      builder: (context) => AlertDialog(
        title: Text(t('تم إنشاء قرص اللعبة', 'Game disk created')),
        content: Text(
          '${t('الملفات', 'Files')}: ${report['files']}\n'
          '${t('الحجم', 'Size')}: ${mib.toStringAsFixed(1)} MiB\n'
          'vCPU: ${report['cpu']} | RAM: ${report['ram']} MiB\n'
          '${t('الدقة', 'Resolution')}: ${report['resolution']}\n'
          'SHA-256: ${report['sha256']}\n\n'
          '${t('قرص بيانات محلي فقط. لم يرفق بالمحرك ولم تبدأ اللعبة.', 'Local data disk only. It has not been attached to the engine and the game has not started.')}',
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(context), child: Text(t('إغلاق', 'Close'))),
        ],
      ),
    );
  }

  Future<void> _discard(Map<String, dynamic> game) async {
    await _channel.invokeMethod<void>('discardPrepared', {'id': game['id']});
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(t(
      'تم مسح النسخة المؤقتة فقط.', 'Temporary copy cleared.'))));
  }

  @override
  Widget build(BuildContext context) => ListView(
        padding: const EdgeInsets.all(18),
        children: [
          Text(t('مكتبة الألعاب', 'Game library'),
              style: const TextStyle(fontSize: 22, fontWeight: FontWeight.bold)),
          const SizedBox(height: 12),
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(t('إضافة لعبة', 'Add a game'),
                      style: Theme.of(context).textTheme.titleLarge),
                  const SizedBox(height: 8),
                  Text(t('اختر مجلد اللعبة كاملا للاحتفاظ بالوصول إلى ملفاتها، أو حدد ملف EXE منفردا.',
                      'Choose a game folder to retain access to its files, or select a single EXE.')),
                  const SizedBox(height: 12),
                  Wrap(
                    spacing: 10,
                    runSpacing: 8,
                    children: [
                      FilledButton.icon(
                        onPressed: _busy ? null : () => _run(() => _add(true)),
                        icon: const Icon(Icons.folder_open),
                        label: Text(t('اختيار مجلد اللعبة', 'Choose game folder')),
                      ),
                      OutlinedButton.icon(
                        onPressed: _busy ? null : () => _run(() => _add(false)),
                        icon: const Icon(Icons.insert_drive_file_outlined),
                        label: Text(t('اختيار EXE', 'Choose EXE')),
                      ),
                    ],
                  ),
                ],
              ),
            ),
          ),
          if (_busy)
            Padding(
              padding: const EdgeInsets.symmetric(vertical: 8),
              child: Text(t('جار إكمال العملية…', 'Operation in progress…')),
            ),
          if (_error != null)
            Card(child: ListTile(
              leading: const Icon(Icons.error_outline),
              title: Text(t('تعذر إكمال العملية', 'Operation could not complete')),
              subtitle: Text(_error!),
              trailing: IconButton(
                tooltip: t('إعادة التحميل', 'Reload'),
                onPressed: _busy ? null : () => _run(_reload),
                icon: const Icon(Icons.refresh),
              ),
            )),
          if (_games.isEmpty && !_busy && _error == null)
            Card(child: ListTile(
              leading: const Icon(Icons.sports_esports),
              title: Text(t('مكتبتك فارغة حاليا', 'Your library is empty')),
            )),
          for (final game in _games)
            Card(
              child: Padding(
                padding: const EdgeInsets.all(14),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(children: [
                      const Icon(Icons.sports_esports, size: 32),
                      const SizedBox(width: 12),
                      Expanded(child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(game['name'] as String, style: Theme.of(context).textTheme.titleLarge),
                          Text(game['path'] as String),
                          Text('${game["architecture"]} • Wine 11'),
                        ],
                      )),
                    ]),
                    const SizedBox(height: 8),
                    Text(t('التشغيل والتحكم الخارجي غير معتمدين بعد.',
                        'External game launch and controls are not validated yet.')),
                    Text(t('التجهيز ينسخ ملفات اللعبة إلى مساحة مؤقتة وقد يتطلب مساحة كبيرة.', 'Preparation copies game files to temporary storage and may require substantial space.')),
                    Wrap(spacing: 8, children: [
                      OutlinedButton.icon(
                        onPressed: _busy ? null : () => _run(() => _verify(game)),
                        icon: const Icon(Icons.fact_check_outlined),
                        label: Text(t('تحقق من الملف', 'Verify file')),
                      ),
                      OutlinedButton.icon(
                        onPressed: _busy ? null : () => _run(() => _prepare(game)),
                        icon: const Icon(Icons.folder_open),
                        label: Text(t('تجهيز ملفات اللعبة', 'Prepare game files')),
                      ),
                      OutlinedButton.icon(
                        onPressed: _busy ? null : () => _run(() => _buildGuestDisk(game)),
                        icon: const Icon(Icons.storage),
                        label: Text(t('إنشاء قرص اللعبة', 'Create game disk')),
                      ),
                      TextButton.icon(
                        onPressed: _busy ? null : () => _run(() => _discard(game)),
                        icon: const Icon(Icons.delete_outline),
                        label: Text(t('مسح النسخة المؤقتة', 'Clear temporary copy')),
                      ),
                      TextButton.icon(
                        onPressed: _busy ? null : () => _run(() => _settings(game)),
                        icon: const Icon(Icons.settings),
                        label: Text(t('الإعدادات', 'Settings')),
                      ),
                      TextButton.icon(
                        onPressed: _busy ? null : () => _run(() => _remove(game)),
                        icon: const Icon(Icons.remove_circle_outline),
                        label: Text(t('إزالة', 'Remove')),
                      ),
                    ]),
                  ],
                ),
              ),
            ),
        ],
      );
}

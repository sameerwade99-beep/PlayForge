import 'library_live_328.dart';

import 'dart:typed_data' as pf325_data;

import 'package:material_ui/material_ui.dart';
import 'package:flutter/services.dart';

import '../../../l10n/app_strings.dart';

class GameLibraryScreen extends StatefulWidget {
  const GameLibraryScreen({super.key, required this.locale, this.onSnapshot});
  final Locale locale;
  final void Function(List<String>, bool, bool)? onSnapshot;

  @override
  State<GameLibraryScreen> createState() => GameLibraryScreenState();
}

class GameLibraryScreenState extends State<GameLibraryScreen> {
  static const _channel = MethodChannel('com.playforge/library301');
  List<Map<String, dynamic>> _games = [];
  bool _busy = true;
  String? _error;
  final _search = TextEditingController();

  @override
  void dispose() {
    _search.dispose();
    super.dispose();
  }

  // Share confirmed names, never SAF paths or duplicate list/picker requests.
  void _publishSnapshot() {
    final names = List<String>.unmodifiable(
      _games.reversed.take(3).map((e) => e['name'] as String),
    );
    final busy = _busy;
    final unavailable = _error != null;
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (mounted) widget.onSnapshot?.call(names, busy, unavailable);
    });
  }

  Future<void> addFolderFromHome() async {
    if (!mounted || _busy) return;
    await _run(() => _add(true));
  }

  String t(String ar, String en) => AppStrings.text(widget.locale, ar, en);

  @override
  void initState() {
    super.initState();
    _run(_reload);
  }

  Future<void> _reload() async {
    final records =
        await _channel
            .invokeListMethod<dynamic>('list')
            .timeout(const Duration(seconds: 10)) ??
        [];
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
    _publishSnapshot();
    try {
      await operation();
    } on PlatformException catch (e) {
      if (mounted) setState(() => _error = '${e.code}: ${e.message ?? ""}');
    } on MissingPluginException {
      if (mounted) {
        setState(
          () => _error = t(
            'مكتبة Android غير متوفرة في هذا البناء.',
            'Android library is unavailable in this build.',
          ),
        );
      }
    } catch (e) {
      if (mounted) setState(() => _error = e.toString());
    } finally {
      if (mounted) {
        setState(() => _busy = false);
        _publishSnapshot();
      }
    }
  }

  Future<void> _add(bool folder) async {
    final paths = await _channel.invokeListMethod<String>(
      folder ? 'pickFolder' : 'pickExe',
    );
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

  // Mirror the reviewed ordinary-route profiles. This is explanatory UI only:
  // the existing native admission/configuration remains authoritative.
  static const _preparedCpu = 8, _preparedRam = 3072, _directRam = 4096;
  static const _desktopTarget = '1280x720';

  bool _preparedCompatible(int cpu, int ram, String resolution) =>
      cpu == _preparedCpu && ram == _preparedRam && resolution == _desktopTarget;

  bool _preparedAllowed(Map<String, dynamic> game) =>
      game['cpu'] == _preparedCpu && game['ram'] == _preparedRam &&
      game['resolution'] == _desktopTarget;

  String _preparedProfile() => t(
      'المسار المجهّز: $_preparedCpu vCPU / $_preparedRam MiB / سطح مكتب 1280×720 (ثابت)',
      'Prepared route: $_preparedCpu vCPU / $_preparedRam MiB / 1280×720 desktop (fixed)');
  String _directProfile() => t(
      'المسار المباشر: $_preparedCpu vCPU / $_directRam MiB / سطح مكتب 1280×720 (ثابت)',
      'Direct route: $_preparedCpu vCPU / $_directRam MiB / 1280×720 desktop (fixed)');
  String _preparedWarning() => t(
      'التفضيلات المحفوظة لا توافق المسار المجهّز. استعد ملفه المعتمد قبل تشغيله أو فحص جلسته.',
      'Saved preferences do not match the prepared route. Restore its reviewed profile before launching or verifying its session.');

  Future<void> _restorePreparedProfile(Map<String, dynamic> game) async {
    if (_preparedAllowed(game)) return;
    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: Text(t('استعادة ملف التشغيل المجهّز؟', 'Restore reviewed prepared profile?')),
        content: Text(t(
          'سيُحفظ 8 vCPU و3072 MiB و1280×720 فقط، ويبقى اسم اللعبة وملفاتها كما هي. لن يبدأ تشغيل أو نسخ أو حذف. قد تحتاج إلى إعادة إنشاء القرص المجهّز يدويًا.',
          'Save 8 vCPU, 3072 MiB and 1280×720 only. The game name and original files stay unchanged. No launch, copying or deletion occurs. You may need to recreate the prepared disk manually.',
        )),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: Text(t('إلغاء', 'Cancel'))),
          FilledButton(onPressed: () => Navigator.pop(ctx, true), child: Text(t('استعادة', 'Restore'))),
        ],
      ),
    );
    if (!mounted || ok != true) return;
    await _channel.invokeMethod<dynamic>('settings', {
      'id': game['id'],
      'name': game['name'],
      'cpu': _preparedCpu,
      'ram': _preparedRam,
      'resolution': _desktopTarget,
    });
    await _reload();
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(t(
      'تم حفظ الملف المعتمد. أعد إنشاء القرص المجهّز يدويًا إذا كان غير متوافق؛ لم يتم التحقق من جاهزيته.',
      'Reviewed profile saved. Recreate an incompatible prepared disk manually; disk readiness has not been checked.',
    ))));
  }

  Future<void> _settings(Map<String, dynamic> game) async {
    final name = TextEditingController(text: game['name'] as String);
    var cpu = game['cpu'] as int;
    var ram = game['ram'] as int;
    var resolution = game['resolution'] as String;
    try {
      final route = DialogRoute<Map<String, dynamic>>(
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
                  if (game['folder'] == true) Text(_directProfile()),
                  Text(_preparedProfile()),
                  if (!_preparedCompatible(cpu, ram, resolution))
                    Text(_preparedWarning(), key: const ValueKey('prepared-incompatible-draft')),
                  const SizedBox(height: 8),
                  Text(t(
                    'القيم المحفوظة: $cpu vCPU / $ram MiB / $resolution — ليست إعدادات المحرك الفعلية.',
                    'Saved values: $cpu vCPU / $ram MiB / $resolution — not active engine settings.',
                  )),
                  ExpansionTile(
                    key: const ValueKey('saved-profile-draft'),
                    title: Text(t('تفضيلات محفوظة فقط (متقدمة)', 'Saved-only draft (advanced)')),
                    subtitle: Text(t('لا تغيّر المحرك وقد تمنع التشغيل المجهّز.', 'Does not change the engine and may block prepared launch.')),
                    children: [
                  DropdownButtonFormField<int>(
                    initialValue: cpu,
                    decoration: InputDecoration(labelText: t('vCPU (محفوظ فقط)', 'vCPU (saved only)')),
                    items: [2, 4, 8]
                        .map(
                          (v) => DropdownMenuItem(value: v, child: Text('$v')),
                        )
                        .toList(),
                    onChanged: (v) => setDialogState(() => cpu = v!),
                  ),
                  DropdownButtonFormField<int>(
                    initialValue: ram,
                    decoration: InputDecoration(labelText: t('RAM (محفوظ فقط)', 'RAM (MiB, saved only)')),
                    items: [2048, 3072, 4096]
                        .map(
                          (v) => DropdownMenuItem(value: v, child: Text('$v')),
                        )
                        .toList(),
                    onChanged: (v) => setDialogState(() => ram = v!),
                  ),
                  DropdownButtonFormField<String>(
                    initialValue: resolution,
                    decoration: InputDecoration(
                      labelText: t('الدقة (محفوظة فقط)', 'Resolution (saved only)'),
                    ),
                    items: ['960x540', '1280x720', '1920x1080']
                        .map((v) => DropdownMenuItem(value: v, child: Text(v)))
                        .toList(),
                    onChanged: (v) => setDialogState(() => resolution = v!),
                  ),
                    ],
                  ),
                ],
              ),
            ),
            actions: [
              TextButton(
                onPressed: () => Navigator.pop(context),
                child: Text(t('إلغاء', 'Cancel')),
              ),
              FilledButton(
                onPressed: () {
                  if (name.text.trim().isEmpty) return;
                  Navigator.pop(context, {
                    'id': game['id'],
                    'name': name.text.trim(),
                    'cpu': cpu,
                    'ram': ram,
                    'resolution': resolution,
                  });
                },
                child: Text(t('حفظ', 'Save')),
              ),
            ],
          ),
        ),
      );
      final result = await Navigator.of(context, rootNavigator: true).push(route);
      await route.completed;
      if (result != null && mounted) {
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
        content: Text(
          t(
            'لن تحذف ملفات اللعبة الأصلية.',
            'Original game files will not be deleted.',
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context, false),
            child: Text(t('إلغاء', 'Cancel')),
          ),
          TextButton(
            onPressed: () => Navigator.pop(context, true),
            child: Text(t('إزالة', 'Remove')),
          ),
        ],
      ),
    );
    if (confirmed != true) return;
    await _channel.invokeMethod<void>('remove', {'id': game['id']});
    await _reload();
  }

  Future<void> _verify(Map<String, dynamic> game) async {
    final result = await _channel.invokeMapMethod<String, dynamic>('verify', {
      'id': game['id'],
    });
    if (!mounted) return;
    if (result?['status'] != 'verified_header') {
      throw StateError('Executable verification failed');
    }
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text(
          t(
            'تم التحقق من الوصول وترويسة EXE فقط. لم تشغل اللعبة.',
            'File access and EXE header verified only. Game not run.',
          ),
        ),
      ),
    );
  }

  Future<void> _prepare(Map<String, dynamic> game) async {
    final result = await _channel.invokeMapMethod<String, dynamic>('prepare', {
      'id': game['id'],
    });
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
          TextButton(
            onPressed: () => Navigator.pop(context),
            child: Text(t('إغلاق', 'Close')),
          ),
        ],
      ),
    );
  }

  Future<void> _buildGuestDisk(Map<String, dynamic> game) async {
    final report = await _channel.invokeMapMethod<String, dynamic>(
      'buildGuestDisk',
      {'id': game['id']},
    );
    if (!mounted) return;
    if (report == null || report['status'] != 'disk_not_executed') {
      throw StateError('Guest disk generation failed');
    }
    final mib = (report['bytes'] as int) / (1024 * 1024);
    final sessionStatus = report['sessionStatus'];
    final sessionMessage = switch (sessionStatus) {
      'config_ready_not_executed' => t(
        'تم تجهيز إعدادات جلسة Wine والتحقق من القرص. لم تبدأ اللعبة.',
        'Wine session config prepared and disk verified. Game not started.',
      ),
      'unsupported_size' => t(
        'حجم القرص خارج النطاق المختبر (أكبر من 64 MiB وحتى 2560 MiB).',
        'Disk outside reviewed range (over 64 MiB through 2560 MiB).',
      ),
      'unsupported_profile' => t(
        'الجلسة التجريبية تتطلب 8 vCPU و3072 MiB ودقة 1280x720.',
        'Reviewed session requires 8 vCPU, 3072 MiB and 1280x720.',
      ),
      _ => t('إعدادات الجلسة غير متوفرة.', 'Session config unavailable.'),
    };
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
          '$sessionMessage\n\n'
          '${t('قرص بيانات محلي فقط. لم يرفق بالمحرك ولم تبدأ اللعبة.', 'Local data disk only. It has not been attached to the engine and the game has not started.')}',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context),
            child: Text(t('إغلاق', 'Close')),
          ),
        ],
      ),
    );
  }

  Future<void> _testFixedProfile(int cpu) async {
    final report = await _channel.invokeMapMethod<String, dynamic>(
      'testFixedProfile309',
      cpu,
    );
    if (!mounted) return;
    if (report == null ||
        report['cpu'] != (cpu >= 312 ? 8 : cpu) ||
        report['userGameExecuted'] != false ||
        report['controlsVerified'] != false ||
        ![
          'fixed_profile_ok',
          'fixed_profile_failed',
        ].contains(report['status'])) {
      throw StateError('Invalid fixed profile test result');
    }
    final ok = report['status'] == 'fixed_profile_ok';
    final scope = t(
      'اختبار القرص المؤقت المباشر فقط. لم تشغل لعبتك.',
      'Fixed synthetic data and disposable storage test only. Your game was not run.',
    );
    final details = [
      report['phases'],
      report['reason'],
      report['log'],
    ].join('\n');
    await showDialog<void>(
      context: context,
      builder: (context) => AlertDialog(
        title: Text(
          ok
              ? t('نجح اختبار إعدادات Wine', 'Fixed Wine profile passed')
              : t('فشل اختبار إعدادات Wine', 'Fixed Wine profile failed'),
        ),
        content: SizedBox(
          width: 560,
          child: SingleChildScrollView(
            child: SelectableText('$scope\n\n$details'),
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context),
            child: Text(t('إغلاق', 'Close')),
          ),
        ],
      ),
    );
  }

  Future<void> _testFixedTransfer() async {
    final report = await _channel.invokeMapMethod<String, dynamic>(
      'testFixedTransfer308',
    );
    if (!mounted) return;
    if (report == null ||
        report['userGameExecuted'] != false ||
        report['controlsVerified'] != false ||
        ![
          'fixed_wine_disk_ok',
          'fixed_wine_disk_failed',
        ].contains(report['status'])) {
      throw StateError('Invalid fixed Wine test result');
    }
    final ok = report['status'] == 'fixed_wine_disk_ok';
    final scope = t(
      'اختبار مستقل بملف ثابت. لم تشغل لعبتك ولم يختبر التحكم.',
      'Independent fixed fixture. Your game was not run and controls were not tested.',
    );
    final details = [
      report['phases'],
      report['reason'],
      report['log'],
    ].join('\n');
    await showDialog<void>(
      context: context,
      builder: (context) => AlertDialog(
        title: Text(
          ok
              ? t('نجح اختبار ربط قرص Wine', 'Fixed Wine disk test passed')
              : t('فشل اختبار ربط قرص Wine', 'Fixed Wine disk test failed'),
        ),
        content: SizedBox(
          width: 560,
          child: SingleChildScrollView(
            child: SelectableText('$scope\n\n$details'),
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context),
            child: Text(t('إغلاق', 'Close')),
          ),
        ],
      ),
    );
  }

  Future<void> _validatePreparedSession(Map<String, dynamic> game) async {
    final report = await _channel.invokeMapMethod<String, dynamic>(
      'validatePreparedSession',
      {'id': game['id']},
    );
    if (!mounted) return;
    if (report?['status'] != 'prepared_session_verified_not_executed') {
      throw StateError('Prepared session verification failed');
    }
    await showDialog<void>(
      context: context,
      builder: (context) => AlertDialog(
        title: Text(t('تم التحقق من جلسة اللعبة', 'Prepared session verified')),
        content: Text(
          t(
            'تم التحقق من القرص وإعدادات الجلسة والنسخة المعزولة. لم تبدأ اللعبة.',
            'Disk, session configuration and isolated copy verified. Game not started.',
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context),
            child: Text(t('إغلاق', 'Close')),
          ),
        ],
      ),
    );
  }

  Future<void> _launchPreparedGame317(
    Map<String, dynamic>? game, {
    String method = 'launchPreparedGame317',
  }) async {
    final completion = _channel.invokeMapMethod<String, dynamic>(
      method,
      game == null ? null : {'id': game['id']},
    );
    await showDialog<void>(
      context: context,
      barrierDismissible: false,
      builder: (_) => LibraryLive328Dialog(
        channel: _channel,
        completion: completion,
        translate: t,
      ),
    );
    final report = await completion;
    if (!mounted || report?['status'] == 'cancelled') return;
    if (report == null ||
        ![
          'library_session_complete',
          'library_session_incomplete',
        ].contains(report['status'])) {
      throw StateError('Invalid library session report');
    }
    final complete = report['status'] == 'library_session_complete';
    final details = [
      report['phases'],
      report['reason'],
      report['log'],
    ].join('\n');
    final snapshots = <Map<dynamic, dynamic>>[];
    final raw = report['rootSnapshots'];
    if (raw is List && raw.length <= 4) {
      for (final item in raw) {
        if (item is Map &&
            item['sequence'] is int &&
            item['png'] is pf325_data.Uint8List) {
          final bytes = item['png'] as pf325_data.Uint8List;
          if (bytes.isNotEmpty && bytes.length <= 100000) snapshots.add(item);
        }
      }
    }
    await showDialog<void>(
      context: context,
      builder: (context) => AlertDialog(
        title: Text(
          complete
              ? t('انتهت جلسة Wine', 'Wine session completed')
              : t('جلسة Wine غير مكتملة', 'Wine session incomplete'),
        ),
        content: SizedBox(
          width: 560,
          child: SingleChildScrollView(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                if (snapshots.isNotEmpty) ...[
                  Text(
                    t(
                      'لقطات شاشة الضيف بعد الاختبار (ليست بثًا مباشرًا)',
                      'Guest root snapshots after the test (not live playback)',
                    ),
                  ),
                  for (final item in snapshots) ...[
                    Text('${t('عينة', 'Sample')} ${item['sequence']}'),
                    Image.memory(
                      item['png'] as pf325_data.Uint8List,
                      width: 320,
                      height: 180,
                      fit: BoxFit.contain,
                      filterQuality: FilterQuality.none,
                      errorBuilder: (context, error, stack) => Text(
                        t('تعذر عرض اللقطة', 'Snapshot could not be displayed'),
                      ),
                    ),
                  ],
                  const SizedBox(height: 12),
                ],
                SelectableText(
                  "${t('جلسة Wine تجريبية. رمز الخروج', 'Experimental Wine session. Exit code')}: ${report['exitCode']}\n\n$details",
                ),
              ],
            ),
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context),
            child: Text(t('إغلاق', 'Close')),
          ),
        ],
      ),
    );
  }

  Future<void> _discard(Map<String, dynamic> game) async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: Text(t('مسح النسخة المؤقتة؟', 'Clear temporary copy?')),
        content: Text(t('لن تُحذف ملفات اللعبة الأصلية.', 'Original game files will not be deleted.')),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx, false), child: Text(t('إلغاء', 'Cancel'))),
          FilledButton(onPressed: () => Navigator.pop(ctx, true), child: Text(t('مسح', 'Clear'))),
        ],
      ),
    );
    if (!mounted || confirmed != true) return;
    await _channel.invokeMethod<void>('discardPrepared', {'id': game['id']});
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text(
          t('تم مسح النسخة المؤقتة فقط.', 'Temporary copy cleared.'),
        ),
      ),
    );
  }

  Future<void> openFixedDiagnostics() async {
    if (!mounted || _busy) return;
    bool running = false;
    await Navigator.of(context, rootNavigator: true).push<void>(MaterialPageRoute<void>(
      builder: (_) => StatefulBuilder(
        builder: (ctx, update) {
          Future<void> execute(Future<void> Function() operation) async {
            if (running || _busy || !mounted) return;
            update(() => running = true);
            try {
              await _run(operation);
            } finally {
              if (ctx.mounted) update(() => running = false);
            }
          }
          return PopScope(
            canPop: !running,
            child: Directionality(
            textDirection: widget.locale.languageCode == 'ar' ? TextDirection.rtl : TextDirection.ltr,
            child: Scaffold(
              appBar: AppBar(title: Text(t('فحوصات ثابتة للمطوّر', 'Fixed developer diagnostics')),
                actions: [TextButton(onPressed: running ? null : () => Navigator.pop(ctx), child: Text(t('إغلاق', 'Close')))]),
              body: SingleChildScrollView(padding: const EdgeInsets.all(16), child: Column(children: [
      if (running) Text(t('جار إكمال العملية…', 'Operation in progress…')),
      if (_error != null) ListTile(leading: const Icon(Icons.error_outline), title: Text(t('تعذر إكمال العملية', 'Operation could not complete')), subtitle: Text(_error!)),
      Card(
        child: ListTile(
          title: Text(
            t('اختبار ربط قرص Wine 11', 'Test Wine 11 disk connection'),
          ),
          subtitle: Text(
            t(
              'اختبار ملف ثابت فقط، لا يشغل ألعاب المكتبة.',
              'Fixed fixture only; does not run library games.',
            ),
          ),
          onTap: running ? null : () => execute( _testFixedTransfer),
        ),
      ),
      Card(
        child: ListTile(
          title: Text(
            t('اختبار بيانات Wine الكبيرة', 'Test Wine large game data'),
          ),
          subtitle: const Text(
            '8 vCPU / 3072 MiB / 1280x720 / 2056 MiB synthetic data',
          ),
          onTap: running ? null : () => execute( () => _testFixedProfile(312)),
        ),
      ),
      for (final selector in [313, 314])
        Card(
          child: ListTile(
            title: Text(
              selector == 313
                  ? t('اختبار جلسة Wine الأولى', 'Test Wine session root')
                  : t('اختبار جلسة Wine الثانية', 'Test Wine session nested'),
            ),
            subtitle: const Text('8 vCPU / 3072 MiB / 1280x720'),
            onTap: running ? null : () => execute( () => _testFixedProfile(selector)),
          ),
        ),
      for (final selector in [315, 316])
        Card(
          child: ListTile(
            title: Text(
              selector == 315
                  ? t('اختبار خروج Wine 0', 'Test Wine process exit 0')
                  : t('اختبار خروج Wine 23', 'Test Wine process exit 23'),
            ),
            subtitle: const Text('Fixed synthetic EXE / 8 vCPU / 3072 MiB'),
            onTap: running ? null : () => execute( () => _testFixedProfile(selector)),
          ),
        ),
      for (final cpu in [4, 8])
        Card(
          child: ListTile(
            title: Text(
              cpu == 4
                  ? t(
                      'اختبار قرص Wine مباشر: 4 أنوية',
                      'Test Wine direct scratch: 4 cores',
                    )
                  : t(
                      'اختبار قرص Wine مباشر: 8 أنوية',
                      'Test Wine direct scratch: 8 cores',
                    ),
            ),
            subtitle: Text(
              cpu == 4
                  ? '2048 MiB / 960x540 / 512 MiB'
                  : '3072 MiB / 1280x720 / 3 GiB',
            ),
            onTap: running ? null : () => execute( () => _testFixedProfile(cpu)),
          ),
        ),
      Card(
        key: const ValueKey('pf353-fixed-gpu-test'),
        child: ListTile(
          title: Text(
            t(
              'PF353 اختبار نافذة Windows وتسريع GPU',
              'PF353 Windows GPU window test',
            ),
          ),
          subtitle: Text(
            t(
              'اختبار ثابت دون لعبة. انتظر ظهور النافذة الخضراء، ثم اضغط داخلها لتتحول إلى الأحمر وأرسل التقرير.',
              'Fixed test, not a game. Wait for the green window, tap inside to turn it red, then copy the report.',
            ),
          ),
          onTap: running
              ? null
              : () => execute(
                  () => _launchPreparedGame317(
                    null,
                    method: 'testAccelerated353',
                  ),
                ),
          trailing: TextButton(
            onPressed: running
                ? null
                : () => execute(
                    () => _launchPreparedGame317(
                      null,
                      method: 'testAccelerated353',
                    ),
                  ),
            child: Text(t('اختبار', 'Test')),
          ),
        ),
      ),
              ])),
            ),
          ));
        },
      ),
    ));
  }

  Future<void> _details(Map<String, dynamic> game) async {
    final compatible = _preparedAllowed(game);
    Widget row(String label, IconData icon, Future<void> Function() action, BuildContext ctx, {bool enabled = true}) =>
        ListTile(leading: Icon(icon), title: Text(label), enabled: enabled,
          onTap: enabled ? () => Navigator.pop(ctx, action) : null);
    final route = DialogRoute<Future<void> Function()>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: Text(game['name'] as String),
        content: SizedBox(width: 560, child: SingleChildScrollView(child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(game['path'] as String),
            if (game['folder'] == true) Text(_directProfile()),
            Text(_preparedProfile()),
            Text(t('دقة سطح المكتب المستهدفة، وليست ضمانًا لدقة اللعبة أو سرعتها. عدد عمال الرسم 2 أو 4 في التشغيل المجهّز مستقل عن عدد vCPU.', 'Desktop target, not a guarantee of game resolution or speed. Prepared launch’s 2/4 render workers are separate from vCPU.')),
            if (!compatible) ...[
              Text(_preparedWarning(), key: const ValueKey('prepared-incompatible-details')),
              row(t('استعادة ملف التشغيل المجهّز المعتمد', 'Restore reviewed prepared profile'), Icons.restore, () => _restorePreparedProfile(game), ctx),
            ],
            Text(t('التشغيل والتحكم الخارجي غير معتمدين بعد.', 'External game launch and controls are not validated yet.')),
            const Divider(),
            Text(t('التحقق والتجهيز', 'Verification and preparation'), style: Theme.of(ctx).textTheme.titleMedium),
            Text(t('التجهيز ينسخ ملفات اللعبة إلى مساحة مؤقتة وقد يتطلب مساحة كبيرة.', 'Preparation copies game files to temporary storage and may require substantial space.')),
            row(t('تحقق من الملف', 'Verify file'), Icons.fact_check_outlined, () => _verify(game), ctx),
            row(t('تجهيز ملفات اللعبة', 'Prepare game files'), Icons.folder_open, () => _prepare(game), ctx),
            row(t('إنشاء قرص اللعبة', 'Create game disk'), Icons.storage, () => _buildGuestDisk(game), ctx),
            Text(t('قرص بيانات فقط؛ جلسة التشغيل المجهّز تتطلب حجمًا أكبر من 64 MiB وحتى 2560 MiB وملفًا معتمدًا والتحقق من القرص.', 'Data disk only; prepared execution requires over 64 MiB through 2560 MiB, the reviewed profile and disk verification.')),
            row(t('فحص جلسة اللعبة', 'Verify prepared session'), Icons.check_circle_outline, () => _validatePreparedSession(game), ctx, enabled: compatible),
            const Divider(),
            Text(t('طرق تشغيل تجريبية', 'Experimental launch routes'), style: Theme.of(ctx).textTheme.titleMedium),
            row(t('تشغيل تجريبي', 'Experimental launch'), Icons.play_arrow, () => _launchPreparedGame317(game), ctx, enabled: compatible),
            row(t('تشغيل VirGL تجريبي', 'Experimental VirGL launch'), Icons.speed, () => _launchPreparedGame317(game, method: 'launchAcceleratedGame353'), ctx, enabled: compatible),
            if (game['folder'] == true) ...[
              Text(t('المباشر: ملف Windows ‏x86-64 ومجلد كامل، دون اتصال؛ تفضيلاتك المحفوظة لا تغيّره.', 'Direct route: Windows x86-64 executable and full folder, offline; saved preferences do not alter it.')),
              row(t('تشغيل مباشر من مجلد اللعبة (تجريبي)', 'Direct folder launch (experimental)'), Icons.folder_open, () => _launchPreparedGame317(game, method: 'launchDirectGame355'), ctx),
            ],
            const Divider(),
            Text(t('الإدارة والتفضيلات المحفوظة', 'Manage and saved preferences'), style: Theme.of(ctx).textTheme.titleMedium),
            row(t('الإعدادات', 'Settings'), Icons.settings, () => _settings(game), ctx),
            row(t('مسح النسخة المؤقتة', 'Clear temporary copy'), Icons.delete_outline, () => _discard(game), ctx),
            row(t('إزالة', 'Remove'), Icons.remove_circle_outline, () => _remove(game), ctx),
          ],
        ))),
        actions: [TextButton(onPressed: () => Navigator.pop(ctx), child: Text(t('إغلاق', 'Close')))],
      ),
    );
    final action = await Navigator.of(context, rootNavigator: true).push(route);
    await route.completed;
    if (mounted && !_busy && action != null) await _run(action);
  }

  Widget _card(Map<String, dynamic> game) {
    final folder = game['folder'] == true;
    return Card(
      margin: EdgeInsets.zero,
      clipBehavior: Clip.antiAlias,
      child: Padding(padding: const EdgeInsets.all(12), child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Container(
            height: 88,
            decoration: BoxDecoration(borderRadius: BorderRadius.circular(12), gradient: const LinearGradient(colors: [Color(0xff233e82), Color(0xff56358d)])),
            child: const Center(child: Icon(Icons.sports_esports, size: 44, color: Colors.white)),
          ),
          const SizedBox(height: 10),
          Text(game['name'] as String, maxLines: 2, overflow: TextOverflow.ellipsis, style: Theme.of(context).textTheme.titleLarge),
          Text('${game["architecture"]} • ${folder ? t("مجلد", "Folder") : "EXE"}'),
          const SizedBox(height: 6),
          Text(folder ? _directProfile() : _preparedProfile()),
          if (!folder && !_preparedAllowed(game)) Text(_preparedWarning(), key: ValueKey('prepared-incompatible-card-${game['id']}')),
          const SizedBox(height: 8),
          FilledButton.icon(
            key: folder ? ValueKey('pf355-direct-${game['id']}') : ValueKey('prepared-${game['id']}'),
            onPressed: _busy || (!folder && !_preparedAllowed(game)) ? null : () => _run(() => _launchPreparedGame317(game, method: folder ? 'launchDirectGame355' : 'launchPreparedGame317')),
            icon: const Icon(Icons.play_arrow),
            label: Text(folder ? t('تشغيل مباشر من مجلد اللعبة (تجريبي)', 'Direct folder launch (experimental)') : t('تشغيل تجريبي', 'Experimental launch')),
          ),
          OutlinedButton.icon(
            key: ValueKey('game-details-${game['id']}'),
            onPressed: _busy ? null : () => _details(game),
            icon: const Icon(Icons.tune),
            label: Text(t('التفاصيل والخيارات المتقدمة', 'Advanced & details')),
          ),
        ],
      )),
    );
  }

  @override
  Widget build(BuildContext context) => LayoutBuilder(builder: (context, bounds) {
    final columns = bounds.maxWidth >= 1020 ? 3 : bounds.maxWidth >= 600 ? 2 : 1;
    final width = (bounds.maxWidth - 32 - (columns - 1) * 12) / columns;
    final query = _search.text.trim().toLowerCase();
    final filtered = _games.where((g) => (g['name'] as String).toLowerCase().contains(query));
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        Text(t('مكتبة الألعاب', 'Game library'), style: Theme.of(context).textTheme.headlineSmall),
        const SizedBox(height: 8),
        Wrap(spacing: 8, runSpacing: 8, children: [
          FilledButton.icon(onPressed: _busy ? null : () => _run(() => _add(true)), icon: const Icon(Icons.folder_open), label: Text(t('اختيار مجلد اللعبة', 'Choose game folder'))),
          OutlinedButton.icon(onPressed: _busy ? null : () => _run(() => _add(false)), icon: const Icon(Icons.insert_drive_file_outlined), label: Text(t('اختيار EXE', 'Choose EXE'))),
        ]),
        const SizedBox(height: 12),
        TextField(
          key: const ValueKey('library-search'),
          controller: _search,
          onChanged: (_) => setState(() {}),
          decoration: InputDecoration(labelText: t('بحث في الألعاب', 'Search games'), prefixIcon: const Icon(Icons.search), suffixIcon: IconButton(icon: const Icon(Icons.clear), tooltip: t('مسح البحث', 'Clear search'), onPressed: () { _search.clear(); setState(() {}); }), border: const OutlineInputBorder()),
        ),
        const SizedBox(height: 12),
        if (_busy) Text(t('جار إكمال العملية…', 'Operation in progress…')),
        if (_error != null) Card(child: ListTile(leading: const Icon(Icons.error_outline), title: Text(t('تعذر إكمال العملية', 'Operation could not complete')), subtitle: Text(_error!), trailing: IconButton(tooltip: t('إعادة التحميل', 'Reload'), onPressed: _busy ? null : () => _run(_reload), icon: const Icon(Icons.refresh)))),
        if (_games.isEmpty && !_busy && _error == null) Card(child: ListTile(leading: const Icon(Icons.sports_esports), title: Text(t('مكتبتك فارغة حاليا', 'Your library is empty')))),
        if (_games.isNotEmpty && filtered.isEmpty) Text(t('لا توجد نتائج مطابقة', 'No matching games')),
        if (filtered.isNotEmpty) ...[
          Text(t('طرق التشغيل تجريبية، وليست اعتمادًا لتوافق الألعاب.', 'Launch routes are experimental; game compatibility is not certified.')),
          const SizedBox(height: 10),
          Wrap(spacing: 12, runSpacing: 12, children: [for (final game in filtered) SizedBox(width: width, child: _card(game))]),
        ],
      ],
    );
  });
}

  bool _unified340Running = false;
  bool _unified340Cancel = false;
  String? _unified340Current;
  final Map<String, DiagnosticResult340> _unified340Results = {};

  Future<void> _runUnified340(List<DiagnosticCase340> cases) async {
    if (_busy || _unified340Running || cases.isEmpty) {
      return;
    }
    setState(() {
      _unified340Running = true;
      _unified340Cancel = false;
      _unified340Current = null;
    });
    try {
      if (cases.any((c) => c.deep)) {
        final accepted = await showDialog<bool>(
          context: context,
          builder: (dialogContext) => AlertDialog(
            title: Text(t('اختبار المحركات الكامل', 'Full engine regression')),
            content: Text(t(
              'قد تستغرق اختبارات الضيف وقتا طويلا وتستهلك ذاكرة وطاقة. تبقى بوابات الحماية الأصلية مفعلة. لا تبدأ اختبارا آخر أو تغادر التطبيق.',
              'Guest probes may take considerable time, RAM and battery. Existing native safeguards remain active. Do not start another test or leave the app.')),
            actions: [
              TextButton(onPressed: () => Navigator.of(dialogContext).pop(false),
                  child: Text(t('إلغاء', 'Cancel'))),
              TextButton(onPressed: () => Navigator.of(dialogContext).pop(true),
                  child: Text(t('بدء', 'Start'))),
            ],
          ),
        );
        if (accepted != true || !mounted) {
          return;
        }
      }
      setState(() {
        for (final spec in cases) {
          _unified340Results.remove(spec.operation);
        }
      });
      await runDiagnostics340(
        cases: cases,
        invoke: RuntimeBridge.x11,
        mayContinue: () => mounted && !_unified340Cancel &&
          WidgetsBinding.instance.lifecycleState == AppLifecycleState.resumed &&
          (ModalRoute.of(context)?.isCurrent ?? true),
        onStart: (spec) {
          if (mounted) {
            setState(() => _unified340Current = spec.operation);
          }
        },
        onResult: (result) {
          if (mounted) {
            setState(() => _unified340Results[result.operation] = result);
          }
        },
      );
    } finally {
      if (mounted) {
        setState(() {
          _unified340Running = false;
          _unified340Current = null;
        });
      }
    }
  }

  Widget _unified340Panel() {
    final ordered = diagnosticCases340
        .map((spec) => _unified340Results[spec.operation])
        .whereType<DiagnosticResult340>().toList();
    int count(DiagnosticVerdict340 v) => ordered.where((r) => r.verdict == v).length;
    return Card(child: Padding(
      padding: const EdgeInsets.all(16),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Text(t('الاختبارات الموحدة PF340', 'PF340 unified diagnostics'),
            style: const TextStyle(fontSize: 17, fontWeight: FontWeight.bold)),
        Text(t('تنفيذ آمن ومتسلسل في نسخة واحدة. لا يعد نجاح المحرك إثباتا لتوافق الألعاب.',
            'Safe sequential engine probes in one build. Engine success is not game compatibility.')),
        Wrap(spacing: 8, runSpacing: 4, children: [
          TextButton(onPressed: (_busy || _unified340Running) ? null : () => _runUnified340(
              diagnosticCases340.where((c) => !c.deep).toList()),
              child: Text(t('الاختبارات السريعة', 'Quick diagnostics'))),
          TextButton(onPressed: (_busy || _unified340Running) ? null : () => _runUnified340(diagnosticCases340),
              child: Text(t('تشغيل جميع اختبارات المحركات', 'Run all engine diagnostics'))),
          if (_unified340Running)
            TextButton(onPressed: _unified340Cancel ? null : () => setState(() => _unified340Cancel = true),
              child: Text(t('أوقف بعد الاختبار الحالي', 'Stop after current test'))),
          TextButton(onPressed: _unified340Running || ordered.isEmpty ? null : () async {
            await Clipboard.setData(ClipboardData(
                text: diagnosticReport340(ordered, compact: true)));
            if (!mounted) {
              return;
            }
            ScaffoldMessenger.of(context).showSnackBar(SnackBar(content:
                Text(t('تم نسخ التقرير المختصر', 'Compact report copied'))));
          }, child: Text(t('نسخ التقرير المختصر', 'Copy compact report'))),
          TextButton(onPressed: _unified340Running || ordered.isEmpty ? null : () async {
            await Clipboard.setData(ClipboardData(text: diagnosticReport340(ordered)));
            if (!mounted) {
              return;
            }
            ScaffoldMessenger.of(context).showSnackBar(SnackBar(content:
                Text(t('تم نسخ تقرير الاختبارات', 'Diagnostic report copied'))));
          }, child: Text(t('نسخ التقرير الموحد', 'Copy unified report'))),
        ]),
        if (_unified340Current != null)
          Text('${t('قيد التشغيل', 'Running')}: $_unified340Current'),
        Text('PASS ${count(DiagnosticVerdict340.pass)} · FAIL ${count(DiagnosticVerdict340.fail)} · '
            'BLOCKED ${count(DiagnosticVerdict340.blocked)}'),
        for (final spec in diagnosticCases340)
          if (_unified340Results[spec.operation] case final result?)
            ListTile(
              title: Text(t(spec.labelAr, spec.labelEn)),
              subtitle: Text('${result.status} · ${result.elapsedMs} ms\n${result.reason}'),
              trailing: TextButton(
                onPressed: (_busy || _unified340Running) ? null : () => _runUnified340([spec]),
                child: Text(t('إعادة', 'Retry')),
              ),
            ),
        Text(t('اختبارات Wine الكاملة و64/64 والتحكم والألعاب والصوت والحفظ تحتاج مساراتها الأصلية وتبقى معلقة حتى التحقق.',
            'Full Wine, 64/64 frame/control, game, audio and save checks require their existing flows and remain pending until verified.')),
      ]),
    ));
  }

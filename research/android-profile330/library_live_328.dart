import 'dart:async';
import 'package:material_ui/material_ui.dart';
import 'package:flutter/services.dart';

/// A bounded guest root preview, not a video player or measured game FPS.
class LibraryLive328Dialog extends StatefulWidget {
  const LibraryLive328Dialog({super.key, required this.channel,
    required this.completion, required this.translate});
  final MethodChannel channel;
  final Future<Map<String, dynamic>?> completion;
  final String Function(String, String) translate;

  @override
  State<LibraryLive328Dialog> createState() => _LibraryLive328DialogState();
}

class _LibraryLive328DialogState extends State<LibraryLive328Dialog> {
  Timer? _timer;
  bool _polling = false, _sending = false, _done = false;
  int _token = 0, _sequence = 0, _frames = 0, _acks = 0;
  bool _ready = false, _pending = false;
  bool _fast = false, _canTap = false, _canRefresh = false, _stopping = false;
  bool _awaitingFresh = false;
  int _remaining = 4096;
  Uint8List? _png;
  String _notice = '';

  @override
  void initState() {
    super.initState();
    widget.completion.then<void>((_) => _complete(), onError: (Object _, StackTrace __) => _complete());
    _timer = Timer.periodic(const Duration(seconds: 1), (_) => _poll());
  }

  void _complete() {
    _done = true;
    _timer?.cancel();
    if (mounted) {
      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (mounted) { Navigator.of(context).pop(); }
      });
      WidgetsBinding.instance.scheduleFrame();
    }
  }

  Future<void> _poll({bool refresh = false}) async {
    if (_polling || _done || _sending || _stopping) { return; }
    _polling = true;
    try {
      final m = await widget.channel.invokeMapMethod<String, dynamic>('libraryLive328Poll', {'after': _sequence, 'fast': _fast, 'refresh': refresh});
      if (!mounted || _done || m == null) { return; }
      setState(() {
        _token = m['token'] as int? ?? 0;
        _ready = m['ready'] == true;
        _pending = m['pending'] == true;
        _frames = m['frames'] as int? ?? 0;
        _acks = m['tapAcks'] as int? ?? 0;
        _remaining = m['commandsRemaining'] as int? ?? 0;
        _canTap = m['canTap'] == true;
        _canRefresh = m['canRefresh'] == true;
        _awaitingFresh = m['awaitingFresh'] == true;
        _notice = m['notice'] as String? ?? '';
        final p = m['png'];
        final seq = m['sequence'] as int? ?? 0;
        if (p is Uint8List && p.isNotEmpty && p.length <= 200000 && seq > _sequence) {
          _png = p;
          _sequence = seq;
        }
      });
    } on PlatformException catch (_) {
      if (mounted && !_done) { setState(() { _notice = 'preview unavailable'; }); }
    } finally {
      _polling = false;
    }
  }

  Future<void> _tap(TapUpDetails event, Size size) async {
    if (!_ready || !_canTap || _pending || _sending || _polling || _png == null || _done || _stopping) { return; }
    final x = (event.localPosition.dx * 256 / size.width).floor().clamp(0,255);
    final y = (event.localPosition.dy * 144 / size.height).floor().clamp(0,143);
    setState(() { _sending = true; });
    try {
      final accepted = await widget.channel.invokeMethod<bool>('libraryLive328Tap',
        {'token': _token, 'sequence': _sequence, 'x': x, 'y': y});
      if (mounted && !_done) {
        setState(() {
          _pending = accepted == true;
          if (_pending) { _canTap = false; _awaitingFresh = true; }
          if (!_pending) { _notice = 'tap not queued'; }
        });
      }
    } on PlatformException catch (_) {
      if (mounted && !_done) { setState(() { _notice = 'tap unavailable'; }); }
    } finally {
      if (mounted && !_done) { setState(() { _sending = false; }); }
    }
  }

  Future<void> _stop() async {
    if (_stopping || _done || _token == 0) { return; }
    setState(() { _stopping = true; });
    try {
      final accepted = await widget.channel.invokeMethod<bool>('libraryLive328Stop', {'token': _token});
      if (mounted && !_done) {
        setState(() {
          _stopping = accepted == true;
          _notice = _stopping ? 'stopping' : 'stop unavailable';
          if (_stopping) { _ready = false; }
        });
      }
    } on PlatformException catch (_) {
      if (mounted && !_done) { setState(() { _stopping = false; _notice = 'stop unavailable'; }); }
    }
  }

  String _status() {
    final t = widget.translate;
    if (_stopping) { return t('جار إيقاف الجلسة', 'Stopping session'); }
    if (_notice == 'stop unavailable') { return t('تعذر الإيقاف', 'Stop unavailable'); }
    if (_pending || _sending) { return t('بانتظار استجابة الضيف', 'Waiting for guest response'); }
    if (_remaining == 0) { return t('انتهت ميزانية الأوامر', 'Command budget exhausted'); }
    if (_awaitingFresh) { return t('بانتظار لقطة جديدة بعد النقر', 'Waiting for a fresh sample after tap'); }
    switch (_notice) {
      case 'frame verified': return t('لقطة مؤكدة', 'Sample verified');
      case 'tap acknowledged': return t('استلم الضيف النقرة', 'Guest acknowledged tap');
      case 'response timeout': return t('انتهت مهلة الرد', 'Response timeout');
      case 'invalid response': return t('رد غير صالح', 'Invalid response');
      case 'not available': return t('اللقطة غير متاحة', 'Sample unavailable');
      case 'tap not queued': return t('لم تُرسل النقرة', 'Tap not queued');
      case 'tap unavailable': return t('النقر غير متاح', 'Tap unavailable');
      case 'preview unavailable': return t('المعاينة غير متاحة', 'Preview unavailable');
      case 'stopped': return t('انتهت المعاينة', 'Preview stopped');
      default: return t('بانتظار الضيف', 'Waiting for guest');
    }
  }

  @override
  void dispose() { _timer?.cancel(); super.dispose(); }

  @override
  Widget build(BuildContext context) {
    final t = widget.translate;
    final controlEnabled = _ready && !_pending && !_sending && !_stopping;
    return PopScope(canPop: false, child: Dialog.fullscreen(
      child: SafeArea(child: Padding(
        padding: const EdgeInsets.all(8),
        child: Column(children: [
          Row(children: [
            Expanded(child: Text(t('معاينة Wine التجريبية', 'Experimental Wine preview'),
              style: Theme.of(context).textTheme.titleMedium)),
            TextButton(onPressed: _token != 0 && !_stopping ? _stop : null,
              child: Text(t('إيقاف الجلسة', 'Stop session'))),
          ]),
          Wrap(alignment: WrapAlignment.center, spacing: 12, runSpacing: 2, children: [
            Text('${t('لقطات مؤكدة', 'Verified root samples')}: $_frames'),
            Text('${t('إقرارات النقر', 'Tap acknowledgements')}: $_acks'),
            Text('${t('أوامر متبقية', 'Commands left')}: $_remaining'),
          ]),
          const SizedBox(height: 4),
          Expanded(child: Center(child: LayoutBuilder(builder: (context, constraints) {
            final maxWidth = constraints.maxWidth;
            final maxHeight = constraints.maxHeight;
            final width = maxWidth <= maxHeight * 16 / 9 ? maxWidth : maxHeight * 16 / 9;
            final size = Size(width, width * 9 / 16);
            return SizedBox(width: size.width, height: size.height, child: GestureDetector(
              key: const Key('library329-viewport'),
              onTapUp: controlEnabled && _canTap ? (event) => _tap(event, size) : null,
              child: ColoredBox(color: Colors.black, child: _png == null
                ? Center(child: Text(t('بانتظار أول لقطة من الضيف', 'Waiting for first guest image'),
                  style: const TextStyle(color: Colors.white)))
                : Image.memory(_png!, fit: BoxFit.fill, gaplessPlayback: true, filterQuality: FilterQuality.medium)),
            ));
          }))),
          Wrap(alignment: WrapAlignment.center, crossAxisAlignment: WrapCrossAlignment.center,
            spacing: 8, children: [
              TextButton(
                onPressed: _stopping ? null : () { setState(() { _fast = !_fast; }); },
                child: Text(_fast ? t('تحديث سريع: 5 ث', 'Fast sampling: 5s') : t('تحديث عادي: 10 ث', 'Normal sampling: 10s'))),
              TextButton(
                onPressed: controlEnabled && _canRefresh ? () => _poll(refresh: true) : null,
                child: Text(t('تحديث الآن', 'Refresh sample'))),
              Text(_status()),
            ]),
          if (_remaining <= 64 && _remaining > 0)
            Text(t('حُجزت الأوامر المتبقية للتحكم والتحديث اليدوي', 'Remaining commands reserved for taps and manual refresh')),
          Text(t('لقطات 256×144 · نقرة واحدة · ليست فيديو أو قياس FPS',
            '256×144 samples · single click · not video or measured FPS'),
            textAlign: TextAlign.center, style: Theme.of(context).textTheme.bodySmall),
        ]),
      )),
    ));
  }
}

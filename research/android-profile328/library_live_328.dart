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
  Uint8List? _png;
  String _notice = '';

  @override
  void initState() {
    super.initState();
    widget.completion.then<void>((_) => _complete(), onError: (Object _, StackTrace __) => _complete());
    _timer = Timer.periodic(const Duration(seconds: 2), (_) => _poll());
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

  Future<void> _poll() async {
    if (_polling || _done || _sending) { return; }
    _polling = true;
    try {
      final m = await widget.channel.invokeMapMethod<String, dynamic>('libraryLive328Poll', {'after': _sequence});
      if (!mounted || _done || m == null) { return; }
      setState(() {
        _token = m['token'] as int? ?? 0;
        _ready = m['ready'] == true;
        _pending = m['pending'] == true;
        _frames = m['frames'] as int? ?? 0;
        _acks = m['tapAcks'] as int? ?? 0;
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
    if (!_ready || _pending || _sending || _polling || _png == null || _done) { return; }
    final x = (event.localPosition.dx * 256 / size.width).floor().clamp(0,255);
    final y = (event.localPosition.dy * 144 / size.height).floor().clamp(0,143);
    setState(() { _sending = true; });
    try {
      final accepted = await widget.channel.invokeMethod<bool>('libraryLive328Tap',
        {'token': _token, 'sequence': _sequence, 'x': x, 'y': y});
      if (mounted && !_done) {
        setState(() {
          _pending = accepted == true;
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
    try {
      await widget.channel.invokeMethod<bool>('libraryLive328Stop', {'token': _token});
      if (mounted && !_done) { setState(() { _notice = 'stopping'; _ready = false; }); }
    } on PlatformException catch (_) {
      if (mounted && !_done) { setState(() { _notice = 'stop unavailable'; }); }
    }
  }

  @override
  void dispose() { _timer?.cancel(); super.dispose(); }

  @override
  Widget build(BuildContext context) {
    final t = widget.translate;
    return PopScope(canPop: false, child: AlertDialog(
      title: Text(t('معاينة Wine التجريبية', 'Experimental Wine preview')),
      content: SizedBox(width: 640, child: SingleChildScrollView(child: Column(mainAxisSize: MainAxisSize.min, children: [
        AspectRatio(aspectRatio: 16/9, child: LayoutBuilder(builder: (context, constraints) {
          final size = Size(constraints.maxWidth, constraints.maxHeight);
          return GestureDetector(
            onTapUp: (event) => _tap(event, size),
            child: ColoredBox(color: Colors.black, child: _png == null
              ? Center(child: Text(t('بانتظار أول لقطة من الضيف', 'Waiting for first guest image'), style: const TextStyle(color: Colors.white)))
              : Image.memory(_png!, fit: BoxFit.fill, gaplessPlayback: true, filterQuality: FilterQuality.low)),
          );
        })),
        const SizedBox(height: 8),
        Text('${t('لقطات مؤكدة', 'Verified root samples')}: $_frames · ${t('إقرارات النقر', 'Tap acknowledgements')}: $_acks'),
        Text(_pending || _sending ? t('بانتظار استجابة الضيف', 'Waiting for guest response') : _notice),
        Text(t('اضغط على اللقطة لإرسال نقرة واحدة. ليست فيديو مباشرًا ولا اختبار FPS أو إثبات استجابة اللعبة.',
          'Tap the image to send one click. Not live video, FPS or proof of game response.')),
      ]))),
      actions: [TextButton(onPressed: _token != 0 && _notice != 'stopping' ? _stop : null,
        child: Text(t('إيقاف الجلسة', 'Stop session')))],
    ));
  }
}

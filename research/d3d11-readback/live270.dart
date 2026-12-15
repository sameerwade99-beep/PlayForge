  int _accepted270 = 0;
  Uint8List? _image270;

  Future<void> _start270() async {
    if (_busy) return;
    const channel = pf270.MethodChannel('com.playforge/virgl270');
    _accepted270 = 0;
    _image270 = null;
    bool active = true;
    channel.setMethodCallHandler((call) async {
      final args = call.arguments;
      if (!active || !mounted || _x11Operation != 'testWineVirgl270' ||
          call.method != 'frame' || args is! List || args.length != 2 ||
          args[0] != _accepted270 || _accepted270 >= 8 || args[1] is! Uint8List) {
        return -1;
      }
      final png = args[1] as Uint8List;
      if (png.isEmpty || png.length > 32768) return -1;
      final image = MemoryImage(png);
      bool failed = false;
      await precacheImage(image, context, onError: (_, stack) { failed = true; });
      if (!active || !mounted || failed || _x11Operation != 'testWineVirgl270') return -1;
      final index = _accepted270;
      setState(() { _image270 = png; _accepted270++; });
      await WidgetsBinding.instance.endOfFrame;
      return active && mounted && _x11Operation == 'testWineVirgl270' ? index : -1;
    });
    try {
      await _x11('testWineVirgl270');
    } finally {
      active = false;
      channel.setMethodCallHandler(null);
    }
  }

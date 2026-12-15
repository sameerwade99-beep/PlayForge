  _Frame271? _paint271;
  int _count271 = 0;

  Future<void> _start271() async {
    if (_busy) return;
    const channel = pf270.MethodChannel('com.playforge/virgl271');
    _count271 = 0;
    var active = true;
    final images = <ui271.Image>[];
    channel.setMethodCallHandler((call) async {
      final args = call.arguments;
      if (!active || !mounted || _x11Operation != 'testWineVirgl271' ||
          call.method != 'frame' || args is! List || args.length != 2 ||
          args[0] != _count271 || _count271 >= 8 || args[1] is! Uint8List) {
        return -1;
      }
      final png = args[1] as Uint8List;
      if (png.isEmpty || png.length > 32768) return -1;
      final codec = await ui271.instantiateImageCodec(png);
      late final ui271.Image image;
      try {
        image = (await codec.getNextFrame()).image;
      } finally {
        codec.dispose();
      }
      if (!active || !mounted || image.width != 64 || image.height != 64 ||
          _x11Operation != 'testWineVirgl271') {
        image.dispose();
        return -1;
      }
      images.add(image);
      final index = _count271;
      final frame = _Frame271(image);
      setState(() { _paint271 = frame; });
      await WidgetsBinding.instance.endOfFrame;
      if (!frame.painted && mounted && active) {
        await WidgetsBinding.instance.endOfFrame;
      }
      if (!active || !mounted || _x11Operation != 'testWineVirgl271' ||
          !frame.painted || _paint271 != frame) return -1;
      _count271++;
      return index;
    });
    try {
      await _x11('testWineVirgl271');
    } finally {
      active = false;
      channel.setMethodCallHandler(null);
      if (mounted) setState(() { _paint271 = null; });
      await WidgetsBinding.instance.endOfFrame;
      for (final image in images) { image.dispose(); }
    }
  }

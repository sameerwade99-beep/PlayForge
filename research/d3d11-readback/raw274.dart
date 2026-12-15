
Future<ui271.Image> _decode274(Uint8List bytes) async {
  if (bytes.length != 64 * 64 * 4) throw const FormatException('Invalid RGBA frame');
  final buffer = await ui271.ImmutableBuffer.fromUint8List(bytes);
  try {
    final descriptor = ui271.ImageDescriptor.raw(buffer,
        width: 64, height: 64, rowBytes: 256,
        pixelFormat: ui271.PixelFormat.rgba8888);
    try {
      final codec = await descriptor.instantiateCodec();
      try {
        return (await codec.getNextFrame()).image;
      } finally {
        codec.dispose();
      }
    } finally {
      descriptor.dispose();
    }
  } finally {
    buffer.dispose();
  }
}

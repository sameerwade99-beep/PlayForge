
class _Frame271 extends CustomPainter {
  _Frame271(this.image);
  final ui271.Image image;
  bool painted = false;

  @override
  void paint(ui271.Canvas canvas, ui271.Size size) {
    if (size.isEmpty) return;
    final dst = ui271.Offset.zero & size;
    if (!canvas.getLocalClipBounds().overlaps(dst)) return;
    canvas.drawImageRect(image, const ui271.Rect.fromLTWH(0, 0, 64, 64), dst,
        ui271.Paint()..filterQuality = ui271.FilterQuality.none);
    painted = true;
  }

  @override
  bool shouldRepaint(_Frame271 oldDelegate) => oldDelegate.image != image;
}

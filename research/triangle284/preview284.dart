
class _Paint284 {
  const _Paint284(this.index, this.painter);
  final int index;
  final _Frame271 painter;
}

class _Preview284 extends local284.StatelessWidget {
  const _Preview284(this.frames, this.preparing);
  final state284.ValueNotifier<_Paint284?> frames;
  final String preparing;

  @override
  local284.Widget build(local284.BuildContext context) {
    return local284.ValueListenableBuilder<_Paint284?>(
      valueListenable: frames,
      builder: (context, current, child) => local284.Column(
        mainAxisSize: local284.MainAxisSize.min,
        children: [
          local284.Text(current == null ? preparing : '${current.index + 1} / 64'),
          local284.SizedBox.square(
            dimension: 256,
            child: current == null
                ? const Center(child: CircularProgressIndicator())
                : local284.CustomPaint(painter: current.painter),
          ),
        ],
      ),
    );
  }
}

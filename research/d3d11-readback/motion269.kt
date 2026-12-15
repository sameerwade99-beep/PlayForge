    // Measure the receive window on one Android clock. Markers may span reads.
    private class ReceiveClock {
        private val begin = "PF269_RGBA_BEGIN".toByteArray()
        private val end = "PF269_RGBA_END".toByteArray()
        private var pos = 0
        private var start: Long? = null
        private var finish: Long? = null
        fun observe(bytes: ByteArray, count: Int) {
            for (i in 0 until count) {
                if (finish != null) return
                val target = if (start == null) begin else end
                pos = when (bytes[i]) {
                    target[pos] -> pos + 1
                    target[0] -> 1
                    else -> 0
                }
                if (pos == target.size) {
                    val now = System.nanoTime()
                    if (start == null) start = now else finish = now
                    pos = 0
                }
            }
        }
        fun elapsedUs(): Long? {
            val a = start ?: return null
            val b = finish ?: return null
            return (b-a)/1000
        }
    }

    private fun encodeFrames(raw: ByteArray): List<ByteArray> = (0 until 8).map { frame ->
        val argb = IntArray(4096) { pixel ->
            val i = frame*16384 + pixel*4
            android.graphics.Color.argb(raw[i+3].toInt() and 255, raw[i].toInt() and 255,
                raw[i+1].toInt() and 255, raw[i+2].toInt() and 255)
        }
        val bitmap = android.graphics.Bitmap.createBitmap(argb,64,64,android.graphics.Bitmap.Config.ARGB_8888)
        try {
            val png = ByteArrayOutputStream()
            check(bitmap.compress(android.graphics.Bitmap.CompressFormat.PNG,100,png))
            check(png.size() in 1..32768)
            png.toByteArray()
        } finally {
            bitmap.recycle()
        }
    }

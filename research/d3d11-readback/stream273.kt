    // Only publish a frame after checking every channel against the pinned control.
    private class Stream273(val ref: ByteArray, val send: (Int, ByteArray) -> Boolean) {
        private val shifts = intArrayOf(0,3,6,4,1,-2,-5,-3)
        private val line = ByteArrayOutputStream()
        // Decode complete Base64 quartets once. Keep up to two bytes for the next frame.
        private val encoded = StringBuilder(21924)
        private var carry = ByteArray(0)
        var decodedBytes = 0
            private set
        var decodeNs = 0L
            private set
        private var active = false
        private var skip = false
        var accepted = 0
            private set
        var error = ""
            private set
        private var first = 0L
        var spanUs = 0L
            private set

        fun observe(bytes: ByteArray, count: Int) {
            if (error.isNotEmpty() || accepted == 32) return
            for (i in 0 until count) {
                val b = bytes[i].toInt() and 255
                if (b == 10) {
                    if (!skip) consume(line.toString("US-ASCII").trim())
                    line.reset()
                    skip = false
                    if (error.isNotEmpty() || accepted == 32) return
                } else if (line.size() < 256) line.write(b)
                else if (active) { error = "oversize line"; return } else skip = true
            }
        }
        private fun consume(s: String) {
            if (!active) {
                if (s == "PF272_RGBA_BEGIN") active = true
                return
            }
            if (s == "PF272_RGBA_END") { error = "short stream"; return }
            if (s.isEmpty()) return
            if (s.length > 76) { error = "size"; return }
            encoded.append(s)
            val needed = 16384 - carry.size
            val chars = ((needed + 2) / 3) * 4
            if (encoded.length < chars) return
            val start = System.nanoTime()
            val data = try { Base64.decode(encoded.substring(0,chars),Base64.DEFAULT) }
                       catch (_: IllegalArgumentException) { error = "base64"; return }
            encoded.delete(0, chars)
            val expected = if (accepted == 31) needed else chars / 4 * 3
            if (data.size != expected || ref.size != 16384 || (accepted == 31 && encoded.isNotEmpty())) {
                error = "length"
                return
            }
            val frame = ByteArray(16384)
            carry.copyInto(frame)
            data.copyInto(frame, carry.size, 0, needed)
            carry = data.copyOfRange(needed, data.size)
            decodedBytes += data.size
            decodeNs += System.nanoTime() - start
            for (pixel in 0 until 4096) {
                val x = (pixel%64 - shifts[accepted % shifts.size] + 64)%64
                val source = (pixel/64*64+x)*4
                for (c in 0..3) if (frame[pixel*4+c] != ref[source+c]) {
                    error = "pixel mismatch at frame $accepted"
                    return
                }
            }
            if (!send(accepted,frame)) { error = "no live ACK at frame $accepted"; return }
            val now = System.nanoTime()
            if (accepted == 0) first = now
            spanUs = (now-first)/1000
            accepted++
        }
    }

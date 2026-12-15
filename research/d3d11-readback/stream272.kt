    // Only publish a frame after checking every channel against the pinned control.
    private class Stream272(val ref: ByteArray, val send: (Int, ByteArray) -> Boolean) {
        private val shifts = intArrayOf(0,3,6,4,1,-2,-5,-3)
        private val line = ByteArrayOutputStream()
        private val encoded = StringBuilder()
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
            if (s.length > 76 || encoded.length+s.length > 699052) { error = "size"; return }
            encoded.append(s)
            val offset = accepted*16384
            if (encoded.length < ((offset+16384+2)/3)*4) return
            val data = try { Base64.decode(encoded.toString(),Base64.DEFAULT) }
                       catch (_: IllegalArgumentException) { error = "base64"; return }
            if (data.size < offset+16384 || ref.size != 16384) { error = "length"; return }
            val frame = data.copyOfRange(offset,offset+16384)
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

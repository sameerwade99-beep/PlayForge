            val begin = lines.indexOf("PF269_RGBA_BEGIN")
            val end = lines.indexOf("PF269_RGBA_END")
            val required = listOf("PLAYFORGE_VM_ROOT_DISK_MOUNT_OK","PLAYFORGE_VM_WINE_VERSION_OK",
                "PLAYFORGE_VM_WINE_PREFIX_OK","PLAYFORGE_VM_PE64_ARITHMETIC_OK",
                "PF249_D3D11_GUEST_READBACK_OK","PF250C_DRM_MODULES_LOADED","PF250C_DRM_READY",
                "PF250C_GLX_VIRGL_OK","PF269_START","PF269_DEVICE_FL93_OK","PF269_SHADERS_OK",
                "PF269_DRAW_READBACK_OK","PF269_EXIT=0","PF269_FL93_READBACK_OK",
                "PF269_TRANSFER_READY","PF269_RGBA_BEGIN","PF269_RGBA_END","PF269_GUEST_COMPLETE",
                "PLAYFORGE_VM_WINE_FIXED_TESTS_OK")
            val ordered = lines.filter { it in required } == required
            val raw = try {
                if (begin >= 0 && end > begin && end - begin <= 2302)
                    Base64.decode(lines.subList(begin+1,end).joinToString(""),Base64.DEFAULT)
                else ByteArray(0)
            } catch (_: IllegalArgumentException) { ByteArray(0) }
            val reference = File(work,"reference-d3d11-rgba.bin").readBytes()
            val shifts = intArrayOf(0,3,6,4,1,-2,-5,-3)
            val mismatches = if (raw.size != 131072 || reference.size != 16384) emptyList() else
                shifts.indices.map { frame ->
                    (0 until 4096).count { i ->
                        val x = (i % 64 - shifts[frame] + 64) % 64
                        val ref = i / 64 * 64 + x
                        (0..3).any { c -> raw[frame*16384 + i*4 + c] != reference[ref*4+c] }
                    }
                }
            val timings = lines.filter { it.startsWith("PF269_DRAW_MAP_US=") }
            val drawUs = timings.singleOrNull()?.substringAfter('=')?.toLongOrNull()
            val host = lines.filter { it.startsWith("PF251_ANDROID_QEMU_RENDERER=") }
            val guest = lines.filter { it.startsWith("OpenGL renderer string:") }
            val wine = lines.filter { it.contains("trace:d3d:") && it.contains("GL_RENDERER:") }
            fun adreno(line: String) = line.contains("Adreno",true) &&
                listOf("llvmpipe","softpipe","swrast").none { line.contains(it,true) }
            val renderers = host.size == 1 && guest.size == 1 && wine.isNotEmpty() &&
                (host + guest + wine).all { adreno(it) } &&
                (guest + wine).all { it.contains("virgl",true) }
            val unchanged = sha(source) == sourceDigest
            val drained = complete.get() && !overflow.get() && !reader.isAlive
            val code = if (p.isAlive) -999 else p.exitValue()
            val good = stop.isEmpty() && code == 0 && drained && unchanged && ordered &&
                renderers && mismatches.size == 8 && mismatches.all { it == 0 } &&
                lines.count { it == "PF251_ANDROID_QEMU_EGL_PIXEL_OK" } == 1 &&
                lines.count { it == "PF251C_VIRGL_CALLBACK_INIT_RESULT=0" } == 1 &&
                lines.any { it.startsWith("PF252A_ANDROID_GL_LIMITS ") } &&
                lines.any { it.contains("reboot: Power down") } &&
                lines.none { it.contains("Kernel panic") || it.contains("PLAYFORGE_VM_WINE_FAILED") ||
                    it.contains("PF250C_MODULE_LOAD_FAILED") || it.contains("RESULT=FAIL") || it.contains("PF269_FAILED=") }
            val marker = if (good) "PLAYFORGE_ANDROID_269_FL93_OK" else "PLAYFORGE_ANDROID_269_FL93_FAILED"
            val message = buildString {
                append("$marker\nProcess exit: $code; drained=$drained; stop=$stop\n")
                append("Original disk unchanged: $unchanged; ordered=$ordered; renderer match=$renderers\n")
                append("RGBA bytes=${raw.size}; matched=${mismatches.count { it == 0 }}/8; mismatches=$mismatches\n")
                append("Guest clear/draw/copy/map total us=$drawUs; Android serial receive us=$receiveUs\n")
                append("Missing: ${required.filterNot { it in lines }}\n")
                append("Wine renderer: ${wine.toString().take(500)}\n")
                lines.filter { it.startsWith("PF269_") || it.contains("HRESULT=") ||
                    it.contains("FAILED=") || it.contains("PIXELS_CHECKED=") || it.startsWith("RESULT=") }
                    .take(24).forEach { append(it.take(240) + "\n") }
                append("8 offscreen FL9_3 frames. Replay only. Timings include synchronization and are not display FPS.\n")
                append(lines.filterIndexed { i,_ -> !(begin >= 0 && i > begin && (end < 0 || i < end)) }
                    .joinToString("\n").takeLast(12000))
            }
            if (!good) return mapOf("status" to "failed", "message" to message)
            return mapOf("status" to "ok", "message" to message, "motion269" to encodeFrames(raw))

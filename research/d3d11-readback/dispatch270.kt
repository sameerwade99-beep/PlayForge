                                    { index, png ->
                                        val ack = java.util.concurrent.CountDownLatch(1)
                                        val valid = java.util.concurrent.atomic.AtomicBoolean(false)
                                        runOnUiThread {
                                            if (owned?.isAlive == true && linuxBootForeground && !isDestroyed) {
                                                val channel = io.flutter.plugin.common.MethodChannel(
                                                    flutterEngine.dartExecutor.binaryMessenger, "com.playforge/virgl270")
                                                channel.invokeMethod("frame", listOf(index,png),
                                                    object : io.flutter.plugin.common.MethodChannel.Result {
                                                        override fun success(value: Any?) {
                                                            valid.set(value == index && owned?.isAlive == true && linuxBootForeground)
                                                            ack.countDown()
                                                        }
                                                        override fun error(code: String, message: String?, details: Any?) { ack.countDown() }
                                                        override fun notImplemented() { ack.countDown() }
                                                    })
                                            } else ack.countDown()
                                        }
                                        ack.await(2,java.util.concurrent.TimeUnit.SECONDS) && valid.get()
                                    },

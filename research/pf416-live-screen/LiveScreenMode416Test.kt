package com.playforge.playforge
import org.junit.Assert.*
import org.junit.Test
class LiveScreenMode416Test {
    @Test fun onlyExplicitDisplayModeChangesVirtioResolution(){
        val base=listOf("-device","virtio-vga-gl","-display","egl-headless,gl=on")
        assertEquals(listOf("-device","virtio-vga-gl,xres=1280,yres=720","-display","egl-headless,gl=on"),LiveScreen416.displayArgs(base))
        assertEquals("virtio-vga-gl",base[1])
        assertThrows(IllegalStateException::class.java){LiveScreen416.displayArgs(listOf("-display","none"))}
        assertThrows(IllegalStateException::class.java){LiveScreen416.displayArgs(listOf("virtio-vga-gl","virtio-vga-gl"))}
    }
}

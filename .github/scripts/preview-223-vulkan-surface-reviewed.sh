set -euo pipefail
cat > android/app/src/main/kotlin/com/playforge/playforge/VulkanSurfaceProbeActivity.kt <<'KOTLIN'
package com.playforge.playforge

import android.app.Activity
import android.content.ClipData
import android.content.ClipboardManager
import android.content.Context
import android.os.Build
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.os.PowerManager
import android.view.Surface
import android.view.SurfaceHolder
import android.view.SurfaceView
import android.widget.Button
import android.widget.LinearLayout
import android.widget.TextView
import java.util.concurrent.atomic.AtomicBoolean

class VulkanSurfaceProbeActivity : Activity(), SurfaceHolder.Callback {
    companion object {
        private val busy = AtomicBoolean(false)
    }
    private external fun nativeRun(surface: Surface, cancel: AtomicBoolean, profile: Int): String
    private val cancel = AtomicBoolean(true)
    private val handler = Handler(Looper.getMainLooper())
    private lateinit var surfaceView: SurfaceView
    private lateinit var start: Button
    private lateinit var profileChoice: android.widget.Spinner
    private val telemetry = mutableListOf<String>()
    private var sampleStart = 0L
    private var lastSample = -1L
    private lateinit var status: TextView
    private var running = false
    private var report = ""
    private var previousMode = 0
    private var previousRate = 0f
    private val thermalCheck = object : Runnable {
        override fun run() {
            if (!running) return
            val power = getSystemService(Context.POWER_SERVICE) as PowerManager
            val thermal = if (Build.VERSION.SDK_INT >= 29) power.currentThermalStatus else -1
            val second = (android.os.SystemClock.elapsedRealtime() - sampleStart) / 1000
            if (second != lastSample && telemetry.size < 75) {
                telemetry.add("t=" + second + "s displayHz=" + windowManager.defaultDisplay.mode.refreshRate +
                    " thermal=" + thermal + " powerSave=" + power.isPowerSaveMode)
                lastSample = second
            }
            if (thermal >= PowerManager.THERMAL_STATUS_SEVERE) {
                cancel.set(true)
            }
            handler.postDelayed(this, 250)
        }
    }

    override fun onCreate(state: Bundle?) {
        super.onCreate(state)
        val layout = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL }
        surfaceView = SurfaceView(this)
        surfaceView.holder.setFixedSize(1280, 720)
        surfaceView.holder.addCallback(this)
        status = TextView(this).apply {
            text = "Vulkan precision pacing — 720p. Select a short baseline or a 60-second 144 FPS test. No game execution."
            setTextIsSelectable(true)
        }
        profileChoice = android.widget.Spinner(this).apply {
            adapter = android.widget.ArrayAdapter(this@VulkanSurfaceProbeActivity,
                android.R.layout.simple_spinner_dropdown_item,
                listOf("FIFO — 1 frame (145 baseline)", "FIFO — 2 frames", "MAILBOX — 2 frames (short uncapped burst)", "FIFO — 144 FPS / 60 s", "MAILBOX — 144 FPS / 60 s (if supported)", "MAILBOX — 144 FPS / detailed feedback"))
        }
        start = Button(this).apply {
            text = "Start Vulkan Surface test"
            isEnabled = false
            setOnClickListener { begin() }
        }
        val copy = Button(this).apply {
            text = "Copy report"
            setOnClickListener {
                if (report.isNotEmpty()) {
                    (getSystemService(Context.CLIPBOARD_SERVICE) as ClipboardManager)
                        .setPrimaryClip(ClipData.newPlainText("PlayForge Vulkan report", report))
                }
            }
        }
        val stop = Button(this).apply {
            text = "Stop / Close"
            setOnClickListener { if (running) cancel.set(true) else finish() }
        }
        layout.addView(surfaceView, LinearLayout.LayoutParams(-1, 0, 1f))
        val scroll = android.widget.ScrollView(this).apply { addView(status) }
        layout.addView(scroll, LinearLayout.LayoutParams(-1, 0, 1f))
        layout.addView(profileChoice)
        layout.addView(start)
        layout.addView(copy)
        layout.addView(stop)
        setContentView(layout)
    }

    private fun begin() {
        if (running || !surfaceView.holder.surface.isValid || !hasWindowFocus()) return
        if (!busy.compareAndSet(false, true)) return
        val surface = surfaceView.holder.surface
        val profile = profileChoice.selectedItemPosition
        val display = windowManager.defaultDisplay
        val current = display.mode
        val target = display.supportedModes.filter {
            it.physicalWidth == current.physicalWidth && it.physicalHeight == current.physicalHeight && it.refreshRate <= 144.5f
        }.maxByOrNull { it.refreshRate } ?: current
        val attrs = window.attributes
        previousMode = attrs.preferredDisplayModeId
        previousRate = attrs.preferredRefreshRate
        attrs.preferredDisplayModeId = target.modeId
        attrs.preferredRefreshRate = target.refreshRate
        window.attributes = attrs
        if (Build.VERSION.SDK_INT >= 30) {
            try { surface.setFrameRate(target.refreshRate, Surface.FRAME_RATE_COMPATIBILITY_DEFAULT) }
            catch (_: Exception) { }
        }
        cancel.set(false)
        running = true
        start.isEnabled = false
        status.text = "Running bounded Vulkan diagnostic..."
        report = ""
        telemetry.clear()
        lastSample = -1L
        sampleStart = android.os.SystemClock.elapsedRealtime()
        profileChoice.isEnabled = false
        window.addFlags(android.view.WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        handler.post(thermalCheck)
        Thread {
            val result = try {
                System.loadLibrary("playforge_vulkan_surface")
                nativeRun(surface, cancel, profile)
            } catch (e: Exception) {
                "PLAYFORGE_ANDROID_VULKAN_SURFACE_OK: false\n" + e.toString()
            } catch (e: LinkageError) {
                "PLAYFORGE_ANDROID_VULKAN_SURFACE_OK: false\n" + e.toString()
            } finally {
                busy.set(false)
            }
            runOnUiThread {
                running = false
                handler.removeCallbacks(thermalCheck)
                window.clearFlags(android.view.WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
                val observed = windowManager.defaultDisplay.mode.refreshRate
                restoreMode()
                if (!isDestroyed && !isFinishing) {
                    report = result + "\nRequested display Hz: " + target.refreshRate +
                        "\nDisplay mode at finish Hz: " + observed
                    report += "\nDisplay/thermal/power samples (from button start):\n" + telemetry.joinToString("\n")
                    status.text = report
                    profileChoice.isEnabled = true
                    start.isEnabled = surfaceView.holder.surface.isValid
                }
            }
        }.start()
    }

    private fun restoreMode() {
        val attrs = window.attributes
        attrs.preferredDisplayModeId = previousMode
        attrs.preferredRefreshRate = previousRate
        window.attributes = attrs
        if (Build.VERSION.SDK_INT >= 30 && surfaceView.holder.surface.isValid) {
            try { surfaceView.holder.surface.setFrameRate(0f, Surface.FRAME_RATE_COMPATIBILITY_DEFAULT) }
            catch (_: Exception) { }
        }
    }
    override fun surfaceCreated(holder: SurfaceHolder) { start.isEnabled = !running }
    override fun surfaceChanged(holder: SurfaceHolder, format: Int, width: Int, height: Int) { }
    override fun surfaceDestroyed(holder: SurfaceHolder) { cancel.set(true); start.isEnabled = false }
    override fun onPause() {
        if (running) cancel.set(true)
        super.onPause()
    }
}
KOTLIN
cat > android/app/src/main/cpp/vulkan_surface_probe.c <<'C'
#define VK_USE_PLATFORM_ANDROID_KHR
#include <jni.h>
#include <android/native_window_jni.h>
#include <vulkan/vulkan.h>
#include <stdio.h>
#include <stdint.h>
#include <time.h>
#include <string.h>
#include <errno.h>

static uint64_t ns(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (uint64_t)t.tv_sec * 1000000000ULL + (uint64_t)t.tv_nsec;
}
#define PF_TIMING_ID_LIMIT 10000u
#define PF_PERIOD_NS 6944445ULL
typedef struct {
    unsigned char seen[PF_TIMING_ID_LIMIT+1];
    unsigned count;
    uint64_t first, last;
    unsigned errors;
    unsigned queries, empty_queries, truncated_batches;
} PfTiming;
static void collect_timing(PFN_vkGetPastPresentationTimingGOOGLE get, VkDevice dev,
    VkSwapchainKHR swap, unsigned first_id, unsigned last_id, PfTiming *t) {
    if(!get || !first_id || last_id<first_id) return;
    for(unsigned batch=0;batch<4;batch++) {
        VkPastPresentationTimingGOOGLE entries[128];
        uint32_t count=128;
        VkResult r=get(dev,swap,&count,entries);
        if(r!=VK_SUCCESS && r!=VK_INCOMPLETE) { t->errors++; return; }
        if(count>128) { t->errors++; return; }
        for(uint32_t i=0;i<count;i++) {
            unsigned id=entries[i].presentID;
            uint64_t when=entries[i].actualPresentTime;
            if(id<first_id || id>last_id || id>PF_TIMING_ID_LIMIT || !when || t->seen[id]) continue;
            t->seen[id]=1;
            if(!t->count || when<t->first) t->first=when;
            if(!t->count || when>t->last) t->last=when;
            t->count++;
        }
        if(r==VK_SUCCESS || count==0) break;
    }
}
static void collect_detailed_timing(PFN_vkGetPastPresentationTimingGOOGLE get, VkDevice dev,
    VkSwapchainKHR swap, unsigned first_id, unsigned last_id, PfTiming *t) {
    if(!get) return;
    for(unsigned batch=0;batch<4;batch++) {
        uint32_t available=0;
        t->queries++;
        VkResult r=get(dev,swap,&available,NULL);
        if(r!=VK_SUCCESS && r!=VK_INCOMPLETE) { t->errors++; return; }
        if(!available) { t->empty_queries++; return; }
        VkPastPresentationTimingGOOGLE entries[128];
        uint32_t count=available>128u?128u:available;
        r=get(dev,swap,&count,entries);
        if(r!=VK_SUCCESS && r!=VK_INCOMPLETE) { t->errors++; return; }
        if(count>128u) { t->errors++; return; }
        for(uint32_t i=0;i<count;i++) {
            unsigned id=entries[i].presentID;
            uint64_t when=entries[i].actualPresentTime;
            if(!first_id || id<first_id || id>last_id || id>PF_TIMING_ID_LIMIT || !when || t->seen[id]) continue;
            t->seen[id]=1;
            if(!t->count || when<t->first) t->first=when;
            if(!t->count || when>t->last) t->last=when;
            t->count++;
        }
        if(r==VK_SUCCESS && available<=128u) return;
        if(!count) return;
        t->truncated_batches++;
    }
}
static int sleep_until(uint64_t deadline) {
    struct timespec t={.tv_sec=(time_t)(deadline/1000000000ULL),.tv_nsec=(long)(deadline%1000000000ULL)};
    int r;
    do { r=clock_nanosleep(CLOCK_MONOTONIC,TIMER_ABSTIME,&t,NULL); } while(r==EINTR);
    return r;
}
#define CHECK(expr) do { rc=(expr); if(rc!=VK_SUCCESS) { stage=#expr; goto cleanup; } } while(0)
#define REQUIRE(expr) do { if(!(expr)) { stage=#expr; rc=VK_ERROR_INITIALIZATION_FAILED; goto cleanup; } } while(0)

JNIEXPORT jstring JNICALL Java_com_playforge_playforge_VulkanSurfaceProbeActivity_nativeRun(
    JNIEnv *env, jobject self, jobject jsurface, jobject cancel, jint profile) {
    (void)self;
    const char *stage="initialization";
    VkResult rc=VK_SUCCESS;
    ANativeWindow *window=ANativeWindow_fromSurface(env,jsurface);
    VkInstance instance=VK_NULL_HANDLE;
    VkSurfaceKHR surface=VK_NULL_HANDLE;
    VkPhysicalDevice gpu=VK_NULL_HANDLE, physical[16];
    VkPhysicalDeviceProperties props={0};
    VkDevice device=VK_NULL_HANDLE;
    VkQueue queue=VK_NULL_HANDLE;
    VkSwapchainKHR swap=VK_NULL_HANDLE;
    VkCommandPool pool=VK_NULL_HANDLE;
    VkCommandBuffer cmds[2]={0};
    VkSemaphore acquires[2]={0}, ready[16]={0};
    VkFence fences[2]={0};
    uint32_t slots=profile==0?1u:2u, slot=0;
    VkPresentModeKHR mode=VK_PRESENT_MODE_FIFO_KHR;
    unsigned fifo_supported=0, mailbox_supported=0;
    unsigned bins[66]={0};
    unsigned measured_bins[61]={0};
    const unsigned paced=profile>=3;
    const uint64_t duration= paced ? 60000000000ULL : 10000000000ULL;
    const uint64_t hard_duration= paced ? 65000000000ULL : 15000000000ULL;
    const unsigned frame_budget= paced ? PF_TIMING_ID_LIMIT : 3000u;
    uint64_t next_deadline=0;
    unsigned missed_periods=0, first_measure_id=0;
    unsigned google_supported=0, ext_present_timing_supported=0;
    PFN_vkGetPastPresentationTimingGOOGLE get_timing=NULL;
    PfTiming timing={0};
    uint64_t wait_sum=0, acquire_sum=0, present_sum=0;
    char series[1024]={0}, measurement_series[1024]={0};
    size_t used=0;
    VkImage images[16];
    uint32_t image_count=0, family=UINT32_MAX;
    VkExtent2D extent={0,0};
    unsigned frames=0, warm=0, completed=0, timeouts=0;
    uint64_t start=0, measure=0, end=0;
    double elapsed=0;
    char report[6144];
    jclass cls=(*env)->GetObjectClass(env,cancel);
    jmethodID cancelled=cls?(*env)->GetMethodID(env,cls,"get","()Z"):NULL;
    if ((*env)->ExceptionCheck(env)) { (*env)->ExceptionClear(env); cancelled=NULL; }
    REQUIRE(window && cancelled && profile>=0 && profile<=5);
    const char *iext[]={VK_KHR_SURFACE_EXTENSION_NAME,VK_KHR_ANDROID_SURFACE_EXTENSION_NAME};
    VkApplicationInfo app={.sType=VK_STRUCTURE_TYPE_APPLICATION_INFO,.pApplicationName="PlayForge fixed surface",.apiVersion=VK_API_VERSION_1_0};
    VkInstanceCreateInfo ici={.sType=VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO,.pApplicationInfo=&app,.enabledExtensionCount=2,.ppEnabledExtensionNames=iext};
    CHECK(vkCreateInstance(&ici,NULL,&instance));
    VkAndroidSurfaceCreateInfoKHR sci={.sType=VK_STRUCTURE_TYPE_ANDROID_SURFACE_CREATE_INFO_KHR,.window=window};
    CHECK(vkCreateAndroidSurfaceKHR(instance,&sci,NULL,&surface));
    uint32_t count=0;
    CHECK(vkEnumeratePhysicalDevices(instance,&count,NULL));
    REQUIRE(count>0 && count<=16);
    CHECK(vkEnumeratePhysicalDevices(instance,&count,physical));
    for(uint32_t i=0;i<count && !gpu;i++) {
        VkPhysicalDeviceProperties candidate;
        vkGetPhysicalDeviceProperties(physical[i],&candidate);
        if(candidate.deviceType==VK_PHYSICAL_DEVICE_TYPE_CPU) continue;
        uint32_t n=0;
        vkGetPhysicalDeviceQueueFamilyProperties(physical[i],&n,NULL);
        if(n==0 || n>64) continue;
        VkQueueFamilyProperties families[64];
        vkGetPhysicalDeviceQueueFamilyProperties(physical[i],&n,families);
        for(uint32_t q=0;q<n;q++) {
            VkBool32 present=VK_FALSE;
            if(vkGetPhysicalDeviceSurfaceSupportKHR(physical[i],q,surface,&present)==VK_SUCCESS &&
                present && (families[q].queueFlags&VK_QUEUE_GRAPHICS_BIT)) {
                gpu=physical[i]; family=q; props=candidate; break;
            }
        }
    }
    REQUIRE(gpu && family!=UINT32_MAX);
    float priority=1.0f;
    VkDeviceQueueCreateInfo qi={.sType=VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO,.queueFamilyIndex=family,.queueCount=1,.pQueuePriorities=&priority};
    const char *dext[]={VK_KHR_SWAPCHAIN_EXTENSION_NAME,VK_GOOGLE_DISPLAY_TIMING_EXTENSION_NAME};
    uint32_t ec=0;
    VkExtensionProperties extensions[512];
    if(vkEnumerateDeviceExtensionProperties(gpu,NULL,&ec,NULL)==VK_SUCCESS && ec>0 && ec<=512 &&
       vkEnumerateDeviceExtensionProperties(gpu,NULL,&ec,extensions)==VK_SUCCESS) {
        for(uint32_t i=0;i<ec;i++) {
            if(strcmp(extensions[i].extensionName,VK_GOOGLE_DISPLAY_TIMING_EXTENSION_NAME)==0) google_supported=1;
            if(strcmp(extensions[i].extensionName,"VK_EXT_present_timing")==0) ext_present_timing_supported=1;
        }
    }
    VkDeviceCreateInfo di={.sType=VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO,.queueCreateInfoCount=1,.pQueueCreateInfos=&qi,.enabledExtensionCount=(paced && google_supported)?2u:1u,.ppEnabledExtensionNames=dext};
    CHECK(vkCreateDevice(gpu,&di,NULL,&device));
    if(paced && google_supported) get_timing=(PFN_vkGetPastPresentationTimingGOOGLE)vkGetDeviceProcAddr(device,"vkGetPastPresentationTimingGOOGLE");
    vkGetDeviceQueue(device,family,0,&queue);
    VkSurfaceCapabilitiesKHR caps;
    CHECK(vkGetPhysicalDeviceSurfaceCapabilitiesKHR(gpu,surface,&caps));
    REQUIRE(caps.supportedUsageFlags & VK_IMAGE_USAGE_TRANSFER_DST_BIT);
    extent=caps.currentExtent;
    if(extent.width==UINT32_MAX) {
        extent.width=1280; extent.height=720;
        if(extent.width<caps.minImageExtent.width) extent.width=caps.minImageExtent.width;
        if(extent.width>caps.maxImageExtent.width) extent.width=caps.maxImageExtent.width;
        if(extent.height<caps.minImageExtent.height) extent.height=caps.minImageExtent.height;
        if(extent.height>caps.maxImageExtent.height) extent.height=caps.maxImageExtent.height;
    }
    REQUIRE(extent.width>0 && extent.height>0 && (uint64_t)extent.width*extent.height<=4096ULL*4096ULL);
    VkSurfaceFormatKHR formats[64]; count=0;
    CHECK(vkGetPhysicalDeviceSurfaceFormatsKHR(gpu,surface,&count,NULL));
    REQUIRE(count>0 && count<=64);
    CHECK(vkGetPhysicalDeviceSurfaceFormatsKHR(gpu,surface,&count,formats));
    VkSurfaceFormatKHR format=formats[0];
    for(uint32_t i=0;i<count;i++) {
        if(formats[i].format==VK_FORMAT_R8G8B8A8_UNORM || formats[i].format==VK_FORMAT_B8G8R8A8_UNORM) { format=formats[i]; break; }
    }
    if(format.format==VK_FORMAT_UNDEFINED) format.format=VK_FORMAT_R8G8B8A8_UNORM;
    VkCompositeAlphaFlagBitsKHR alpha=0;
    const VkCompositeAlphaFlagBitsKHR alphas[]={VK_COMPOSITE_ALPHA_OPAQUE_BIT_KHR,VK_COMPOSITE_ALPHA_PRE_MULTIPLIED_BIT_KHR,VK_COMPOSITE_ALPHA_POST_MULTIPLIED_BIT_KHR,VK_COMPOSITE_ALPHA_INHERIT_BIT_KHR};
    for(unsigned i=0;i<4;i++) if(caps.supportedCompositeAlpha&alphas[i]) { alpha=alphas[i]; break; }
    REQUIRE(alpha);
    VkPresentModeKHR modes[16]; count=0;
    CHECK(vkGetPhysicalDeviceSurfacePresentModesKHR(gpu,surface,&count,NULL));
    REQUIRE(count>0 && count<=16);
    CHECK(vkGetPhysicalDeviceSurfacePresentModesKHR(gpu,surface,&count,modes));
    for(uint32_t i=0;i<count;i++) {
        if(modes[i]==VK_PRESENT_MODE_FIFO_KHR) fifo_supported=1;
        if(modes[i]==VK_PRESENT_MODE_MAILBOX_KHR) mailbox_supported=1;
    }
    if(profile==2 || profile==4 || profile==5) {
        if(!mailbox_supported) { stage="MAILBOX unsupported"; rc=VK_ERROR_FEATURE_NOT_PRESENT; goto cleanup; }
        mode=VK_PRESENT_MODE_MAILBOX_KHR;
    }
    REQUIRE(fifo_supported);
    uint32_t wanted=caps.minImageCount+1;
    if(profile!=0 && wanted<3) wanted=3;
    if(caps.maxImageCount && wanted>caps.maxImageCount) wanted=caps.maxImageCount;
    REQUIRE(wanted>0 && wanted<=16);
    VkSwapchainCreateInfoKHR si={.sType=VK_STRUCTURE_TYPE_SWAPCHAIN_CREATE_INFO_KHR,.surface=surface,.minImageCount=wanted,.imageFormat=format.format,.imageColorSpace=format.colorSpace,.imageExtent=extent,.imageArrayLayers=1,.imageUsage=VK_IMAGE_USAGE_TRANSFER_DST_BIT,.imageSharingMode=VK_SHARING_MODE_EXCLUSIVE,.preTransform=caps.currentTransform,.compositeAlpha=alpha,.presentMode=mode,.clipped=VK_TRUE};
    CHECK(vkCreateSwapchainKHR(device,&si,NULL,&swap));
    CHECK(vkGetSwapchainImagesKHR(device,swap,&image_count,NULL));
    REQUIRE(image_count>0 && image_count<=16);
    CHECK(vkGetSwapchainImagesKHR(device,swap,&image_count,images));
    VkCommandPoolCreateInfo pi={.sType=VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO,.flags=VK_COMMAND_POOL_CREATE_RESET_COMMAND_BUFFER_BIT,.queueFamilyIndex=family};
    CHECK(vkCreateCommandPool(device,&pi,NULL,&pool));
    VkCommandBufferAllocateInfo ai={.sType=VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO,.commandPool=pool,.level=VK_COMMAND_BUFFER_LEVEL_PRIMARY,.commandBufferCount=slots};
    CHECK(vkAllocateCommandBuffers(device,&ai,cmds));
    VkSemaphoreCreateInfo sem={.sType=VK_STRUCTURE_TYPE_SEMAPHORE_CREATE_INFO};
    for(uint32_t i=0;i<image_count;i++) CHECK(vkCreateSemaphore(device,&sem,NULL,&ready[i]));
    VkFenceCreateInfo fi={.sType=VK_STRUCTURE_TYPE_FENCE_CREATE_INFO,.flags=VK_FENCE_CREATE_SIGNALED_BIT};
    for(uint32_t i=0;i<slots;i++) {
        CHECK(vkCreateSemaphore(device,&sem,NULL,&acquires[i]));
        CHECK(vkCreateFence(device,&fi,NULL,&fences[i]));
    }
    start=ns();
    while(ns()-start<hard_duration && frames+warm<frame_budget) {
        if((*env)->CallBooleanMethod(env,cancel,cancelled)) { stage="cancelled (user, lifecycle or thermal)"; break; }
        if((*env)->ExceptionCheck(env)) { (*env)->ExceptionClear(env); stage="cancel check failed"; break; }
        uint64_t now=ns();
        if(paced) {
            if(!next_deadline) next_deadline=now;
            if(now>next_deadline && now-next_deadline>=PF_PERIOD_NS) {
                missed_periods+=(unsigned)((now-next_deadline)/PF_PERIOD_NS);
                next_deadline=now;
            }
            if(now<next_deadline && sleep_until(next_deadline)!=0) {
                stage="monotonic sleep failed"; rc=VK_ERROR_INITIALIZATION_FAILED; goto cleanup;
            }
            now=ns();
            if((*env)->CallBooleanMethod(env,cancel,cancelled)) { stage="cancelled (user, lifecycle or thermal)"; break; }
            if((*env)->ExceptionCheck(env)) { (*env)->ExceptionClear(env); stage="cancel check failed"; break; }
            next_deadline+=PF_PERIOD_NS;
        }
        if(!measure && now-start>=2000000000ULL) {
            measure=now;
            first_measure_id=frames+warm+1;
        }
        if(measure && now-measure>=duration) { completed=1; stage="completed"; break; }
        VkCommandBuffer cmd=cmds[slot];
        VkFence fence=fences[slot];
        VkSemaphore acquired=acquires[slot];
        uint64_t wait_start=ns();
        CHECK(vkWaitForFences(device,1,&fence,VK_TRUE,1000000000ULL));
        uint64_t wait_ns=ns()-wait_start;
        uint32_t index=0;
        uint64_t acquire_start=ns();
        rc=vkAcquireNextImageKHR(device,swap,100000000ULL,acquired,VK_NULL_HANDLE,&index);
        uint64_t acquire_ns=ns()-acquire_start;
        if(rc==VK_TIMEOUT || rc==VK_NOT_READY) { timeouts++; rc=VK_SUCCESS; continue; }
        if(rc!=VK_SUCCESS && rc!=VK_SUBOPTIMAL_KHR) { stage="acquire"; goto cleanup; }
        REQUIRE(index<image_count);
        CHECK(vkResetCommandBuffer(cmd,0));
        VkCommandBufferBeginInfo bi={.sType=VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO,.flags=VK_COMMAND_BUFFER_USAGE_ONE_TIME_SUBMIT_BIT};
        CHECK(vkBeginCommandBuffer(cmd,&bi));
        VkImageSubresourceRange range={.aspectMask=VK_IMAGE_ASPECT_COLOR_BIT,.levelCount=1,.layerCount=1};
        VkImageMemoryBarrier bar={.sType=VK_STRUCTURE_TYPE_IMAGE_MEMORY_BARRIER,.dstAccessMask=VK_ACCESS_TRANSFER_WRITE_BIT,.oldLayout=VK_IMAGE_LAYOUT_UNDEFINED,.newLayout=VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,.srcQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED,.dstQueueFamilyIndex=VK_QUEUE_FAMILY_IGNORED,.image=images[index],.subresourceRange=range};
        vkCmdPipelineBarrier(cmd,VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT,VK_PIPELINE_STAGE_TRANSFER_BIT,0,0,NULL,0,NULL,1,&bar);
        float phase=(float)((frames+warm)%144)/143.0f;
        VkClearColorValue color={.float32={phase*0.6f,0.15f,0.7f-phase*0.5f,1.0f}};
        vkCmdClearColorImage(cmd,images[index],VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,&color,1,&range);
        bar.srcAccessMask=VK_ACCESS_TRANSFER_WRITE_BIT; bar.dstAccessMask=0;
        bar.oldLayout=VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL; bar.newLayout=VK_IMAGE_LAYOUT_PRESENT_SRC_KHR;
        vkCmdPipelineBarrier(cmd,VK_PIPELINE_STAGE_TRANSFER_BIT,VK_PIPELINE_STAGE_BOTTOM_OF_PIPE_BIT,0,0,NULL,0,NULL,1,&bar);
        CHECK(vkEndCommandBuffer(cmd));
        CHECK(vkResetFences(device,1,&fence));
        VkPipelineStageFlags wait=VK_PIPELINE_STAGE_TRANSFER_BIT;
        VkSubmitInfo submit={.sType=VK_STRUCTURE_TYPE_SUBMIT_INFO,.waitSemaphoreCount=1,.pWaitSemaphores=&acquired,.pWaitDstStageMask=&wait,.commandBufferCount=1,.pCommandBuffers=&cmd,.signalSemaphoreCount=1,.pSignalSemaphores=&ready[index]};
        CHECK(vkQueueSubmit(queue,1,&submit,fence));
        VkPresentInfoKHR present={.sType=VK_STRUCTURE_TYPE_PRESENT_INFO_KHR,.waitSemaphoreCount=1,.pWaitSemaphores=&ready[index],.swapchainCount=1,.pSwapchains=&swap,.pImageIndices=&index};
        VkPresentTimeGOOGLE pt={.presentID=frames+warm+1,.desiredPresentTime=0};
        VkPresentTimesInfoGOOGLE pti={.sType=VK_STRUCTURE_TYPE_PRESENT_TIMES_INFO_GOOGLE,.swapchainCount=1,.pTimes=&pt};
        if(get_timing) present.pNext=&pti;
        uint64_t present_start=ns();
        rc=vkQueuePresentKHR(queue,&present);
        uint64_t present_end=ns();
        if(rc!=VK_SUCCESS && rc!=VK_SUBOPTIMAL_KHR) { stage="present"; goto cleanup; }
        rc=VK_SUCCESS;
        unsigned bin=(unsigned)((present_end-start)/1000000000ULL);
        if(bin<66) bins[bin]++;
        if(measure) {
            frames++;
            unsigned mb=(unsigned)((present_end-measure)/1000000000ULL);
            if(mb<61) measured_bins[mb]++;
            wait_sum+=wait_ns; acquire_sum+=acquire_ns; present_sum+=present_end-present_start;
        } else warm++;
        if(get_timing && profile==5)
            collect_detailed_timing(get_timing,device,swap,first_measure_id,frames+warm,&timing);
        else if(get_timing && ((frames+warm)%32u)==0u)
            collect_timing(get_timing,device,swap,first_measure_id,frames+warm,&timing);
        slot=(slot+1)%slots;
    }
    if(!completed && strcmp(stage,"initialization")==0) stage="time/frame budget";
cleanup:
    end=ns();
    if(measure && end>measure) elapsed=(double)(end-measure)/1e9;
    if(device) {
        vkDeviceWaitIdle(device);
        if(swap && get_timing && profile==5 && completed) {
            uint64_t drain_end=ns()+200000000ULL;
            for(unsigned attempt=0;attempt<20 && ns()<drain_end;attempt++) {
                if((*env)->CallBooleanMethod(env,cancel,cancelled)) break;
                if((*env)->ExceptionCheck(env)) { (*env)->ExceptionClear(env); break; }
                collect_detailed_timing(get_timing,device,swap,first_measure_id,frames+warm,&timing);
                uint64_t wake=ns()+10000000ULL;
                if(wake<drain_end && sleep_until(wake)!=0) break;
            }
        } else if(swap && get_timing)
            collect_timing(get_timing,device,swap,first_measure_id,frames+warm,&timing);
        for(unsigned i=0;i<2;i++) {
            if(fences[i]) vkDestroyFence(device,fences[i],NULL);
            if(acquires[i]) vkDestroySemaphore(device,acquires[i],NULL);
        }
        for(unsigned i=0;i<16;i++) if(ready[i]) vkDestroySemaphore(device,ready[i],NULL);
        if(pool) vkDestroyCommandPool(device,pool,NULL);
        if(swap) vkDestroySwapchainKHR(device,swap,NULL);
        vkDestroyDevice(device,NULL);
    }
    if(surface) vkDestroySurfaceKHR(instance,surface,NULL);
    if(instance) vkDestroyInstance(instance,NULL);
    if(window) ANativeWindow_release(window);
    if(start) {
        unsigned last=(unsigned)((end-start)/1000000000ULL);
        if(last>65) last=65;
        for(unsigned i=0;i<=last;i++) {
            int n=snprintf(series+used,sizeof(series)-used,"%s%u:%u",i?", ":"",i,bins[i]);
            if(n<0 || (size_t)n>=sizeof(series)-used) break;
            used+=(size_t)n;
        }
    }
    if(measure) {
        used=0;
        unsigned last=(unsigned)((end-measure)/1000000000ULL);
        if(last>60) last=60;
        for(unsigned i=0;i<=last;i++) {
            int n=snprintf(measurement_series+used,sizeof(measurement_series)-used,"%s%u:%u",i?", ":"",i,measured_bins[i]);
            if(n<0 || (size_t)n>=sizeof(measurement_series)-used) break;
            used+=(size_t)n;
        }
    }
    double timing_span=timing.last>timing.first?(double)(timing.last-timing.first)/1e9:0.0;
    snprintf(report,sizeof(report),
        "PLAYFORGE_ANDROID_VULKAN_SURFACE_OK: %s\nStop reason: %s\nVkResult: %d\nGPU: %s\nActual swapchain extent: %ux%u\nRequested profile: %d\nPresent mode: %s\nFIFO supported: %u; MAILBOX supported: %u\nFrames in flight: %u\nSwapchain images: %u\nWarm-up frames: %u\nAccepted presents: %u\nMeasurement seconds: %.3f\nAccepted present rate FPS: %.2f\nAcquire timeouts: %u\nAccepted presents per elapsed second (from first render, includes warm-up; last bin partial): %s\nMean CPU fence wait ms: %.3f\nMean CPU acquire ms: %.3f\nMean CPU present call ms: %.3f\nPacing target FPS: %u\nPlanned measurement seconds: %.0f\nSkipped pacing periods: %u\nMeasurement-only per-second bins (last bin partial): %s\nVK_GOOGLE_display_timing supported: %u; feedback enabled: %u\nVK_EXT_present_timing advertised (not used): %u\nUnique measurement IDs with actual-present feedback: %u/%u\nFeedback query errors: %u\nDetailed count queries: %u; empty: %u; truncated batches: %u\nActual-present feedback span seconds: %.3f\nFeedback event rate across span (0 if insufficient): %.2f\nFeedback may be incomplete; no physical scan-out or game FPS claim.\nFixed clear-color workload only; no game FPS or physical scan-out claim.",
        (completed && frames>0 && rc==VK_SUCCESS)?"true":"false",stage,(int)rc,props.deviceName,extent.width,extent.height,(int)profile,mode==VK_PRESENT_MODE_MAILBOX_KHR?"MAILBOX":"FIFO",fifo_supported,mailbox_supported,slots,image_count,warm,frames,elapsed,elapsed>0?frames/elapsed:0.0,timeouts,series,frames?wait_sum/1e6/frames:0.0,frames?acquire_sum/1e6/frames:0.0,frames?present_sum/1e6/frames:0.0,paced?144u:0u,duration/1e9,missed_periods,measurement_series,google_supported,get_timing?1u:0u,ext_present_timing_supported,timing.count,frames,timing.errors,timing.queries,timing.empty_queries,timing.truncated_batches,timing_span,timing.count>1 && timing_span>0?(timing.count-1)/timing_span:0.0);
    return (*env)->NewStringUTF(env,report);
}
C
python3 - <<'PY'
from pathlib import Path
import xml.etree.ElementTree as ET
def one(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)
p=Path("android/app/src/main/kotlin/com/playforge/playforge/MainActivity.kt")
s=p.read_text()
s=one(s,'val permitted = setOf("testNativeDisplay144",','val permitted = setOf("testNativeDisplay144", "testVulkanSurface",')
anchor='                if (call.method == "testNativeDisplay144") {'
s=one(s,anchor,'''                if (call.method == "testVulkanSurface") {
                    if (wineCandidateBusy.get() || linuxBootProcess != null || !linuxBootForeground) {
                        result.error("CANDIDATE_BUSY", "Another diagnostic is running or app is not foreground", null)
                    } else {
                        startActivity(android.content.Intent(this, VulkanSurfaceProbeActivity::class.java))
                        result.success(mapOf("status" to "vulkan_surface_opened", "message" to "Copy the report from the native Vulkan screen."))
                    }
                    return@setMethodCallHandler
                }
'''+anchor)
p.write_text(s)
m=Path("android/app/src/main/AndroidManifest.xml")
t=m.read_text()
m.write_text(one(t,'        <activity android:name=".NativeDisplayProbeActivity"', '        <activity android:name=".VulkanSurfaceProbeActivity" android:exported="false" android:hardwareAccelerated="true" />\n        <activity android:name=".NativeDisplayProbeActivity"'))
root=ET.parse(m).getroot()
ns="{http://schemas.android.com/apk/res/android}"
a=[x for x in root.findall("./application/activity") if x.get(ns+"name")==".VulkanSurfaceProbeActivity"]
assert len(a)==1 and a[0].get(ns+"exported")=="false" and not a[0].findall("intent-filter")
ui=Path("lib/features/runtime/presentation/runtime_tools_screen.dart")
t=ui.read_text()
anchor="          Card(child: ListTile(\n            leading: const Icon(Icons.speed),\n            title: Text(t('اختبار معدل تحديث الشاشة 144 هرتز', 'Native 144 Hz display test')),"
card="""          Card(child: ListTile(
            leading: const Icon(Icons.speed),
            title: Text(t('اختبار Vulkan المباشر', 'Native Vulkan Surface test')),
            subtitle: Text(t('اختبار رسومي ثابت مستقل دون تشغيل الألعاب', 'Fixed native Vulkan test; no game execution')),
            onTap: _busy ? null : () => _x11('testVulkanSurface'),
          )),
"""
ui.write_text(one(t,anchor,card+anchor))
test=Path("test/runtime_tools_screen_test.dart")
t=test.read_text()
test.write_text(one(t,"'Native 144 Hz display test']", "'Native 144 Hz display test', 'Native Vulkan Surface test']"))
PY
git add -N android/app/src/main/kotlin/com/playforge/playforge/VulkanSurfaceProbeActivity.kt android/app/src/main/cpp/vulkan_surface_probe.c
git diff --check
git diff -- android/app/src/main/AndroidManifest.xml android/app/src/main/kotlin android/app/src/main/cpp/vulkan_surface_probe.c android/app/build.gradle.kts lib/main.dart lib/app lib/core/settings lib/features/settings lib/features/runtime lib/core/runtime test > "$RUNNER_TEMP/preview-189-integration.patch"
test -s "$RUNNER_TEMP/preview-189-integration.patch"

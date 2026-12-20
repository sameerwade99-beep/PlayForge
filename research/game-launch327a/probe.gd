extends Node

func fail_probe(message: String) -> void:
    print("PF322_GODOT_FAILURE=", message)
    get_tree().quit(71)

func _ready() -> void:
    var start_us := Time.get_ticks_usec()
    var version = Engine.get_version_info()
    if version.major != 4 or version.minor != 6 or version.patch != 1:
        fail_probe("version")
        return
    var method = RenderingServer.get_current_rendering_method()
    var driver = RenderingServer.get_current_rendering_driver_name()
    print("PF322_GODOT_RENDERER=", method, "/", driver)
    if method != "gl_compatibility" or driver != "opengl3":
        fail_probe("renderer")
        return
    var rect = ColorRect.new()
    rect.size = get_viewport().get_visible_rect().size
    var shader = Shader.new()
    shader.code = "shader_type canvas_item; render_mode unshaded; void fragment() { COLOR = vec4(0.0, 1.0, 0.0, 1.0); }"
    var material = ShaderMaterial.new()
    material.shader = shader
    rect.material = material
    add_child(rect)
    for i in range(4):
        await get_tree().process_frame
        await RenderingServer.frame_post_draw
    var image = get_viewport().get_texture().get_image()
    if image == null or image.is_empty() or image.get_width() < 96 or image.get_height() < 96:
        fail_probe("image")
        return
    var good := 0
    for y in [16, 32, 48, 64]:
        for x in [16, 32, 48, 64]:
            var pixel = image.get_pixel(x, y)
            if pixel.g > 0.9 and pixel.r < 0.1 and pixel.b < 0.1:
                good += 1
    print("PF322_GODOT_SHADER_PIXELS=", good, "/16")
    if good != 16:
        fail_probe("pixels")
        return
    var output = FileAccess.open("res://pf322-result.txt", FileAccess.WRITE)
    if output == null:
        fail_probe("file")
        return
    output.store_string("PF322_GODOT_4_6_1_GL_SHADER_PIXELS_OK=16/16\n")
    output.close()
    print("PF322_GODOT_4_6_1_GL_SHADER_PIXELS_OK=16/16")
    var first_us := Time.get_ticks_usec() - start_us
    # Fixed render/readback workload, distinct from the 75-second observation wait.
    # Vary the shader each frame, retain green pixels for independent X11 proof.
    shader.code = "shader_type canvas_item; render_mode unshaded; uniform float phase; void fragment() { float v = sin(UV.x * 31.0 + phase) * cos(UV.y * 23.0 - phase); COLOR = vec4(0.0, 0.95 + v * 0.04, 0.0, 1.0); }"
    var bench_start := Time.get_ticks_usec()
    var checked := 0
    for i in range(120):
        material.set_shader_parameter("phase", float(i) * 0.1)
        await get_tree().process_frame
        await RenderingServer.frame_post_draw
        var sample := get_viewport().get_texture().get_image()
        if sample == null or sample.is_empty():
            fail_probe("benchmark image")
            return
        var pixel := sample.get_pixel(32, 32)
        if pixel.g > 0.8 and pixel.r < 0.1 and pixel.b < 0.1:
            checked += 1
    var bench_us := Time.get_ticks_usec() - bench_start
    if checked != 120:
        fail_probe("benchmark pixel")
        return
    var metric := FileAccess.open("res://pf327-benchmark.txt", FileAccess.WRITE)
    if metric == null:
        fail_probe("benchmark file")
        return
    metric.store_string("first_us=%d bench_us=%d frames=%d width=%d height=%d\n" % [first_us, bench_us, checked, image.get_width(), image.get_height()])
    metric.close()
    print("PF327_GODOT_BENCHMARK_DONE frames=", checked)
    shader.code = "shader_type canvas_item; render_mode unshaded; void fragment() { COLOR = vec4(0.0, 1.0, 0.0, 1.0); }"

    # Keep the original visible green fixture mapped for external X11 readback,
    # then change to red, independently of the shader readback file.
    await get_tree().create_timer(75.0).timeout
    shader.code = "shader_type canvas_item; render_mode unshaded; void fragment() { COLOR = vec4(1.0, 0.0, 0.0, 1.0); }"
    for i in range(4):
        await get_tree().process_frame
        await RenderingServer.frame_post_draw
    await get_tree().create_timer(75.0).timeout
    get_tree().quit(0)


extends Node

func fail_probe(message: String) -> void:
    print("PF322_GODOT_FAILURE=", message)
    get_tree().quit(71)

func _ready() -> void:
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
    rect.size = Vector2(160, 160)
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
    get_tree().quit(0)

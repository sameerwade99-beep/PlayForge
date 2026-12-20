extends Node

var armed := false
var clicked := false

func _input(event: InputEvent) -> void:
    if armed and not clicked and event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
        clicked = true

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
    rect.size = get_viewport().get_visible_rect().size
    var shader = Shader.new()
    shader.code = "shader_type canvas_item; render_mode unshaded; void fragment() { COLOR = vec4(0.0, 1.0, 0.0, 1.0); }"
    var material = ShaderMaterial.new()
    material.shader = shader
    rect.material = material
    add_child(rect)
    armed = true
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
    # Keep the original visible green fixture mapped for external X11 readback,
    # then change to red, independently of the shader readback file.
    while not clicked:
        await get_tree().process_frame
    var click_output = FileAccess.open("res://pf326-click.txt", FileAccess.WRITE)
    if click_output == null:
        fail_probe("click-file")
        return
    click_output.store_string("PF326_GODOT_LEFT_CLICK_RECEIVED\n")
    click_output.close()
    print("PF326_GODOT_LEFT_CLICK_RECEIVED")
    shader.code = "shader_type canvas_item; render_mode unshaded; void fragment() { COLOR = vec4(1.0, 0.0, 0.0, 1.0); }"
    for i in range(4):
        await get_tree().process_frame
        await RenderingServer.frame_post_draw
    await get_tree().create_timer(120.0).timeout
    get_tree().quit(0)


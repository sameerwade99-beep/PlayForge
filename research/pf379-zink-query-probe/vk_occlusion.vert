#version 450
// Fixed triangle: pixel (8,8) inside on a 16x16 viewport, (0,0) outside.
const vec2 vertices[3] = vec2[3](vec2(-0.75,-0.75), vec2(0.75,-0.75), vec2(0.0,0.75));
void main() {
    gl_Position = vec4(vertices[gl_VertexIndex], 0.0, 1.0);
}

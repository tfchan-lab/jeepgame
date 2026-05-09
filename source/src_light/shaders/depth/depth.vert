#version 120
attribute vec2 a_position;
varying vec2 vTexCoord;

void main() {
    vTexCoord = (a_position + 1.0) * 0.5; // map [-1,1] quad coords to [0,1]
    gl_Position = vec4(a_position, 0.0, 1.0);
}
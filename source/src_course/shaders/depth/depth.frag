#version 120
varying vec2 vTexCoord;
uniform sampler2D u_depthTex;
uniform float u_near;
uniform float u_far;

float linearizeDepth(float depth) {
    float z = depth * 2.0 - 1.0; // back to NDC
    return (2.0 * u_near * u_far) / (u_far + u_near - z * (u_far - u_near));
}

void main() {
    float rawDepth = texture2D(u_depthTex, vTexCoord).r;
    float linearDepth = linearizeDepth(rawDepth);
    float normalized = (linearDepth - u_near) / (u_far - u_near);
    gl_FragColor = vec4(vec3(normalized), 1.0);
}
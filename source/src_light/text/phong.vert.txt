#version 120
// Compatibility profile: uses fixed-function matrices and attributes
varying vec3 vNormal;     // eye-space normal
varying vec3 vEyePos;     // eye-space position
varying vec2 vTex;        // texcoord

void main() {
    // Position to eye space using current modelview
    vec4 eyePos = gl_ModelViewMatrix * vec4(gl_Vertex.xyz, 1.0);
    vEyePos = eyePos.xyz;

    // Normal to eye space using current normal matrix
    vNormal = normalize(gl_NormalMatrix * gl_Normal);

    // Pass fixed-function texcoord 0
    vTex = gl_MultiTexCoord0.xy;

    // Final clip-space position
    gl_Position = gl_ProjectionMatrix * eyePos;
}
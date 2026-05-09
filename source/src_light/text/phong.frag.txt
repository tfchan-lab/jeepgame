#version 120
varying vec3 vNormal;
varying vec3 vEyePos;
varying vec2 vTex;

uniform sampler2D diffuseTex;
uniform int uLightEnabled[8];

void main() {
    vec3 N = normalize(vNormal);
    vec3 V = normalize(-vEyePos);

    // Sample base; fall back to white if effectively absent
    vec3 base = texture2D(diffuseTex, vTex).rgb;
    if (base.r + base.g + base.b < 0.0001) {
        base = vec3(1.0);
    }

    // Start with emission (unmodulated) and global ambient * material ambient
    vec3 color = gl_FrontMaterial.emission.rgb;
    vec3 litAccum = gl_LightModel.ambient.rgb * gl_FrontMaterial.ambient.rgb;

    // Accumulate per-light ambient/diffuse into litAccum (to be modulated by texture)
    // Accumulate specular separately (not modulated by texture)
    vec3 specAccum = vec3(0.0);

    for (int i = 0; i < 8; ++i) {
        if (uLightEnabled[i] == 0) continue;

        vec4 Lpos = gl_LightSource[i].position;
        vec3 Ldir;
        float att = 1.0;

        if (Lpos.w == 0.0) {
            // Directional light
            Ldir = normalize(-Lpos.xyz);
        } else {
            // Point/spot light
            vec3 Lvec = Lpos.xyz - vEyePos;
            float dist = max(length(Lvec), 1e-4);
            Ldir = Lvec / dist;

            float c = gl_LightSource[i].constantAttenuation;
            float l = gl_LightSource[i].linearAttenuation;
            float q = gl_LightSource[i].quadraticAttenuation;
            att = 1.0 / (c + l * dist + q * dist * dist);
        }

        float spot = 1.0;
        if (gl_LightSource[i].spotCutoff < 180.0) {
            vec3 Sdir = normalize(gl_LightSource[i].spotDirection);
            float cosTheta = dot(-Ldir, Sdir);
            float cutoff = cos(radians(gl_LightSource[i].spotCutoff));
            if (cosTheta <= cutoff) {
                spot = 0.0;
            } else {
                float expf = gl_LightSource[i].spotExponent;
                spot = pow(max(cosTheta, 0.0), expf);
            }
        }

        float diff = max(dot(N, Ldir), 0.0);
        vec3 R = reflect(-Ldir, N);
        float spec = pow(max(dot(V, R), 0.0), gl_FrontMaterial.shininess);

        // Per-light ambient: not attenuated, not spotlight-limited
        litAccum += gl_FrontLightProduct[i].ambient.rgb;

        // Diffuse: attenuated and spotlight-limited
        litAccum += gl_FrontLightProduct[i].diffuse.rgb * diff * (att * spot);

        // Specular: attenuated and spotlight-limited, not modulated by texture
        specAccum += gl_FrontLightProduct[i].specular.rgb * spec * (att * spot);
    }

    // Texture modulates ambient+diffuse; specular and emission add on top
    color += base * litAccum + specAccum;

    gl_FragColor = vec4(color, 1.0);
}
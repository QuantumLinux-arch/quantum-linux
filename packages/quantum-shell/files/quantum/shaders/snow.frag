#version 440
// Nieve de Navidad sobre el fondo de pantalla (modules/Background → components/Snow.qml).
// Seis capas con profundidad: las cercanas son copos grandes, desenfocados y más rápidos; las lejanas, chicos y lentos.
// Compilar:  /usr/lib/qt6/bin/qsb --qt6 -O -o snow.frag.qsb snow.frag
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float time;      // segundos
    float aspect;    // ancho / alto
};

vec4 hash4(vec2 p) {
    vec4 q = vec4(dot(p, vec2(127.1, 311.7)), dot(p, vec2(269.5, 183.3)), dot(p, vec2(419.2, 371.9)), dot(p, vec2(113.5, 271.9)));
    return fract(sin(q) * 43758.5453);
}

void main() {
    vec2 uv = qt_TexCoord0 * vec2(aspect, 1.0);
    float a = 0.0;
    // viento suave que cambia lento
    float wind = 0.035 * sin(time * 0.07) + 0.02 * sin(time * 0.023 + 1.3);
    for (int i = 0; i < 6; i++) {
        float f = float(i) / 5.0;                       // 0 = cerca, 1 = lejos
        float scale = mix(3.0, 17.0, f);
        float speed = mix(0.10, 0.03, f);               // altos de pantalla por segundo
        vec2 p = uv * scale;
        p.y -= time * speed * scale;
        p.x -= time * wind * scale * mix(1.4, 0.5, f) + sin(p.y * 0.35 + float(i) * 1.7) * 0.35;
        vec2 cell = floor(p), g = fract(p);
        vec4 r = hash4(cell + float(i) * 17.31);
        if (r.z > mix(0.3, 0.22, f)) continue;          // pocas celdas tienen copo: nieve suave
        vec2 c = vec2(0.5) + (r.xy - 0.5) * 0.36;
        c.x += 0.15 * sin(time * (0.5 + r.w * 0.8) + r.x * 6.2832);   // se mece al caer
        c.y += 0.1 * sin(time * (0.3 + r.y * 0.5) + r.w * 6.2832);
        float rad = mix(0.06, 0.12, r.w) * mix(1.0, 0.7, f);
        float soft = mix(0.95, 0.55, f);                // los cercanos, desenfocados
        float d = length(g - c);
        float flake = 1.0 - smoothstep(rad * (1.0 - soft), rad, d);
        float tw = 0.85 + 0.15 * sin(time * 2.0 + r.x * 40.0);
        float op = mix(0.3, 0.55, f) * tw;
        a = 1.0 - (1.0 - a) * (1.0 - flake * op);
    }
    fragColor = vec4(vec3(0.95, 0.97, 1.0) * a, a) * qt_Opacity;
}

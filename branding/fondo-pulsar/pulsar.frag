#version 330
// Fondo «Pulsar» de Quantum 2.0: un disco oscuro con el borde de neón (con imperfecciones suaves) delante de una
// línea de luz ondulada que cruza en diagonal, como un eclipse. Rosado con degradado a morado, estilo «Onda».
// Medidas en píxeles de 1080p. uT: fase del bucle (0..1, en 1 vuelve al mismo dibujo).
uniform vec2 uRes;
uniform float uT;
uniform float uLine;     // intensidad de la línea (el video la enciende)
uniform float uRing;     // intensidad del borde del círculo
uniform float uDisc;     // 0..1: cuánto tapa el disco (0 = solo el borde)
uniform float uBg;       // brillo del fondo
uniform float uAlpha;    // 0 = solo las luces sobre negro
out vec4 o;

const float PI = 3.14159265;
const float R0 = 250.0;
const float ANG = -0.48869;   // -28°

vec3 ramp(float u) {
    u = clamp(u, 0.0, 1.0);
    vec3 a = vec3(0xFF, 0xB3, 0xD9) / 255.0, b = vec3(0xFF, 0x6F, 0xB5) / 255.0;
    vec3 c = vec3(0xD9, 0x5C, 0xFF) / 255.0, d = vec3(0x7B, 0x4D, 0xFF) / 255.0;
    if (u < 0.30) return mix(a, b, u / 0.30);
    if (u < 0.62) return mix(b, c, (u - 0.30) / 0.32);
    return mix(c, d, (u - 0.62) / 0.38);
}
float hash(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
vec3 neon(float d, float thin) {
    float core = exp(-pow(d / thin, 2.0));
    float glow = exp(-pow(d / 9.0, 2.0)) * 0.55 + exp(-pow(d / 38.0, 2.0)) * 0.22;
    return vec3(core * 1.25 + glow, core * 0.35, 0.0);   // (color, blanco)
}

void main() {
    vec2 fc = vec2(gl_FragCoord.x, uRes.y - gl_FragCoord.y);
    vec2 uv = fc / uRes;
    vec2 P = (uv - 0.5) * vec2(1920.0, 1080.0);
    float p = 2.0 * PI * uT;

    // fondo ciruela
    vec3 col = mix(vec3(0x0C, 0x05, 0x14) / 255.0, vec3(0x1A, 0x09, 0x27) / 255.0, uv.y);
    col += exp(-(pow(P.x / 820.0, 2.0) + pow(P.y / 520.0, 2.0))) * vec3(0.10, 0.03, 0.12);
    col *= uBg;

    // el círculo (radio con imperfecciones que respiran)
    float th = atan(P.y, P.x);
    float r = length(P);
    float rr = R0 * (1.0 + 0.020 * sin(3.0 * th + 1.0 + 0.35 * sin(p))
                         + 0.012 * sin(5.0 * th + 2.3 - 0.45 * sin(p + 1.0))
                         + 0.006 * sin(8.0 * th + 0.4 + 0.6 * sin(2.0 * p)));
    float inside = clamp((rr - r) / 3.0, 0.0, 1.0) * uDisc;

    // la línea ondulada (las ondas avanzan por ella)
    vec2 u = vec2(cos(ANG), sin(ANG));
    float along = dot(P, u);
    float perp = -P.x * u.y + P.y * u.x;
    float k1 = 2.0 * PI / 900.0, k2 = 2.0 * PI / 430.0, k3 = 2.0 * PI / 240.0;
    float f = 26.0 * sin(k1 * along + 0.6 - p) + 10.0 * sin(k2 * along + 2.1 + 2.0 * p) + 4.0 * sin(k3 * along + 4.0 - 3.0 * p);
    float df = 26.0 * k1 * cos(k1 * along + 0.6 - p) + 10.0 * k2 * cos(k2 * along + 2.1 + 2.0 * p) + 4.0 * k3 * cos(k3 * along + 4.0 - 3.0 * p);
    float dl = abs(perp - f) / sqrt(1.0 + df * df);
    vec3 nl = neon(dl, 1.6);
    vec3 light = (ramp((along + 1000.0) / 2000.0) * nl.x + nl.y) * uLine * (1.0 - inside);

    // el disco tapa el fondo; su borde brilla por dentro
    col *= 1.0 - 0.75 * inside;
    light += inside * exp(-pow((rr - r) / 60.0, 2.0)) * 0.10 * vec3(1.0, 0.35, 0.8) * uRing;
    vec3 nr = neon(abs(r - rr), 1.6);
    light += (ramp(0.15 + 0.5 * (0.5 + 0.5 * sin(th - 0.9))) * nr.x + nr.y) * 1.1 * uRing;

    col = col * uAlpha + light;
    float vig = 1.0 - 0.38 * (pow((uv.x - 0.5) * 1.1, 2.0) + pow((uv.y - 0.5) * 1.3, 2.0));
    col *= mix(1.0, vig, uAlpha);
    col += (hash(fc) - 0.5) * (1.2 / 255.0) * uAlpha;
    o = vec4(clamp(col, 0.0, 1.0), 1.0);
}

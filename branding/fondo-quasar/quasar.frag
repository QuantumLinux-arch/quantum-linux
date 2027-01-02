#version 300 es
// Bocetos del fondo «Quásar» de Quantum 3.0. Misma familia que «Pulsar» (luces de neón sobre oscuro, el disco negro
// con el borde imperfecto), pero más grande y con más energía: un disco de acreción que cruza el agujero, el anillo
// curvado por la gravedad y dos chorros de luz. Degradado de Quantum: celeste → azul violeta → morado.
// uVar: 0 = Chorros, 1 = Lente, 2 = Faro doble, 3 = Galaxia.  uT: fase del bucle (0..1).  Medidas en píxeles de 1080p.
precision highp float;
uniform vec2 uRes;
uniform float uT;
uniform int uVar;
out vec4 o;

const float PI = 3.14159265;

vec3 ramp(float u) {           // #4FD8FF → #6A5CFF → #B14DFF
    u = clamp(u, 0.0, 1.0);
    vec3 a = vec3(0x9E, 0xEC, 0xFF) / 255.0, b = vec3(0x4F, 0xD8, 0xFF) / 255.0;
    vec3 c = vec3(0x6A, 0x5C, 0xFF) / 255.0, d = vec3(0xB1, 0x4D, 0xFF) / 255.0;
    if (u < 0.22) return mix(a, b, u / 0.22);
    if (u < 0.60) return mix(b, c, (u - 0.22) / 0.38);
    return mix(c, d, (u - 0.60) / 0.40);
}
float hash(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
// núcleo nítido + resplandor (x = color, y = blanco), como en Pulsar
vec2 neon(float d, float thin, float g) {
    float core = exp(-pow(d / thin, 2.0));
    float glow = exp(-pow(d / (9.0 * g), 2.0)) * 0.55 + exp(-pow(d / (38.0 * g), 2.0)) * 0.22;
    return vec2(core * 1.25 + glow, core * 0.35);
}
mat2 rot(float a) { float c = cos(a), s = sin(a); return mat2(c, -s, s, c); }
// distancia aproximada a una elipse de semiejes ab
float dEll(vec2 q, vec2 ab) {
    float f = length(q / ab) - 1.0;
    float g = length(q / (ab * ab)) / max(length(q / ab), 1e-4);
    return abs(f) / max(g, 1e-4);
}

void main() {
    vec2 fc = vec2(gl_FragCoord.x, uRes.y - gl_FragCoord.y);
    vec2 uv = fc / uRes;
    vec2 P = (uv - 0.5) * vec2(1920.0, 1080.0);
    float p = 2.0 * PI * uT;

    // fondo índigo profundo (Pulsar era ciruela) con estrellas tenues
    vec3 col = mix(vec3(0x05, 0x07, 0x14) / 255.0, vec3(0x0E, 0x0A, 0x24) / 255.0, uv.y);
    col += exp(-(pow(P.x / 900.0, 2.0) + pow(P.y / 560.0, 2.0))) * vec3(0.05, 0.05, 0.13);
    vec2 cell = floor(fc / 3.0);
    float st = hash(cell);
    if (st > 0.9965) col += vec3(0.55, 0.65, 0.9) * (st - 0.9965) / 0.0035 * (0.5 + 0.5 * sin(p * 2.0 + st * 60.0)) * 0.6;

    float ANG = uVar == 2 ? -0.48869 : -0.21;          // inclinación del disco (Faro doble usa la diagonal de Pulsar)
    float R0 = uVar == 1 ? 170.0 : (uVar == 3 ? 120.0 : 190.0);
    vec2 q = rot(-ANG) * P;                           // coordenadas del disco
    float th = atan(P.y, P.x), r = length(P);
    float rr = R0 * (1.0 + 0.020 * sin(3.0 * th + 1.0 + 0.35 * sin(p)) + 0.012 * sin(5.0 * th + 2.3 - 0.45 * sin(p + 1.0)) + 0.006 * sin(8.0 * th + 0.4 + 0.6 * sin(2.0 * p)));
    float inside = clamp((rr - r) / 3.0, 0.0, 1.0);
    vec3 light = vec3(0.0);
    float tilt = uVar == 1 ? 0.13 : 0.20;              // aplastamiento del disco (inclinación hacia la cámara)

    // ---- disco de acreción: filamentos de neón (con brillo Doppler: un lado más fuerte)
    int N = uVar == 0 ? 7 : (uVar == 1 ? 12 : (uVar == 2 ? 1 : 4));
    for (int i = 0; i < 12; i++) {
        if (i >= N) break;
        float fi = float(i) / max(float(N - 1), 1.0);
        float a = mix(R0 * 1.55, uVar == 1 ? R0 * 4.6 : R0 * 3.4, fi) * (uVar == 2 ? 1.9 : 1.0);
        vec2 ab = vec2(a, a * tilt);
        float d = dEll(q, ab);
        float ang = atan(q.y / tilt, q.x);
        float flow = 0.55 + 0.45 * sin(ang * 3.0 - p * (2.0 + fi) + fi * 7.0);      // grumos que giran
        float dop = 0.55 + 0.45 * cos(ang + 0.4);                                  // el lado que viene hacia ti brilla más
        float front = step(0.0, q.y);                                              // mitad delantera tapa el agujero
        float vis = mix(1.0 - inside, 1.0, front);
        vec2 n = neon(d, uVar == 1 ? 1.1 : 1.5, uVar == 1 ? 0.6 : 1.0);
        float w = (1.0 - fi * 0.6) * flow * dop * vis * (uVar == 1 ? 0.55 : 0.85);
        light += (ramp(0.1 + 0.75 * fi + 0.15 * (1.0 - dop)) * n.x + n.y) * w;
    }

    // ---- el anillo de luz curvado por la gravedad (la parte de atrás del disco se ve por encima y por debajo)
    if (uVar == 0 || uVar == 1) {
        float lr = R0 * (uVar == 1 ? 1.32 : 1.22);
        float wave = 0.03 * sin(4.0 * th - p);
        float d = abs(r - lr * (1.0 + wave * 0.3));
        float arc = pow(abs(sin(th - ANG)), 1.6);                                   // fuerte arriba y abajo
        vec2 n = neon(d, 1.4, uVar == 1 ? 0.7 : 1.0);
        light += (ramp(0.25 + 0.4 * (0.5 + 0.5 * sin(th + p))) * n.x + n.y) * arc * (uVar == 1 ? 1.1 : 0.8) * (1.0 - inside);
        if (uVar == 1) {                                                           // segundo anillo, más fino
            float d2 = abs(r - lr * 1.12);
            vec2 n2 = neon(d2, 0.9, 0.5);
            light += (ramp(0.55) * n2.x + n2.y) * arc * 0.45;
        }
    }

    // ---- los dos chorros, perpendiculares al disco, con ondas y nudos de luz que salen hacia afuera
    if (uVar != 1) {
        vec2 jd = vec2(-sin(ANG), cos(ANG)) * -1.0;      // eje del chorro (hacia arriba en pantalla)
        if (uVar == 2) jd = vec2(cos(ANG), sin(ANG));    // Faro doble: los chorros siguen la diagonal de Pulsar
        float s = dot(P, jd);
        float perp = P.x * jd.y - P.y * jd.x;
        float as = abs(s);
        float amp = uVar == 2 ? 1.0 : smoothstep(R0, R0 * 4.0, as);
        float k1 = 2.0 * PI / 900.0, k2 = 2.0 * PI / 430.0, k3 = 2.0 * PI / 240.0;
        float sg = sign(s);
        float f = amp * (22.0 * sin(k1 * as - p + 0.6 * sg) + 9.0 * sin(k2 * as - 2.0 * p + 2.1) + 4.0 * sin(k3 * as - 3.0 * p + 4.0 * sg));
        float df = amp * (22.0 * k1 * cos(k1 * as - p + 0.6 * sg) + 9.0 * k2 * cos(k2 * as - 2.0 * p + 2.1) + 4.0 * k3 * cos(k3 * as - 3.0 * p + 4.0 * sg));
        if (uVar == 0 || uVar == 3) { f *= 0.45; df *= 0.45; }
        float dl = abs(perp - f) / sqrt(1.0 + df * df);
        float on = smoothstep(R0 * 0.95, R0 * 1.25, as) * (uVar == 2 ? 1.0 : (1.0 - smoothstep(560.0, 1150.0, as) * 0.65));
        vec2 n = neon(dl, uVar == 2 ? 1.6 : 1.9, uVar == 2 ? 1.0 : 1.25);
        float knots = 0.0;
        for (int j = 0; j < 3; j++) {
            float pos = mod(uT + float(j) / 3.0, 1.0) * 1100.0 + R0;
            knots += exp(-pow((as - pos) / 40.0, 2.0)) * (1.0 - pos / 1300.0);
        }
        float uu = uVar == 2 ? (s + 1000.0) / 2000.0 : 0.05 + as / 1300.0;
        light += (ramp(uu) * n.x + n.y * 1.4) * on * (1.0 + knots * 1.6) * (uVar == 2 ? 1.0 : 1.15);
        // haz ancho y suave alrededor del chorro
        if (uVar != 2) light += ramp(0.15 + as / 1500.0) * exp(-pow(perp / (30.0 + as * 0.05), 2.0)) * on * 0.10;
    }

    // ---- Galaxia: dos brazos en espiral de neón alrededor del quásar
    if (uVar == 3) {
        vec2 dq = vec2(q.x, q.y / 0.42);
        float rd = length(dq), ad = atan(dq.y, dq.x);
        float pitch = 0.32;
        for (int k = 0; k < 2; k++) {
            float target = log(max(rd, 1.0) / 90.0) / tan(pitch) + float(k) * PI + p * 0.5;
            float dth = mod(ad - target + PI, 2.0 * PI) - PI;
            float d = abs(dth) * rd * sin(pitch) * 0.42;
            float fade = smoothstep(R0 * 1.6, R0 * 2.6, rd) * (1.0 - smoothstep(500.0, 900.0, rd));
            vec2 n = neon(d, 1.3, 0.9);
            float front = step(0.0, q.y);
            light += (ramp(0.2 + rd / 1000.0) * n.x + n.y) * fade * mix(1.0 - inside, 1.0, front) * 0.75;
        }
        // polvo de estrellas siguiendo el disco
        float dust = hash(floor(fc / 2.0) + 7.0);
        float band = exp(-pow(q.y / (rd * 0.18 + 40.0), 2.0)) * smoothstep(900.0, 200.0, rd);
        if (dust > 0.985) light += ramp(0.4) * band * (dust - 0.985) / 0.015 * 0.9;
    }

    // el disco negro tapa el fondo y su borde brilla (la marca de la familia Pulsar)
    col *= 1.0 - 0.85 * inside;
    light *= 1.0 - inside * 0.0;
    light += inside * exp(-pow((rr - r) / 50.0, 2.0)) * 0.10 * vec3(0.5, 0.6, 1.0);
    vec2 nr = neon(abs(r - rr), 1.6, 1.0);
    light += (ramp(0.2 + 0.6 * (0.5 + 0.5 * sin(th - 0.9 + p))) * nr.x + nr.y) * 1.1;
    // brillo central detrás del agujero
    light += ramp(0.3) * exp(-pow(r / (R0 * 2.2), 2.0)) * 0.12 * (1.0 - inside);

    col += light;
    float vig = 1.0 - 0.38 * (pow((uv.x - 0.5) * 1.1, 2.0) + pow((uv.y - 0.5) * 1.3, 2.0));
    col *= vig;
    col += (hash(fc + uT) - 0.5) * (1.2 / 255.0);
    o = vec4(clamp(col, 0.0, 1.0), 1.0);
}

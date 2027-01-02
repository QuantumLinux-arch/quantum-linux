#version 330
// Logo antiguo de Quantum (3 órbitas + cubo + 2 electrones) dibujado como Pulsar: líneas de neón con núcleo blanco,
// brillo suave, imperfecciones leves y profundidad (la mitad de atrás de cada órbita pasa detrás del cubo).
uniform vec2 uRes;
uniform float uTime;
uniform float uPal;      // 0 = azul→morado de Quantum, 1 = rosa→morado de Pulsar
uniform float uWob;      // imperfecciones de las órbitas
uniform float uWave;     // 0..1: una órbita ondulada como la línea de Pulsar
uniform float uFill;     // 0 = cubo de alambre, 1 = cubo oscuro (como el disco del eclipse) con borde de neón
uniform float uDepth;    // atenúa la mitad de atrás
uniform float uTrail;    // estela corta detrás de los electrones
uniform float uThin;     // grosor del núcleo
uniform float uHalo;     // resplandor de fondo
uniform float uScale;
out vec4 o;

const float PI = 3.14159265;
const float RX = 104.0, RY = 38.0;

vec3 rampQ(float u) {
    u = clamp(u, 0.0, 1.0);
    vec3 a = vec3(0x8F, 0xE6, 0xFF) / 255.0, b = vec3(0x4F, 0x9B, 0xFF) / 255.0, c = vec3(0x6A, 0x5C, 0xFF) / 255.0, d = vec3(0xB1, 0x4D, 0xFF) / 255.0;
    if (u < 0.33) return mix(a, b, u / 0.33);
    if (u < 0.66) return mix(b, c, (u - 0.33) / 0.33);
    return mix(c, d, (u - 0.66) / 0.34);
}
vec3 rampP(float u) {
    u = clamp(u, 0.0, 1.0);
    vec3 a = vec3(0xFF, 0xB3, 0xD9) / 255.0, b = vec3(0xFF, 0x6F, 0xB5) / 255.0, c = vec3(0xD9, 0x5C, 0xFF) / 255.0, d = vec3(0x7B, 0x4D, 0xFF) / 255.0;
    if (u < 0.30) return mix(a, b, u / 0.30);
    if (u < 0.62) return mix(b, c, (u - 0.30) / 0.32);
    return mix(c, d, (u - 0.62) / 0.38);
}
vec3 ramp(float u) { vec3 c = mix(rampQ(u), rampP(u), uPal); return pow(c, vec3(1.25)) * 1.15; }
vec2 neon(float d, float thin) {
    float core = exp(-pow(d / thin, 2.0));
    return vec2(core * 1.0 + exp(-pow(d / 6.0, 2.0)) * 0.5 + exp(-pow(d / 22.0, 2.0)) * 0.16, core * 0.22);
}
float sdSeg(vec2 p, vec2 a, vec2 b) { vec2 pa = p - a, ba = b - a; float h = clamp(dot(pa, ba) / dot(ba, ba), 0.0, 1.0); return length(pa - ba * h); }
mat2 rot(float a) { float c = cos(a), s = sin(a); return mat2(c, s, -s, c); }

// distancia a la órbita i (elipse girada, con imperfecciones) y su ángulo
vec2 orbit(vec2 p, float ang, float seed, float wave) {
    vec2 e = rot(-ang) * p;
    float a = atan(e.y / RY, e.x / RX);
    float k = 1.0 + uWob * (0.020 * sin(3.0 * a + seed) + 0.012 * sin(5.0 * a + 2.3 * seed) + 0.006 * sin(8.0 * a + seed * 0.7));
    vec2 en = e / (vec2(RX, RY) * k);
    float le = length(en);
    float d = (le - 1.0) / max(length(en / (vec2(RX, RY) * k)) / le, 1e-5);
    d += wave * 4.0 * sin(a * 3.0 + seed);                  // ondulada como la línea de Pulsar
    return vec2(abs(d), a);
}
vec2 opos(float ang, float a) { return rot(ang) * vec2(RX * cos(a), RY * sin(a)); }

void main() {
    vec2 fc = vec2(gl_FragCoord.x, uRes.y - gl_FragCoord.y);
    vec2 p = (fc - 0.5 * uRes) / uRes.y * 256.0 / uScale;    // unidades del logo (256)
    vec2 uv = fc / uRes;
    float gu = clamp((p.x + p.y) / 300.0 + 0.5, 0.0, 1.0);  // degradado diagonal

    // el cubo (isométrico): caras y aristas
    float s = 1.15, h = 26.0 * s, w = 22.6 * s;
    vec2 T0 = vec2(0, -h), T1 = vec2(w, -h * 0.5), T2 = vec2(0, 0), T3 = vec2(-w, -h * 0.5);
    vec2 B1 = vec2(w, h * 0.5), B2 = vec2(0, h), B3 = vec2(-w, h * 0.5);
    // hexágono (silueta)
    vec2 hp = abs(p); float hex = max(hp.x / w, (hp.y + hp.x * 0.5 / w * h * 0.0) / h);
    float inHex = 0.0;
    {   // punto dentro del hexágono T0 T1 B1 B2 B3 T3
        vec2 v[6] = vec2[6](T0, T1, B1, B2, B3, T3); float sgn = 1.0;
        for (int i = 0; i < 6; i++) { vec2 a = v[i], b = v[(i + 1) % 6]; if ((b.x - a.x) * (p.y - a.y) - (b.y - a.y) * (p.x - a.x) < 0.0) sgn = 0.0; }
        inHex = sgn;
    }
    float de = 1e9;
    de = min(de, sdSeg(p, T0, T1)); de = min(de, sdSeg(p, T1, B1)); de = min(de, sdSeg(p, B1, B2));
    de = min(de, sdSeg(p, B2, B3)); de = min(de, sdSeg(p, B3, T3)); de = min(de, sdSeg(p, T3, T0));
    float di = min(min(sdSeg(p, T2, T1), sdSeg(p, T2, T3)), sdSeg(p, T2, B2));

    vec3 bg = mix(vec3(0x0C, 0x06, 0x16) / 255.0, vec3(0x14, 0x0A, 0x26) / 255.0, uv.y);
    bg += exp(-dot(p, p) / (2.0 * 95.0 * 95.0)) * mix(vec3(0.05, 0.06, 0.16), vec3(0.12, 0.04, 0.12), uPal) * uHalo;
    vec3 back = vec3(0.0), front = vec3(0.0);

    float angs[3] = float[3](PI * 0.5, -PI / 6.0, PI / 6.0);
    for (int i = 0; i < 3; i++) {
        vec2 oa = orbit(p, angs[i], float(i) * 2.1 + 0.7, i == 1 ? uWave : 0.0);
        vec2 n = neon(oa.x, uThin);
        vec3 c = ramp(gu * 0.85 + float(i) * 0.05) * n.x + n.y;
        if (sin(oa.y) > 0.0) front += c; else back += c * (1.0 - 0.45 * uDepth);
    }
    // electrones (con estela corta)
    vec2 E[2] = vec2[2](vec2(1.0, 3.05), vec2(2.0, 0.9));
    vec3 elec = vec3(0.0);
    for (int k = 0; k < 2; k++) {
        float ang = angs[int(E[k].x)], a0 = E[k].y;
        vec2 ep = opos(ang, a0);
        float dd = length(p - ep);
        elec += vec3(1.0) * exp(-pow(dd / 4.2, 2.0)) * 1.6 + ramp(0.25) * exp(-pow(dd / 13.0, 2.0)) * 0.7 + ramp(0.4) * exp(-dd / 40.0) * 0.18;
        // destello en cruz, muy suave
        vec2 q = p - ep;
        elec += vec3(0.85, 0.92, 1.0) * (exp(-abs(q.y) * 1.6) * exp(-abs(q.x) / 9.0) + exp(-abs(q.x) * 1.6) * exp(-abs(q.y) / 9.0)) * 0.3;
        if (uTrail > 0.0) {
            for (int j = 1; j < 18; j++) {
                float aj = a0 - float(j) * 0.05;
                vec2 tp = opos(ang, aj);
                float fall = 1.0 - float(j) / 18.0;
                elec += ramp(0.2 + 0.03 * float(j)) * exp(-pow(length(p - tp) / (4.0 * fall + 1.0), 2.0)) * fall * 0.35 * uTrail;
            }
        }
    }
    // cubo: relleno oscuro (opcional) + aristas de neón
    vec2 ne = neon(de, uThin), ni = neon(di, uThin * 0.9);
    vec3 cubeL = ramp(0.15 + gu * 0.5) * ne.x * 1.05 + ne.y + (ramp(0.35) * ni.x * 0.8 + ni.y * 0.8);
    vec3 col = bg + back;
    col = mix(col, mix(col, vec3(0.012, 0.008, 0.03), 0.96), inHex * uFill);      // el cubo tapa lo de atrás
    col += inHex * uFill * exp(-de / 9.0) * ramp(0.4) * 0.25;                     // brillo interior del borde
    col += cubeL + front + elec;
    col = 1.0 - exp(-col * 0.95);                                                 // tono suave (sin quemar)
    col = pow(col, vec3(0.95));
    o = vec4(col, 1.0);
}

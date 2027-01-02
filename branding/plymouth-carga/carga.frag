#version 330
// Muestra de la animación de carga (Plymouth) con el logo nuevo: el círculo oscuro cuyo borde de neón ondula
// suavemente, el anillo inclinado con los dos electrones (con estela) que pasan por detrás, un halo que respira
// y estrellas que titilan. uT: fase del bucle (0..1).
uniform vec2 uRes;
uniform float uT;
uniform float uFade;
uniform vec2 uLogical;     // tamaño del cuadro en px reales (en modo sprite)
uniform float uSprite;     // 1 = solo el logo, con transparencia (para Plymouth: el fondo lo pone el script)
out vec4 o;

const float PI = 3.14159265;
const float R = 150.0;                 // radio del círculo en la pantalla de carga (px de 1080p)
const float A = 215.0;                 // el anillo (mismas proporciones que el logo: 430·0,5 y 110·0,5)
float B = 55.0;                        // se abre y se cierra un poco al mecerse
float ROT = -0.34907;                  // -20°, oscila unos grados

float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
vec3 ramp(float u) {
    u = clamp(u, 0.0, 1.0);
    vec3 a = vec3(0x8F, 0xD8, 0xFF) / 255.0, b = vec3(0x4F, 0x8B, 0xFF) / 255.0;
    vec3 c = vec3(0x6A, 0x5C, 0xFF) / 255.0, d = vec3(0xA0, 0x4D, 0xFF) / 255.0;
    if (u < 0.33) return mix(a, b, u / 0.33);
    if (u < 0.66) return mix(b, c, (u - 0.33) / 0.33);
    return mix(c, d, (u - 0.66) / 0.34);
}
vec2 neon(float d, float thin) {
    float core = exp(-pow(d / thin, 2.0));
    return vec2(core * 1.25 + exp(-pow(d / 7.0, 2.0)) * 0.55 + exp(-pow(d / 28.0, 2.0)) * 0.22, core * 0.35);
}
// un punto del anillo (y si está adelante: z < 0)
vec3 ringPt(float a) {
    vec2 q = vec2(A * cos(a), B * sin(a));
    float c = cos(ROT), s = sin(ROT);
    return vec3(q.x * c - q.y * s, q.x * s + q.y * c, -sin(a));
}

void main() {
    vec2 fc = vec2(gl_FragCoord.x, uRes.y - gl_FragCoord.y);
    vec2 uv = fc / uRes;
    float p = 2.0 * PI * uT;
    // flotando: sube y baja, vaivén lateral leve y el anillo se mece (todo vuelve igual al final del bucle)
    vec2 bob = vec2(7.0 * sin(p + 0.8), 14.0 * sin(p));
    vec2 P = (uSprite > 0.5 ? (uv - 0.5) * uLogical : (uv - 0.5) * vec2(1920.0, 1080.0) + vec2(0.0, 30.0)) - bob;
    ROT = -0.34907 + 0.055 * sin(p + 1.3);
    B = 55.0 * (1.0 + 0.16 * sin(p + 2.2));

    // fondo: el degradado de la pantalla de arranque, con estrellas que titilan
    vec3 bgc = mix(vec3(0.020, 0.016, 0.047), vec3(0.040, 0.034, 0.120), uv.y);
    vec3 col = uSprite > 0.5 ? vec3(0.0) : bgc;
    vec2 cell = floor(fc / 34.0);
    float h = hash(cell);
    if (h > 0.93 && uSprite < 0.5) {
        vec2 sp = (cell + vec2(hash(cell + 1.7), hash(cell + 4.3))) * 34.0;
        float d = length(fc - sp);
        float tw = 0.35 + 0.65 * (0.5 + 0.5 * sin(p * floor(1.0 + h * 4.0) + h * 40.0));   // titila en bucle exacto
        col += vec3(0.75, 0.8, 1.0) * exp(-d * d / 1.6) * (h - 0.93) * 9.0 * tw;
    }

    // halo que respira
    float r = length(P);
    float breathe = 0.5 + 0.5 * sin(p);
    if (uSprite < 0.5) col += ramp(0.5) * (exp(-pow(r / 260.0, 2.0)) * (0.05 + 0.04 * breathe));

    // el borde del círculo: las irregularidades ondulan (las fases giran despacio, en bucle)
    float th = atan(P.y, P.x);
    float rr = R * (1.0 + 0.020 * sin(3.0 * th + 1.0 + 0.6 * sin(p))
                        + 0.012 * sin(5.0 * th + 2.3 - p)
                        + 0.007 * sin(8.0 * th + 0.4 + 2.0 * p)
                        + 0.004 * sin(2.0 * th - p));
    float inside = clamp((rr - r) / 2.0, 0.0, 1.0);

    // anillo: atrás, disco, adelante
    float dBack = 1e5, dFront = 1e5, aBack = 0.0, aFront = 0.0;
    vec3 prev = ringPt(0.0);
    for (int i = 1; i <= 120; i++) {
        float a = 2.0 * PI * float(i) / 120.0;
        vec3 cur = ringPt(a);
        vec2 pa = P - prev.xy, ba = cur.xy - prev.xy;
        float hh = clamp(dot(pa, ba) / dot(ba, ba), 0.0, 1.0);
        float d = length(pa - ba * hh);
        if (mix(prev.z, cur.z, hh) > 0.0) { if (d < dBack) { dBack = d; aBack = a; } }
        else { if (d < dFront) { dFront = d; aFront = a; } }
        prev = cur;
    }
    vec2 nb = neon(dBack, 1.4);
    col += (ramp(0.15 + 0.7 * (0.5 + 0.5 * cos(aBack))) * nb.x + nb.y) * 0.75 * (1.0 - inside);
    col = mix(col, vec3(0.004, 0.003, 0.012), inside * 0.95);
    col += inside * exp(-pow((rr - r) / 45.0, 2.0)) * 0.10 * vec3(0.45, 0.45, 1.0);
    vec2 nf = neon(dFront, 1.4);
    col += (ramp(0.15 + 0.7 * (0.5 + 0.5 * cos(aFront))) * nf.x + nf.y) * 0.75;
    vec2 nr = neon(abs(r - rr), 1.5);
    col += (ramp(0.1 + 0.6 * (0.5 + 0.5 * sin(th - 0.9))) * nr.x + nr.y) * (1.05 + 0.15 * breathe);

    // los dos electrones recorren el anillo con una estela corta (una vuelta por bucle)
    for (int k = 0; k < 2; k++) {
        float a0 = p + float(k) * PI + 1.05;
        for (int j = 0; j < 14; j++) {
            float a = a0 - float(j) * 0.045;
            vec3 e = ringPt(a);
            if (e.z > 0.0 && length(e.xy) < rr - 2.0) continue;      // detrás del círculo
            float de = length(P - e.xy);
            float k2 = 1.0 - float(j) / 14.0;
            col += (j == 0 ? vec3(1.0) * exp(-pow(de / 5.0, 2.0)) * 2.0 : vec3(0.0))
                 + ramp(0.25 + 0.05 * float(j)) * exp(-pow(de / (4.0 + 6.0 * k2), 2.0)) * 0.55 * k2 * k2;
        }
    }

    if (uSprite > 0.5) {
        // sobre un fondo oscuro: el disco es opaco y las luces se aproximan con alfa = su brillo
        float a = clamp(max(inside * 0.95, max(col.r, max(col.g, col.b))), 0.0, 1.0);
        o = vec4(clamp(col / max(a, 1e-3), 0.0, 1.0), a);
        return;
    }
    col += (hash(fc) - 0.5) * (1.2 / 255.0);
    o = vec4(clamp(col * uFade, 0.0, 1.0), 1.0);
}

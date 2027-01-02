#version 440
// Regalo 3D de Novedades: caja roja de papel, cinta y moño verde satinado, tapa que sale volando,
// luz dorada que escapa de adentro y sombra suave en el suelo. Trazado de rayos sobre distancias (SDF).
// Todo el movimiento lo calcula WhatsNew.qml y llega en los uniformes.
// Compilar:  /usr/lib/qt6/bin/qsb --qt6 -O -o gift.frag.qsb gift.frag
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float aspect;     // ancho / alto del área
    float yaw;        // giro de la cámara alrededor de la caja (rad)
    float posY;       // altura de la caja (cae, rebota, se hunde)
    float sqX;        // aplastado/estirado
    float sqY;
    float tilt;       // ladeo sobre un borde (rad, el signo elige el borde)
    float lidY;       // tapa: subida
    float lidX;       // tapa: corrimiento
    float lidRX;      // tapa: vueltas
    float lidRZ;
    float glow;       // luz de adentro (0..1)
    float rays;       // haz de luz hacia arriba (0..1)
    float boxA;       // opacidad de la caja (se desvanece al final)
};

const float W = 0.5;      // media anchura de la caja
const float H = 0.78;     // alto de la caja
const float RW = 0.06;    // media anchura de la cinta
const vec3 LID0 = vec3(0.0, H - 0.035, 0.0);

mat2 rot(float a) { float c = cos(a), s = sin(a); return mat2(c, -s, s, c); }
float sdRBox(vec3 p, vec3 b, float r) { vec3 q = abs(p) - b + r; return length(max(q, 0.0)) + min(max(q.x, max(q.y, q.z)), 0.0) - r; }
float sdBox2(vec2 p, vec2 b) { vec2 q = abs(p) - b; return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0); }
float hash(vec3 p) { p = fract(p * 0.3183099 + 0.1); p *= 17.0; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
float noise(vec3 x) {
    vec3 i = floor(x), f = fract(x); f = f * f * (3.0 - 2.0 * f);
    return mix(mix(mix(hash(i), hash(i + vec3(1,0,0)), f.x), mix(hash(i + vec3(0,1,0)), hash(i + vec3(1,1,0)), f.x), f.y),
               mix(mix(hash(i + vec3(0,0,1)), hash(i + vec3(1,0,1)), f.x), mix(hash(i + vec3(0,1,1)), hash(i + vec3(1,1,1)), f.x), f.y), f.z);
}

// del mundo al espacio de la caja (posición, ladeo, aplastado)
vec3 toBox(vec3 p) {
    p.y -= posY;
    vec3 piv = vec3(sign(tilt + 1e-6) * W, 0.0, 0.0);
    p -= piv; p.xy = rot(tilt) * p.xy; p += piv;
    p.x /= sqX; p.z /= sqX; p.y /= sqY;
    return p;
}
// del espacio de la caja al de la tapa
vec3 toLid(vec3 p) {
    p -= LID0 + vec3(lidX, lidY, 0.0);
    p.yz = rot(lidRX) * p.yz;
    p.xy = rot(lidRZ) * p.xy;
    return p;
}

// lazo del moño: un anillo plano de cinta, inclinado hacia afuera
float loopD(vec3 p, float side, float ang, float R, float w) {
    p.x -= side * R * 1.05;
    p.y -= R * 0.78;
    p.xy = rot(side * ang) * p.xy;
    p.y *= 1.45;                                       // lazo aplastado, como cinta que cae por su peso
    vec2 q = vec2(length(p.xy) - R, p.z);
    return sdBox2(q, vec2(0.007, w)) * 0.66;
}

// mat: 1 papel rojo, 2 cinta, 3 interior, 4 moño
vec2 mapBox(vec3 p) {
    float o = sdRBox(p - vec3(0.0, H * 0.5, 0.0), vec3(W, H * 0.5, W), 0.02);
    float i = sdRBox(p - vec3(0.0, H * 0.5 + 0.035, 0.0), vec3(W - 0.022, H * 0.5, W - 0.022), 0.01);
    float d = max(o, -i);
    float m = 1.0;
    if (-i > o) m = 3.0;                              // pared de adentro
    else if (min(abs(p.x), abs(p.z)) < RW) { m = 2.0; d -= 0.005; }
    return vec2(d, m);
}
vec2 mapLid(vec3 q) {
    float o = sdRBox(q, vec3(W + 0.035, 0.085, W + 0.035), 0.025);
    float i = sdRBox(q - vec3(0.0, -0.03, 0.0), vec3(W + 0.014, 0.085, W + 0.014), 0.01);
    float d = max(o, -i);
    float m = (-i > o) ? 3.0 : 1.0;
    if (m < 2.0 && min(abs(q.x), abs(q.z)) < RW) { m = 2.0; d -= 0.005; }
    // moño sobre la tapa
    vec3 b = q - vec3(0.0, 0.085, 0.0);
    float knot = length((b - vec3(0.0, 0.04, 0.0)) / vec3(0.07, 0.055, 0.075)) - 1.0;
    knot *= 0.055;
    float bow = knot;
    if (length(b - vec3(0.0, 0.12, 0.0)) < 0.5) {
        bow = min(bow, loopD(b, 1.0, 0.42, 0.17, RW * 0.95));
        bow = min(bow, loopD(b, -1.0, 0.42, 0.17, RW * 0.95));
        vec3 bz = vec3(b.z, b.y + 0.025, -b.x);         // el otro par, cruzado, más chico
        bz.xz = rot(0.35) * bz.xz;
        bow = min(bow, loopD(bz, 1.0, 0.75, 0.12, RW * 0.85));
        bow = min(bow, loopD(bz, -1.0, 0.75, 0.12, RW * 0.85));
    }
    // colitas que caen sobre la tapa
    vec3 t1 = b; t1.xz = rot(0.55) * t1.xz;
    vec3 t2 = b; t2.xz = rot(-0.55) * t2.xz;
    float tails = min(sdRBox(t1 - vec3(0.2, 0.012, 0.0), vec3(0.19, 0.006, RW * 0.9), 0.005),
                      sdRBox(t2 - vec3(-0.2, 0.012, 0.0), vec3(0.19, 0.006, RW * 0.9), 0.005));
    bow = min(bow, tails);
    if (bow < d) { d = bow; m = 4.0; }
    return vec2(d, m);
}
vec2 mapAll(vec3 p) {
    vec3 bp = toBox(p);
    float k = min(sqX, sqY);
    vec2 a = mapBox(bp); a.x *= k;
    vec2 b = mapLid(toLid(bp)); b.x *= k;
    return a.x < b.x ? a : b;
}
float mapD(vec3 p) { return mapAll(p).x; }

vec3 normalAt(vec3 p) {
    const vec2 e = vec2(1.0, -1.0) * 0.0015;
    return normalize(e.xyy * mapD(p + e.xyy) + e.yyx * mapD(p + e.yyx) + e.yxy * mapD(p + e.yxy) + e.xxx * mapD(p + e.xxx));
}
float softShadow(vec3 ro, vec3 rd) {
    float res = 1.0, t = 0.02;
    for (int i = 0; i < 28; i++) {
        float h = mapD(ro + rd * t);
        res = min(res, 10.0 * h / t);
        t += clamp(h, 0.02, 0.25);
        if (res < 0.002 || t > 4.0) break;
    }
    return clamp(res, 0.0, 1.0);
}
float ao(vec3 p, vec3 n) {
    float o = 0.0, s = 1.0;
    for (int i = 1; i <= 5; i++) { float h = 0.025 * float(i); o += (h - mapD(p + n * h)) * s; s *= 0.7; }
    return clamp(1.0 - 2.2 * o, 0.0, 1.0);
}
float ggx(vec3 n, vec3 h, float r) { float a = r * r, d = max(dot(n, h), 0.0); d = d * d * (a * a - 1.0) + 1.0; return a * a / (3.14159 * d * d); }

// centro de la boca de la caja en el mundo (para la luz de adentro)
vec3 mouthWorld() { return vec3(0.0, posY + H * sqY * 0.92, 0.0); }

vec3 shade(vec3 p, vec3 n, vec3 v, float m) {
    vec3 bp = toBox(p);
    vec3 alb; float rough; float sheen = 0.0;
    if (m < 1.5) {
        float g = noise(bp * 90.0) * 0.6 + noise(bp * 23.0) * 0.4;
        alb = vec3(0.6, 0.018, 0.026) * (0.9 + 0.2 * g);
        rough = 0.42;
    } else if (m < 2.5 || m > 3.5) {
        alb = vec3(0.025, 0.30, 0.11);
        rough = 0.24; sheen = 0.55;
    } else {
        alb = vec3(0.30, 0.02, 0.025);
        rough = 0.8;
    }
    float occ = ao(p, n);
    vec3 col = vec3(0.0);
    // luz principal cálida, con sombra
    vec3 L1 = normalize(vec3(-0.55, 0.85, 0.65));
    float d1 = max(dot(n, L1), 0.0);
    float sh = d1 > 0.0 ? softShadow(p + n * 0.004, L1) : 0.0;
    vec3 h1 = normalize(L1 + v);
    float fr = 0.04 + 0.96 * pow(1.0 - max(dot(h1, v), 0.0), 5.0);
    col += vec3(1.0, 0.94, 0.86) * 2.6 * sh * (alb * d1 + fr * ggx(n, h1, rough) * d1 * 0.9);
    // relleno frío
    vec3 L2 = normalize(vec3(0.8, 0.25, 0.45));
    col += vec3(0.75, 0.7, 0.8) * 0.4 * alb * max(dot(n, L2), 0.0);
    // contorno desde atrás
    vec3 L3 = normalize(vec3(0.3, 0.5, -1.0));
    float rim = pow(1.0 - max(dot(n, v), 0.0), 3.0) * max(dot(n, L3) + 0.3, 0.0);
    col += mix(vec3(1.0, 0.45, 0.4), vec3(0.85, 1.0, 0.9), sheen) * rim * (0.45 + 1.1 * sheen);
    // satinado
    col += alb * sheen * pow(1.0 - max(dot(n, v), 0.0), 2.0) * 1.6;
    // cielo y suelo
    col += alb * mix(vec3(0.04, 0.03, 0.03), vec3(0.22, 0.2, 0.2), n.y * 0.5 + 0.5) * occ;
    // luz dorada de adentro
    if (glow > 0.001) {
        vec3 lp = mouthWorld() - vec3(0.0, 0.25, 0.0);
        vec3 ld = lp - p; float dist = length(ld); ld /= dist;
        float inside = (m > 2.5 && m < 3.5) ? 1.0 : 0.06;
        col += vec3(1.0, 0.72, 0.32) * glow * inside * (alb * 3.0 + 0.15) * max(dot(n, ld), 0.0) / (0.4 + dist * dist * 3.0);
    }
    return col * mix(0.55, 1.0, occ);
}

void main() {
    vec2 uv = (qt_TexCoord0 - 0.5) * vec2(aspect, -1.0) * 2.0;
    // cámara: un poco desde arriba, girando alrededor
    vec3 ta = vec3(0.0, 0.55, 0.0);
    vec3 ro = ta + vec3(sin(yaw), 0.0, cos(yaw)) * 6.2 * cos(0.33) + vec3(0.0, 6.2 * sin(0.33), 0.0);
    vec3 ww = normalize(ta - ro), uu = normalize(cross(ww, vec3(0, 1, 0))), vv = cross(uu, ww);
    vec3 rd = normalize(uv.x * uu + uv.y * vv + 2.9 * ww);

    vec3 col = vec3(0.0);
    float alpha = 0.0;

    // esferas que envuelven la caja y la tapa: si el rayo no las toca, no hay nada que trazar
    vec3 cB = vec3(0.0, posY + 0.45, 0.0);
    float bB = dot(ro - cB, rd), cBq = dot(ro - cB, ro - cB) - 1.25 * 1.25 * max(sqX, sqY) * max(sqX, sqY);
    vec3 cL = vec3(lidX, posY + LID0.y * sqY + lidY * sqY, 0.0);
    float bL = dot(ro - cL, rd), cLq = dot(ro - cL, ro - cL) - 0.95 * 0.95;
    bool hitB = bB * bB - cBq > 0.0, hitL = bL * bL - cLq > 0.0;

    float t = 1e9; float mat = 0.0;
    if ((hitB || hitL) && boxA > 0.001) {
        float t0 = 1e9;
        if (hitB) t0 = min(t0, -bB - sqrt(bB * bB - cBq));
        if (hitL) t0 = min(t0, -bL - sqrt(bL * bL - cLq));
        float tt = max(t0, 0.5);
        for (int i = 0; i < 110; i++) {
            vec2 h = mapAll(ro + rd * tt);
            if (h.x < 0.0008 * tt) { t = tt; mat = h.y; break; }
            tt += h.x;
            if (tt > 12.0) break;
        }
    }

    // suelo invisible (y = 0): sombra suave y charco de luz
    float tf = -ro.y / rd.y;
    vec3 fp = ro + rd * tf;
    if (rd.y < 0.0 && tf < t && boxA > 0.001 && length(fp.xz) < 2.6) {
        vec3 L1 = normalize(vec3(-0.55, 0.85, 0.65));
        float s = softShadow(fp + vec3(0.0, 0.002, 0.0), L1);
        float r = length(fp.xz);
        float contact = exp(-max(r - 0.45, 0.0) * 5.0) * exp(-max(posY, 0.0) * 2.5);
        float a = clamp((1.0 - s) * 0.55 + contact * 0.35, 0.0, 0.8) * exp(-r * 0.35) * boxA;
        alpha = a;
        // la luz de adentro ilumina el suelo (se suma, sin tapar)
        col += vec3(1.0, 0.7, 0.3) * rays * 0.35 * exp(-r * r * 1.4) * boxA;
    }
    if (t < 1e8) {
        vec3 p = ro + rd * t;
        vec3 n = normalAt(p);
        vec3 c = shade(p, n, -rd, mat);
        col = c * boxA + col * (1.0 - boxA);
        alpha = boxA + alpha * (1.0 - boxA);
    }

    // rendija: si la tapa está apenas levantada, se escapa una línea de luz alrededor del borde
    float gap = clamp(lidY * 12.0, 0.0, 1.0) * (1.0 - smoothstep(0.15, 0.4, lidY));
    if (glow > 0.001 && gap > 0.001) {
        float yr = posY + (H - 0.02) * sqY;
        float tp = (yr - ro.y) / rd.y;
        if (tp > 0.0) {
            vec3 q = ro + rd * tp;
            float e = abs(max(abs(q.x), abs(q.z)) / sqX - (W + 0.04));
            float leak = exp(-e * e / 0.0012) * (tp < t + 0.05 ? 1.0 : 0.25);
            col += vec3(1.0, 0.8, 0.45) * leak * glow * gap * 1.6;
        }
    }

    // haz de luz que sale de la caja: brillo junto al eje vertical, sobre la boca
    if (rays > 0.001) {
        vec3 m0 = mouthWorld();
        // punto del rayo más cercano al eje (x = 0, z = 0)
        vec2 o2 = ro.xz, d2 = rd.xz;
        float k = -dot(o2, d2) / max(dot(d2, d2), 1e-5);
        vec3 q = ro + rd * k;
        float dAx = length(q.xz);
        float above = q.y - m0.y;
        float width = 0.2 + max(above, 0.0) * 0.16;
        float beam = exp(-dAx * dAx / (width * width)) * smoothstep(-0.05, 0.3, above) * exp(-max(above, 0.0) * 0.45);
        if (t < 1e8 && k > t) beam *= 0.15;            // detrás de la caja casi no se ve
        float core = exp(-dot(q - m0, q - m0) * 14.0);
        col += (vec3(1.0, 0.78, 0.42) * beam * 0.5 + vec3(1.0, 0.9, 0.7) * core * 0.7) * rays;
    }

    // tono de cine y gama
    col = col * (2.51 * col + 0.03) / (col * (2.43 * col + 0.59) + 0.14);
    col = pow(max(col, 0.0), vec3(1.0 / 2.2));
    fragColor = vec4(col, alpha) * qt_Opacity;
}

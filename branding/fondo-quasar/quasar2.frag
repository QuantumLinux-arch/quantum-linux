#version 300 es
// Bocetos 2 del fondo «Quásar»: realista. Se sigue cada rayo de luz alrededor del agujero negro (la gravedad lo curva),
// así el disco de gas aparece por encima y por debajo del agujero y se forma el anillo de fotones (el «borde» de Pulsar,
// ahora de verdad). Gas con turbulencia que gira, brillo Doppler, chorros de plasma y estrellas lejanas deformadas.
// uPal: 0 oro, 1 brasa, 2 esmeralda, 3 plata.  uT: fase del bucle (0..1).
precision highp float;
uniform vec2 uRes;
uniform float uT;
uniform int uPal;
out vec4 o;
const float PI = 3.14159265;

float h1(vec3 p) { p = fract(p * 0.3183099 + 0.1); p *= 17.0; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
float noise(vec3 x) {
    vec3 i = floor(x), f = fract(x); f = f * f * (3.0 - 2.0 * f);
    return mix(mix(mix(h1(i), h1(i + vec3(1, 0, 0)), f.x), mix(h1(i + vec3(0, 1, 0)), h1(i + vec3(1, 1, 0)), f.x), f.y),
               mix(mix(h1(i + vec3(0, 0, 1)), h1(i + vec3(1, 0, 1)), f.x), mix(h1(i + vec3(0, 1, 1)), h1(i + vec3(1, 1, 1)), f.x), f.y), f.z);
}
float fbm(vec3 p) { float a = 0.5, s = 0.0; for (int i = 0; i < 5; i++) { s += a * noise(p); p = p * 2.03 + 1.7; a *= 0.5; } return s; }

// color del gas según la temperatura (0 = frío, 1 = muy caliente)
vec3 pal(float T) {
    T = clamp(T, 0.0, 1.3);
    vec3 c0, c1, c2, c3;
    if (uPal == 0) { c0 = vec3(0.25, 0.04, 0.01); c1 = vec3(0.95, 0.35, 0.05); c2 = vec3(1.0, 0.72, 0.28); c3 = vec3(1.0, 0.95, 0.82); }
    else if (uPal == 1) { c0 = vec3(0.22, 0.01, 0.03); c1 = vec3(0.85, 0.06, 0.08); c2 = vec3(1.0, 0.38, 0.18); c3 = vec3(1.0, 0.86, 0.72); }
    else if (uPal == 2) { c0 = vec3(0.01, 0.12, 0.08); c1 = vec3(0.05, 0.62, 0.40); c2 = vec3(0.45, 0.95, 0.72); c3 = vec3(0.90, 1.0, 0.95); }
    else { c0 = vec3(0.08, 0.08, 0.10); c1 = vec3(0.45, 0.45, 0.50); c2 = vec3(0.82, 0.82, 0.86); c3 = vec3(1.0, 0.99, 0.97); }
    if (T < 0.35) return mix(c0, c1, T / 0.35);
    if (T < 0.7) return mix(c1, c2, (T - 0.35) / 0.35);
    return mix(c2, c3, min((T - 0.7) / 0.5, 1.0));
}
mat3 rotX(float a) { float c = cos(a), s = sin(a); return mat3(1, 0, 0, 0, c, s, 0, -s, c); }
mat3 rotZ(float a) { float c = cos(a), s = sin(a); return mat3(c, s, 0, -s, c, 0, 0, 0, 1); }

vec3 fondo(vec3 d) {
    vec3 c = vec3(0.0);
    // estrellas
    vec2 su = vec2(atan(d.z, d.x) / PI, asin(clamp(d.y, -1.0, 1.0)) / (0.5 * PI));
    vec2 g = su * vec2(900.0, 450.0), ig = floor(g);
    float h = h1(vec3(ig, 7.0));
    if (h > 0.992) { vec2 fq = fract(g) - 0.5 - (vec2(h1(vec3(ig, 1.0)), h1(vec3(ig, 2.0))) - 0.5) * 0.5; float s = exp(-dot(fq, fq) * 30.0); c += s * (h - 0.992) / 0.008 * mix(vec3(1.0, 0.9, 0.8), vec3(0.85, 0.9, 1.0), h1(vec3(ig, 3.0))) * 1.8; }
    // nebulosa muy tenue del mismo tono
    float n = fbm(d * 2.2 + 4.0);
    c += pal(0.3) * pow(n, 3.0) * 0.10;
    return c;
}

void main() {
    vec2 fc = gl_FragCoord.xy;
    vec2 sp = (fc - 0.5 * uRes) / uRes.y;
    float p = 2.0 * PI * uT;

    // cámara: un poco por encima del disco y girada en diagonal (como la línea de Pulsar)
    vec3 cam = vec3(0.0, 0.0, -36.0);
    mat3 R = rotZ(-0.22) * rotX(0.13);
    vec3 pos = R * cam;
    vec3 v = R * normalize(vec3(sp * 0.62, 1.0));
    vec3 v0 = v;
    vec3 Lh = cross(pos, v); float h2 = dot(Lh, Lh);

    const float RIN = 2.6, ROUT = 12.5;
    vec3 acc = vec3(0.0); float aA = 0.0;
    bool hit = false;
    for (int i = 0; i < 420; i++) {
        float r2 = dot(pos, pos), r = sqrt(r2);
        if (r < 1.0) { hit = true; break; }
        if (r > 45.0 && dot(pos, v) > 0.0) break;
        float dt = clamp(0.06 * r, 0.03, 0.5);
        vec3 prev = pos;
        v += -1.5 * h2 * pos / pow(r2, 2.5) * dt;
        pos += v * dt;
        // chorros: plasma tenue a lo largo del eje, con nudos que salen
        float ax = length(pos.xz), ay = abs(pos.y);
        if (ay > 1.4 && ay < 40.0) {
            float w = 0.10 + ay * 0.022;
            float knot = 0.5 + 1.5 * pow(0.5 + 0.5 * sin(ay * 0.7 - p * 3.0), 8.0);
            float dens = exp(-ax * ax / (w * w)) * exp(-ay / 16.0) * knot * smoothstep(1.4, 3.5, ay);
            float halo = exp(-ax * ax / (w * w * 9.0)) * exp(-ay / 12.0) * smoothstep(1.4, 3.5, ay) * 0.12;
            acc += (1.0 - aA) * (pal(1.2) * dens * 0.55 + pal(0.6) * halo) * dt;
        }
        // cruce del plano del disco
        if (prev.y * pos.y < 0.0) {
            vec3 hp = mix(prev, pos, prev.y / (prev.y - pos.y));
            float rr = length(hp.xz);
            if (rr > RIN && rr < ROUT) {
                float phi = atan(hp.z, hp.x);
                float om = 2.2 / pow(rr, 1.5);                       // gira más rápido adentro
                float ph = phi + om * p * 1.0;
                vec3 nq = vec3(cos(ph) * 2.2, sin(ph) * 2.2, rr * 2.6);
                float gas = fbm(nq) * 0.75 + fbm(nq * 2.7 + 9.0) * 0.35;
                gas = smoothstep(0.25, 0.95, gas);
                float T = pow(RIN / rr, 0.8);
                vec3 tang = normalize(vec3(-hp.z, 0.0, hp.x));
                float beta = sqrt(0.5 / rr);
                float dop = pow(clamp(1.0 + 1.8 * beta * dot(tang, -normalize(v)), 0.2, 3.0), 3.0);
                float edge = smoothstep(RIN, RIN + 0.6, rr) * (1.0 - smoothstep(ROUT * 0.55, ROUT, rr));
                float a = edge * (0.35 + 0.65 * gas);
                vec3 c = pal(T * (0.75 + 0.35 * gas) * mix(0.85, 1.15, clamp(dop / 3.0, 0.0, 1.0))) * (0.6 + 2.6 * T) * (0.35 + gas) * dop;
                acc += (1.0 - aA) * c * a * 1.4;
                aA += (1.0 - aA) * a * 0.92;
                if (aA > 0.985) break;
            }
        }
    }
    vec3 bg = hit ? vec3(0.0) : fondo(normalize(mix(v0, normalize(v), 0.3)));   // lente suavizada en las estrellas: si no, se estiran como rayas
    vec3 col = acc + (1.0 - aA) * bg;
    // resplandor suave alrededor (como la luz que rebota en el polvo)
    float rc = length(sp);
    col += pal(0.55) * exp(-rc * rc * 18.0) * 0.05;
    col = 1.0 - exp(-col * 1.15);                                   // exposición
    col = pow(col, vec3(0.92));
    vec2 uv = fc / uRes;
    col *= 1.0 - 0.35 * (pow((uv.x - 0.5) * 1.1, 2.0) + pow((uv.y - 0.5) * 1.3, 2.0));
    col += (h1(vec3(fc, uT * 100.0)) - 0.5) * (1.5 / 255.0);
    o = vec4(clamp(col, 0.0, 1.0), 1.0);
}

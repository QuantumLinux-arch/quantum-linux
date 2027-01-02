#!/usr/bin/env python3
"""Sonidos suaves de Nimbus y un soplido nuevo (el anterior asustaba): síntesis propia, misma escala (La mayor
pentatónica) y la misma reverberación ligera que el resto de Quantum. Todos son bajitos y cortos.

  whoosh          abrir paneles / el menú de apagado: un aire suave con una nota de cristal
  nimbus-drop     gota de agua (el clic con onda)
  nimbus-fill     mantener presionado: un tono que sube suave mientras se llena
  nimbus-pop      la gota revienta en el panel: burbuja
  nimbus-absorb   se cierra y se absorbe: un «blup» que baja
  nimbus-tab      cambiar de pestaña: un toque de vidrio
  nimbus-ws       cambiar de escritorio: un deslizamiento con nota

Uso: make-nimbus.py CARPETA_SALIDA
"""
import os, subprocess, sys
import numpy as np

SR = 48000
OUT = sys.argv[1] if len(sys.argv) > 1 else "out"
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(23)
A = [57, 59, 61, 64, 66, 69, 71, 73, 76, 78, 81, 83, 85, 88]          # La mayor pentatónica (MIDI)


def note(n): return 440.0 * 2 ** ((n - 69) / 12)
def t_(d): return np.arange(int(SR * d)) / SR


def glide(f0, f1, dur, decay, curve=3.0):
    """tono que se desliza de f0 a f1 (rápido al principio): la base de las gotas"""
    t = t_(dur)
    f = f1 + (f0 - f1) * np.exp(-t * curve * 10)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return (np.sin(ph) + 0.12 * np.sin(2 * ph)) * np.minimum(1, t / 0.002) * np.exp(-t * decay)


def bell(freq, dur, decay=5.0, bright=0.6):
    t = t_(dur)
    s = np.zeros_like(t)
    for r, a, dk in ((1, 1, 1), (2, 0.4 * bright, 1.8), (2.76, 0.18 * bright, 2.6), (4.07, 0.08 * bright, 3.5)):
        s += a * np.sin(2 * np.pi * freq * r * t + rng.uniform(0, 6.28)) * np.exp(-t * decay * dk)
    return s * np.minimum(1, t / 0.004)


def air(dur, f0, f1, peak_at=0.35):
    """aire filtrado que barre de f0 a f1, con subida y bajada suaves (sin golpe)"""
    n = int(SR * dur); x = rng.normal(0, 1, n)
    out = np.zeros(n); seg = 24
    freqs = np.fft.rfftfreq(n, 1 / SR); spec = np.fft.rfft(x)
    for k in range(seg):
        a, b = k * n // seg, (k + 1) * n // seg
        fc = f0 + (f1 - f0) * (k + 0.5) / seg
        y = np.fft.irfft(spec * np.exp(-((freqs - fc) / (fc * 0.5)) ** 2), n)
        out[a:b] = y[a:b]
    t = np.linspace(0, 1, n)
    env = np.where(t < peak_at, (t / peak_at) ** 1.6, ((1 - t) / (1 - peak_at)) ** 2.2)
    return out / (np.abs(out).max() + 1e-9) * env


def place(buf, sig, at, gain=1.0):
    i = int(at * SR); j = min(len(buf), i + len(sig)); buf[i:j] += sig[: j - i] * gain


def reverb(x, size=0.9, mix=0.2):
    n = int(SR * size); t = np.arange(n) / SR
    ir_l = rng.normal(0, 1, n) * np.exp(-t * 6 / size); ir_r = rng.normal(0, 1, n) * np.exp(-t * 6 / size)
    def conv(a, b):
        m = len(a) + len(b); return np.fft.irfft(np.fft.rfft(a, m) * np.fft.rfft(b, m), m)[: len(a) + n]
    xx = np.concatenate([x, np.zeros(n)])
    wl, wr = conv(x, ir_l), conv(x, ir_r)
    wl /= np.abs(wl).max() + 1e-9; wr /= np.abs(wr).max() + 1e-9
    return np.stack([xx + mix * wl * np.abs(xx).max(), xx + mix * wr * np.abs(xx).max()], 1)


def save(name, x, peak, rev=0.9, mix=0.2):
    st = reverb(x, rev, mix)
    st = st / (np.abs(st).max() + 1e-9) * peak
    fade = int(SR * 0.03); st[-fade:] *= np.linspace(1, 0, fade)[:, None]     # sin chasquido al final
    raw = (np.clip(st, -1, 1) * 32767).astype("<i2").tobytes()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "s16le", "-ar", str(SR), "-ac", "2", "-i", "-", "-c:a", "libvorbis",
                    "-q:a", "6", f"{OUT}/{name}.oga"], input=raw, check=True)
    print(name)


# el soplido nuevo: un aire suave y redondo (sin el golpe de antes) con una nota de cristal muy bajita
b = np.zeros(int(SR * 0.75))
place(b, air(0.62, 260, 1100, 0.4), 0.0, 0.55)
place(b, bell(note(76), 0.6, 6, 0.4), 0.12, 0.22)
save("whoosh", b, 0.32, 0.8, 0.18)

# gota de agua: sube rápido de tono, como una gota en un vaso
b = np.zeros(int(SR * 0.32)); place(b, glide(note(81) * 0.62, note(81), 0.3, 26, 4.5), 0); place(b, glide(note(88) * 0.7, note(88), 0.2, 40, 6), 0.012, 0.25)
save("nimbus-drop", b, 0.34, 0.6, 0.22)

# llenar: un tono que sube durante 0,65 s, con un aire muy leve
b = np.zeros(int(SR * 0.8)); t = t_(0.7)
f = note(64) * 2 ** (t / 0.7 * 7 / 12)                   # sube una quinta
tone = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.minimum(1, t / 0.08) * (0.4 + 0.6 * t / 0.7) * np.exp(-np.maximum(0, t - 0.6) * 30)
place(b, tone, 0, 0.7); place(b, air(0.7, 400, 1400, 0.85), 0, 0.12)
save("nimbus-fill", b, 0.15, 0.7, 0.18)

# revienta: burbuja doble y un brillo
b = np.zeros(int(SR * 0.6))
place(b, glide(note(69) * 0.55, note(69) * 1.05, 0.22, 18, 5), 0)
place(b, glide(note(76) * 0.6, note(76), 0.2, 22, 6), 0.05, 0.7)
place(b, bell(note(85), 0.5, 7, 0.3), 0.07, 0.35)
save("nimbus-pop", b, 0.36, 0.8, 0.22)

# se absorbe: un «blup» que baja, redondo
b = np.zeros(int(SR * 0.4)); place(b, glide(note(76), note(64), 0.35, 14, 1.6), 0)
save("nimbus-absorb", b, 0.3, 0.6, 0.18)

# pestaña: un toque de vidrio corto y agudo, muy bajito
b = np.zeros(int(SR * 0.25)); place(b, bell(note(88), 0.22, 18, 0.5), 0)
save("nimbus-tab", b, 0.2, 0.5, 0.15)

# escritorio: un deslizamiento (aire) con dos notas
b = np.zeros(int(SR * 0.55)); place(b, air(0.4, 700, 1800, 0.3), 0, 0.35)
place(b, bell(note(73), 0.4, 9, 0.4), 0.05, 0.5); place(b, bell(note(78), 0.4, 9, 0.4), 0.13, 0.5)
save("nimbus-ws", b, 0.26, 0.7, 0.2)

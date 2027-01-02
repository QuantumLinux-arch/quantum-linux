// Quantum Web 3.0 — piezas animadas compartidas por los bocetos (estilo Shade).
// Código propio. Algunas ideas (texto que aparece desenfocado, foco de luz en tarjetas, botón magnético, chispas al
// hacer clic) están inspiradas en React Bits, pero están rehechas desde cero: su licencia (MIT + Commons Clause) no
// deja copiar ni portar su código.
const Q = (() => {
  const Q = {};
  Q.clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
  Q.lerp = (a, b, t) => a + (b - a) * t;
  Q.map = (v, a, b) => Q.clamp((v - a) / (b - a));
  Q.ease = {
    out: t => 1 - Math.pow(1 - t, 3),
    out5: t => 1 - Math.pow(1 - t, 5),
    inOut: t => t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2,
    in: t => t * t * t,
  };
  Q.reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;

  // Texto partido en palabras o letras (data-split="words|chars"), para que entren una tras otra.
  Q.split = (root = document) => root.querySelectorAll('[data-split]').forEach(el => {
    if (el.dataset.hecho) return; el.dataset.hecho = 1;
    const mode = el.dataset.split, nodes = [...el.childNodes];
    el.setAttribute('aria-label', el.textContent.trim());
    el.textContent = '';
    let i = 0;
    const add = (text, parent, cls) => text.split(/(\s+)/).forEach(w => {
      if (!w) return;
      if (/^\s+$/.test(w)) { parent.append(' '); return; }
      const ws = document.createElement('span'); ws.className = 'w' + (cls ? ' ' + cls : ''); ws.setAttribute('aria-hidden', 'true');
      if (mode === 'chars') [...w].forEach(c => { const s = document.createElement('span'); s.className = 'c'; s.textContent = c; s.style.setProperty('--i', i++); ws.append(s); });
      else { ws.textContent = w; ws.style.setProperty('--i', i++); }
      parent.append(ws);
    });
    // se respetan los <span class="..."> de adentro (por ejemplo, la palabra con degradado)
    nodes.forEach(n => n.nodeType === 3 ? add(n.textContent, el) : add(n.textContent, el, n.className));
  });

  // Aparición al entrar en pantalla: agrega .in a [data-rev], [data-split] y [data-in].
  Q.revelar = (root = document) => {
    const io = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); } }), { threshold: .18, rootMargin: '0px 0px -6% 0px' });
    root.querySelectorAll('[data-rev],[data-split],[data-in]').forEach(el => io.observe(el));
  };

  // Escena fija al hacer scroll: la sección es alta y su contenido queda pegado; fn(p) recibe el avance 0..1.
  const escenas = [];
  Q.escena = (el, fn) => escenas.push({ el, fn, last: -1 });
  let sy = -1;
  const tick = () => {
    const y = scrollY, h = innerHeight;
    for (const s of escenas) {
      const r = s.el.getBoundingClientRect();
      if (r.bottom < -h * .2 || r.top > h * 1.2) continue;
      const p = Q.clamp(-r.top / Math.max(1, r.height - h));
      if (p !== s.last || y !== sy) { s.last = p; s.fn(p, r); }
    }
    sy = y;
    requestAnimationFrame(tick);
  };
  requestAnimationFrame(tick);

  // Foco de luz que sigue al mouse (.spot) y tarjetas que se inclinan (data-tilt).
  Q.interaccion = (root = document) => {
    root.addEventListener('pointermove', e => {
      const el = e.target.closest?.('.spot'); if (!el) return;
      const r = el.getBoundingClientRect();
      el.style.setProperty('--mx', (e.clientX - r.left) + 'px'); el.style.setProperty('--my', (e.clientY - r.top) + 'px');
    });
    root.querySelectorAll('[data-tilt]').forEach(el => {
      const k = +el.dataset.tilt || 8;
      el.style.transition = 'transform .8s cubic-bezier(.22,1,.36,1)';
      el.addEventListener('pointermove', e => {
        const r = el.getBoundingClientRect(), x = (e.clientX - r.left) / r.width - .5, y = (e.clientY - r.top) / r.height - .5;
        el.style.transition = 'transform .15s ease-out';
        el.style.transform = `perspective(1200px) rotateX(${(-y * k).toFixed(2)}deg) rotateY(${(x * k).toFixed(2)}deg) translateZ(0)`;
      });
      el.addEventListener('pointerleave', () => { el.style.transition = 'transform .9s cubic-bezier(.22,1,.36,1)'; el.style.transform = ''; });
    });
    // botones magnéticos: se acercan un poco al cursor
    root.querySelectorAll('[data-magnet]').forEach(el => {
      const k = +el.dataset.magnet || .3;
      el.addEventListener('pointermove', e => { const r = el.getBoundingClientRect(); el.style.transform = `translate(${(e.clientX - r.left - r.width / 2) * k}px, ${(e.clientY - r.top - r.height / 2) * k}px)`; });
      el.addEventListener('pointerleave', () => { el.style.transform = ''; });
    });
    // números que cuentan (data-count="4.8" data-dec="1")
    const io = new IntersectionObserver(es => es.forEach(e => {
      if (!e.isIntersecting) return; io.unobserve(e.target);
      const el = e.target, to = +el.dataset.count, dec = +(el.dataset.dec || 0), t0 = performance.now(), dur = 1600;
      const f = now => { const u = Q.ease.out5(Q.clamp((now - t0) / dur)); el.textContent = (to * u).toFixed(dec).replace('.', ','); if (u < 1) requestAnimationFrame(f); };
      requestAnimationFrame(f);
    }), { threshold: .5 });
    root.querySelectorAll('[data-count]').forEach(el => io.observe(el));
    // los videos solo corren a la vista
    const iv = new IntersectionObserver(es => es.forEach(e => { const v = e.target; if (e.isIntersecting) v.play().catch(() => {}); else v.pause(); }), { threshold: .15 });
    root.querySelectorAll('video[data-auto]').forEach(v => { v.muted = true; v.loop = true; v.playsInline = true; iv.observe(v); });
  };

  // Chispas al hacer clic (menta y cian), en una capa que no estorba.
  Q.chispas = () => {
    const c = document.createElement('canvas'); c.style.cssText = 'position:fixed;inset:0;pointer-events:none;z-index:90';
    document.body.append(c); const x = c.getContext('2d'); let P = [], run = false;
    const fit = () => { c.width = innerWidth * devicePixelRatio; c.height = innerHeight * devicePixelRatio; }; fit(); addEventListener('resize', fit);
    addEventListener('pointerdown', e => {
      for (let i = 0; i < 10; i++) { const a = i / 10 * Math.PI * 2 + Math.random() * .3; P.push({ x: e.clientX, y: e.clientY, a, t: 0, col: i % 2 ? '#5CE1B9' : '#4FD8FF' }); }
      if (!run) { run = true; requestAnimationFrame(f); }
    });
    const f = () => {
      const d = devicePixelRatio; x.clearRect(0, 0, c.width, c.height); x.lineCap = 'round';
      P = P.filter(p => (p.t += .045) < 1);
      for (const p of P) { const e = Q.ease.out(p.t), r0 = 8 + e * 34, r1 = r0 - 14 * (1 - p.t); x.strokeStyle = p.col; x.globalAlpha = 1 - p.t; x.lineWidth = 2.2 * d; x.beginPath(); x.moveTo((p.x + Math.cos(p.a) * r1) * d, (p.y + Math.sin(p.a) * r1) * d); x.lineTo((p.x + Math.cos(p.a) * r0) * d, (p.y + Math.sin(p.a) * r0) * d); x.stroke(); }
      if (P.length) requestAnimationFrame(f); else { run = false; x.clearRect(0, 0, c.width, c.height); }
    };
  };

  // Agujero negro «Quásar» en vivo (el mismo shader del fondo de la 3.0). Se dibuja a baja resolución, baja la calidad
  // sola si el PC no da abasto y se detiene fuera de pantalla. Sin WebGL2 muestra la imagen fija.
  Q.Agujero = class {
    constructor(canvas, o = {}) {
      this.c = canvas;
      this.p = Object.assign({ dist: 34, elev: .30, roll: -.38, yaw: 0, fov: .95, expo: 1.15, jet: .55, lx: 0, ly: 0 }, o);
      this.escala = o.escala || .5; this.vel = o.vel || 1 / 26; this.t = o.t0 || .15; this.visible = true; this.on = true;
      const gl = this.gl = canvas.getContext('webgl2', { antialias: false, alpha: false, powerPreference: 'high-performance', preserveDrawingBuffer: !!o.guardar });
      if (!gl || !window.QFRAG || Q.reduce && !o.siempre) { this.falla(); return; }
      const fs = window.QFRAG.replace('uniform float uDist,', 'uniform mat3 uLook;\nuniform float uDist,').replace('vec3 v = R * normalize(vec3(sp * uFov, 1.0));', 'vec3 v = R * uLook * normalize(vec3(sp * uFov, 1.0));');
      const sh = (t, s) => { const x = gl.createShader(t); gl.shaderSource(x, s); gl.compileShader(x); if (!gl.getShaderParameter(x, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(x)); return x; };
      try {
        const pr = this.pr = gl.createProgram();
        gl.attachShader(pr, sh(gl.VERTEX_SHADER, '#version 300 es\nin vec2 p;void main(){gl_Position=vec4(p,0.,1.);}'));
        gl.attachShader(pr, sh(gl.FRAGMENT_SHADER, fs)); gl.linkProgram(pr); gl.useProgram(pr);
      } catch (e) { console.warn(e); this.falla(); return; }
      const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
      const l = gl.getAttribLocation(this.pr, 'p'); gl.enableVertexAttribArray(l); gl.vertexAttribPointer(l, 2, gl.FLOAT, false, 0, 0);
      this.u = {}; ['uRes', 'uT', 'uPal', 'uDist', 'uElev', 'uRoll', 'uYaw', 'uFov', 'uExpo', 'uJet', 'uLook'].forEach(n => this.u[n] = gl.getUniformLocation(this.pr, n));
      new IntersectionObserver(es => { this.visible = es[0].isIntersecting; if (this.visible) this.loop(); }, { threshold: 0 }).observe(canvas);
      addEventListener('resize', () => this.fit()); this.fit();
      this.ft = []; this.last = performance.now(); this.loop();
    }
    falla() { this.c.classList.add('sin-gl'); this.roto = true; }
    fit() { const d = Math.min(devicePixelRatio, 1.5); this.c.width = Math.max(2, Math.round(this.c.clientWidth * d * this.escala)); this.c.height = Math.max(2, Math.round(this.c.clientHeight * d * this.escala)); }
    set(o) { Object.assign(this.p, o); }
    loop() {
      if (this.roto || this.corriendo || !this.visible) return; this.corriendo = true;
      const f = now => {
        if (!this.visible) { this.corriendo = false; return; }
        const dt = Math.min(.1, (now - this.last) / 1000); this.last = now;
        if (this.on) this.t = (this.t + dt * this.vel) % 1; else { requestAnimationFrame(f); return; }   // tapado: no se dibuja
        // calidad automática: si un cuadro tarda mucho, se dibuja con menos píxeles
        this.ft.push(dt); if (this.ft.length > 40) { const m = this.ft.reduce((a, b) => a + b) / this.ft.length; this.ft = []; if (m > .045 && this.escala > .22) { this.escala *= .8; this.fit(); } else if (m < .02 && this.escala < (this.max || .6)) { this.escala = Math.min(this.max || .6, this.escala * 1.1); this.fit(); } }
        this.draw(); requestAnimationFrame(f);
      };
      requestAnimationFrame(f);
    }
    draw() {
      const gl = this.gl, u = this.u, p = this.p, W = this.c.width, H = this.c.height;
      gl.viewport(0, 0, W, H); gl.uniform2f(u.uRes, W, H); gl.uniform1f(u.uT, this.t); gl.uniform1i(u.uPal, p.pal ?? 1);
      gl.uniform1f(u.uDist, p.dist); gl.uniform1f(u.uElev, p.elev); gl.uniform1f(u.uRoll, p.roll); gl.uniform1f(u.uYaw, p.yaw); gl.uniform1f(u.uFov, p.fov); gl.uniform1f(u.uExpo, p.expo); gl.uniform1f(u.uJet, p.jet);
      const cy = Math.cos(p.lx), sy = Math.sin(p.lx), cx = Math.cos(p.ly), sx = Math.sin(p.ly);
      // mirada: giro horizontal (lx) y vertical (ly) de la cámara sin moverla
      gl.uniformMatrix3fv(u.uLook, false, new Float32Array([cy, 0, -sy, sy * sx, cx, cy * sx, sy * cx, -sx, cy * cx]));
      gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    }
  };

  // Átomo de Quantum en 2D: tres órbitas, electrones con estela y el núcleo (vacío con anillo irregular).
  // luz: 0 = gris (antes del golpe), 1 = color.
  Q.Atomo = class {
    constructor(canvas, o = {}) {
      this.c = canvas; this.x = canvas.getContext('2d'); this.luz = o.luz ?? 1; this.giro = o.giro || 0; this.t = 0;
      addEventListener('resize', () => this.fit()); this.fit();
      new IntersectionObserver(es => { this.vis = es[0].isIntersecting; if (this.vis) this.run(); }).observe(canvas);
    }
    fit() { const d = Math.min(devicePixelRatio, 2); this.c.width = this.c.clientWidth * d; this.c.height = this.c.clientHeight * d; }
    run() { if (this.go) return; this.go = true; let l = performance.now(); const f = n => { if (!this.vis) { this.go = false; return; } this.t += Math.min(.05, (n - l) / 1000); l = n; this.draw(); requestAnimationFrame(f); }; requestAnimationFrame(f); }
    col(k, a) { // gris → cian / azul / violeta
      const C = [[79, 216, 255], [106, 92, 255], [177, 77, 255]][k % 3], g = [150, 152, 168], L = this.luz;
      return `rgba(${C.map((v, i) => Math.round(g[i] + (v - g[i]) * L)).join(',')},${a})`;
    }
    draw() {
      const x = this.x, W = this.c.width, H = this.c.height, cx = W / 2, cy = H / 2, R = Math.min(W, H) * .42, t = this.t, L = this.luz;
      x.clearRect(0, 0, W, H);
      const halo = x.createRadialGradient(cx, cy, 0, cx, cy, Math.min(W, H) * .5);   // dentro del lienzo: si no, se ve el borde cuadrado halo.addColorStop(0, `rgba(106,92,255,${.28 * L})`); halo.addColorStop(1, 'rgba(106,92,255,0)'); x.fillStyle = halo; x.fillRect(0, 0, W, H);
      const E = [];
      for (let k = 0; k < 3; k++) {
        const f = (k * 60 + this.giro) * Math.PI / 180, C = Math.cos(f), S = Math.sin(f);
        const pt = a => { const u = Math.cos(a) * R, v = Math.sin(a) * R * .36; return [cx + u * C - v * S, cy + u * S + v * C, Math.sin(a)]; };
        const el = t * (1.6 + .25 * k) + k * 2.1;
        for (let i = 0; i < 90; i++) {
          const a = i / 90 * 6.2832, b = (i + 1.05) / 90 * 6.2832, p = pt(a), q = pt(b);
          const d = ((el - a) % 6.2832 + 6.2832) % 6.2832, co = Math.exp(-d * 1.4), z = .55 + .45 * p[2];
          x.strokeStyle = this.col(k, (.16 + .34 * z + co * .9).toFixed(3)); x.lineWidth = R * (.012 + .01 * z + .03 * co);
          x.beginPath(); x.moveTo(p[0], p[1]); x.lineTo(q[0], q[1]); x.stroke();
        }
        E.push(pt(el));
      }
      const r = R * .22;
      x.beginPath(); for (let i = 0; i <= 90; i++) { const a = i / 90 * 6.2832, q = r * (1 + .04 * Math.sin(a * 3 + t * 2.2) + .025 * Math.sin(a * 5 - t * 1.6)); x[i ? 'lineTo' : 'moveTo'](cx + Math.cos(a) * q, cy + Math.sin(a) * q); } x.closePath();
      x.fillStyle = '#07051A'; x.fill();
      const g = x.createLinearGradient(cx - r, cy - r, cx + r, cy + r); g.addColorStop(0, this.col(0, 1)); g.addColorStop(.5, this.col(1, 1)); g.addColorStop(1, this.col(2, 1));
      x.strokeStyle = g; x.lineWidth = r * .12; x.shadowColor = this.col(1, .9 * L); x.shadowBlur = r * .6 * L; x.stroke(); x.shadowBlur = 0;
      for (const p of E) {
        const s = R * (.04 + .012 * p[2]);
        const G = x.createRadialGradient(p[0], p[1], 0, p[0], p[1], s * 5); G.addColorStop(0, `rgba(200,245,255,${.9 * L + .2})`); G.addColorStop(.3, `rgba(110,215,255,${.35 * L})`); G.addColorStop(1, 'rgba(80,180,255,0)');
        x.fillStyle = G; x.beginPath(); x.arc(p[0], p[1], s * 5, 0, 7); x.fill();
        x.fillStyle = '#fff'; x.beginPath(); x.arc(p[0], p[1], s, 0, 7); x.fill();
      }
    }
  };

  // Campo de estrellas suave (fondo de secciones), con parpadeo lento.
  Q.estrellas = (canvas, n = 160) => {
    const x = canvas.getContext('2d'); let S = [];
    const fit = () => { canvas.width = canvas.clientWidth * devicePixelRatio; canvas.height = canvas.clientHeight * devicePixelRatio; S = Array.from({ length: n }, () => ({ x: Math.random(), y: Math.random(), r: Math.random() ** 3 * 1.6 + .3, f: Math.random() * 6 })); };
    fit(); addEventListener('resize', fit);
    let vis = true; new IntersectionObserver(e => { vis = e[0].isIntersecting; if (vis) requestAnimationFrame(f); }).observe(canvas);
    const f = n => { if (!vis) return; x.clearRect(0, 0, canvas.width, canvas.height); const d = devicePixelRatio; for (const s of S) { x.globalAlpha = .25 + .75 * (.5 + .5 * Math.sin(n / 1400 + s.f)); x.fillStyle = '#fff'; x.beginPath(); x.arc(s.x * canvas.width, s.y * canvas.height, s.r * d, 0, 7); x.fill(); } requestAnimationFrame(f); };
    requestAnimationFrame(f);
  };

  Q.copiar = () => document.querySelectorAll('[data-copy]').forEach(b => b.addEventListener('click', () => { navigator.clipboard?.writeText(b.dataset.copy); b.classList.add('ok'); setTimeout(() => b.classList.remove('ok'), 1400); }));

  Q.iniciar = () => { Q.split(); Q.revelar(); Q.interaccion(); Q.chispas(); Q.copiar(); };
  return Q;
})();

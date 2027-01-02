// Escritorio de Quantum que se puede usar en la web (boceto). Pantalla fija de 1280×720 escalada al ancho.
// Clic derecho de cristal con submenús, íconos que se arrastran con la malla, ventanas que se abren con doble clic,
// Shade (Super + H) que pregunta antes de hacer algo, menú de Inicio, widgets y el fondo Quásar en vivo.
const Escritorio = (root) => {
  const W = 1280, H = 720, IC = 'media/ic/';
  const h = (tag, cls, html) => { const e = document.createElement(tag); if (cls) e.className = cls; if (html != null) e.innerHTML = html; return e; };
  const scr = h('div', 'pantalla'); root.append(scr);
  const fondo = h('canvas', 'fondo'); scr.append(fondo);
  const fade = h('div', 'fondo-fade'); scr.append(fade);
  const malla = h('div', 'malla'); scr.append(malla);
  let k = 1;
  const ajustar = () => { k = root.clientWidth / W; scr.style.transform = `scale(${k})`; };
  new ResizeObserver(ajustar).observe(root); ajustar();
  const pt = e => { const r = root.getBoundingClientRect(); return { x: (e.clientX - r.left) / k, y: (e.clientY - r.top) / k }; };

  // fondo Quásar en vivo; «Cambiar fondo» pasa por los cuatro colores del shader
  const bh = new Q.Agujero(fondo, { dist: 30, elev: .2, roll: -.42, expo: 1.15, escala: .42, t0: .2, fov: 1.0 });
  const PALS = [[1, 'Quásar'], [0, 'Quásar oro'], [2, 'Quásar esmeralda'], [3, 'Quásar plata']];
  let pal = 0;
  const cambiarFondo = () => { fade.style.opacity = 1; setTimeout(() => { pal = (pal + 1) % 4; bh.set({ pal: PALS[pal][0] }); fade.style.opacity = 0; isla(`Fondo: ${PALS[pal][1]}`); }, 450); };
  root.addEventListener('pointermove', e => { const p = pt(e); if (!bh.roto) bh.set({ yaw: (p.x / W - .5) * .12, elev: .2 + (p.y / H - .5) * .06 }); });

  // isla con la hora; muestra avisos cortos
  const il = h('div', 'isla', `<img src="media/quantum-mark.svg" alt=""><span></span>`); scr.append(il);
  const hora = () => new Date().toLocaleTimeString('es', { hour: '2-digit', minute: '2-digit' });
  let islaT = 0;
  const isla = txt => { il.classList.add('aviso'); il.querySelector('span').textContent = txt; clearTimeout(islaT); islaT = setTimeout(() => { il.classList.remove('aviso'); il.querySelector('span').textContent = hora(); }, 1800); };
  il.querySelector('span').textContent = hora();

  // ---------- íconos y cuadrícula ----------
  const TAM = { grandes: { cw: 108, ch: 116, ti: 62 }, medianos: { cw: 92, ch: 98, ti: 46 }, pequenos: { cw: 78, ch: 82, ti: 34 } };
  let tam = 'medianos', mostrarIconos = true;
  const X0 = 8, Y0 = 8, filas = () => Math.floor((H - 70 - Y0) / TAM[tam].ch), cols = () => Math.floor((W - X0) / TAM[tam].cw);
  const iconos = [
    { n: 'Papelera', i: 'papelera.svg', a: 'papelera', c: 0, r: 0 },
    { n: 'Quantum Store', i: 'store.svg', a: 'store', c: 1, r: 0 },
    { n: 'Tareas del colegio', i: 'carpeta.svg', a: 'archivos', c: 0, r: 1 },
    { n: 'Bloc de notas.exe', i: 'notepad.svg', a: 'exe', c: 0, r: 2 },
    { n: 'Proyecto final.pdf', i: 'pdf.svg', a: 'pdf', c: 0, r: 3 },
    { n: 'fondo final.png', i: 'imagen.svg', a: 'imagen', c: 0, r: 4 },
    { n: 'Fotón', i: 'foton.svg', a: 'foton', c: 1, r: 1 },
    { n: 'Centro Quantum', i: 'centro.svg', a: 'centro', c: 1, r: 2 },
  ];
  const ocupada = (c, r, sin) => iconos.find(o => o !== sin && !o.borrado && o.c === c && o.r === r);
  const colocar = o => { const t = TAM[tam]; o.el.style.left = X0 + o.c * t.cw + (t.cw - 84) / 2 + 'px'; o.el.style.top = Y0 + o.r * t.ch + 'px'; };
  const crearIcono = (o, entra) => {
    o.el = h('div', 'ico' + (entra ? ' entra' : ''), `<img src="${IC + o.i}" alt=""><span></span>`); o.el.querySelector('span').textContent = o.n;
    o.el.style.setProperty('--ti', TAM[tam].ti + 'px'); scr.append(o.el); colocar(o);
    o.el.addEventListener('pointerdown', e => iconoDown(e, o));
    o.el.addEventListener('dblclick', () => abrir(o.a, o));
    o.el.addEventListener('contextmenu', e => { e.preventDefault(); e.stopPropagation(); seleccionar([o]); menuIcono(pt(e), o); });
  };
  iconos.forEach(o => crearIcono(o));
  const relayout = () => { const t = TAM[tam]; iconos.forEach(o => { if (o.borrado) return; o.el.style.setProperty('--ti', t.ti + 'px'); if (o.r >= filas()) { const l = libre(); o.c = l.c; o.r = l.r; } colocar(o); }); hacerMalla(); };
  const libre = () => { for (let c = 0; c < cols(); c++) for (let r = 0; r < filas(); r++) if (!ocupada(c, r)) return { c, r }; return { c: 0, r: 0 }; };
  let sel = [];
  const seleccionar = l => { sel = l; iconos.forEach(o => o.el?.classList.toggle('sel', l.includes(o))); };

  // la malla: celdas de cristal alrededor del cursor mientras arrastras
  let celdas = [];
  const hacerMalla = () => { malla.innerHTML = ''; celdas = []; const t = TAM[tam]; for (let c = 0; c < cols(); c++) for (let r = 0; r < filas(); r++) { const d = h('div', 'celda'); d.style.cssText = `left:${X0 + c * t.cw + 4}px;top:${Y0 + r * t.ch + 2}px;width:${t.cw - 8}px;height:${t.ch - 4}px`; malla.append(d); celdas.push({ c, r, d }); } };
  hacerMalla();
  const celdaEn = (x, y) => { const t = TAM[tam]; return { c: Q.clamp(Math.floor((x - X0) / t.cw), 0, cols() - 1), r: Q.clamp(Math.floor((y - Y0) / t.ch), 0, filas() - 1) }; };
  const verMalla = (x, y, meta) => { const t = TAM[tam]; celdas.forEach(q => { const cx = X0 + (q.c + .5) * t.cw, cy = Y0 + (q.r + .5) * t.ch, d = Math.hypot(cx - x, cy - y); q.d.classList.toggle('on', d < 260); q.d.classList.toggle('meta', !!meta && q.c === meta.c && q.r === meta.r); q.d.style.transitionDelay = (d / 2200) + 's'; }); };
  const ocultarMalla = () => celdas.forEach(q => q.d.classList.remove('on', 'meta'));

  let drag = null;
  const iconoDown = (e, o) => {
    if (e.button !== 0) return; e.stopPropagation(); cerrarMenus();
    if (!sel.includes(o)) seleccionar([o]);
    const p = pt(e); drag = { o, p0: p, dx: p.x - parseFloat(o.el.style.left), dy: p.y - parseFloat(o.el.style.top), mov: false };
    quitarPista();
  };
  const moverDrag = p => {
    const o = drag.o;
    if (!drag.mov && Math.hypot(p.x - drag.p0.x, p.y - drag.p0.y) < 5) return;
    drag.mov = true; o.el.classList.add('arrastra');
    o.el.style.left = p.x - drag.dx + 'px'; o.el.style.top = p.y - drag.dy + 'px';
    drag.meta = celdaEn(p.x, p.y); verMalla(p.x, p.y, drag.meta);
  };
  const soltarDrag = () => {
    const o = drag.o; o.el.classList.remove('arrastra');
    if (drag.mov && drag.meta) { const otro = ocupada(drag.meta.c, drag.meta.r, o); if (otro) { otro.c = o.c; otro.r = o.r; colocar(otro); } o.c = drag.meta.c; o.r = drag.meta.r; }
    colocar(o); ocultarMalla(); drag = null;
  };

  // selección con recuadro en el escritorio vacío
  let lazo = null;
  scr.addEventListener('pointerdown', e => {
    if (e.target !== scr && e.target !== fondo && e.target !== malla) return;
    cerrarMenus(); cerrarInicio(); if (e.button !== 0) return;
    seleccionar([]); const p = pt(e); lazo = { p0: p, el: h('div', 'lazo') }; scr.append(lazo.el); quitarPista();
  });
  addEventListener('pointermove', e => {
    const p = pt(e);
    if (drag) moverDrag(p);
    else if (lazo) { const x = Math.min(p.x, lazo.p0.x), y = Math.min(p.y, lazo.p0.y), w = Math.abs(p.x - lazo.p0.x), hh = Math.abs(p.y - lazo.p0.y); Object.assign(lazo.el.style, { left: x + 'px', top: y + 'px', width: w + 'px', height: hh + 'px' }); seleccionar(iconos.filter(o => { if (o.borrado) return false; const ox = parseFloat(o.el.style.left) + 42, oy = parseFloat(o.el.style.top) + 40; return ox > x && ox < x + w && oy > y && oy < y + hh; })); }
    else if (vdrag) { vdrag.v.style.left = p.x - vdrag.dx + 'px'; vdrag.v.style.top = Math.max(0, p.y - vdrag.dy) + 'px'; }
    else if (wdrag) { wdrag.w.style.left = p.x - wdrag.dx + 'px'; wdrag.w.style.top = p.y - wdrag.dy + 'px'; }
  });
  addEventListener('pointerup', () => { if (drag) soltarDrag(); if (lazo) { lazo.el.remove(); lazo = null; } vdrag = null; wdrag = null; });

  // ---------- menús de cristal ----------
  let menus = [];
  const cerrarMenus = () => { menus.forEach(m => { m.classList.add('cierra'); setTimeout(() => m.remove(), 160); }); menus = []; };
  const ponerMenu = (m, x, y, ox = 0, oy = 0) => {
    scr.append(m); const w = m.offsetWidth, hh = m.offsetHeight;
    if (x + w > W - 6) { x = W - w - 6; ox = w; } if (y + hh > H - 62) { y = Math.max(6, H - 62 - hh); oy = hh; }
    m.style.left = x + 'px'; m.style.top = y + 'px'; m.style.setProperty('--ox', ox + 'px'); m.style.setProperty('--oy', oy + 'px'); menus.push(m); return m;
  };
  const item = (ic, txt, fn, extra = '') => { const it = h('div', 'it', `<span class="ms">${ic}</span><span>${txt}</span>${extra}`); if (fn) it.addEventListener('click', e => { e.stopPropagation(); fn(); cerrarMenus(); }); return it; };
  const sub = (ic, txt, hacer) => {
    const it = h('div', 'it', `<span class="ms">${ic}</span><span>${txt}</span><span class="ms fl">chevron_right</span>`);
    let s = null;
    it.addEventListener('pointerenter', () => {
      const padre = it.parentElement; padre.querySelectorAll('.it.abre').forEach(x => { if (x !== it) { x.classList.remove('abre'); x._sub?.remove(); menus = menus.filter(m => m !== x._sub); } });
      if (s) return; it.classList.add('abre');
      s = h('div', 'menu sub'); hacer(s); const r = it.getBoundingClientRect(), rs = root.getBoundingClientRect();
      let x = (r.right - rs.left) / k + 4, y = (r.top - rs.top) / k - 6; scr.append(s);
      if (x + s.offsetWidth > W - 6) x = (r.left - rs.left) / k - s.offsetWidth - 4;
      ponerMenu(s, x, y); it._sub = s;
      const obs = new MutationObserver(() => { if (!it.classList.contains('abre')) { s = null; obs.disconnect(); } }); obs.observe(it, { attributes: true });
    });
    return it;
  };
  const marca = on => on ? '<span class="ms ok">check</span>' : '';
  const menuEscritorio = p => {
    cerrarMenus(); cerrarInicio(); quitarPista();
    const m = h('div', 'menu');
    const fila = h('div', 'fila');
    [['refresh', 'Actualizar', () => { isla('Escritorio actualizado'); }], ['create_new_folder', 'Nueva carpeta', () => nuevo('carpeta')], ['wallpaper', 'Cambiar fondo', cambiarFondo], ['terminal', 'Terminal', () => abrir('terminal')]]
      .forEach(([ic, t, fn]) => { const b = h('button', '', `<span class="ms">${ic}</span>`); b.title = t; b.addEventListener('click', e => { e.stopPropagation(); fn(); cerrarMenus(); }); fila.append(b); });
    m.append(fila);
    m.append(sub('visibility', 'Ver', s => {
      s.append(item('apps', 'Íconos grandes', () => { tam = 'grandes'; relayout(); }, marca(tam === 'grandes')));
      s.append(item('grid_view', 'Íconos medianos', () => { tam = 'medianos'; relayout(); }, marca(tam === 'medianos')));
      s.append(item('view_comfy', 'Íconos pequeños', () => { tam = 'pequenos'; relayout(); }, marca(tam === 'pequenos')));
      s.append(h('div', 'sep'));
      s.append(item('desktop_windows', 'Mostrar los íconos', () => { mostrarIconos = !mostrarIconos; iconos.forEach(o => o.el && (o.el.style.display = mostrarIconos ? '' : 'none')); }, marca(mostrarIconos)));
    }));
    m.append(sub('sort', 'Ordenar por', s => {
      s.append(item('sort_by_alpha', 'Nombre', () => ordenar((a, b) => a.n.localeCompare(b.n))));
      s.append(item('category', 'Tipo', () => ordenar((a, b) => a.i.localeCompare(b.i))));
    }));
    m.append(sub('add_circle', 'Nuevo', s => {
      s.append(item('folder', 'Carpeta', () => nuevo('carpeta')));
      s.append(item('description', 'Documento de texto', () => nuevo('texto')));
    }));
    m.append(sub('widgets', 'Widgets', s => {
      s.append(item('schedule', 'Reloj', () => widget('reloj')));
      s.append(item('partly_cloudy_day', 'Clima', () => widget('clima')));
      s.append(item('sticky_note_2', 'Notas', () => widget('notas')));
      s.append(item('monitoring', 'Uso del PC', () => widget('uso')));
    }));
    m.append(h('div', 'sep'));
    m.append(item('wallpaper', 'Cambiar fondo', cambiarFondo));
    m.append(item('desktop_windows', 'Configuración de pantalla', () => aviso('centro.svg', 'Pantallas', 'Resolución, frecuencia y escala de cada monitor.')));
    m.append(item('edit', 'Editar escritorio', () => aviso('centro.svg', 'Editar escritorio', 'Mueve los íconos y los widgets donde quieras.')));
    m.append(item('palette', 'Personalizar', () => aviso('centro.svg', 'Personalizar', 'Colores, barra, dock, íconos y cinco estilos de escritorio.')));
    ponerMenu(m, p.x, p.y);
  };
  const menuIcono = (p, o) => {
    cerrarMenus(); const m = h('div', 'menu');
    m.append(item('open_in_new', 'Abrir', () => abrir(o.a, o)));
    if (o.a !== 'papelera') {
      m.append(item('edit', 'Cambiar nombre', () => renombrar(o)));
      m.append(item('delete', 'Mover a la Papelera', () => borrar(o)));
    }
    m.append(h('div', 'sep'));
    m.append(item('info', 'Propiedades', () => aviso(IC + o.i, o.n, o.a === 'exe' ? 'Programa de Windows · se abre con Beer' : 'En el Escritorio', true)));
    ponerMenu(m, p.x, p.y);
  };
  scr.addEventListener('contextmenu', e => { e.preventDefault(); if (e.target.closest('.vn,.barra,.menu,.inicio,.wg')) return; menuEscritorio(pt(e)); });
  const ordenar = f => { const l = iconos.filter(o => !o.borrado).sort(f); l.forEach((o, i) => { o.c = Math.floor(i / filas()); o.r = i % filas(); colocar(o); }); };
  let nn = 1;
  const nuevo = tipo => { const l = libre(); const o = { n: tipo === 'carpeta' ? 'Nueva carpeta' + (nn > 1 ? ' ' + nn : '') : 'Documento nuevo.txt', i: tipo === 'carpeta' ? 'carpeta.svg' : 'imagen.svg', a: tipo === 'carpeta' ? 'archivos' : 'texto', c: l.c, r: l.r }; if (tipo === 'texto') o.i = 'exe.svg'; nn++; iconos.push(o); crearIcono(o, true); seleccionar([o]); setTimeout(() => renombrar(o), 350); };
  const renombrar = o => { const sp = o.el.querySelector('span'); const inp = h('input'); inp.value = o.n; sp.replaceWith(inp); inp.focus(); inp.select(); const fin = () => { o.n = inp.value.trim() || o.n; const s = h('span'); s.textContent = o.n; inp.replaceWith(s); }; inp.addEventListener('keydown', e => { e.stopPropagation(); if (e.key === 'Enter') inp.blur(); }); inp.addEventListener('blur', fin); inp.addEventListener('pointerdown', e => e.stopPropagation()); };
  const papelera = [];
  const borrar = o => { o.el.classList.add('sale'); setTimeout(() => { o.el.remove(); o.borrado = true; papelera.push(o); }, 480); isla('Movido a la Papelera'); };

  // ---------- ventanas ----------
  let zv = 60, vdrag = null;
  const abiertas = {};
  const APPS = {
    store: { t: 'Quantum Store', ic: 'store.svg', w: 860, hh: 540, html: `<video src="media/store.mp4" autoplay muted loop playsinline></video>` },
    foton: { t: 'Fotón', ic: 'foton.svg', w: 880, hh: 560, html: `<video src="media/foton.mp4" autoplay muted loop playsinline></video>` },
    act: { t: 'Actualizaciones', ic: 'act.svg', w: 760, hh: 540, html: `<video src="media/act.mp4" autoplay muted loop playsinline></video>` },
    centro: { t: 'Centro Quantum', ic: 'centro.svg', w: 720, hh: 470, html: `<div class="centro-q"><h4>Lo nuevo de la 3.0</h4><p>Shade, Beer, Actualizaciones y un fondo que absorbe la luz.</p><div class="nv">${[['auto_awesome', 'Shade, la IA de Quantum', 'Corre en tu PC, sin internet. Super + H.'], ['sports_bar', 'Beer, nuestro Wine', 'Programas de Windows con doble clic.'], ['system_update_alt', 'Actualizaciones', 'Ves qué llega y en qué etapa va.'], ['sports_esports', 'Fotón renovado', 'Tu biblioteca de juegos, más rápida.'], ['storefront', 'Quantum Store renovada', 'Busca por lo que quieres hacer.'], ['wallpaper', 'Fondo Quásar', 'Un agujero negro que curva la luz.']].map(([i, b, s], n) => `<div style="--i:${n}"><span class="ms">${i}</span><div><b>${b}</b><span>${s}</span></div></div>`).join('')}</div></div>` },
    archivos: { t: 'Archivos', ic: 'archivos.svg', w: 700, hh: 430, html: o => `<div class="arch"><aside><div><span class="ms">home</span>Inicio</div><div class="act"><span class="ms">folder</span>${o ? o.n : 'Tareas del colegio'}</div><div><span class="ms">download</span>Descargas</div><div><span class="ms">image</span>Imágenes</div><div><span class="ms">delete</span>Papelera</div></aside><main>${o && o.n.startsWith('Nueva') ? '' : [['pdf.svg', 'Historia.pdf'], ['pdf.svg', 'Matemáticas.pdf'], ['imagen.svg', 'Maqueta.png'], ['carpeta.svg', 'Inglés'], ['exe.svg', 'Resumen.txt']].map(([i, n]) => `<div><img src="${IC + i}" alt="">${n}</div>`).join('')}</main></div>` },
    pdf: { t: 'Proyecto final.pdf', ic: 'pdf.svg', w: 620, hh: 520, html: `<div class="doc"><div class="hoja"><h4>Proyecto final</h4><small>Tecnología · 2027</small><p>Este documento se abre directo en Quantum, sin instalar nada. Los PDF, las fotos y los documentos de Office funcionan desde el primer día.</p><p>Con doble clic abres tus archivos como en Windows, y con clic derecho tienes todo a mano.</p></div></div>` },
    imagen: { t: 'fondo final.png', ic: 'imagen.svg', w: 760, hh: 470, html: `<div class="visor"><img src="media/quasar-poster.webp" alt=""></div>` },
    papelera: { t: 'Papelera', ic: 'papelera.svg', w: 560, hh: 360, html: () => papelera.length ? `<div class="arch" style="grid-template-columns:1fr"><main>${papelera.map(o => `<div><img src="${IC + o.i}" alt="">${o.n}</div>`).join('')}</main></div>` : `<div class="pap"><div><img src="${IC}papelera.svg" alt="">La Papelera está vacía.</div></div>` },
    notepad: { t: 'Bloc de notas', ic: 'notepad.svg', w: 560, hh: 380, html: `<div class="nota-w"><div class="mb"><span>Archivo</span><span>Edición</span><span>Formato</span><span>Ver</span><span>Ayuda</span></div><textarea spellcheck="false">Hola desde Windows.\n\nEste es un programa de Windows (.exe) abierto con Beer, con doble clic y sin configurar nada.\n\nPuedes escribir aquí.</textarea></div>` },
    terminal: { t: 'Terminal', ic: 'terminal.svg', w: 600, hh: 340, html: `<div style="height:100%;background:#0b0b12;padding:14px;font:13px monospace;color:#cfd2e6"><span style="color:#5CE1B9">sofia@quantum</span>:<span style="color:#4FD8FF">~</span>$ fastfetch<br><br><span style="color:#8A8CA0">SO:</span> Quantum Linux 3.0 «Quásar»<br><span style="color:#8A8CA0">Escritorio:</span> Quantum Shell · Wayfire<br><span style="color:#8A8CA0">Kernel:</span> CachyOS<br><br><span style="color:#5CE1B9">sofia@quantum</span>:<span style="color:#4FD8FF">~</span>$ <span style="animation:pensar 1s infinite">▌</span></div>` },
    texto: { t: 'Documento nuevo.txt', ic: 'exe.svg', w: 520, hh: 340, html: `<div class="nota-w"><textarea spellcheck="false" placeholder="Escribe algo…"></textarea></div>` },
  };
  const abrir = (a, o) => {
    cerrarMenus(); cerrarInicio(); quitarPista();
    if (a === 'exe') return beer(o);
    if (a === 'shade') return abrirShade();
    const ap = APPS[a]; if (!ap) return;
    if (abiertas[a]) { abiertas[a].style.zIndex = ++zv; abiertas[a].classList.remove('min'); abiertas[a].style.display = ''; return; }
    const v = h('div', 'vn'); v.style.cssText = `width:${ap.w}px;height:${ap.hh}px;left:${(W - ap.w) / 2 + (Object.keys(abiertas).length * 26) % 120 - 40}px;top:${Math.max(20, (H - 60 - ap.hh) / 2 + (Object.keys(abiertas).length * 22) % 90 - 20)}px;z-index:${++zv}`;
    v.innerHTML = `<div class="tit"><img src="${IC + ap.ic}" alt=""><span>${o && a === 'archivos' ? o.n : ap.t}</span><div class="bs"><button class="m" aria-label="Minimizar"><span class="ms">remove</span></button><button class="g" aria-label="Maximizar"><span class="ms">crop_square</span></button><button class="x" aria-label="Cerrar"><span class="ms">close</span></button></div></div><div class="cuerpo">${typeof ap.html === 'function' ? ap.html(o) : ap.html}</div>`;
    scr.append(v); abiertas[a] = v; marcarBarra(); isla('Abriendo ' + (o && a === 'archivos' ? o.n : ap.t));
    v.addEventListener('pointerdown', () => v.style.zIndex = ++zv);
    v.querySelector('.tit').addEventListener('pointerdown', e => { if (e.target.closest('button')) return; const p = pt(e); vdrag = { v, dx: p.x - v.offsetLeft, dy: p.y - v.offsetTop }; });
    v.querySelector('.tit').addEventListener('dblclick', () => maxi(v));
    v.querySelector('.x').addEventListener('click', () => { v.classList.add('cierra'); setTimeout(() => v.remove(), 220); delete abiertas[a]; marcarBarra(); });
    v.querySelector('.m').addEventListener('click', () => { v.classList.add('min'); setTimeout(() => v.style.display = 'none', 340); });
    v.querySelector('.g').addEventListener('click', () => maxi(v));
    return v;
  };
  const maxi = v => { v.style.transition = 'all .4s cubic-bezier(.22,1,.36,1)'; if (v._antes) { Object.assign(v.style, v._antes); v._antes = null; } else { v._antes = { left: v.style.left, top: v.style.top, width: v.style.width, height: v.style.height }; Object.assign(v.style, { left: '0px', top: '0px', width: W + 'px', height: H - 62 + 'px' }); } setTimeout(() => v.style.transition = '', 420); };

  // Beer: un .exe se prepara y se abre solo
  const beer = o => {
    const t = aviso(IC + 'beer.svg', 'Beer está preparando ' + o.n.replace('.exe', ''), 'Primera vez: un momento…', false, true);
    setTimeout(() => { t.querySelector('.pb i').style.width = '100%'; }, 60);
    setTimeout(() => { cerrarAviso(t); abrir('notepad'); aviso(IC + 'beer.svg', 'Bloc de notas está listo', 'Ya está en tu menú de Inicio, como cualquier app.'); }, 1500);
  };

  // avisos
  let avisoActual = null;
  const cerrarAviso = t => { if (!t) return; t.classList.add('cierra'); setTimeout(() => t.remove(), 250); if (avisoActual === t) avisoActual = null; };
  const aviso = (ic, b, s, grande, prog) => {
    cerrarAviso(avisoActual);
    const t = h('div', 'toast', `<img src="${ic.includes('/') ? ic : IC + ic}" alt=""><div style="flex:1"><b></b><span></span>${prog ? '<div class="pb"><i></i></div>' : ''}</div>`);
    t.querySelector('b').textContent = b; t.querySelector('span').textContent = s; scr.append(t); avisoActual = t;
    if (!prog) setTimeout(() => cerrarAviso(t), 3200); return t;
  };

  // ---------- Shade: pide permiso antes de hacer algo ----------
  const ACC = [
    { re: /fondo|wallpaper|color/i, txt: 'Cambiar el fondo de pantalla', det: 'Pasar al siguiente color de Quásar', fn: cambiarFondo },
    { re: /reloj|hora/i, txt: 'Agregar un widget de reloj', det: 'En el escritorio', fn: () => widget('reloj') },
    { re: /clima|tiempo/i, txt: 'Agregar el widget del clima', det: 'En el escritorio', fn: () => widget('clima') },
    { re: /grande/i, txt: 'Poner los íconos grandes', det: 'Ver → Íconos grandes', fn: () => { tam = 'grandes'; relayout(); } },
    { re: /peque|chic/i, txt: 'Poner los íconos pequeños', det: 'Ver → Íconos pequeños', fn: () => { tam = 'pequenos'; relayout(); } },
    { re: /orden/i, txt: 'Ordenar los íconos por nombre', det: 'Ordenar por → Nombre', fn: () => ordenar((a, b) => a.n.localeCompare(b.n)) },
    { re: /juego|fot[oó]n/i, txt: 'Abrir Fotón', det: 'Tu biblioteca de juegos', fn: () => abrir('foton') },
    { re: /app|store|tienda|instal/i, txt: 'Abrir la Quantum Store', det: 'Para buscar apps', fn: () => abrir('store') },
    { re: /actualiz/i, txt: 'Buscar actualizaciones', det: 'Abre Actualizaciones', fn: () => abrir('act') },
  ];
  APPS.shade_v = { t: 'Shade · Titanium', ic: 'shade.svg', w: 520, hh: 470, html: `<div class="shade"><div class="chat"><div class="hola"><img src="${IC}shade.svg" alt=""><b>¿Qué tienes en mente hoy, Sofía?</b>Pídeme algo con tus palabras. Antes de cambiar algo, siempre te pregunto.</div></div><div class="sug"><button>Cambia el fondo</button><button>Pon un reloj</button><button>Íconos más grandes</button><button>Quiero jugar</button></div><form><input placeholder="Escríbele a Shade…" maxlength="120"><button aria-label="Enviar"><span class="ms">arrow_upward</span></button></form></div>` };
  const abrirShade = () => {
    if (abiertas.shade_v) { abiertas.shade_v.style.zIndex = ++zv; abiertas.shade_v.querySelector('input').focus(); return; }
    const v = abrir('shade_v'); v.style.left = W - 560 + 'px'; v.style.top = 60 + 'px';
    const chat = v.querySelector('.chat'), inp = v.querySelector('input');
    const enviar = txt => {
      txt = txt.trim(); if (!txt) return; v.querySelector('.hola')?.remove();
      const yo = h('div', 'yo'); yo.textContent = txt; chat.append(yo);
      const pens = h('div', 'ella', '<div class="pensando"><i></i><i></i><i></i></div>'); chat.append(pens); chat.scrollTop = 1e6;
      setTimeout(() => {
        pens.remove(); const a = ACC.find(x => x.re.test(txt));
        if (!a) { const e = h('div', 'ella'); e.textContent = 'En esta demo puedo cambiar el fondo, agregar widgets, cambiar el tamaño de los íconos, ordenarlos o abrir apps. Prueba con «cambia el fondo».'; chat.append(e); chat.scrollTop = 1e6; return; }
        const e = h('div', 'ella'); e.textContent = 'Claro. Esto es lo que voy a hacer:'; chat.append(e);
        const c = h('div', 'pide', `<span class="ms">auto_awesome</span><div><small>Shade quiere hacer esto</small><b></b></div><div class="bs"><button class="no">Ahora no</button><button class="si">Hacerlo</button></div>`);
        c.querySelector('b').textContent = a.txt; chat.append(c); chat.scrollTop = 1e6;
        c.querySelector('.si').addEventListener('click', () => { c.classList.add('hecho'); a.fn(); const ok = h('div', 'ella'); ok.textContent = 'Listo.'; chat.append(ok); chat.scrollTop = 1e6; });
        c.querySelector('.no').addEventListener('click', () => { c.classList.add('hecho'); const ok = h('div', 'ella'); ok.textContent = 'Está bien, no cambié nada.'; chat.append(ok); chat.scrollTop = 1e6; });
      }, 900);
    };
    v.querySelector('form').addEventListener('submit', e => { e.preventDefault(); enviar(inp.value); inp.value = ''; });
    v.querySelectorAll('.sug button').forEach(b => b.addEventListener('click', () => enviar(b.textContent)));
    inp.addEventListener('keydown', e => e.stopPropagation()); inp.addEventListener('pointerdown', e => e.stopPropagation());
    setTimeout(() => inp.focus({ preventScroll: true }), 300);
  };

  // ---------- barra de tareas, menú de Inicio ----------
  const barra = h('div', 'barra');
  const centro = h('div', 'centro');
  const BT = [['inicio', 'media/quantum-mark.svg', 'Inicio'], ['buscar', null, 'Buscar', 'search'], ['shade_v', IC + 'shade.svg', 'Shade'], ['archivos', IC + 'archivos.svg', 'Archivos'], ['store', IC + 'store.svg', 'Quantum Store'], ['foton', IC + 'foton.svg', 'Fotón'], ['centro', IC + 'centro.svg', 'Centro Quantum'], ['act', IC + 'act.svg', 'Actualizaciones']];
  const bts = {};
  BT.forEach(([a, img, t, ms]) => { const b = h('div', 'bt', img ? `<img src="${img}" alt="">` : `<span class="ms">${ms}</span>`); b.title = t; bts[a] = b; centro.append(b); b.addEventListener('click', e => { e.stopPropagation(); if (a === 'inicio' || a === 'buscar') return alternarInicio(); if (a === 'shade_v') return abrirShade(); abrir(a); }); });
  barra.append(centro);
  const band = h('div', 'bandeja', `<span class="ms">wifi</span><span class="ms">volume_up</span><span class="ms">battery_5_bar</span><div class="hora"><b></b><br><span></span></div>`); barra.append(band); scr.append(barra);
  const reloj = () => { const d = new Date(); band.querySelector('b').textContent = hora(); band.querySelector('.hora span').textContent = d.toLocaleDateString('es', { weekday: 'short', day: 'numeric', month: 'short' }); if (!il.classList.contains('aviso')) il.querySelector('span').textContent = hora(); scr.querySelectorAll('.wg.reloj b').forEach(b => b.textContent = hora()); };
  reloj(); setInterval(reloj, 10000);
  const marcarBarra = () => Object.entries(bts).forEach(([a, b]) => b.classList.toggle('abierta', !!abiertas[a]));
  let inicio = null;
  const cerrarInicio = () => { if (!inicio) return; const m = inicio; m.classList.add('cierra'); setTimeout(() => m.remove(), 200); inicio = null; };
  const alternarInicio = () => {
    if (inicio) return cerrarInicio(); cerrarMenus(); quitarPista();
    inicio = h('div', 'inicio', `<div class="bus"><span class="ms">search</span>Busca apps, archivos y ajustes</div><h5>Ancladas</h5><div class="apps">${[['shade_v', 'shade.svg', 'Shade'], ['store', 'store.svg', 'Store'], ['foton', 'foton.svg', 'Fotón'], ['centro', 'centro.svg', 'Centro'], ['archivos', 'archivos.svg', 'Archivos'], ['act', 'act.svg', 'Actualizar'], ['terminal', 'terminal.svg', 'Terminal'], ['exe', 'notepad.svg', 'Bloc de notas'], ['pdf', 'pdf.svg', 'Proyecto'], ['imagen', 'imagen.svg', 'Fotos'], ['papelera', 'papelera.svg', 'Papelera'], ['beer', 'beer.svg', 'Beer']].map(([a, i, t], n) => `<div data-a="${a}" style="--i:${n}"><img src="${IC + i}" alt="">${t}</div>`).join('')}</div><div class="pie2"><span class="av-s">S</span>Sofía<span class="ms">power_settings_new</span></div>`);
    inicio.addEventListener('pointerdown', e => e.stopPropagation());
    inicio.querySelectorAll('.apps div').forEach(d => d.addEventListener('click', () => { const a = d.dataset.a; cerrarInicio(); if (a === 'shade_v') abrirShade(); else if (a === 'exe') beer({ n: 'Bloc de notas.exe' }); else if (a === 'beer') aviso('beer.svg', 'Beer', 'Abre cualquier .exe con doble clic.'); else abrir(a); }));
    scr.append(inicio);
  };

  // ---------- widgets ----------
  let wdrag = null, nw = 0;
  const widget = tipo => {
    const w = h('div', 'wg ' + tipo);
    if (tipo === 'reloj') w.innerHTML = `<b>${hora()}</b><span>${new Date().toLocaleDateString('es', { weekday: 'long', day: 'numeric', month: 'long' })}</span>`;
    if (tipo === 'clima') w.innerHTML = `<span class="ms">sunny</span><div><b>23°</b><span>Despejado · ejemplo</span></div>`;
    if (tipo === 'notas') w.innerHTML = `<div contenteditable="true" spellcheck="false">Comprar pan\nTerminar el proyecto</div>`;
    if (tipo === 'uso') { w.innerHTML = ['Procesador', 'Memoria', 'Disco'].map(n => `<div><div class="l"><span>${n}</span><span class="v">0 %</span></div><div class="b"><i style="width:0"></i></div></div>`).join(''); const up = () => { if (!w.isConnected) return; w.querySelectorAll('.b i').forEach((i, j) => { const v = [8 + Math.random() * 18, 34 + Math.random() * 6, 41][j]; i.style.width = v + '%'; i.parentElement.previousElementSibling.querySelector('.v').textContent = Math.round(v) + ' %'; }); setTimeout(up, 2000); }; setTimeout(up, 100); }
    w.append(Object.assign(h('button', 'cerrar-w', '×'), { onclick: e => { e.stopPropagation(); w.remove(); } }));
    w.style.left = W - 250 - (nw % 2) * 230 + 'px'; w.style.top = 20 + (Math.floor(nw / 2) % 3) * 150 + 'px'; nw++;
    w.addEventListener('pointerdown', e => { if (e.target.isContentEditable || e.target.tagName === 'BUTTON') return; e.stopPropagation(); const p = pt(e); wdrag = { w, dx: p.x - w.offsetLeft, dy: p.y - w.offsetTop }; });
    w.querySelector('[contenteditable]')?.addEventListener('keydown', e => e.stopPropagation());
    scr.append(w); isla('Widget agregado');
  };

  // ---------- teclado ----------
  let dentro = false; root.addEventListener('pointerenter', () => dentro = true); root.addEventListener('pointerleave', () => dentro = false);
  addEventListener('keydown', e => {
    if (!dentro) return;
    if ((e.metaKey || e.getModifierState?.('OS')) && e.key.toLowerCase() === 'h') { e.preventDefault(); abrirShade(); }
    if (e.key === 'Escape') { cerrarMenus(); cerrarInicio(); }
    if ((e.key === 'Delete' || e.key === 'Supr') && sel.length) sel.filter(o => o.a !== 'papelera').forEach(borrar);
    if (e.key === 'F2' && sel.length === 1) renombrar(sel[0]);
    if (e.key === 'Enter' && sel.length === 1) abrir(sel[0].a, sel[0]);
  });

  // pista de la primera vez
  const pista = h('div', 'pista-d', '<span class="ms">touch_app</span>Pruébalo: clic derecho, arrastra un ícono o ábrelo con doble clic'); scr.append(pista);
  function quitarPista() { pista.classList.add('fuera'); }

  // ---------- demostraciones guiadas (para los botones de afuera) ----------
  const cursor = h('div', '', `<svg width="22" height="22" viewBox="0 0 24 24"><path d="M4 2l16 10-7 1.5L9.5 21z" fill="#fff" stroke="#000" stroke-width="1.5" stroke-linejoin="round"/></svg>`);
  cursor.style.cssText = 'position:absolute;z-index:200;pointer-events:none;opacity:0;transition:opacity .3s;left:640px;top:360px;filter:drop-shadow(0 2px 4px #000)'; scr.append(cursor);
  const mover = (x, y, ms = 700) => new Promise(res => { const x0 = parseFloat(cursor.style.left), y0 = parseFloat(cursor.style.top), t0 = performance.now(); const f = n => { const u = Q.ease.inOut(Q.clamp((n - t0) / ms)); cursor.style.left = Q.lerp(x0, x, u) + 'px'; cursor.style.top = Q.lerp(y0, y, u) + 'px'; if (u < 1) requestAnimationFrame(f); else res(); }; requestAnimationFrame(f); });
  const espera = ms => new Promise(r => setTimeout(r, ms));
  let guiando = false;
  const guia = async fn => { if (guiando) return; guiando = true; quitarPista(); cerrarMenus(); cerrarInicio(); cursor.style.opacity = 1; try { await fn(); } finally { await espera(400); cursor.style.opacity = 0; guiando = false; } };
  const demos = {
    menu: () => guia(async () => { await mover(760, 300); await espera(200); menuEscritorio({ x: 760, y: 300 }); await espera(700); const it = [...scr.querySelectorAll('.menu .it')].find(x => x.textContent.includes('Ver')); if (it) { await mover(800, parseFloat(it.closest('.menu').style.top) + it.offsetTop + 16, 500); it.dispatchEvent(new Event('pointerenter')); } await espera(1600); }),
    malla: () => guia(async () => { const o = iconos.find(x => x.a === 'pdf' && !x.borrado) || iconos.find(x => !x.borrado); const x0 = parseFloat(o.el.style.left) + 42, y0 = parseFloat(o.el.style.top) + 30; await mover(x0, y0); drag = { o, p0: { x: x0, y: y0 }, dx: 42, dy: 30, mov: false }; seleccionar([o]); const dest = { x: X0 + 3.5 * TAM[tam].cw, y: Y0 + 2.5 * TAM[tam].ch }; const t0 = performance.now(); await new Promise(res => { const f = n => { const u = Q.ease.inOut(Q.clamp((n - t0) / 1500)); const x = Q.lerp(x0, dest.x, u), y = Q.lerp(y0, dest.y, u) - Math.sin(u * Math.PI) * 60; cursor.style.left = x + 'px'; cursor.style.top = y + 'px'; moverDrag({ x, y }); if (u < 1) requestAnimationFrame(f); else res(); }; requestAnimationFrame(f); }); await espera(350); soltarDrag(); }),
    shade: () => guia(async () => { const b = bts.shade_v; const rb = b.getBoundingClientRect(), rs = root.getBoundingClientRect(); await mover((rb.left - rs.left) / k + 16, (rb.top - rs.top) / k + 16); await espera(200); abrirShade(); await espera(700); const v = abiertas.shade_v; const inp = v.querySelector('input'); for (const ch of 'cambia el fondo') { inp.value += ch; await espera(45); } await espera(300); v.querySelector('form').requestSubmit(); }),
    exe: () => guia(async () => { const o = iconos.find(x => x.a === 'exe' && !x.borrado); if (!o) return; await mover(parseFloat(o.el.style.left) + 42, parseFloat(o.el.style.top) + 28); await espera(250); seleccionar([o]); await espera(150); beer(o); }),
    inicio: () => guia(async () => { const rb = bts.inicio.getBoundingClientRect(), rs = root.getBoundingClientRect(); await mover((rb.left - rs.left) / k + 16, (rb.top - rs.top) / k + 16); await espera(200); alternarInicio(); await espera(1400); }),
  };
  return { demos, abrirShade };
};

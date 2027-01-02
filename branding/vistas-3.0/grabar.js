// Graba una página (con window.render(t) y window.DUR) cuadro a cuadro con la GPU y la pasa a ffmpeg.
// Uso: node grabar.js pagina.html salida.mp4 [fps] [ancho alto]   |   node grabar.js pagina.html cuadros:t1,t2 (PNGs)
const { chromium } = require('/home/telmop/dev/youtube/node_modules/playwright');
const { spawn } = require('child_process'); const path = require('path');
const [, , pag, sal, fpsA, wA, hA] = process.argv; const FPS = +(fpsA || 60), W = +(wA || 1920), H = +(hA || 1080);
(async () => {
  const b = await chromium.launch({ executablePath: '/usr/bin/google-chrome-stable', args: ['--use-angle=vulkan', '--enable-features=Vulkan', '--ignore-gpu-blocklist'] });
  const p = await b.newPage({ viewport: { width: W, height: H } });
  const errs = []; p.on('pageerror', e => errs.push(String(e))); p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
  await p.goto('file://' + path.resolve(pag)); await p.evaluate(() => document.fonts.ready);
  await p.waitForFunction(() => window.listo === true, null, { timeout: 20000 });
  if (sal.startsWith('cuadros:')) {
    for (const t of sal.slice(8).split(',')) { await p.evaluate(t => window.render(t), +t); await p.screenshot({ path: path.join(process.env.SALIDA || path.dirname(path.resolve(pag)), `cuadro-${path.basename(pag, '.html')}-${t}.png`) }); }
  } else {
    const DUR = await p.evaluate(() => window.DUR), N = Math.round(DUR * FPS);
    const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', String(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'slow', '-crf', '16', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', sal], { stdio: ['pipe', 'inherit', 'inherit'] });
    for (let i = 0; i < N; i++) { await p.evaluate(t => window.render(t), i / FPS); const buf = await p.screenshot({ type: 'png' }); if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r)); }
    ff.stdin.end(); await new Promise(r => ff.on('close', r));
  }
  console.log(errs.length ? 'ERRORES: ' + errs.join(' | ') : 'sin errores'); await b.close();
})();

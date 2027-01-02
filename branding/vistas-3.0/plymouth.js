// Cuadros del arranque (Plymouth) a partir de inicio.html?ply: la parte del centro, recortada, a 30 cuadros por segundo.
// Uso: node plymouth.js carpeta-de-salida
// Después: python3 plymouth-cuadros.py carpeta-de-salida ../../packages/quantum-branding/files/plymouth/quantum/cuadros
const { chromium } = require('/home/telmop/dev/youtube/node_modules/playwright');
const path = require('path'), fs = require('fs');
const FPS = 30;                                       // hasta que el logo queda completo: window.FIN (T_ENC + T_DIB) + 0,05 s
const LADO = 704, CX = 960, CY = 510;                // recorte (en la vista de 1920x1080): solo donde hay dibujo
(async () => {
  const out = path.resolve(process.argv[2]); fs.mkdirSync(out, { recursive: true });
  const b = await chromium.launch({ executablePath: '/usr/bin/google-chrome-stable', args: ['--use-angle=vulkan', '--enable-features=Vulkan', '--ignore-gpu-blocklist'] });
  const p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  const errs = []; p.on('pageerror', e => errs.push(String(e)));
  await p.goto('file://' + path.resolve(__dirname, 'inicio.html') + '?ply=1');
  await p.waitForFunction(() => window.listo === true, null, { timeout: 20000 });
  const FIN = await p.evaluate(() => window.FIN) + 0.05;
  const N = Math.ceil(FIN * FPS);
  for (let i = 0; i <= N; i++) {
    await p.evaluate(t => window.render(t), i / FPS);
    await p.screenshot({ path: path.join(out, `c${String(i).padStart(3, '0')}.png`), clip: { x: CX - LADO / 2, y: CY - LADO / 2, width: LADO, height: LADO } });
  }
  console.log(errs.length ? 'ERRORES: ' + errs.join(' | ') : `sin errores, ${N + 1} cuadros`); await b.close();
})();

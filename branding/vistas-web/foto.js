// node foto.js pagina.html salida-prefijo y1,y2,... [ancho alto]  → capturas a esas alturas de scroll (en % de la página o px si >1)
const { chromium } = require('/home/telmop/dev/youtube/node_modules/playwright');
const path = require('path');
const [, , pag, out, ys, aw, ah] = process.argv;
(async () => {
  const b = await chromium.launch({ executablePath: '/usr/bin/google-chrome-stable', headless: true, args: ['--use-angle=vulkan', '--enable-features=Vulkan', '--enable-gpu', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'] });
  const p = await b.newPage({ viewport: { width: +(aw || 1600), height: +(ah || 900) } });
  const errs = []; p.on('pageerror', e => errs.push(String(e))); p.on('console', m => { if (m.type() === 'error' || m.type() === 'warning') errs.push(m.text()); });
  await p.goto('file://' + path.resolve(pag)); await p.waitForTimeout(2600);
  let i = 0;
  for (const y of ys.split(',')) {
    await p.evaluate(y => { const Y = y <= 1 ? y * (document.documentElement.scrollHeight - innerHeight) : y; window.scrollTo(0, Y); }, +y);
    await p.waitForTimeout(1300);
    await p.screenshot({ path: `${out}-${String(i++).padStart(2, '0')}.jpg`, quality: 70 });
  }
  if (errs.length) console.log('ERRORES:\n' + [...new Set(errs)].join('\n'));
  await b.close();
})();

// node snap.js t1,t2,...  → cuadros de prueba en snaps/ + datos (END, SFX) en snaps/info.json
const { chromium } = require('/home/telmop/dev/youtube/node_modules/playwright');
const fs = require('fs'), path = require('path');
(async () => {
  let b; try { b = await chromium.launch(); } catch { b = await chromium.launch({ executablePath: '/usr/bin/google-chrome-stable' }); }
  const p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  const errs = []; p.on('pageerror', e => errs.push(String(e))); p.on('console', m => { if (m.type() === 'error') errs.push(m.text()); });
  await p.goto('file://' + path.join(__dirname, 'escena.html')); await p.evaluate(() => document.fonts.ready); await p.waitForFunction(() => window.__pend ? window.__pend() : true, null, { timeout: 30000 });
  fs.mkdirSync(path.join(__dirname, 'snaps'), { recursive: true });
  const info = await p.evaluate(() => ({ END: window.END, SFX: window.SFX, VOCES: window.VOCES || [], MOFF: window.MOFF || 0, MARCA: window.MARCA || null, TABS: window.TABS, SHOTT: window.SHOTT }));
  fs.writeFileSync(path.join(__dirname, 'snaps/info.json'), JSON.stringify(info));
  for (const t of (process.argv[2] || '').split(',').filter(Boolean)) {
    await p.evaluate(t => window.seek(t), +t);
    await p.screenshot({ path: path.join(__dirname, `snaps/${(+t).toFixed(2).padStart(7, '0')}.jpg`), type: 'jpeg', quality: 80 });
  }
  console.log('END', info.END, 'SFX', info.SFX.length, errs.length ? 'ERRORES: ' + errs.join(' | ') : 'sin errores');
  await b.close();
})();

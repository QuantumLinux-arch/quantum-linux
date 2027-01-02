// Graba escena.html cuadro por cuadro y lo pasa a ffmpeg.
// Uso: node render.js [fps] [segundos_preview]   (sin args: 30 fps, video completo)
const { chromium } = require('/home/telmop/dev/youtube/node_modules/playwright');
const { spawn } = require('child_process');
const path = require('path');

const FPS = +(process.argv[2] || 30);
const ONLY = process.argv[3] ? +process.argv[3] : null;
const dir = __dirname;

(async () => {
  let browser;
  try { browser = await chromium.launch(); }
  catch { browser = await chromium.launch({ executablePath: '/usr/bin/google-chrome-stable' }); }
  const page = await browser.newPage({ viewport: { width: 1920, height: 1080 } });
  await page.goto('file://' + path.join(dir, 'escena.html'));
  await page.evaluate(() => document.fonts.ready); await page.waitForFunction(() => window.__pend ? window.__pend() : true, null, { timeout: 30000 });
  const END = ONLY || await page.evaluate(() => window.END);
  const N = Math.round(END * FPS);
  const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-framerate', String(FPS), '-i', '-',
    '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p', path.join(dir, 'video_mudo.mp4')],
    { stdio: ['pipe', 'inherit', 'inherit'] });
  for (let i = 0; i < N; i++) {
    await page.evaluate(t => window.seek(t), i / FPS);
    const buf = await page.screenshot({ type: 'jpeg', quality: 93 });
    if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
    if (i % 150 === 0) console.log(`cuadro ${i}/${N}`);
  }
  ff.stdin.end();
  await new Promise(r => ff.on('close', r));
  await browser.close();
  console.log('listo', N, 'cuadros');
})();

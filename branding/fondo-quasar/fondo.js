// Fondo de la 3.0 «Quásar»: renderiza quasar3.frag (paleta brasa = rojo) con WebGL2 en Chromium sin ventana.
//   node fondo.js png  [ancho alto]   → quasar.png (por defecto 3840x2160)
//   node fondo.js mp4  [ancho alto]   → cuadros PNG por stdout para ffmpeg (bucle de 12 s a 30 fps)
const { chromium } = require('/home/telmop/dev/youtube/node_modules/playwright');
const fs = require('fs'), path = require('path');
const [, , modo, aw, ah] = process.argv;
const W = +(aw || 3840), H = +(ah || 2160), PAL = 1, T0 = 0.15;
const html = `<!doctype html><html><body style="margin:0;background:#000"><canvas id=c width=${W} height=${H}></canvas><script>
const gl=document.getElementById('c').getContext('webgl2',{preserveDrawingBuffer:true});
const vs='#version 300 es\\nin vec2 p;void main(){gl_Position=vec4(p,0.,1.);}';
const fs=${JSON.stringify(fs.readFileSync(path.join(__dirname, 'quasar3.frag'), 'utf8'))};
function sh(t,s){const x=gl.createShader(t);gl.shaderSource(x,s);gl.compileShader(x);if(!gl.getShaderParameter(x,gl.COMPILE_STATUS))throw new Error(gl.getShaderInfoLog(x));return x;}
const pr=gl.createProgram();gl.attachShader(pr,sh(gl.VERTEX_SHADER,vs));gl.attachShader(pr,sh(gl.FRAGMENT_SHADER,fs));gl.linkProgram(pr);gl.useProgram(pr);
const b=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,b);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-1,-1,1,-1,-1,1,1,1]),gl.STATIC_DRAW);
const l=gl.getAttribLocation(pr,'p');gl.enableVertexAttribArray(l);gl.vertexAttribPointer(l,2,gl.FLOAT,false,0,0);
window.draw=(t)=>{gl.uniform2f(gl.getUniformLocation(pr,'uRes'),${W},${H});gl.viewport(0,0,${W},${H});gl.uniform1i(gl.getUniformLocation(pr,'uPal'),${PAL});gl.uniform1f(gl.getUniformLocation(pr,'uT'),t);gl.drawArrays(gl.TRIANGLE_STRIP,0,4);gl.finish();};
</script></body></html>`;
(async () => {
  const b = await chromium.launch({ executablePath: '/usr/bin/google-chrome-stable', headless: true, args: (process.env.GL === 'cpu' ? ['--use-gl=angle', '--use-angle=swiftshader'] : ['--use-angle=vulkan', '--enable-features=Vulkan', '--enable-gpu', '--ignore-gpu-blocklist']).concat(['--ignore-gpu-blocklist']) });
  const p = await b.newPage({ viewport: { width: W, height: H } });
  const errs = []; p.on('pageerror', e => errs.push(String(e)));
  await p.setContent(html);
  if (errs.length) { console.error(errs.join('\n')); process.exit(1); }
  if (modo === 'png') {
    await p.evaluate(t => window.draw(t), T0);
    await p.screenshot({ path: path.join(__dirname, 'quasar.png'), timeout: 0 });
    console.error('quasar.png', W, H);
  } else {
    const n = 12 * 30;
    for (let f = 0; f < n; f++) {
      await p.evaluate(t => window.draw(t), (T0 + f / n) % 1);
      process.stdout.write(await p.screenshot({ type: 'png', timeout: 0 }));
      if (f % 30 === 0) console.error('cuadro', f, '/', n);
    }
  }
  await b.close();
})();

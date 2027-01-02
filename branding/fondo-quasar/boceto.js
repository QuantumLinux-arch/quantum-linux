// Bocetos del fondo «Quásar». Renderiza quasar.frag con WebGL2 en Chromium sin ventana.
//   node boceto.js png                → a-chorros.png, b-lente.png, c-faro.png, d-galaxia.png (1920x1080)
//   node boceto.js mp4 <var> <seg>    → cuadros crudos por stdout para ffmpeg (bucle de 12 s)
const { chromium } = require('/home/telmop/dev/youtube/node_modules/playwright');
const fs = require('fs'), path = require('path');
const NOMBRES = (process.env.NAMES || 'a-chorros,b-lente,c-faro,d-galaxia').split(',');
const html = `<!doctype html><html><body style="margin:0;background:#000"><canvas id=c width=${process.env.RW||1920} height=${process.env.RH||1080}></canvas><script>
const gl=document.getElementById('c').getContext('webgl2',{preserveDrawingBuffer:true});
const vs='#version 300 es\\nin vec2 p;void main(){gl_Position=vec4(p,0.,1.);}';
const fs=${JSON.stringify(fs.readFileSync(path.join(__dirname, process.env.FRAG || 'quasar.frag'), 'utf8'))};
function sh(t,s){const x=gl.createShader(t);gl.shaderSource(x,s);gl.compileShader(x);if(!gl.getShaderParameter(x,gl.COMPILE_STATUS))throw new Error(gl.getShaderInfoLog(x));return x;}
const pr=gl.createProgram();gl.attachShader(pr,sh(gl.VERTEX_SHADER,vs));gl.attachShader(pr,sh(gl.FRAGMENT_SHADER,fs));gl.linkProgram(pr);gl.useProgram(pr);
const b=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,b);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-1,-1,1,-1,-1,1,1,1]),gl.STATIC_DRAW);
const l=gl.getAttribLocation(pr,'p');gl.enableVertexAttribArray(l);gl.vertexAttribPointer(l,2,gl.FLOAT,false,0,0);
window.draw=(v,t)=>{gl.uniform2f(gl.getUniformLocation(pr,'uRes'),${process.env.RW||1920},${process.env.RH||1080});gl.viewport(0,0,${process.env.RW||1920},${process.env.RH||1080});gl.uniform1i(gl.getUniformLocation(pr,'uVar'),v);gl.uniform1i(gl.getUniformLocation(pr,'uPal'),v);gl.uniform1f(gl.getUniformLocation(pr,'uT'),t);gl.drawArrays(gl.TRIANGLE_STRIP,0,4);gl.finish();};
</script></body></html>`;
(async () => {
  const b = await chromium.launch({ executablePath: '/usr/bin/google-chrome-stable', args: ['--use-gl=angle', '--use-angle=swiftshader', '--ignore-gpu-blocklist'] });
  const p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  const errs = []; p.on('pageerror', e => errs.push(String(e)));
  await p.setContent(html);
  if (errs.length) { console.error(errs.join('\n')); process.exit(1); }
  const [, , modo, v, seg] = process.argv;
  if (modo === 'png') {
    for (let i = 0; i < NOMBRES.length; i++) { await p.evaluate(([v, t]) => window.draw(v, t), [i, 0.15]); await p.screenshot({ path: path.join(__dirname, NOMBRES[i] + '.png') }); console.error(NOMBRES[i]); }
  } else {
    const n = Math.round(+(seg || 12) * 30);
    for (let f = 0; f < n; f++) { await p.evaluate(([v, t]) => window.draw(v, t), [+v, (f / 30 / 12) % 1]); process.stdout.write(await p.screenshot({ type: 'png', clip: { x: 0, y: 0, width: +(process.env.RW || 1920), height: +(process.env.RH || 1080) } })); }
  }
  await b.close();
})();

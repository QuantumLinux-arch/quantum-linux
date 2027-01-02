const { chromium } = require('/home/telmop/dev/youtube/node_modules/playwright');
(async()=>{const b=await chromium.launch({executablePath:'/usr/bin/google-chrome-stable'});
 for(const [sc,f] of [[1,'kofi-1200x630.png'],[2,'kofi-2400x1260.png']]){const p=await b.newPage({viewport:{width:1200,height:630},deviceScaleFactor:sc});
  await p.goto('file://'+__dirname+'/tarjeta.html');await p.evaluate(()=>document.fonts.ready);await p.waitForTimeout(300);await p.screenshot({path:__dirname+'/'+f});}
 await b.close();})();

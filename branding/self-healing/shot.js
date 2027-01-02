const { chromium } = require('/home/telmop/dev/youtube/node_modules/playwright');
(async()=>{let b;try{b=await chromium.launch();}catch{b=await chromium.launch({executablePath:'/usr/bin/google-chrome-stable'});}
const p=await b.newPage({viewport:{width:1920,height:1080}});await p.goto('file://'+__dirname+'/boceto.html');await p.evaluate(()=>document.fonts.ready);await p.waitForTimeout(300);
await p.screenshot({path:__dirname+'/boceto.png'});await b.close();})();

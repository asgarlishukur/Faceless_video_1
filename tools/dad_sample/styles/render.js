const { chromium } = require('playwright'); const fs=require('fs');
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1920,height:1080}});
for (const f of process.argv.slice(2)){
 const svg=fs.readFileSync(f,'utf8');
 fs.writeFileSync('/home/user/styles/_t.html',`<html><head><style>@font-face{font-family:Nunito;font-weight:800;src:url(file:///home/user/repo/assets/fonts/Nunito-ExtraBold.ttf)}@font-face{font-family:Nunito;font-weight:600;src:url(file:///home/user/repo/assets/fonts/Nunito-SemiBold.ttf)}@font-face{font-family:Baloo;src:url(file:///home/user/repo/assets/fonts/Baloo2-ExtraBold.ttf)}body{margin:0}</style></head><body>${svg}</body></html>`);
 await p.goto('file:///home/user/styles/_t.html'); await p.evaluate(()=>document.fonts.ready); await p.waitForTimeout(200); await p.screenshot({path:f.replace('.svg','.png')});}
await b.close();})();

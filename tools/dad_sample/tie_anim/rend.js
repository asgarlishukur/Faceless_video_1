const { chromium } = require('playwright'); const fs=require('fs');
(async()=>{const dir=process.argv[2];const b=await chromium.launch();const p=await b.newPage({viewport:{width:1920,height:1080}});
fs.writeFileSync('/home/user/tie/_r.html',`<html><head><style>@font-face{font-family:Nunito;font-weight:800;src:url(file:///home/user/repo/assets/fonts/Nunito-ExtraBold.ttf)}@font-face{font-family:Nunito;font-weight:600;src:url(file:///home/user/repo/assets/fonts/Nunito-SemiBold.ttf)}@font-face{font-family:Baloo;src:url(file:///home/user/repo/assets/fonts/Baloo2-ExtraBold.ttf)}body{margin:0}</style></head><body><div id="c"></div><span style="font-family:Nunito;font-weight:800">.</span><span style="font-family:Nunito;font-weight:600">.</span><span style="font-family:Baloo">.</span></body></html>`);
await p.goto('file:///home/user/tie/_r.html');await p.evaluate(()=>document.fonts.ready);
const fs2=fs.readdirSync(dir).filter(f=>f.endsWith('.svg')).sort();
for(const f of fs2){await p.evaluate(s=>{document.getElementById('c').innerHTML=s},fs.readFileSync(dir+'/'+f,'utf8'));await p.screenshot({path:dir+'/'+f.replace('.svg','.png')});}
await b.close();})();

// node bench.cjs JOB variant n
const http=require('http'),fs=require('fs'),path=require('path');const root=path.join(__dirname,'..','..'),three=path.join(root,'render3d','node_modules','three'),{chromium}=require(path.join(root,'render3d','node_modules','playwright'));
const [job,variant,n,save]=process.argv.slice(2);const types={'.html':'text/html','.js':'text/javascript','.json':'application/json','.ttf':'font/ttf'};
const V=variant.split(',');
const srv=http.createServer((q,r)=>{const u=decodeURIComponent(q.url.split('?')[0]),f=u.startsWith('/three/')?path.join(three,u.slice(7)):u.startsWith('/job/')?path.join(job,u.slice(5)):path.join(root,u);
fs.readFile(f,(e,d)=>{if(!e&&u.endsWith('play.js')){d=d.toString();
 if(V.includes('noaa'))d=d.replace('antialias: true','antialias: false');
 if(V.includes('pcf'))d=d.replace('THREE.PCFSoftShadowMap','THREE.PCFShadowMap');
 if(V.includes('noshadow'))d=d.replace('gl.shadowMap.enabled = true','gl.shadowMap.enabled = false');
 d=d.replace('gl.render(s, cam); g.set','const q0=performance.now(); gl.render(s, cam); if(window.fin){gl.getContext().finish();const px=new Uint8Array(4);gl.getContext().readPixels(0,0,1,1,6408,5121,px);} window.tr=(window.tr||0)+performance.now()-q0; window.info=[gl.info.render.calls,gl.info.render.triangles]; g.set');
 d=d.replace("window.frame = (t, q = .94) => { f(t); return out.toDataURL('image/jpeg', q); }","window.frame = (t, q = .94) => { window.fin=1;const a=performance.now(); f(t); const im=g.getImageData(0,0,1,1); const b=performance.now(); const o=out.toDataURL('image/jpeg', q); window.tj=(window.tj||0)+performance.now()-b; window.ta=(window.ta||0)+performance.now()-a; return o; }");}
 r.writeHead(e?404:200,{'content-type':types[path.extname(f)]||'application/octet-stream'});r.end(d);});}).listen(0,'127.0.0.1',async()=>{
 const args=(process.env.ARGS||'--use-angle=swiftshader --enable-unsafe-swiftshader --ignore-gpu-blocklist').split(' ');
 const br=await chromium.launch({args,...(process.env.CHANNEL?{channel:process.env.CHANNEL}:{})}),p=await br.newPage();p.on('pageerror',e=>{console.log(e.message);process.exit(1)});
 await p.goto(`http://127.0.0.1:${srv.address().port}/render3d/play.html?scale=1`);await p.waitForFunction('window.ready',null,{timeout:180000});
 await p.evaluate(()=>{window.frame(1);window.tr=window.tj=window.ta=0});
 const t0=Date.now();for(let i=0;i<+n;i++){const s=await p.evaluate(x=>window.frame(x),1+i/30);if(save&&i==5)fs.writeFileSync(save,Buffer.from(s.split(',')[1],'base64'));}
 const ren=await p.evaluate(()=>{const c=document.createElement('canvas').getContext('webgl2'),e=c.getExtension('WEBGL_debug_renderer_info');return c.getParameter(e?37446:7937)});const w=Date.now()-t0,r=await p.evaluate('[tr,tj,ta,info]');console.log(path.basename(job),variant,'ms/frame',(w/n).toFixed(0),'gl',(r[0]/n).toFixed(0),'jpeg',(r[1]/n).toFixed(0),'js total',(r[2]/n).toFixed(0),ren.slice(0,90));process.exit(0)});

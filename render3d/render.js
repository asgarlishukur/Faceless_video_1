// node render.js stills OUT t1,t2,... [scale] | node render.js film OUT.mp4 [fps] [workers]
const { chromium } = require('playwright'), http = require('http'), fs = require('fs'), path = require('path'), { spawn, execFileSync } = require('child_process');
const root = path.join(__dirname, '..'), three = process.env.THREE_DIR, work = process.env.WORK_DIR || '/tmp/k3d/work';
const types = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.ttf': 'font/ttf' };
fs.mkdirSync(work, { recursive: true });
{ // loudness of the voice, 30 values per second, for lip movement
  const raw = execFileSync('ffmpeg', ['-v', 'error', '-i', path.join(root, 'samples/clip.m4a'), '-af', 'highpass=f=250,lowpass=f=3500', '-ac', '1', '-ar', '12000', '-f', 's16le', '-'], { maxBuffer: 1 << 28 }), n = 400, a = [];
  for (let i = 0; i * n * 2 + n * 2 <= raw.length; i++) { let s = 0; for (let k = 0; k < n; k++) s += raw.readInt16LE((i * n + k) * 2) ** 2; a.push(Math.sqrt(s / n)); }
  const top = [...a].sort((x, y) => x - y)[Math.floor(a.length * .95)]; fs.writeFileSync(path.join(work, 'amp.json'), JSON.stringify(a.map((v) => +Math.min(1, v / top).toFixed(3))));
}
const srv = http.createServer((q, r) => {
  const u = decodeURIComponent(q.url.split('?')[0]), f = u.startsWith('/three/') ? path.join(three, u.slice(7)) : u.startsWith('/work/') ? path.join(work, u.slice(6)) : path.join(root, u);
  fs.readFile(f, (e, d) => { r.writeHead(e ? 404 : 200, { 'content-type': types[path.extname(f)] || 'application/octet-stream' }); r.end(d); });
}).listen(0, async () => {
  const [mode, out, a, b] = process.argv.slice(2), url = `http://localhost:${srv.address().port}/render3d/index.html`;
  const open = async (scale) => { const br = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }), p = await br.newPage(); p.on('console', (m) => /error/i.test(m.type()) && console.log(m.text())); p.on('requestfailed', (r) => console.log('FAIL', r.url())); p.on('response', (r) => r.status() > 399 && console.log(r.status(), r.url())); p.on('pageerror', (e) => { console.log('PAGE', e.message, e.stack); process.exit(1); }); await p.goto(`${url}?scale=${scale}`); await p.waitForFunction('window.ready', null, { timeout: 180000 }); return [br, p]; };
  const grab = async (p, t) => Buffer.from((await p.evaluate((x) => window.frame(x), t)).split(',')[1], 'base64');
  if (mode === 'stills') {
    fs.mkdirSync(out, { recursive: true }); const [br, p] = await open(+(b || .5)); let i = 0, t0 = Date.now();
    for (const t of a.split(',')) fs.writeFileSync(path.join(out, String(i++).padStart(3, '0') + '.jpg'), await grab(p, +t));
    console.log(i, 'stills', ((Date.now() - t0) / i / 1000).toFixed(2), 's each'); await br.close();
  } else {
    const fps = +(a || 30), n = +(b || 3), dir = path.join(work, 'frames'); fs.mkdirSync(dir, { recursive: true }); let next = 0, total = 0; const t0 = Date.now();
    await Promise.all(Array.from({ length: n }, async () => { const [br, p] = await open(1); total ||= Math.floor(await p.evaluate('window.DUR') * fps); for (let i; (i = next++) < total;) { const f = path.join(dir, String(i).padStart(5, '0') + '.jpg'); if (fs.existsSync(f)) continue; fs.writeFileSync(f + '.tmp', await grab(p, i / fps)); fs.renameSync(f + '.tmp', f); if (i % 60 === 0) console.log(i, '/', total, ((Date.now() - t0) / 1000).toFixed(0) + 's'); } await br.close(); }));
    const d = total / fps; await new Promise((ok) => spawn('ffmpeg', ['-v', 'error', '-y', '-framerate', fps, '-i', path.join(dir, '%05d.jpg'), '-i', path.join(root, 'samples/clip.m4a'), '-t', d, '-af', `afade=t=out:st=${(d - 0.35).toFixed(2)}:d=0.35`, '-c:v', 'libx264', '-crf', '17', '-preset', 'medium', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', out], { stdio: 'inherit' }).on('close', ok));
  }
  srv.close(); process.exit(0);
});

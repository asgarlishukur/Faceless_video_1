// node render_scene.js video JOBDIR OUT.mp4 [scale] | stills JOBDIR OUTDIR t1,t2,... [scale] | sheet JOBDIR OUT.jpg
// JOBDIR holds job.json (+ map.png), written by studio/render/three_d.py. Frames are piped straight into ffmpeg.
const http = require('http'), fs = require('fs'), path = require('path'), { spawn } = require('child_process');
const root = path.join(__dirname, '..'), three = process.env.THREE_DIR || path.join(__dirname, 'node_modules', 'three'), { chromium } = require('playwright');
const [mode, job, out, a, b] = process.argv.slice(2), types = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.ttf': 'font/ttf', '.png': 'image/png' };
const die = (m) => { console.error(m); process.exit(1); };
if (!fs.existsSync(path.join(three, 'build', 'three.module.js'))) die(`three.js not found in ${three}: run "npm ci" in render3d/`);
// The picture is drawn by the processor. Chromium's own way (SwiftShader) is the default; Mesa's lavapipe draws the same picture 2-3 times faster on
// GitHub's machines (measured 2026-12-29), so it is used wherever `mesa-vulkan-drivers` is installed. If it does not start, Chromium falls back by itself.
const icd = '/usr/share/vulkan/icd.d', lvp = process.env.RENDER3D_GL === 'swiftshader' || !fs.existsSync(icd) ? null : fs.readdirSync(icd).find((f) => f.startsWith('lvp_icd'));
const GL = lvp ? { args: ['--use-angle=vulkan', '--enable-features=Vulkan', '--disable-vulkan-surface', '--ignore-gpu-blocklist'], env: { ...process.env, VK_ICD_FILENAMES: path.join(icd, lvp) } }
  : { args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] };
const srv = http.createServer((q, r) => {
  const u = decodeURIComponent(q.url.split('?')[0]), f = u.startsWith('/three/') ? path.join(three, u.slice(7)) : u.startsWith('/job/') ? path.join(job, u.slice(5)) : path.join(root, u);
  fs.readFile(f, (e, d) => { r.writeHead(e ? 404 : 200, { 'content-type': types[path.extname(f)] || 'application/octet-stream' }); r.end(d); });
}).listen(0, '127.0.0.1', async () => {
  try {
    const br = await chromium.launch(GL), p = await br.newPage(), scale = +((mode === 'stills' ? b : a) || 1);
    p.on('pageerror', (e) => die('PAGE ' + e.message + '\n' + e.stack)); p.on('console', (m) => m.type() === 'error' && !/favicon/.test(m.text() + m.location().url) && console.error(m.text(), m.location().url));
    await p.goto(`http://127.0.0.1:${srv.address().port}/render3d/play.html?scale=${scale}`); await p.waitForFunction('window.ready', null, { timeout: 180000 });
    const buf = (s) => Buffer.from(s.split(',')[1], 'base64'), grab = async (t) => buf(await p.evaluate((x) => window.frame(x), t));
    if (mode === 'names') console.log(JSON.stringify(await p.evaluate('window.names')));
    else if (mode === 'sheet') fs.writeFileSync(out, buf(await p.evaluate('window.sheet()')));
    else if (mode === 'stills') { fs.mkdirSync(out, { recursive: true }); let i = 0; for (const t of a.split(',')) fs.writeFileSync(path.join(out, String(i++).padStart(3, '0') + '.jpg'), await grab(+t)); }
    else {
      const J = JSON.parse(fs.readFileSync(path.join(job, 'job.json'))), n = Math.max(1, Math.round(J.duration * J.fps)), tmp = out + '.part.mp4';
      const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-c:v', 'mjpeg', '-framerate', J.fps, '-i', '-', '-vf', 'scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-g', '60', '-movflags', '+faststart', tmp], { stdio: ['pipe', 'inherit', 'inherit'] });
      const done = new Promise((ok) => ff.on('close', ok)); ff.stdin.on('error', () => {});
      const layout = await p.evaluate('window.layout()');
      for (let i = 0; i < n; i++) if (!ff.stdin.write(await grab(i / J.fps))) await new Promise((ok) => ff.stdin.once('drain', ok));
      ff.stdin.end(); if (await done) die('ffmpeg failed'); fs.renameSync(tmp, out); console.log(JSON.stringify({ frames: n, layout }));
    }
    await br.close(); process.exit(0);
  } catch (e) { die(e.stack || String(e)); }
});

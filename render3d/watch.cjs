// Preloaded by studio/render/three_d.py (node -r). A headless browser sometimes hangs in the middle of a scene on GitHub's machines:
// no new frame reached ffmpeg for 6 minutes -> stop with an error, and the caller renders the scene again.
// (Not a *.js file on purpose: the hash of the finished scenes covers *.js, and this file does not change the picture.)
// It also counts the frames and the hangs into STUDIO_WATCH_DIR, where tools/guard.py reads them (Telegram, 5-minute checks).
const fs = require('fs'), path = require('path'), cp = require('child_process'), spawn = cp.spawn, LIMIT = +(process.env.STALL_MS || 360000), DIR = process.env.STUDIO_WATCH_DIR;
const note = (name, text) => { try { if (DIR) fs.writeFileSync(path.join(DIR, `${name}-${process.pid}`), text); } catch {} };
cp.spawn = (cmd, ...a) => {
  const c = spawn(cmd, ...a);
  if (cmd === 'ffmpeg') {
    let last = Date.now(), n = 0, said = 0; const w = c.stdin.write.bind(c.stdin);
    c.stdin.write = (...x) => { last = Date.now(); n++; if (last - said > 2000) { said = last; note('frames', String(n)); } return w(...x); };
    const t = setInterval(() => { if (Date.now() - last > LIMIT) { note('hung', '1'); console.error(`no new frame for ${LIMIT / 1000} s`); process.exit(1); } }, Math.min(5000, LIMIT));
    c.on('close', () => clearInterval(t));
  }
  return c;
};

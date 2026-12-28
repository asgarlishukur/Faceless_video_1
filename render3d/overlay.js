// 2D graphics on top of the 3D picture: brass plates, paper slips and the word-by-word captions. Everything stays inside the middle 1440 px (Shorts crop).
import { clamp, smooth } from './kit.js';

export const pop = (t, a, b) => t < a || t > b ? 0 : smooth(a, a + .16, t) * smooth(b, b - .12, t);
/** Words [{ x: text, a: start, b: end }] -> caption lines. */
export function captionLines(words) {
  const caps = []; let c = [];
  for (const w of words) { c.push(w); if (/[.!?:,]$/.test(w.x) || c.map((q) => q.x).join(' ').length > 19) { caps.push(c); c = []; } }
  if (c.length) caps.push(c);
  for (let i = caps.length - 1; i > 0; i--) if (caps[i].length === 1 && caps[i][0].x.length < 9 && !/[.!?]$/.test(caps[i - 1].at(-1).x)) { caps[i - 1].push(...caps[i]); caps.splice(i, 1); }
  return caps;
}
export function overlay(g, W, PR) {
  const type = (s, size, f = 'Alfa', al = 'center') => { g.font = `${size}px ${f}`; g.textAlign = al; g.textBaseline = 'middle'; };
  const drop = (blur, a = .5) => { g.shadowColor = `rgba(0,0,0,${a})`; g.shadowBlur = blur * PR; g.shadowOffsetY = 8 * PR; };
  /** Engraved brass plate that slides down on two chains. */
  function plate(k, s, { x = W / 2, y = 120, size = 70, sub, bare } = {}) {
    if (k <= .01) return; type(s, size); const w = Math.max(g.measureText(s).width, 200) + size * 1.5, h = size * 1.55 + (sub ? size * .62 : 0), oy = (k - 1) * (y + h);
    g.save(); g.translate(x, y + oy); g.strokeStyle = '#8A6420'; g.lineWidth = 6; if (!bare) for (const s1 of [-1, 1]) { g.setLineDash([12, 7]); g.beginPath(); g.moveTo(s1 * w * .36, -h / 2 + 8); g.lineTo(s1 * w * .36, -y - 400); g.stroke(); } g.setLineDash([]);
    g.save(); drop(26); const q = g.createLinearGradient(-w / 2, -h / 2, w / 2, h / 2); [[0, '#C98F2E'], [.3, '#F3CF7A'], [.55, '#D9A441'], [.8, '#F0C566'], [1, '#B47A22']].forEach(([o, c]) => q.addColorStop(o, c)); g.fillStyle = q; g.beginPath(); g.roundRect(-w / 2, -h / 2, w, h, 12); g.fill(); g.restore();
    g.strokeStyle = 'rgba(74,44,10,.75)'; g.lineWidth = 4; g.strokeRect(-w / 2 + 14, -h / 2 + 14, w - 28, h - 28); for (const a of [-1, 1]) for (const b of [-1, 1]) { g.fillStyle = '#7A5218'; g.beginPath(); g.arc(a * (w / 2 - 14), b * (h / 2 - 14), 7, 0, 7); g.fill(); }
    type(s, size); const yy = sub ? -size * .28 : size * .05; g.fillStyle = 'rgba(255,240,200,.7)'; g.fillText(s, 0, yy + 3); g.fillStyle = '#3A2208'; g.fillText(s, 0, yy); if (sub) { type(sub, size * .5, 'Zilla'); g.fillText(sub, 0, size * .62); } g.restore();
  }
  /** Spoken line of another person: a typed paper slip. */
  function slip(t, a, b, s, { x, y, size = 54, rot = -.03, red = false } = {}) {
    const k = pop(t, a, b); if (k <= .01) return; const n = Math.ceil(clamp((t - a) / Math.min(.55, (b - a) * .5)) * s.length); type(s, size, 'Zilla'); const w = g.measureText(s).width + 90, h = size * 1.9;
    g.save(); g.translate(x, y + (1 - k) * 40); g.rotate(rot); g.globalAlpha = k; g.save(); drop(24, .45); g.fillStyle = '#F1E4C6'; g.beginPath(); g.moveTo(-w / 2, -h / 2); const m = Math.round(w / 22); g.lineTo(w / 2, -h / 2); const z = Math.round(h / 16); for (let i = 1; i <= z; i++) g.lineTo(w / 2 + (i % 2 ? 9 : 0), -h / 2 + i * h / z); g.lineTo(-w / 2, h / 2); for (let i = 1; i <= z; i++) g.lineTo(-w / 2 - (i % 2 ? 9 : 0), h / 2 - i * h / z); g.closePath(); g.fill(); g.restore();
    g.fillStyle = red ? '#A32A1E' : '#2B4A6A'; g.fillRect(-w / 2 + 16, -h / 2 + 10, w - 32, 5); g.fillRect(-w / 2 + 16, h / 2 - 15, w - 32, 5); type(s, size, 'Zilla', 'left'); g.fillStyle = red ? '#A32A1E' : '#2A1B12'; g.fillText(s.slice(0, n), -w / 2 + 45, 3); g.restore();
  }
  /** Captions: no box, big slab letters; each word lights up in scarf yellow as it is said. */
  function captions(t, caps) {
    const i = caps.findLastIndex((q) => t >= q[0].a - .05); if (i < 0) return; const c = caps[i], sp = 24, wide = (z) => { type('', z, 'Alfa', 'left'); return c.map((w) => g.measureText(w.x.replace(/[.,:]$/, '')).width); }; let size = 74, ws = wide(size); const all = ws.reduce((p, q) => p + q, 0) + sp * (c.length - 1); if (all > 1360) ws = wide(size = 74 * 1360 / all); let x = W / 2 - (ws.reduce((p, q) => p + q, 0) + sp * (c.length - 1)) / 2;
    c.forEach((w, n) => { const s = w.x.replace(/[.,:]$/, ''), said = t >= w.a - .04, now = said && t < (c[n + 1]?.a ?? 1e9) - .04, up = now ? 8 * Math.sin(clamp((t - w.a + .04) / .2) * Math.PI) : 0; g.lineJoin = 'round'; g.lineWidth = 16; g.strokeStyle = 'rgba(8,16,20,.92)'; g.strokeText(s, x, 985 - up); g.fillStyle = now ? '#FFC928' : said ? '#FBF1DC' : '#B9B4A6'; g.fillText(s, x, 985 - up); x += ws[n] + sp; });
  }
  return { type, drop, plate, slip, captions };
}

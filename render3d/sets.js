// Sets as museum miniatures: every place is a cut-open model on a round walnut base in a dark room.
import * as THREE from 'three';
import { V, mat, mesh, box, cyl, ball, tube, lathe, canvasTex, rnd, dynamo, bulb, clock } from './kit.js';
import { Character } from './people.js';
import { PASSERS } from './look.js';

const brass = () => mat('#D9A441', { roughness: .3, metalness: .6 }), WALNUT = '#4E2C1C';
const skyTex = canvasTex(1024, 512, (g, w, h) => {
  const q = g.createLinearGradient(0, 0, 0, h); q.addColorStop(0, '#07141C'); q.addColorStop(.45, '#0F2E38'); q.addColorStop(.62, '#1B4A50'); q.addColorStop(1, '#0A1A20'); g.fillStyle = q; g.fillRect(0, 0, w, h);
});
/** Dark room, warm lamp from the front, cool light from behind, floating gold dust, round base with a brass year plate. */
function room({ R = 3.5, key = 3.1, year = '1884', size = 4.4 } = {}) {
  const s = new THREE.Scene(); s.environmentIntensity = .30;
  const sky = new THREE.Mesh(new THREE.SphereGeometry(30, 40, 24), new THREE.MeshBasicMaterial({ map: skyTex, side: THREE.BackSide })); s.add(sky);
  s.add(new THREE.HemisphereLight('#BFE0E6', '#5A3A2A', .8));
  const k = s.keyLight = new THREE.DirectionalLight('#FFE0B0', key); k.position.set(3.0, 5.6, 4.6); k.target.position.set(0, .7, 0); s.add(k, k.target); k.castShadow = true; k.shadow.mapSize.set(2048, 2048); k.shadow.radius = 6; k.shadow.bias = -.0004; k.shadow.normalBias = .025; Object.assign(k.shadow.camera, { left: -size, right: size, top: size, bottom: -size, near: .5, far: 22 });
  const f = new THREE.DirectionalLight('#5FD0D8', 1.5); f.position.set(-4.5, 3.2, -3.6); s.add(f); const f2 = new THREE.DirectionalLight('#FFB070', .5); f2.position.set(-4, 2, 5); s.add(f2);
  s.model = new THREE.Group(); s.add(s.model); const m = s.model;
  const pts = [[0, 0], [R, 0], [R + .06, -.03], [R + .06, -.12], [R + .16, -.2], [R + .2, -.32], [R + .34, -.4], [R + .36, -.55], [0, -.55]].map(([x, y]) => new THREE.Vector2(x, y));
  mesh(new THREE.LatheGeometry(pts, 96), mat(WALNUT, { roughness: .35 }), m, [0, -.012, 0]); mesh(new THREE.TorusGeometry(R + .11, .03, 12, 120), brass(), m, [0, -.15, 0], [Math.PI / 2, 0, 0]);
  const pl = new THREE.MeshStandardMaterial({ roughness: .35, metalness: .45, map: canvasTex(512, 128, (g) => { g.fillStyle = '#E0B055'; g.fillRect(0, 0, 512, 128); g.strokeStyle = '#6A4414'; g.lineWidth = 8; g.strokeRect(12, 12, 488, 104); g.fillStyle = '#3A2208'; g.font = '84px Alfa'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(year, 256, 70); }) });
  const plate = mesh(new THREE.BoxGeometry(1.0, .25, .03), [pl, pl, pl, pl, pl, pl], m, [0, -.33, R + .30], [-.35, 0, 0]); plate.castShadow = false;
  const table = mesh(new THREE.CircleGeometry(16, 60), new THREE.MeshStandardMaterial({ color: '#0A181D', roughness: 1, envMapIntensity: .2 }), s, [0, -.57, 0], [-Math.PI / 2, 0, 0]); table.castShadow = false;
  const n = 260, r = rnd(5), p = new Float32Array(n * 3); for (let i = 0; i < n; i++) p.set([(r() - .5) * 16, r() * 6 - .3, (r() - .5) * 12 - 1], i * 3);
  const dg = new THREE.BufferGeometry(); dg.setAttribute('position', new THREE.BufferAttribute(p, 3)); s.dust = new THREE.Points(dg, new THREE.PointsMaterial({ color: '#FFD890', size: .022, transparent: true, opacity: .6, depthWrite: false })); s.add(s.dust); return s;
}
const paint = (w, h, base, draw, o = {}) => new THREE.MeshStandardMaterial({ roughness: .9, map: canvasTex(w, h, (g) => { g.fillStyle = base; g.fillRect(0, 0, w, h); draw?.(g, w, h); }), ...o });
const fade = (g, x0, y0, x1, y1, a, w, h) => { const q = g.createLinearGradient(x0, y0, x1, y1); q.addColorStop(0, `rgba(8,14,18,${a})`); q.addColorStop(1, 'rgba(8,14,18,0)'); g.fillStyle = q; g.fillRect(0, 0, w, h); };
export const contact = (p, x, z, r = .3, a = .5) => {
  const t = canvasTex(128, 128, (g) => { const q = g.createRadialGradient(64, 64, 6, 64, 64, 64); q.addColorStop(0, `rgba(15,8,8,${a})`); q.addColorStop(1, 'rgba(15,8,8,0)'); g.fillStyle = q; g.fillRect(0, 0, 128, 128); });
  const m = new THREE.Mesh(new THREE.PlaneGeometry(r * 2, r * 2), new THREE.MeshBasicMaterial({ map: t, transparent: true, depthWrite: false })); m.rotation.x = -Math.PI / 2; m.position.set(x, .006, z); p.add(m); return m;
};
const floor = (s, R, m) => { const f = mesh(new THREE.CircleGeometry(R, 96), m, s.model, [0, 0, 0], [-Math.PI / 2, 0, 0]); f.castShadow = false; return f; };
/** Three thick wall pieces (left, middle, right) like an open doll's house; returns their groups, z = out of the wall. */
function walls(s, h, tex, cap, wc = 3.4, ws = 2.35) {
  const a = .87, mk = (w, x, z, ry) => { const g = new THREE.Group(); g.position.set(x, 0, z); g.rotation.y = ry; s.model.add(g); const side = mat(cap); mesh(new THREE.BoxGeometry(w, h, .14), [side, side, side, side, tex(w, h), side], g, [0, h / 2, -.07]); box(g, w + .06, .09, .24, cap, [0, h + .03, -.05]); return g; };
  const dx = Math.cos(a) * ws / 2, dz = Math.sin(a) * ws / 2, z0 = -1.9; return [mk(ws, -wc / 2 - dx, z0 + dz, a), mk(wc, 0, z0, 0), mk(ws, wc / 2 + dx, z0 + dz, -a)];
}
const boards = (c, n = 20) => paint(1024, 1024, c, (g, w, h) => { const R = rnd(7); for (let i = 0; i < n; i++) { g.fillStyle = `rgba(${R() > .5 ? '255,200,140' : '20,8,4'},${R() * .13})`; g.fillRect(i * w / n, 0, w / n, h); g.fillStyle = 'rgba(15,6,4,.6)'; g.fillRect(i * w / n, 0, 3, h); g.fillRect(i * w / n, R() * h, w / n, 3); } }, { roughness: .6 });

export function workshop() {
  const s = room(); const m = s.model; floor(s, 3.5, boards('#7A4A2C'));
  const paper = (w, h) => paint(1024, 1024 * h / w | 0, '#1F5450', (g, W, H) => { // damask over dark panelling
    const u = W / w; g.fillStyle = '#2B6963'; for (let y = 0; y < h; y += .3) for (let x = (Math.round(y / .3) % 2) * .15; x < w; x += .3) { g.save(); g.translate(x * u, y * u); g.beginPath(); g.ellipse(0, 0, .035 * u, .075 * u, 0, 0, 7); g.ellipse(-.05 * u, .03 * u, .022 * u, .05 * u, .8, 0, 7); g.ellipse(.05 * u, .03 * u, .022 * u, .05 * u, -.8, 0, 7); g.fill(); g.restore(); }
    g.fillStyle = '#3E2216'; g.fillRect(0, H - .85 * u, W, .85 * u); g.fillStyle = '#5E3622'; g.fillRect(0, H - .9 * u, W, .07 * u); for (let x = .08; x < w; x += .5) { g.strokeStyle = '#25130B'; g.lineWidth = .02 * u; g.strokeRect(x * u, H - .72 * u, .4 * u, .56 * u); } fade(g, 0, 0, 0, H * .3, .45, W, H); fade(g, 0, H, 0, H * .85, .5, W, H); });
  const [l, c, r] = walls(s, 2.75, paper, WALNUT);
  s.sky = new THREE.MeshBasicMaterial({ color: '#F2A65A' });
  for (const g of [l, r]) { // round-top windows
    const sh = new THREE.Shape(); sh.moveTo(-.42, 0); sh.lineTo(.42, 0); sh.lineTo(.42, .95); sh.absarc(0, .95, .42, 0, Math.PI); sh.lineTo(-.42, 0); const p = new THREE.Mesh(new THREE.ShapeGeometry(sh, 30), s.sky); p.position.set(0, 1.02, .012); g.add(p);
    tube(g, [...[0, .4, .8].map((y) => [-.45, 1.0 + y, .02]), ...Array.from({ length: 13 }, (_, i) => { const a = Math.PI * (1 - i / 12); return [Math.cos(a) * .45, 1.97 + Math.sin(a) * .45, .02]; }), ...[.8, .4, 0].map((y) => [.45, 1.0 + y, .02])], .04, '#8A5430', 90);
    box(g, 1.1, .07, .2, '#8A5430', [0, .98, .06]); box(g, .035, 1.38, .03, '#8A5430', [0, 1.7, .02]); for (const y of [1.4, 1.95]) box(g, .86, .035, .03, '#8A5430', [0, y, .02]);
  }
  s.clock = clock(c, .27, [0, 2.32, .05]);
  for (const x of [-1.05, 1.05]) { box(c, .95, .05, .26, '#8A5430', [x, 1.62, .13]); for (let i = 0; i < 3; i++) { cyl(c, .05, .06, .06, '#25130B', [x - .3 + i * .3, 1.675, .13]); bulb(c, [x - .3 + i * .3, 1.75, .13], i !== 1); } }
  const pat = paint(256, 320, '#E9DCC0', (g) => { g.strokeStyle = '#2B4A6A'; g.lineWidth = 5; g.beginPath(); g.arc(128, 130, 74, 0, 7); g.stroke(); g.beginPath(); g.arc(128, 130, 28, 0, 7); g.stroke(); for (let i = 0; i < 6; i++) { g.beginPath(); g.moveTo(128, 130); g.lineTo(128 + 74 * Math.cos(i * 1.047), 130 + 74 * Math.sin(i * 1.047)); g.stroke(); } for (let i = 0; i < 4; i++) g.fillRect(40, 236 + i * 18, 176, 4); });
  for (const [x, z] of [[-.28, .05], [.3, -.06]]) mesh(new THREE.PlaneGeometry(.42, .52), pat, c, [x, 1.55 + z, .008], [0, 0, z]);
  s.dyn = dynamo(m); s.dyn.position.set(-2.0, 0, -.45); s.dyn.rotation.y = .75; s.dyn.scale.setScalar(.95); contact(m, -2.0, -.45, .95, .6);
  const b = new THREE.Group(); m.add(b); b.position.set(2.05, 0, -.5); b.rotation.y = -.8; contact(b, 0, 0, 1, .6);
  box(b, 1.5, .09, .7, '#8A5430', [0, .86, 0]); for (const x of [-.65, .65]) lathe(b, [[.05, 0], [.07, .1], [.04, .2], [.07, .45], [.05, .7], [.08, .82]], '#5E3622', [x, 0, 0], 24); box(b, 1.2, .05, .4, '#5E3622', [0, .25, 0]);
  lathe(b, [[.09, 0], [.1, .16], [.04, .22], [.035, .3]], mat('#7FB8A8', { roughness: .15 }), [-.5, .905, .05], 30); bulb(b, [-.2, .95, .1]); for (let i = 0; i < 4; i++) box(b, .32, .055, .23, ['#7E2F2A', '#C9A15A', '#1F5C5A', '#4A2B4F'][i], [.25, .935 + i * .056, -.05], [0, i * .2, 0], .01);
  // sun and moon on brass rods, turning behind the model
  s.orbit = new THREE.Group(); s.orbit.position.set(0, 1.2, -2.75); m.add(s.orbit);
  const sun = new THREE.Group(); s.orbit.add(sun); sun.position.y = 2.35; ball(sun, .28, new THREE.MeshStandardMaterial({ color: '#FFC928', emissive: '#FF9A20', emissiveIntensity: .7 })); for (let i = 0; i < 12; i++) { const a = i / 12 * Math.PI * 2; const q = mesh(new THREE.ConeGeometry(.055, .19, 12), brass(), sun, [Math.cos(a) * .42, Math.sin(a) * .42, 0], [0, 0, a - Math.PI / 2]); q.castShadow = false; }
  const moon = new THREE.Group(); s.orbit.add(moon); moon.position.y = -2.35; const cs = new THREE.Shape(); cs.absarc(0, 0, .33, -1.9, 1.9, false); cs.absarc(.14, 0, .27, 1.55, -1.55, true); mesh(new THREE.ExtrudeGeometry(cs, { depth: .08, bevelEnabled: true, bevelSize: .02, bevelThickness: .02, curveSegments: 30 }), new THREE.MeshStandardMaterial({ color: '#EAF2F0', emissive: '#9FD0D8', emissiveIntensity: .5 }), moon);
  cyl(s.orbit, .016, .016, 4.2, brass()); return s;
}

export function ship() {
  const s = room({ key: 2.2, year: 'GECƏ, 1884' }), m = s.model; floor(s, 3.1, boards('#5A3A2A', 16));
  const steel = (w, h) => paint(1024, 1024 * h / w | 0, '#6E2F26', (g, W, H) => { const u = W / w; for (let y = 0; y < h; y += .55) { g.fillStyle = '#4E1F1A'; g.fillRect(0, y * u, W, .03 * u); g.fillStyle = '#C98A5A'; for (let x = .1; x < w; x += .2) { g.beginPath(); g.arc(x * u, (y + .08) * u, .016 * u, 0, 7); g.fill(); } } fade(g, 0, H, 0, H * .7, .6, W, H); fade(g, 0, 0, 0, H * .3, .5, W, H); });
  const g = walls(s, 2.5, steel, '#2E4A46', 2.9, 2.0); s.sky = new THREE.MeshBasicMaterial({ color: '#16294A' });
  for (const q of g) { const p = new THREE.Mesh(new THREE.CircleGeometry(.34, 48), s.sky); p.position.set(0, 1.75, .012); q.add(p); mesh(new THREE.TorusGeometry(.37, .055, 16, 60), brass(), q, [0, 1.75, .02]); for (let i = 0; i < 8; i++) ball(q, .02, brass(), [Math.cos(i * .785) * .37, 1.75 + Math.sin(i * .785) * .37, .07]); }
  tube(m, [[-1.4, 2.3, -1.7], [0, 2.32, -1.7], [1.4, 2.3, -1.7]], .06, '#C97B3A'); 
  s.dyn = dynamo(m); s.dyn.position.set(.72, 0, -.55); s.dyn.rotation.y = -.3; contact(m, .72, -.55, 1, .6);
  s.sea = mesh(new THREE.RingGeometry(3.3, 7.5, 120, 14).rotateX(-Math.PI / 2), new THREE.MeshStandardMaterial({ color: '#1C6E80', roughness: .2, metalness: .1, flatShading: true }), s, [0, -.3, 0]); s.sea.castShadow = false; s.seaBase = s.sea.geometry.attributes.position.clone();
  s.smoke = Array.from({ length: 9 }, () => { const b = ball(m, .15, new THREE.MeshStandardMaterial({ color: '#8A8088', transparent: true, opacity: .8, roughness: 1 })); b.castShadow = false; return b; }); s.fx = new THREE.Group(); m.add(s.fx); return s;
}
export function board(m) { // chalkboard with tally marks
  const g = new THREE.Group(); m.add(g); const t = canvasTex(1200, 760, () => {}); mesh(new THREE.PlaneGeometry(2.1, 1.33), new THREE.MeshStandardMaterial({ map: t, roughness: .95 }), g, [0, 1.62, .035]); box(g, 2.26, 1.49, .06, '#8A5430', [0, 1.62, 0]); for (const x of [-.85, .85]) box(g, .07, 2.3, .07, '#5E3622', [x, 1.15, -.06], [.05, 0, 0]);
  g.tally = (n) => t.redraw((q, w, h) => { q.fillStyle = '#17302E'; q.fillRect(0, 0, w, h); q.strokeStyle = '#F2EBDD'; q.lineCap = 'round'; q.lineWidth = 7; for (let i = 0; i < n; i++) { const k = i / 5 | 0, x = 50 + (k % 15) * 74, y = 50 + (k / 15 | 0) * 136; q.beginPath(); if (i % 5 < 4) { q.moveTo(x + (i % 5) * 13, y + (i * 7 % 5)); q.lineTo(x + (i % 5) * 13 - 3, y + 92); } else { q.moveTo(x - 10, y + 72); q.lineTo(x + 50, y + 20); } q.stroke(); } }); g.tally(0); return g;
}
export const empty = (o) => { const s = room(o); floor(s, (o?.R || 3.5), boards('#5E3622', 22)); return s; };
export function hall() {
  const s = room({ R: 4.6, year: '24 MAŞIN', size: 5.6 }), m = s.model; floor(s, 4.6, boards('#6A4028', 26)); s.dyns = []; const proto = dynamo(new THREE.Group());
  for (const [n, r, k] of [[9, 2.35, .72], [15, 3.75, .72]]) for (let i = 0; i < n; i++) { const a = (i + .5) / n * Math.PI * 2, d = proto.clone(); d.position.set(Math.sin(a) * r, 0, Math.cos(a) * r); d.rotation.y = a; d.k = k; m.add(d); d.wheelRef = d.children.flatMap((q) => q.children).find((q) => q.type === 'Group'); s.dyns.push(d); }
  return s;
}

function house(p, a, R, w, h, col, trim, seed) {
  const g = new THREE.Group(); p.add(g); g.position.set(Math.sin(a) * R, 0, -Math.cos(a) * R); g.rotation.y = -a; const r = rnd(seed), glow = new THREE.MeshStandardMaterial({ color: '#FFD070', emissive: '#FFA030', emissiveIntensity: .9 }), dark = mat('#17303A', { roughness: .2 });
  const brick = paint(512, 1024, col, (q, W, H) => { q.strokeStyle = 'rgba(10,6,6,.28)'; q.lineWidth = 2; for (let y = 0; y < 64; y++) { q.beginPath(); q.moveTo(0, y * H / 64); q.lineTo(W, y * H / 64); q.stroke(); for (let x = 0; x < 13; x++) q.strokeRect((x + (y % 2) / 2) * W / 13, y * H / 64, W / 13, H / 64); } });
  mesh(new THREE.BoxGeometry(w, h, .7), brick, g, [0, h / 2, -.35]); box(g, w + .1, .1, .85, trim, [0, h, -.33]);
  if (seed % 2) { const f = mesh(new THREE.ConeGeometry(w * .72, .8, 4), '#2A3A40', g, [0, h + .43, -.35], [0, Math.PI / 4, 0]); f.scale.z = .62; } else { box(g, w * .4, .4, .5, trim, [0, h + .2, -.35]); cyl(g, .09, .1, .45, '#5A2E24', [w * .3, h + .25, -.4]); }
  for (let y = 1.55; y < h - .45; y += .78) for (const x of [-.3, 0, .3]) { box(g, .25, .5, .05, trim, [x * w, y, .01], null, .02); mesh(new THREE.BoxGeometry(.18, .42, .06), r() > .35 ? glow : dark, g, [x * w, y, .015]); }
  box(g, .4, .95, .06, '#25130B', [w * .22, .5, .01]); ball(g, .022, brass(), [w * .22 - .13, .5, .06]); mesh(new THREE.BoxGeometry(.58, .62, .05), glow, g, [-w * .2, .68, .01]); box(g, w * .95, .13, .16, trim, [0, 1.12, .04]); for (let i = 0; i < 3; i++) box(g, .5, .07 * (3 - i), .12, '#8A8078', [w * .22, .035 * (3 - i), .07 + i * .11], null, .01);
}
export function street() {
  const s = room({ R: 4.4, year: 'NYU-YORK', size: 5.4 }), m = s.model;
  floor(s, 4.4, paint(1536, 1536, '#4A5458', (g, w) => { const R = rnd(4); for (let r = 40; r < w * .72; r += 34) { const n = Math.round(r * 6.28 / 46); for (let i = 0; i < n; i++) { const a = (i + (r / 34 % 2) / 2) / n * 6.283; g.save(); g.translate(w / 2 + Math.cos(a) * r, w / 2 + Math.sin(a) * r); g.rotate(a); const v = 78 + R() * 40 | 0; g.fillStyle = `rgb(${v},${v + 8},${v + 10})`; g.beginPath(); g.roundRect(-14, -20, 28, 40, 9); g.fill(); g.restore(); } } }));
  [['#7A3326', '#C9A15A', 3.3], ['#3E5A5A', '#D8C3A0', 4.1], ['#8A5A34', '#2E4A46', 3.6], ['#5A2E3A', '#C9A15A', 4.4], ['#4A5232', '#D8C3A0', 3.4]].forEach(([c, t, h], i) => house(m, (i - 2) * .50, 3.55, 1.72, h, c, t, i + 2));
  s.lamps = [-1.75, 1.75].map((x) => { lathe(m, [[.1, 0], [.1, .12], [.04, .2], [.03, 1.9], [.05, 1.95]], '#17262A', [x, 0, -1.75], 24); const q = lathe(m, [[.05, 0], [.11, .1], [.12, .24], [.03, .34]], new THREE.MeshStandardMaterial({ color: '#FFE9A8', emissive: '#FFB040', emissiveIntensity: 1.4 }), [x, 1.96, -1.75], 24); const l = new THREE.PointLight('#FFB050', 4, 4.5); l.position.set(x, 2.1, -1.4); m.add(l); return q; });
  s.walkers = PASSERS.map((p) => new Character(m, p)); return s;
}
export function ditch(m) {
  const g = new THREE.Group(); m.add(g); const dirt = mat('#6E4630', { roughness: 1 }), dark = mat('#48301F', { roughness: 1 }), R = rnd(9);
  const p = new THREE.Mesh(new THREE.CircleGeometry(1, 60), new THREE.MeshStandardMaterial({ color: '#2A1A12', roughness: 1 })); p.scale.set(1.75, .72, 1); p.rotation.x = -Math.PI / 2; p.position.set(0, .012, 1.35); p.receiveShadow = true; g.add(p);
  for (let i = 0; i < 90; i++) { const a = i / 90 * Math.PI * 2, r = .07 + R() * .1; mesh(new THREE.DodecahedronGeometry(r, 0), R() > .4 ? dirt : dark, g, [Math.cos(a) * 1.78, r * .3, 1.35 + Math.sin(a) * .75], [R() * 3, R() * 3, 0]); }
  for (let i = 0; i < 70; i++) { const a = R() * 7, q = R(), r = .09 + R() * .12; mesh(new THREE.DodecahedronGeometry(r, 0), R() > .35 ? dirt : dark, g, [-1.9 + Math.cos(a) * q * .6, (1 - q) * .6, .75 + Math.sin(a) * q * .45], [R() * 3, R() * 3, 0]); }
  cyl(g, .1, .12, .05, brass(), [2.1, .1, .75]); lathe(g, [[.09, 0], [.1, .16], [.03, .25]], new THREE.MeshStandardMaterial({ color: '#FFE9A8', emissive: '#FFB040', emissiveIntensity: 1.2 }), [2.1, .12, .75], 24); g.dirt = dirt; return g;
}
export function shovel(p) {
  const g = new THREE.Group(); p.add(g); cyl(g, .018, .018, 1.0, '#8A5430', [0, .1, 0]); mesh(new THREE.TorusGeometry(.06, .016, 10, 24), '#8A5430', g, [0, .65, 0]);
  const b = mesh(new THREE.SphereGeometry(.15, 30, 20), mat('#A9B4B8', { metalness: .55, roughness: .35 }), g, [0, -.5, 0]); b.scale.set(.75, 1.2, .16); return g;
}
export function coins(m) { // pile of gold that lifts him up
  const g = new THREE.Group(); m.add(g); const R = rnd(12), geo = new THREE.CylinderGeometry(.095, .095, .028, 28), n = 620, im = new THREE.InstancedMesh(geo, mat('#F0B93A', { roughness: .28, metalness: .55 }), n), M = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler();
  for (let i = 0; i < n; i++) { const y = R() ** 1.6, r = (1 - y) * 1.45 * Math.sqrt(R()) + .05, a = R() * 6.283; e.set((R() - .5) * 1.1, R() * 6, (R() - .5) * 1.1); M.compose(V(Math.cos(a) * r, y * .95 * (1 - (r / 1.6) ** 2 * .4), Math.sin(a) * r), q.setFromEuler(e), V(1, 1, 1)); im.setMatrixAt(i, M); } im.castShadow = im.receiveShadow = true; g.add(im);
  mesh(new THREE.ConeGeometry(1.35, .92, 40), mat('#B07A1E', { roughness: .5, metalness: .4 }), g, [0, .42, 0]); return g;
}

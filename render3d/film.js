// Tesla / Edison joke in 3D. window.frame(t) draws the film at second t and returns a JPEG; everything is a pure function of t.
import * as THREE from 'three';
import { TTFLoader } from 'three/addons/loaders/TTFLoader.js';
import { Font } from 'three/addons/loaders/FontLoader.js';
import { TextGeometry } from 'three/addons/geometries/TextGeometry.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { V, key, clamp, lerp, smooth, rnd, mat, mesh, box, canvasTex, Character, walk, acMotor, bolt, clock as makeClock, makeHat } from './kit.js';
import { workshop, ship, stage, hall, street, ditch, shovel, contact } from './sets.js';
import * as LOOK from './look.js';

const W = 1920, H = 1080, Q = new URLSearchParams(location.search), PR = +(Q.get('scale') || 1);
const gl = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true }); gl.setSize(W * PR, H * PR, false);
gl.shadowMap.enabled = true; gl.shadowMap.type = THREE.PCFSoftShadowMap; gl.toneMapping = THREE.NeutralToneMapping; gl.toneMappingExposure = 1.02;
const env = new THREE.PMREMGenerator(gl).fromScene(new RoomEnvironment(), .04).texture;
const out = document.createElement('canvas'); out.width = W * PR; out.height = H * PR; document.body.append(out); const g = out.getContext('2d'); g.scale(PR, PR);
const cam = new THREE.PerspectiveCamera(35, W / H, .05, 60);

const clip = await (await fetch('/samples/clip.json')).json(), amp = await (await fetch('/work/amp.json')).json();
const words = clip.flatMap((s) => s.words.map((w) => ({ x: w.text, a: s.start + w.start, b: s.start + w.end })));
const END = clip.at(-1).start + clip.at(-1).duration;
await Promise.all([document.fonts.load('40px Baloo'), document.fonts.load('40px Nun')]);
const font = new Font(await new TTFLoader().loadAsync('/assets/fonts/Baloo2-ExtraBold.ttf'));
const text3 = (p, s, size, m, side, pos) => { const geo = new TextGeometry(s, { font, size, depth: size * .28, curveSegments: 10, bevelEnabled: true, bevelThickness: size * .035, bevelSize: size * .025, bevelSegments: 3 }); geo.computeBoundingBox(); const b = geo.boundingBox; geo.translate(-(b.max.x + b.min.x) / 2, 0, 0); return mesh(geo, [mat(m, { roughness: .5 }), mat(side, { roughness: .6 })], p, pos); };
/** Mouth opening from the real voice, only while a word is being said. */
const talk = (t) => { const w = words.some((q) => t > q.a - .03 && t < q.b + .03); return w ? clamp(amp[Math.round(t * 30)] * 1.25) * .95 : 0; };
const blink = (t, o = 0) => { const p = (t + o) % 2.7; return p < .16 ? Math.sin(p / .16 * Math.PI) : 0; };
const wob = (t, f, o = 0) => Math.sin(t * f + o);

// ---------- 2D graphics ----------
const rr = (x, y, w, h, r) => { g.beginPath(); g.roundRect(x, y, w, h, r); };
const shadow = (f, b = 26, a = .28) => { g.save(); g.shadowColor = `rgba(30,15,10,${a})`; g.shadowBlur = b * PR; g.shadowOffsetY = 8 * PR; f(); g.restore(); };
const pop = (t, a, b) => { const i = clamp((t - a) / .24), o = clamp((b - t) / .14), c = 1.9; return t < a || t > b ? 0 : Math.max(0, (1 + (c + 1) * (i - 1) ** 3 + c * (i - 1) ** 2) * o); };
const scaled = (x, y, k, f, rot = 0) => { if (k <= .01) return; g.save(); g.translate(x, y); g.rotate(rot); g.scale(k, k); f(); g.restore(); };
const label = (s, size, c, y = 0, f = 'Baloo', al = 'center', x = 0) => { g.font = `${size}px ${f}`; g.textAlign = al; g.textBaseline = 'middle'; g.fillStyle = c; g.fillText(s, x, y + size * .06); };
function badge(k, s, { x = W / 2, y = 130, bg = '#D8281F', fg = '#fff', size = 84, rot = 0 } = {}) { scaled(x, y, k, () => { g.font = `${size}px Baloo`; const w = g.measureText(s).width + size * .9; shadow(() => { g.fillStyle = bg; rr(-w / 2, -size * .66, w, size * 1.32, size * .4); g.fill(); }); label(s, size, fg); }, rot); }
function bubble(k, s, p3, { size = 50, dx = 0, dy = -30, loud = false } = {}) {
  if (k <= .01) return; const p = p3.clone().project(cam); let x = (p.x + 1) * W / 2 + dx, y = Math.max(200, (1 - p.y) * H / 2 + dy); g.font = `${size}px Baloo`; const w = g.measureText(s).width + size * 1.3, h = size * 1.75; x = clamp(x, w / 2 + 50, W - w / 2 - 50);
  scaled(x, y, k, () => { shadow(() => { g.fillStyle = loud ? '#FFC421' : '#fff'; g.beginPath();
    if (loud) { const n = 34; for (let i = 0; i < n * 2; i++) { const a = i / n * Math.PI, r = i % 2 ? 1 : 1.17; g[i ? 'lineTo' : 'moveTo'](Math.cos(a) * w * .56 * r, -h / 2 + Math.sin(a) * h * .68 * r); } } else { g.roundRect(-w / 2, -h, w, h, h * .42); g.moveTo(22, -4); g.lineTo(0, 30); g.lineTo(-22, -4); }
    g.fill(); }); label(s, size, loud ? '#B3231B' : '#231A1C', -h / 2); });
}
function card(k, a, b) { scaled(70, 850, k, () => { g.font = '84px Baloo'; const w1 = g.measureText(a).width; g.font = '38px Nun'; const w = Math.max(w1, g.measureText(b).width) + 90; shadow(() => { g.fillStyle = '#fff'; rr(0, -100, w, 178, 30); g.fill(); }); label(a, 84, '#D8281F', -38, 'Baloo', 'left', 44); label(b, 38, '#5A4640', 34, 'Nun', 'left', 46); }); }
// captions: short phrases, split at punctuation
const caps = []; { let c = []; for (const w of words) { c.push(w); const n = c.map((q) => q.x).join(' ').length; if (/[.!?:,]$/.test(w.x) && (n > 11 || /[.!?]$/.test(w.x)) || n > 38) { caps.push(c); c = []; } } if (c.length) caps.push(c); }
function captions(t) { const i = caps.findLastIndex((q) => t >= q[0].a - .05); if (i < 0) return; const c = caps[i], s = c.map((w) => w.x).join(' ').replace(/[.,:]$/, ''); g.font = '46px Nun'; const w = g.measureText(s).width + 60; g.fillStyle = 'rgba(48,28,26,.90)'; rr(W / 2 - w / 2, 966, w, 74, 26); g.fill(); label(s, 46, '#fff', 1003, 'Nun', 'center', W / 2); }

// ---------- sets & cast ----------
const A = workshop(), B = ship(), C = stage('#F2A516', '#F7B42C'), D = hall(), E = street(), F = street(), G = stage('#2F78D6', '#3F8BE6'), I = stage('#C93A2B', '#D9493A');
for (const s of [A, B, C, D, E, F, G, I]) s.environment = env;
const shadows = new Map();
const person = (s, look) => { const c = new Character(s, look); c.shadow = contact(s, 0, 0, .4, .5); return c; };
const at = (c, x, z, ry, y) => { c.at(x, z, ry, 1, y); c.shadow?.position.set(x, .008 + (y || 0), z); return c; };
const a = { t: person(A, LOOK.TESLA), e: person(A, LOOK.EDISON), b: person(A, LOOK.BOSS) };
const b = { t: person(B, LOOK.TESLA) }, c = { t: person(C, LOOK.TESLA) }, d = { t: person(D, LOOK.TESLA) }, e = { t: person(E, { ...LOOK.TESLA_COAT, hat: 'bowler', hatColor: '#4A3A34' }) }, f = { t: person(F, LOOK.TESLA_DIG) }, gg = { t: person(G, LOOK.TESLA) }, ii = { t: person(I, LOOK.TESLA) };
// props
const wrench = new THREE.Group(); { box(wrench, .045, .34, .025, mat('#C9D0DA', { metalness: .6, roughness: .3 }), [0, .1, 0]); for (const s of [-1, 1]) box(wrench, .035, .1, .03, mat('#C9D0DA', { metalness: .6, roughness: .3 }), [s * .038, .31, 0], [0, 0, -s * .25]); }
b.t.arms[0].hand.add(wrench); wrench.position.set(0, .06, .05); wrench.rotation.x = 1.2; const wrench2 = wrench.clone(); a.t.arms[0].hand.add(wrench2); const wrench3 = wrench.clone(); d.t.arms[0].hand.add(wrench3);
const money = text3(C, '50 000 $', .78, '#FFF7E6', '#D8281F', [0, 2.15, -1.6]);
const note = new THREE.MeshStandardMaterial({ roughness: .8, side: THREE.DoubleSide, map: canvasTex(256, 120, (q) => { q.fillStyle = '#7DBB72'; q.fillRect(0, 0, 256, 120); q.strokeStyle = '#2F6B3A'; q.lineWidth = 10; q.strokeRect(9, 9, 238, 102); q.fillStyle = '#E9F3D8'; q.beginPath(); q.arc(128, 60, 38, 0, 7); q.fill(); q.fillStyle = '#2F6B3A'; q.font = '62px Baloo'; q.textAlign = 'center'; q.textBaseline = 'middle'; q.fillText('$', 128, 64); }) });
const bills = []; { const R = rnd(3); for (let i = 0; i < 90; i++) { const geo = new THREE.PlaneGeometry(.36, .17, 8, 1), p = geo.attributes.position; for (let k = 0; k < p.count; k++) p.setZ(k, .03 * Math.sin(p.getX(k) * 14 + i)); geo.computeVertexNormals(); const m = mesh(geo, note, C); bills.push({ m, x: (R() - .5) * 7.5, z: -1.2 + R() * 3.6, v: 1.3 + R() * .9, o: R() * 5, r: R() * 6 }); } }
const cal = [], calT = Array.from({ length: 8 }, (_, i) => new THREE.MeshStandardMaterial({ roughness: .9, map: canvasTex(256, 300, (q) => { q.fillStyle = '#FFFDF5'; q.fillRect(0, 0, 256, 300); q.fillStyle = '#D8281F'; q.fillRect(0, 0, 256, 76); q.fillStyle = '#fff'; q.font = '46px Baloo'; q.textAlign = 'center'; q.textBaseline = 'middle'; q.fillText('1884', 128, 42); q.fillStyle = '#2B2430'; q.font = '150px Baloo'; q.fillText(String(3 + i * 4), 128, 196); }) }));
{ const R = rnd(8); for (let i = 0; i < 46; i++) { const m = mesh(new THREE.PlaneGeometry(.62, .73), calT[i % 8], I); mesh(m.geometry, '#F3EBDC', m, [0, 0, -.002], [0, Math.PI, 0]); cal.push({ m, x: (R() - .5) * 8, y: R() * 5, z: -2.4 + R() * 3.4, v: 1.2 + R(), r: R() * 6 }); } }
const bigClock = makeClock(I, 1.15, [0, 1.95, -2.3]);
const motor = acMotor(G); motor.scale.setScalar(1.15); motor.position.set(1.15, 0, -.1); contact(G, 1.15, -.1, .85, .45);
const gfx = new THREE.Group(); G.add(gfx); const acText = text3(G, 'MƏNİM CƏRƏYANIM', .46, '#FFFFFF', '#1C4C94', [0, 2.35, -1.7]);
const trench = ditch(F); const sh = shovel(F), clods = Array.from({ length: 12 }, (_, i) => mesh(new THREE.DodecahedronGeometry(.05 + (i % 4) * .016, 1), trench.dirt, F)); const ffx = new THREE.Group(); F.add(ffx); const fl = new THREE.PointLight('#8FCBFF', 0, 4); F.add(fl);
const loose = new THREE.Group(); makeHat(loose, 'bowler', '#4A3A34'); a.hat = loose; A.add(loose);

const setCam = (p, q, fov = 32) => { cam.position.set(...p); cam.fov = fov; cam.updateProjectionMatrix(); cam.lookAt(...q); };
/** Camera move from one framing to another with a soft ease and a little hand-held life. */
const move = (t, t0, t1, A0, B0, ease = true) => { let k = clamp((t - t0) / (t1 - t0)); if (ease) k = 1 - (1 - k) ** 2.2; const m = (i) => A0[i].map((v, n) => lerp(v, B0[i][n], k)); const p = m(0), q = m(1); p[0] += wob(t, 1.3) * .012; p[1] += wob(t, 1.7, 1) * .008; setCam(p, q, lerp(A0[2], B0[2], k)); };
const hide = (...x) => x.forEach((q) => { q.root.visible = false; if (q.shadow) q.shadow.visible = false; }), show = (...x) => x.forEach((q) => { q.root.visible = true; if (q.shadow) q.shadow.visible = true; });
const day = new THREE.Color('#8FD0F2'), night = new THREE.Color('#1B2E55'), dawn = new THREE.Color('#FFB27A');
const REST_L = [.3, .62, .08], REST_R = [-.3, .62, .08];
const reset = () => { show(a.t, a.e, a.b); loose.visible = false; wrench2.visible = false; A.sky.color.copy(day); A.keyLight.intensity = 2.6; A.clock.setTime(10.5); };

// ---------- shots: [start, scene, draw, overlay] ----------
const SH = [];
const shot = (t0, scene, draw, over) => SH.push({ t0, scene, draw, over });

shot(0, A, (t) => { // hello
  reset(); hide(a.e, a.b); at(a.t, 0, .2, 0);
  a.t.set({ R: key(t, [[0, REST_R], [.12, [-.46, 1.5, .22]]], .35), L: [.27, .74, .16], tilt: wob(t, 7) * .02, hz: key(t, [[0, 0], [.3, -.1]]), hx: -.03, look: [.1, .05], lid: blink(t, 1.6), brow: [.5 + wob(t, 6) * .2, 0], open: talk(t), smile: .75 });
  if (t > .12) a.t.arms[0].hand.rotateZ(wob(t, 18) * .3);
  move(t, 0, 1.1, [[.9, 1.35, 3.6], [.3, 1.25, 0], 34], [[.35, 1.5, 2.75], [.32, 1.38, 0], 33]);
}, (t) => card(pop(t, .2, 1.09), 'Nikola Tesla', 'mühəndis, cibində 4 sent'));

shot(1.09, A, (t) => { // with Edison
  reset(); hide(a.b); const u = t - 1.09; at(a.t, -.47, .3, .85); at(a.e, .47, .3, -.85);
  const s = wob(u, 15) * .035 * smooth(.2, .4, u);
  a.t.set({ R: key(u, [[0, REST_R], [.05, [.05, .92, .56]]]).map((v, i) => v + (i === 1 ? s : 0)), look: [.4, .1], hy: .12, open: talk(t), smile: .7, brow: [.4, 0], lid: blink(t) });
  a.e.set({ R: key(u, [[0, REST_R], [.05, [.05, .92, .56]]]).map((v, i) => v + (i === 1 ? s : 0)), L: [.33, .72, .2], look: [-.3, 0], smile: .5, lid: .22 + blink(t, 1) * .7, brow: [-.1, .15], hx: -.05 });
  A.dyn.wheel.rotation.z = -t * 9; move(t, 1.09, 2.74, [[-1.3, 1.5, 5.0], [0, 1.15, 0], 34], [[.5, 1.35, 4.2], [0, 1.18, 0], 33]);
}, (t) => badge(pop(t, 1.45, 2.74), 'TOMAS EDİSON', { x: 1330, y: 190, bg: '#FFC421', fg: '#6A2418', size: 58 }));

shot(2.74, B, (t) => { // broken ship dynamo, then fixed at dawn
  const u = t - 2.74, fix = smooth(4.95, 5.25, t); at(b.t, -.75, .15, .75 * (1 - fix));
  B.sky.color.copy(night).lerp(dawn, smooth(4.5, 5.4, t)); B.sea.color.set('#0F3A5C').lerp(new THREE.Color('#2F7FA8'), fix); B.keyLight.intensity = lerp(1.9, 3, fix); B.waves.forEach((w, i) => { w.rotation.z = wob(t, 2.2, i) * .13; w.position.y = 2.12; });
  B.dyn.wheel.rotation.z = -16 * Math.max(0, t - 5) ** 1.5; B.dyn.position.x = .75 + (1 - fix) * wob(t, 55) * .008;
  B.smoke.forEach((m, i) => { const p = (u * .75 + i / 9) % 1; m.position.set(.75 + wob(p * 5, 1, i) * .15 + (i % 3 - 1) * .2, 1.45 + p * 1.4, -.5 + (i % 2) * .15); m.scale.setScalar(.45 + p * 1.5); m.material.opacity = (1 - p) * .75 * (1 - fix); m.visible = fix < .98; });
  B.fx.clear(); if (fix < .3) for (let i = 0; i < 3; i++) { const k = Math.floor(t * 12) * 7 + i, R = rnd(k); if (R() > .35) bolt(B.fx, V(.48 + (i % 2) * .54, 1.0, -.2), V(.4 + R() * .8, .5 + R() * 1.1, .15), k, .008, '#FFF0B0'); }
  const w = wob(t, 14) * .07;
  b.t.set(fix < .5 ? { R: [-.05, .98 + w, .5], L: [.3, .85 - w * .5, .42], lean: .12, look: [.2, -.2], hy: .1, brow: [-.3, .5], open: talk(t) * .8, smile: -.1, lid: blink(t, .4) } : { R: [-.44, 1.62 + wob(t, 13) * .05, .05], L: [.44, 1.62 - wob(t, 13) * .05, .05], happy: true, open: .35 + talk(t) * .6, smile: 1, brow: [.8, 0], bob: Math.abs(wob(t, 9)) * .05 });
  if (t < 4.79) move(t, 2.74, 4.79, [[-2.3, 1.7, 3.9], [.1, 1.1, -.2], 36], [[-1.6, 1.45, 3.3], [.05, 1.08, -.2], 34]); else move(t, 4.79, 6.1, [[.3, 1.3, 4.6], [0, 1.2, -.2], 36], [[0, 1.2, 3.9], [-.05, 1.25, -.2], 36]);
  cam.rotateZ(wob(t, 1.9) * .035);
}, (t) => badge(pop(t, 5.15, 6.108), 'BİR GECƏYƏ HAZIR!', { bg: '#1F9E57' }));

shot(6.108, A, (t) => { // 10:30, start
  reset(); hide(a.e, a.b); at(a.t, .1, -.9, 0); A.clock.setTime(lerp(9.6, 10.5, smooth(6.1, 6.9, t)));
  const k = smooth(7.0, 7.45, t); a.t.set({ L: key(t, [[6.1, REST_L], [7.1, [.4, 1.55, .12]]]), R: [-.28, .75, .15], hx: lerp(-.3, 0, k), look: [0, .5 - k * .4], open: talk(t), smile: .6, brow: [.5, 0], lid: blink(t) });
  move(t, 6.108, 7.84, [[.1, 2.2, 2.2], [0, 2.7, -2.1], 30], [[.0, 1.75, 3.7], [0, 1.75, -1.2], 38]);
}, (t) => badge(pop(t, 6.72, 7.84), '10:30', { x: 1420, y: 210, size: 110 }));

shot(7.84, I, (t) => { // hands race to 5:00
  hide(ii.t); cal.forEach((q) => { q.m.visible = false; }); bigClock.visible = true; const k = smooth(7.84, 8.75, t); bigClock.setTime(lerp(10.5, 29, k)); bigClock.scale.setScalar(1 + .06 * Math.exp(-Math.max(0, t - 8.72) * 9) * (t > 8.72 ? 1 : 0)); bigClock.position.y = 1.95; bigClock.rotation.z = wob(t, 40) * .02 * (k > 0 && k < 1 ? 1 : 0);
  move(t, 7.84, 9.5, [[-1.2, 2.1, 4.4], [0, 1.95, -2.3], 36], [[.2, 1.95, 3.4], [0, 1.95, -2.3], 36]);
}, (t) => badge(pop(t, 8.62, 9.54), 'SÜBH 5:00', { x: 1500, y: 250, bg: '#FFC421', fg: '#6A2418', size: 104 }));

shot(9.54, I, (t) => { // a year of pages, no day off
  show(ii.t); at(ii.t, 0, .2, 0); bigClock.visible = false; const u = t - 9.54, tired = smooth(10.4, 10.8, t);
  cal.forEach((q) => { q.m.visible = true; const y = ((q.y - u * q.v) % 5 + 5) % 5; q.m.position.set(q.x + wob(t, 1.4, q.r) * .3, y, q.z - .3); q.m.rotation.set(.5 * wob(t, 2.1, q.r), q.r * .3 + .7 * wob(t, 1.6, q.r), .4 * wob(t, 1.2, q.r)); if (Math.abs(q.x) < .8 && q.z > .2) q.m.visible = false; });
  const y = smooth(11.15, 11.4, t); // yawn-like slump
  ii.t.set({ L: key(t, [[9.5, [.46, 1.0, .3]], [10.4, [.26, .6, .12]]], .4), R: key(t, [[9.5, [-.46, 1.0, .3]], [10.4, [-.26, .6, .12]]], .4), hz: tired * .16 + wob(t, 2.4) * .04, hx: tired * .14, lid: Math.max(.12 + tired * .26 + .05 * wob(t, 3), blink(t)), brow: [-.1 + tired * .5, -.5 * tired], look: [0, -.1], open: talk(t) * .8, smile: lerp(.2, -.7, tired), bob: -.03 * tired, lean: .08 * tired, wide: 1 - .15 * y });
  move(t, 9.54, 11.8, [[-.7, 1.6, 5.0], [0, 1.35, 0], 36], [[.1, 1.45, 2.6], [0, 1.34, 0], 34]);
}, (t) => { badge(pop(t, 9.7, 10.5), '365 GÜN', { x: 1480, y: 200, bg: '#FFC421', fg: '#6A2418', size: 96 }); badge(pop(t, 11.0, 11.8), 'İSTİRAHƏT: 0', { x: 1440, y: 200, bg: '#231A1C', size: 78 }); });

shot(11.798, A, (t) => { // the promise
  reset(); hide(a.e); at(a.b, -.75, .3, .7); at(a.t, .75, .3, -.6); const say = t > 12.35;
  a.b.set({ R: key(t, [[11.8, REST_R], [12.4, [-.35, 1.2, .42]], [13.85, [-.12, 1.35, .48]], [14.55, [-.05, 1.12, .52]]]), L: [.33, .74, .22], tilt: wob(t, 5) * .025, hy: .1, look: [.3, .1], open: say ? talk(t) : 0, smile: .5, brow: [.3 + .3 * wob(t, 6), .1], lid: .1 + blink(t, .7) });
  a.t.set({ hy: -.05, look: [-.35, .05], smile: key(t, [[11.8, .1], [14, .9]]), brow: [key(t, [[11.8, 0], [13.9, 1.1]]), 0], lid: blink(t, 2), open: t > 14.05 ? .45 : 0, L: key(t, [[11.8, REST_L], [14.1, [.14, .98, .34]]]), R: key(t, [[11.8, REST_R], [14.1, [-.14, .98, .34]]]) });
  if (t < 13.8) move(t, 11.798, 13.8, [[1.6, 1.55, 3.7], [-.45, 1.3, 0], 34], [[1.1, 1.5, 3.1], [-.5, 1.33, 0], 32]); else move(t, 13.8, 15.2, [[-1.75, 1.6, 3.0], [.45, 1.3, .2], 34], [[-1.45, 1.55, 2.5], [.55, 1.36, .25], 33]);
}, (t) => { bubble(pop(t, 12.45, 13.8), 'Bu maşınları yaxşılaşdır!', a.b.headPos(), { dy: -50 }); bubble(pop(t, 13.95, 15.2), '50 000 dollar sənindir!', a.b.headPos().lerp(a.t.headPos(), .5), { dy: -60, loud: true, size: 62 }); });

shot(15.2, C, (t) => { // money rain
  const u = t - 15.2; at(c.t, 0, .35, 0, Math.abs(wob(u, 9)) * .12); c.t.shadow.position.y = .008;
  bills.forEach((q) => { const y = 4.6 - ((u * q.v + q.o) % 5); q.m.position.set(q.x + wob(t, 2, q.r) * .2, Math.max(.03, y), q.z); q.m.rotation.set(-.9 + wob(t, 5, q.r), q.r, wob(t, 4, q.r) * .6); q.m.visible = !(Math.abs(q.x) < .75 && q.z > .1); });
  money.scale.setScalar(key(u, [[-.1, .3], [0, 1]], .3)); money.rotation.y = wob(t, 3) * .06;
  c.t.set({ L: [.45, 1.56 + wob(t, 14) * .06, .1], R: [-.45, 1.56 - wob(t, 14) * .06, .1], happy: true, open: .55 + talk(t) * .4, smile: 1, brow: [1, 0] });
  move(t, 15.2, 15.85, [[0, 1.0, 5.3], [0, 1.65, 0], 38], [[0, 1.1, 4.7], [0, 1.62, 0], 38]);
});

shot(15.85, A, (t) => { // no sleep, no food
  reset(); hide(a.e, a.b); wrench2.visible = true; A.sky.color.copy(night); A.keyLight.intensity = 1.35; at(a.t, -2.15, -.55, -.85); A.dyn.wheel.rotation.z = -.4; A.clock.setTime(3 + (t - 15.85) * 1.5);
  const w = wob(t, 20); a.t.set({ R: [-.02, .95 + w * .09, .48], L: [.2, .8, .44], lean: .1, hx: .08 + w * .02, look: [0, -.25], lid: Math.max(.3, blink(t)), brow: [-.2, .5], open: talk(t) * .8, smile: -.2 });
  move(t, 15.85, 17.19, [[-3.6, 1.55, 2.6], [-2.4, 1.15, -.7], 38], [[-2.9, 1.5, 2.1], [-2.35, 1.18, -.7], 38]);
}, (t) => { badge(pop(t, 15.95, 17.19), 'YUXU: 0', { x: 1500, y: 190, bg: '#231A1C', size: 74 }); badge(pop(t, 16.65, 17.19), 'YEMƏK: 0', { x: 1500, y: 310, bg: '#231A1C', size: 74 }); });

shot(17.19, D, (t) => { // 24 machines
  const n = clamp((t - 17.25) / 1.1) * 24; D.dyns.forEach((m, i) => { const k = clamp(n - i); m.visible = k > 0; m.scale.set(1, key(k, [[0, .3], [.01, 1]], .9), 1); if (m.wheelRef) m.wheelRef.rotation.z = -t * 10 - i; });
  at(d.t, 0, 1.15, 0); wrench3.visible = true; d.t.set({ R: key(t, [[17.1, [-.3, .8, .2]], [18.0, [-.42, 1.6, .1]]]), L: [.27, .74, .14], open: talk(t), smile: .8, brow: [.7, 0], lid: .2, hz: wob(t, 4) * .05 });
  move(t, 17.19, 18.88, [[0, 1.35, 4.3], [0, 1.25, 0], 38], [[.9, 3.5, 7.2], [0, .75, -1.3], 40]);
}, (t) => badge(pop(t, 17.3, 18.88), `${Math.round(clamp((t - 17.25) / 1.1) * 24)} / 24 MAŞIN`, { bg: '#1F9E57', size: 88 }));

shot(18.88, A, (t) => { // asks for the money, they laugh
  reset(); const k = clamp((t - 18.88) / .95), wk = walk(k * 3.2, .17 * (1 - k * .9)), stop = k >= 1; at(a.t, lerp(1.9, .78, k), .45, stop ? -.75 : -1.2); at(a.b, -1.15, .1, .75); at(a.e, -.42, -.35, .5);
  const l = smooth(19.85, 20.0, t), j = wob(t, 24);
  a.t.set({ ...(stop ? {} : wk), R: key(t, [[18.8, REST_R], [19.35, [-.12, .95, .52]]]), look: [-.2, .1], open: t < 19.85 ? talk(t) : 0, smile: key(t, [[18.8, .8], [20.0, -.3]]), brow: [key(t, [[18.8, .5], [20.0, .9]]), key(t, [[18.8, 0], [20.0, -.5]])], lid: blink(t, 1) });
  a.b.set({ R: lerpA(REST_R, [-.1, .8, .24], l), L: lerpA(REST_L, [.12, .84, .24], l), happy: l > .5, open: l * (.65 + j * .2), smile: 1, lean: -.14 * l, hx: -.22 * l + j * .04 * l, bob: j * .012 * l });
  a.e.set({ R: lerpA(REST_R, [-.08, .85, .3], l), L: lerpA(REST_L, [.35, 1.05, .42], l), happy: l > .5, open: l * (.65 - j * .2), smile: 1, lean: -.1 * l, hx: -.2 * l - j * .04 * l, bob: -j * .012 * l });
  if (t < 19.85) move(t, 18.88, 19.85, [[.6, 1.5, 4.9], [.1, 1.15, 0], 36], [[.2, 1.45, 4.5], [0, 1.18, 0], 36]); else move(t, 19.85, 20.75, [[.35, 1.35, 3.2], [-.75, 1.3, 0], 34], [[.1, 1.4, 2.7], [-.78, 1.36, 0], 33]);
}, (t) => { bubble(pop(t, 19.95, 20.75), 'HA-HA-HA!', a.e.headPos().lerp(a.b.headPos(), .5), { loud: true, size: 74, dy: -20 }); });
const lerpA = (p, q, k) => p.map((v, i) => lerp(v, q[i], k));

shot(20.75, A, (t) => { // "you don't get American humour"
  reset(); at(a.t, .78, .45, -.75); at(a.b, -1.15, .1, .75); at(a.e, -.42, -.35, .6);
  const j = wob(t, 24), q = t > 21.5; A.dyn.wheel.rotation.z = -t * 9;
  a.b.set({ R: [-.1, .8, .24], L: [.12, .84, .24], happy: true, open: .5 + j * .2, smile: 1, lean: -.08, bob: j * .012 }); a.e.set({ R: key(t, [[20.7, [-.1, .9, .4]], [21.5, [-.26, 1.08, .5]]]), L: [.34, .74, .2], look: [.4, -.05], hy: .12, open: talk(t), smile: .9, brow: [.6, 0], lid: .25, tilt: wob(t, 6) * .03 });
  const s = smooth(21.55, 22.6, t); a.t.set({ look: [-.05, .02], hy: .45, hx: .02, smile: lerp(-.2, -1, s), brow: [lerp(.8, -.55, s), lerp(-.4, .95, s)], lid: lerp(0, .3, s) + (t > 22.3 && t < 22.45 ? .7 : 0), open: 0, R: key(t, [[20.7, [-.12, .95, .52]], [21.5, REST_R]], .5) });
  if (q) move(t, 21.5, 23.6, [[-.35, 1.6, 2.9], [.62, 1.42, .35], 36], [[.12, 1.5, 1.75], [.72, 1.43, .4], 34], false); else move(t, 20.75, 21.5, [[.9, 1.55, 3.2], [-.5, 1.32, 0], 32], [[.7, 1.5, 2.9], [-.45, 1.34, 0], 31]);
}, (t) => { badge(pop(t, 20.85, 21.5), 'ZARAFAT İDİ!', { size: 110, rot: -.04 }); bubble(pop(t, 21.62, 22.55), 'Siz amerikan yumorunu başa düşmürsünüz!', V(-.3, 2, .2), { size: 48, dy: -40 }); });

shot(23.666, A, (t) => { // takes the hat
  reset(); hide(a.e, a.b); loose.visible = true; at(a.t, 0, .3, 0); const u = t - 23.666, on = t > 24.95;
  a.t.set({ R: key(t, [[23.6, REST_R], [24.35, [-.4, .95, .3], .2], [24.75, [-.3, 1.7, .08], .25], [25.12, REST_R, .2]]), look: [0, 0], brow: [key(t, [[23.6, -.4], [25, .1]]), .9], lid: .25 + blink(t, 1.2) * .6, open: talk(t) * .9, smile: -.3, hx: .05, L: [.27, .74, .14] });
  a.t.root.updateMatrixWorld(true); if (on) { loose.position.copy(a.t.head.localToWorld(V(0, 0, 0))); loose.rotation.set(0, 0, 0); } else { const h = a.t.handPos(-1), k = smooth(24.7, 24.95, t), top = a.t.head.localToWorld(V(0, 0, 0)); const free = V(-1.1 + u * .2, 1.1, .5), grab = h.clone().add(V(-.2, -.3, .0)); loose.position.copy(t < 24.4 ? free : grab).lerp(top, k); loose.visible = t > 24.3; loose.rotation.z = (1 - k) * .5; }
  move(t, 23.666, 25.2, [[-.5, 1.45, 3.4], [0, 1.3, 0], 34], [[.15, 1.45, 2.7], [0, 1.38, 0], 33]);
});

const walkers = (S, t, o = 0) => S.walkers.forEach((w, i) => { const dir = i % 2 ? -1 : 1, sp = .75 + i * .15, x = ((t * sp * dir + i * 3.4 + o + 5) % 11 + 11) % 11 - 5.5; w.at(x, -1.95 - .28 * (i % 2), dir * Math.PI / 2, .98, .12); w.set({ ...walk(t * sp * 2.7 + i, .19), smile: .4, lid: blink(t, i) }); });
shot(25.2, E, (t) => { // out in New York
  walkers(E, t); const u = t - 25.2; at(e.t, -1.2 + u * 1.05, .55, 1.1); e.t.set({ ...walk(u * 3.1, .2), lean: .05, brow: [-.2, .8], hy: -.25, look: [-.2, 0], open: talk(t), smile: key(t, [[25, -.4], [25.95, .8]]), lid: .12 + blink(t) });
  move(t, 25.2, 26.7, [[.4, 1.0, 6.2], [-.9, 1.55, 0], 38], [[1.0, 1.2, 4.9], [-.1, 1.5, 0], 36], false);
}, (t) => badge(pop(t, 25.3, 26.65), 'MƏN GETDİM!', { x: 1420, y: 170, size: 82 }));

shot(26.7, G, (t) => { // rival current
  const u = t - 26.7, on = t > 27.45; at(gg.t, -1.0, .35, .35); motor.wheel.rotation.z = -14 * Math.max(0, t - 27.4) ** 1.6; motor.position.y = on ? Math.abs(wob(t, 40)) * .012 : 0; acText.scale.setScalar(key(t, [[27.4, .001], [27.5, 1]], .3)); acText.visible = t > 27.5;
  gfx.clear(); if (on) { const k0 = Math.floor(t * 14); for (let i = 0; i < 4; i++) { const R = rnd(k0 * 5 + i), an = R() * Math.PI, r = 1.05 + R() * .7; bolt(gfx, V(1.15 + Math.cos(an) * .5, .72 + Math.sin(an) * .5, .15), V(1.15 + Math.cos(an) * r, .72 + Math.sin(an) * r, .3 * R()), k0 * 9 + i, .013); } }
  gg.t.set({ L: key(t, [[26.7, REST_L], [27.2, [.42, 1.18, .4]]]), R: key(t, [[26.7, [-.16, 1.0, .3]], [27.2, [-.29, .74, .14]]]), hy: key(t, [[26.7, 0], [27.2, .2], [28.0, -.3]]), look: [0, 0], open: talk(t), smile: .95, brow: [.4, .55], lid: .16 + blink(t, .9), hz: wob(t, 5) * .04 });
  move(t, 26.7, 28.87, [[-1.3, 1.45, 3.3], [-.65, 1.3, 0], 36], [[.25, 1.35, 5.2], [.1, 1.4, 0], 38]);
}, (t) => badge(pop(t, 28.05, 28.87), 'EDİSONA RƏQİB!', { x: 1290, y: 415, size: 74 }));

const dig = (t) => { // shovel swing, one scoop per 0.95 s
  const p = (t / .95) % 1, s = p < .4 ? smooth(0, .4, p) : 1 - smooth(.55, .95, p); at(f.t, .1, .75, -.35, -.42); f.t.shadow.visible = false;
  f.t.set({ R: [-.28, lerp(.62, 1.05, s), lerp(.42, .36, s)], L: [.12, lerp(.88, 1.2, s), lerp(.34, .28, s)], lean: lerp(.28, .02, s), hx: lerp(-.12, 0, s), twist: s * -.3, brow: [.1, -.3], look: [0, 0], open: talk(t), smile: -.2, lid: .2 + blink(t) });
  F.updateMatrixWorld(true); const l = f.t.handPos(1), r = f.t.handPos(-1), d0 = r.clone().sub(l).normalize(); sh.position.copy(r).addScaledVector(d0, .05); sh.quaternion.setFromUnitVectors(V(0, -1, 0), d0);
  clods.forEach((c, i) => { const q = (p - .36) / .55; c.visible = q > 0 && q < 1; const tip = V(-.5, .95, 1.2); c.position.set(lerp(tip.x, -2.1 + (i % 4) * .14, q) + (i % 3) * .05, tip.y + q * 1.7 - q * q * 2.3 + (i % 5) * .05, lerp(tip.z, .2 + (i % 3) * .16, q)); });
};
shot(28.869, F, (t) => { walkers(F, t, 2); ffx.clear(); fl.intensity = 0; dig(t - 28.869 + .1); f.t.drawMouth(talk(t), -.2);
  move(t, 28.869, 32.05, [[1.7, 1.9, 5.4], [-.3, .85, .5], 38], [[.5, 1.45, 3.9], [-.1, .85, .7], 36]);
}, (t) => { badge(pop(t, 31.05, 32.05), 'GÜNƏ 2 $', { size: 110 }); });

shot(32.05, F, (t) => { // the world's electricity in my head, a shovel in my hand
  walkers(F, t, 2); clods.forEach((c) => { c.visible = false; }); at(f.t, .1, .75, 0, -.2); f.t.shadow.visible = false;
  const sad = smooth(33.45, 33.75, t), up = key(t, [[32, 0], [33.5, 1]], .3);
  f.t.set({ R: [-.36, lerp(.72, 1.12, up), .34], L: key(t, [[32, [.3, 1.5, .28]], [33.4, REST_L]]), look: [lerp(.1, -.5, sad), lerp(.35, -.05, sad)], hx: lerp(-.08, .04, sad), hy: -sad * .25, brow: [lerp(1, .3, sad), -.6 * sad], open: talk(t), smile: lerp(.8, -.8, sad), lid: sad * .25 + blink(t, .5) });
  F.updateMatrixWorld(true); const h = f.t.handPos(-1); sh.position.copy(h).add(V(0, .1, .06)); sh.quaternion.identity(); sh.rotateZ(Math.PI + .06); sh.visible = true;
  ffx.clear(); fl.intensity = 0; if (t < 33.4) { const k0 = Math.floor(t * 14), hc = f.t.head.localToWorld(V(0, .12, 0)); fl.position.copy(hc).add(V(0, .7, .5)); fl.intensity = 3 + (k0 % 3) * 2; for (let i = 0; i < 6; i++) { const R = rnd(k0 * 11 + i), an = Math.PI * (-.05 + 1.1 * (i + R()) / 6); bolt(ffx, hc.clone().add(V(Math.cos(an) * .42, Math.sin(an) * .36, 0)), hc.clone().add(V(Math.cos(an) * (.8 + R() * .3), Math.sin(an) * (.72 + R() * .22), .1)), k0 * 13 + i, .011); } }
  if (t < 33.45) move(t, 32.05, 33.45, [[.1, 1.35, 3.4], [.1, 1.4, .75], 34], [[.1, 1.35, 2.7], [.1, 1.42, .75], 34]); else move(t, 33.45, END, [[-.15, 1.3, 3.1], [-.05, 1.25, .75], 36], [[-.25, 1.25, 3.5], [-.1, 1.2, .75], 37]);
});

window.DUR = END; window.SHOTS = SH.map((s) => s.t0);
window.frame = (t, q = .94) => {
  const i = SH.findLastIndex((s) => t >= s.t0 - 1e-4), s = SH[Math.max(0, i)]; g.setTransform(PR, 0, 0, PR, 0, 0); s.draw(t); s.scene.updateMatrixWorld(true); gl.render(s.scene, cam);
  g.drawImage(gl.domElement, 0, 0, W, H); s.over?.(t); captions(t); return out.toDataURL('image/jpeg', q);
};
window.ready = true;

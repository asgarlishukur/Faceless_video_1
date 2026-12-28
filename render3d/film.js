// Tesla / Edison joke as a museum miniature. window.frame(t) draws second t and returns a JPEG; everything is a pure function of t.
import * as THREE from 'three';
import { TTFLoader } from 'three/addons/loaders/TTFLoader.js';
import { Font } from 'three/addons/loaders/FontLoader.js';
import { TextGeometry } from 'three/addons/geometries/TextGeometry.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { V, key, clamp, lerp, smooth, rnd, mat, mesh, box, acMotor, bolt } from './kit.js';
import { Character, walk, makeHat } from './people.js';
import * as LOOK from './look.js';

const W = 1920, H = 1080, PR = +(new URLSearchParams(location.search).get('scale') || 1);
await Promise.all([document.fonts.load('40px Alfa', 'Əş'), document.fonts.load('40px Zilla', 'Əş')]);
const { workshop, ship, board, empty, hall, street, ditch, shovel, coins, contact } = await import('./sets.js');
const gl = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true }); gl.setSize(W * PR, H * PR, false);
gl.shadowMap.enabled = true; gl.shadowMap.type = THREE.PCFSoftShadowMap; gl.toneMapping = THREE.NeutralToneMapping; gl.toneMappingExposure = 1.12;
const env = new THREE.PMREMGenerator(gl).fromScene(new RoomEnvironment(), .04).texture;
const out = document.createElement('canvas'); out.width = W * PR; out.height = H * PR; document.body.append(out); const g = out.getContext('2d');
const cam = new THREE.PerspectiveCamera(35, W / H, .05, 80);

const clip = await (await fetch('/samples/clip.json')).json(), amp = await (await fetch('/work/amp.json')).json();
const words = clip.flatMap((s) => s.words.map((w) => ({ x: w.text, a: s.start + w.start, b: s.start + w.end }))), END = clip.at(-1).start + clip.at(-1).duration;
const font = new Font(await new TTFLoader().loadAsync('/assets/fonts/AlfaSlabOne-Regular.ttf'));
const talk = (t) => words.some((q) => t > q.a - .03 && t < q.b + .03) ? clamp(amp[Math.round(t * 30)] * 1.25) * .95 : 0; // lips follow the real voice
const blink = (t, o = 0) => { const p = (t + o) % 2.7; return p < .15 ? 1 : 0; };
const wob = (t, f, o = 0) => Math.sin(t * f + o), mixA = (p, q, k) => p.map((v, i) => lerp(v, q[i], k));

// ---------- graphics: brass plates, paper slips, big spoken words ----------
const pop = (t, a, b) => t < a || t > b ? 0 : smooth(a, a + .16, t) * smooth(b, b - .12, t);
const type = (s, size, f = 'Alfa', al = 'center') => { g.font = `${size}px ${f}`; g.textAlign = al; g.textBaseline = 'middle'; };
const drop = (blur, a = .5) => { g.shadowColor = `rgba(0,0,0,${a})`; g.shadowBlur = blur * PR; g.shadowOffsetY = 8 * PR; };
/** Engraved brass plate that slides down on two chains. */
function plate(k, s, { x = W / 2, y = 120, size = 70, sub } = {}) {
  if (k <= .01) return; type(s, size); const w = Math.max(g.measureText(s).width, 200) + size * 1.5, h = size * 1.55 + (sub ? size * .62 : 0), oy = (k - 1) * (y + h);
  g.save(); g.translate(x, y + oy); g.strokeStyle = '#8A6420'; g.lineWidth = 6; for (const s1 of [-1, 1]) { g.setLineDash([12, 7]); g.beginPath(); g.moveTo(s1 * w * .36, -h / 2 + 8); g.lineTo(s1 * w * .36, -y - 400); g.stroke(); } g.setLineDash([]);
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
const caps = []; { let c = []; for (const w of words) { c.push(w); if (/[.!?:,]$/.test(w.x) || c.map((q) => q.x).join(' ').length > 19) { caps.push(c); c = []; } } if (c.length) caps.push(c); for (let i = caps.length - 1; i > 0; i--) if (caps[i].length === 1 && caps[i][0].x.length < 9 && !/[.!?]$/.test(caps[i - 1].at(-1).x)) { caps[i - 1].push(...caps[i]); caps.splice(i, 1); } }
/** Captions: no box, big slab letters; each word lights up in scarf yellow as it is said. */
function captions(t) {
  const i = caps.findLastIndex((q) => t >= q[0].a - .05); if (i < 0) return; const c = caps[i], size = 74; type('', size, 'Alfa', 'left'); const sp = 24, ws = c.map((w) => g.measureText(w.x.replace(/[.,:]$/, '')).width); let x = W / 2 - (ws.reduce((p, q) => p + q, 0) + sp * (c.length - 1)) / 2;
  c.forEach((w, n) => { const s = w.x.replace(/[.,:]$/, ''), said = t >= w.a - .04, now = said && t < (c[n + 1]?.a ?? 1e9) - .04, up = now ? 8 * Math.sin(clamp((t - w.a + .04) / .2) * Math.PI) : 0; g.lineJoin = 'round'; g.lineWidth = 16; g.strokeStyle = 'rgba(8,16,20,.92)'; g.strokeText(s, x, 985 - up); g.fillStyle = now ? '#FFC928' : said ? '#FBF1DC' : '#B9B4A6'; g.fillText(s, x, 985 - up); x += ws[n] + sp; });
}

// ---------- sets & cast ----------
const A = workshop(), B = ship(), C = empty({ year: '1885' }), D = hall(), E = street(), F = street(), G = empty({ year: 'MƏNİM CƏRƏYANIM' }), K = empty({ year: '1884–1885' }); const ALL = [A, B, C, D, E, F, G, K]; for (const s of ALL) s.environment = env;
const person = (s, look) => { const c = new Character(s.model, look); c.shadow = contact(s.model, 0, 0, .34, .6); return c; }, at = (c, x, z, ry, y) => { c.at(x, z, ry, 1, y); c.shadow?.position.set(x, .008 + (y || 0), z); return c; };
const a = { t: person(A, LOOK.TESLA), e: person(A, LOOK.EDISON), b: person(A, LOOK.BOSS), h: person(A, { ...LOOK.TESLA_COAT, hat: null }), h2: person(A, LOOK.TESLA_COAT) }, T = Object.fromEntries(Object.entries({ B, C, D, G, K }).map(([k, s]) => [k, person(s, LOOK.TESLA)])), eT = person(E, LOOK.TESLA_COAT), fT = person(F, LOOK.TESLA_DIG);
const steel = mat('#C9D0D2', { metalness: .6, roughness: .3 }), wr = new THREE.Group(); box(wr, .035, .32, .022, steel, [0, .1, 0]); for (const s of [-1, 1]) box(wr, .03, .09, .026, steel, [s * .034, .3, 0], [0, 0, -s * .25]); wr.position.set(0, .07, .04); wr.rotation.x = 1.2; const wrenchOf = (c) => { const w = wr.clone(); c.arms[0].hand.add(w); return w; }; wrenchOf(T.B); wrenchOf(T.D); const wA = wrenchOf(a.t);
const text3 = (p, s, size, pos) => { const geo = new TextGeometry(s, { font, size, depth: size * .22, curveSegments: 10, bevelEnabled: true, bevelThickness: size * .03, bevelSize: size * .022, bevelSegments: 3 }); geo.computeBoundingBox(); geo.translate(-(geo.boundingBox.max.x + geo.boundingBox.min.x) / 2, 0, 0); return mesh(geo, [mat('#F2C454', { roughness: .3, metalness: .5 }), mat('#8A5A1C', { roughness: .4, metalness: .5 })], p, pos); };
const money = text3(C.model, '50  000 $', .74, [.72, 0, -1.75]), pile = coins(C.model); pile.position.z = .2;
const chalk = board(K.model); chalk.position.set(-.35, 0, -.55);
const motor = acMotor(G.model); motor.position.set(1.05, 0, 0); contact(G.model, 1.05, 0, .85, .5); const gfx = new THREE.Group(); G.model.add(gfx); const gl1 = new THREE.PointLight('#8FD8FF', 0, 6); gl1.position.set(1.05, 1.5, .8); G.model.add(gl1);
const trench = ditch(F.model), sh = shovel(F.model), clods = Array.from({ length: 12 }, (_, i) => mesh(new THREE.DodecahedronGeometry(.045 + (i % 4) * .014, 0), trench.dirt, F.model)), ffx = new THREE.Group(); F.model.add(ffx); const fl = new THREE.PointLight('#8FD8FF', 0, 5); F.model.add(fl);
const loose = new THREE.Group(); makeHat(loose, 'topper', LOOK.TESLA_COAT.hatColor); A.model.add(loose);

/** Camera on an arc round the model: from/to = [angle deg, camera height, distance, target x, y, z, lens]. Starts with a short swing like a turned display case. */
function orbit(t, t0, t1, A0, B0, { swing = 14, ease = 1.6 } = {}) {
  const k = 1 - (1 - clamp((t - t0) / (t1 - t0))) ** ease, q = A0.map((v, i) => lerp(v, B0[i], k)), an = (q[0] + swing * Math.exp(-(t - t0) * 7)) * Math.PI / 180;
  cam.position.set(q[3] + Math.sin(an) * q[2], q[1], q[5] + Math.cos(an) * q[2]); cam.fov = q[6]; cam.updateProjectionMatrix(); cam.lookAt(q[3], q[4], q[5]);
}
const only = (...c) => { for (const q of Object.values(a)) { q.root.visible = q.shadow.visible = c.includes(q); } };
const RL = [.27, .60, .08], RR = [-.27, .60, .08], amber = new THREE.Color('#F2A65A'), noon = new THREE.Color('#FFE2A0'), night = new THREE.Color('#13284A');
const lit = (day) => { A.sky.color.copy(night).lerp(noon, day); A.keyLight.intensity = lerp(1.15, 3.1, day); A.keyLight.color.set('#8FB8E0').lerp(new THREE.Color('#FFE0B0'), clamp(day * 1.6)); };
const reset = () => { only(a.t); loose.visible = wA.visible = false; lit(1); A.clock.setTime(10.5); A.orbit.visible = false; A.dyn.wheel.rotation.z = 0; };

const SH = [], shot = (t0, scene, draw, over) => SH.push({ t0, scene, draw, over });
shot(0, A, (t) => { // the case comes to life
  reset(); at(a.t, 0, .75, .1); a.t.set({ R: key(t, [[0, RR], [.15, [-.42, 1.5, .2]]], .3), L: [.1, .86, .26], tilt: wob(t, 7) * .02, hz: -.08, look: [0, .1], brow: [.5, 0], open: talk(t), smile: .8, lid: blink(t, 1.9), wind: .15 }); if (t > .15) a.t.arms[0].hand.rotateZ(wob(t, 18) * .3);
  orbit(t, 0, .95, [-34, 3.2, 8.2, 0, 1.0, 0, 34], [10, 1.75, 3.0, .28, 1.52, .75, 34], { swing: 0, ease: 2.6 });
}, (t) => plate(pop(t, .3, 1.09), 'NİKOLA TESLA', { x: 1430, y: 330, size: 64, sub: 'mühəndis, cibində 4 sent' }));

shot(1.09, A, (t) => { // Edison
  reset(); only(a.t, a.e); const u = t - 1.09, s = wob(u, 15) * .03 * smooth(.25, .4, u); at(a.t, -.47, .75, .95); at(a.e, .47, .75, -.95); const hand = (q) => { const v = key(u, [[0, RR], [.05, q]]); v[1] += s; return v; };
  a.t.set({ R: hand([.03, .90, .54]), look: [.3, 0], open: talk(t), smile: .7, brow: [.4, 0], lid: blink(t), hx: .03 }); a.e.set({ R: hand([.03, .90, .54]), L: [.34, .72, .16], look: [-.2, .1], smile: .4, lid: .3 * (1 - blink(t, 1)) + blink(t, 1), brow: [-.2, -.2], hx: -.04 }); A.dyn.wheel.rotation.z = -t * 9;
  orbit(t, 1.09, 2.74, [-30, 1.15, 4.3, 0, 1.35, .6, 36], [12, 1.5, 3.7, .05, 1.42, .7, 34]);
}, (t) => plate(pop(t, 1.45, 2.74), 'TOMAS EDİSON', { x: 1480, y: 130, size: 56 }));

shot(2.74, B, (t) => { // ship at night, then sunrise
  const u = t - 2.74, fix = smooth(4.95, 5.25, t), roll = wob(t, 2.1) * .045; B.model.rotation.set(wob(t, 1.6, 1) * .02, 0, roll); B.model.position.y = wob(t, 2.1, .8) * .05; at(T.B, -.55, .45, 1.0 * (1 - fix) + .15);
  B.sky.color.copy(night).lerp(new THREE.Color('#FFB27A'), smooth(4.5, 5.4, t)); B.keyLight.intensity = lerp(1.7, 3.4, fix); B.keyLight.color.set('#A8C4E8').lerp(new THREE.Color('#FFC890'), fix);
  const p = B.sea.geometry.attributes.position, p0 = B.seaBase; for (let i = 0; i < p.count; i++) p.setY(i, .11 * Math.sin(p0.getX(i) * 1.5 + t * 2.4) + .09 * Math.sin(p0.getZ(i) * 1.9 - t * 1.9 + p0.getX(i))); p.needsUpdate = true;
  B.dyn.wheel.rotation.z = -16 * Math.max(0, t - 5) ** 1.5; B.dyn.position.x = .72 + (1 - fix) * wob(t, 55) * .008;
  B.smoke.forEach((m, i) => { const q = (u * .75 + i / 9) % 1; m.position.set(.72 + wob(q * 5, 1, i) * .15 + (i % 3 - 1) * .2, 1.45 + q * 1.5, -.55 + (i % 2) * .15); m.scale.setScalar(.45 + q * 1.6); m.material.opacity = (1 - q) * .7 * (1 - fix); m.visible = fix < .98; });
  B.fx.clear(); if (fix < .3) for (let i = 0; i < 3; i++) { const k = Math.floor(t * 12) * 7 + i, R = rnd(k); if (R() > .35) bolt(B.fx, V(.46 + (i % 2) * .52, 1.0, -.25), V(.35 + R() * .8, .5 + R() * 1.1, .1), k, .007, '#FFF0B0'); }
  const w = wob(t, 14) * .07; T.B.set(fix < .5 ? { R: [-.04, .94 + w, .46], L: [.24, .82 - w * .5, .38], lean: .14, look: [.2, -.3], brow: [-.3, -.5], open: talk(t) * .8, smile: -.1, lid: blink(t, .4), tilt: -roll } : { R: [-.36, 1.52 + wob(t, 13) * .04, .05], L: [.36, 1.52 - wob(t, 13) * .04, .05], happy: true, open: .35 + talk(t) * .6, smile: 1, brow: [.8, 0], bob: Math.abs(wob(t, 9)) * .05, tilt: -roll });
  if (t < 4.79) orbit(t, 2.74, 4.79, [-38, 3.0, 8.0, 0, .9, 0, 36], [-24, 1.75, 4.2, .1, 1.25, 0, 36], { ease: 2 }); else orbit(t, 4.79, 6.1, [20, 1.0, 4.4, .1, 1.35, 0, 36], [2, 1.35, 4.9, .1, 1.3, 0, 37], { swing: 0 });
}, (t) => plate(pop(t, 5.1, 6.108), 'BİR GECƏYƏ HAZIR!', { size: 72 }));

const hour = (t) => lerp(10.5, 29, clamp(lerp(0, .34, clamp((t - 7.0) / .9)) + lerp(0, .66, smooth(7.9, 8.75, t)))), hhmm = (h) => `${String(Math.floor(h % 24)).padStart(2, '0')}:${String(Math.floor(h * 60 + .01) % 60).padStart(2, '0')}`;
shot(6.108, A, (t) => { // one long working day: sun and moon turn behind the model
  reset(); const h = hour(t), run = t > 7.0 && t < 8.8; A.orbit.visible = true; A.orbit.rotation.z = -(h - 12.5) / 24 * Math.PI * 2; A.clock.setTime(h); lit(clamp(.5 + .62 * Math.cos((h - 13) / 24 * Math.PI * 2))); wA.visible = true; at(a.t, -1.25, .35, -.75); A.dyn.wheel.rotation.z = -h * 2; const w = wob(t, run ? 34 : 15);
  const tired = smooth(8.6, 9.0, t); a.t.set({ R: [-.02, .92 + w * .1, .46], L: [.22, .8, .38], lean: .14 + tired * .14, hx: tired * .2, look: [0, -.2], brow: [.1, -.3 + tired * .7], open: talk(t) * .8, smile: lerp(.4, -.3, tired), lid: Math.max(tired * .55, blink(t)), tired });
  orbit(t, 6.108, 9.54, [-30, 2.3, 6.3, 0, 1.42, 0, 40], [16, 1.8, 5.6, -.2, 1.55, 0, 40], { ease: 1.1 });
}, (t) => plate(pop(t, 6.35, 9.54), hhmm(hour(t)), { x: 1610, y: 150, size: 84 }));

shot(9.54, K, (t) => { // tally of a year
  const n = Math.round(clamp((t - 9.6) / 1.15) * 365), tired = smooth(10.4, 10.9, t); if (K.n !== n) chalk.tally(K.n = n); at(T.K, .95, .35, t < 10.4 ? -.5 : -.12);
  T.K.set({ R: key(t, [[9.5, [-.42, 1.25 + wob(t, 26) * .12, .1]], [10.45, [-.24, .58, .1]]], .3), L: key(t, [[9.5, RL], [10.6, [.22, .56, .1]]], .4), hz: tired * .14 + wob(t, 2.4) * .03, hx: tired * .12, lid: Math.max(tired * .55, blink(t)), brow: [.1 + tired * .3, .7 * tired], look: [-.2 * (1 - tired), 0], open: talk(t) * .8, smile: lerp(.3, -.8, tired), bob: -.03 * tired, lean: .08 * tired, tired });
  if (t < 10.42) orbit(t, 9.54, 10.42, [-26, 1.6, 4.6, .1, 1.45, 0, 36], [-12, 1.6, 4.3, .15, 1.48, 0, 36]); else orbit(t, 10.42, 11.8, [-6, 1.5, 3.5, .5, 1.55, .2, 36], [8, 1.7, 2.5, .72, 1.68, .3, 35], { swing: 0 });
}, (t) => { plate(pop(t, 9.62, 10.42), `${Math.round(clamp((t - 9.6) / 1.15) * 365)} GÜN`, { x: 1450, y: 150, size: 84 }); plate(pop(t, 10.95, 11.8), 'İSTİRAHƏT: 0', { x: 1470, y: 170, size: 66 }); });

shot(11.798, A, (t) => { // the promise
  reset(); only(a.t, a.b); at(a.b, -.55, .6, .85); at(a.t, .6, .6, -.75); const say = t > 12.35; A.dyn.wheel.rotation.z = -t * 6;
  a.b.set({ R: key(t, [[11.8, RR], [12.4, [-.32, 1.15, .4]], [13.85, [-.08, 1.28, .46]], [14.55, [-.02, 1.05, .5]]]), L: [.3, .74, .2], tilt: wob(t, 5) * .025, look: [.2, .1], open: say ? talk(t) : 0, smile: .5, brow: [.3 + .4 * wob(t, 6), -.2], lid: Math.max(.2, blink(t, .7)), hx: -.04 });
  a.t.set({ look: [-.2, 0], smile: key(t, [[11.8, .1], [14, 1]]), brow: [key(t, [[11.8, 0], [13.9, 1.2]]), 0], lid: blink(t, 2), open: t > 14.05 ? .5 : 0, L: key(t, [[11.8, RL], [14.1, [.12, .98, .3]]]), R: key(t, [[11.8, RR], [14.1, [-.12, .98, .3]]]), bob: t > 14.1 ? Math.abs(wob(t, 12)) * .03 : 0 });
  if (t < 13.8) orbit(t, 11.798, 13.8, [34, 1.35, 3.6, -.25, 1.5, .6, 36], [20, 1.5, 3.1, -.3, 1.58, .6, 35]); else orbit(t, 13.8, 15.2, [-44, 1.9, 3.0, .25, 1.55, .6, 36], [-30, 1.7, 2.6, .35, 1.6, .6, 36], { swing: -10 });
}, (t) => { slip(t, 12.45, 13.8, 'Bu maşınları yaxşılaşdır!', { x: 640, y: 150 }); slip(t, 13.9, 15.2, '50 000 dollar sənindir!', { x: 960, y: 150, size: 80, red: true, rot: .02 }); });

shot(15.2, C, (t) => { // gold lifts him up
  const u = t - 15.2, k = key(u, [[-.1, .15], [0, 1]], .42); pile.scale.set(.6 + .4 * k, k, .6 + .4 * k); pile.rotation.y = u * .4; money.position.y = lerp(-.8, .95, smooth(0, .22, u)); at(T.C, 0, .2, -.05, k * .84); T.C.shadow.visible = false;
  T.C.set({ L: [.36, 1.5 + wob(t, 14) * .05, .1], R: [-.36, 1.5 - wob(t, 14) * .05, .1], FL: [.12, .05, .04], FR: [-.12, .07, .0], happy: true, open: .55 + talk(t) * .4, smile: 1, brow: [1, 0], wind: .5 });
  orbit(t, 15.2, 15.85, [-22, .9, 5.6, 0, 1.6, 0, 40], [6, 1.0, 5.0, 0, 1.72, 0, 42], { swing: 0 });
});

shot(15.85, A, (t) => { // no sleep, no food
  reset(); lit(.05); A.clock.setTime(3 + (t - 15.85) * 1.5); wA.visible = true; at(a.t, -1.25, .35, -.75); const w = wob(t, 20);
  a.t.set({ R: [-.02, .92 + w * .09, .46], L: [.22, .8, .38], lean: .14, hx: .08 + w * .02, look: [0, -.2], lid: Math.max(.5, blink(t)), brow: [-.2, .5], open: talk(t) * .8, smile: -.4, tired: 1 }); A.dyn.wheel.rotation.z = w * .1;
  orbit(t, 15.85, 17.19, [38, 1.0, 3.4, -1.4, 1.35, .1, 38], [22, 1.4, 2.9, -1.35, 1.45, .1, 38]);
}, (t) => { plate(pop(t, 15.95, 17.19), 'YUXU: 0', { x: 1400, y: 140, size: 62 }); plate(pop(t, 16.62, 17.19), 'YEMƏK: 0', { x: 1400, y: 300, size: 62 }); });

shot(17.19, D, (t) => { // 24 machines around him, camera climbs in a spiral
  const n = clamp((t - 17.25) / 1.1) * 24; D.dyns.forEach((m, i) => { const k = clamp(n - i); m.visible = k > 0; m.scale.set(m.k, m.k * key(k, [[0, .3], [.01, 1]], .9), m.k); if (m.wheelRef) m.wheelRef.rotation.z = -t * 10 - i; });
  at(T.D, 0, 0, .2 + (t - 17.19) * .5); T.D.set({ R: key(t, [[17.1, [-.3, .8, .2]], [18.0, [-.36, 1.52, .1]]]), L: [.26, .74, .14], open: talk(t), smile: .9, brow: [.7, 0], hz: wob(t, 4) * .05, hx: -.15 });
  orbit(t, 17.19, 18.88, [-60, 1.7, 3.6, 0, 1.4, 0, 40], [25, 6.4, 7.6, 0, .25, .2, 42], { swing: 0, ease: 1.5 });
}, (t) => plate(pop(t, 17.3, 18.88), `${Math.round(clamp((t - 17.25) / 1.1) * 24)} / 24`, { x: 1600, y: 150, size: 84 }));

const trio = () => { only(a.t, a.e, a.b); at(a.b, -1.05, .35, .85); at(a.e, -.28, .1, .7); };
shot(18.88, A, (t) => { // asks for the money, they laugh
  reset(); trio(); const k = clamp((t - 18.88) / .95), stop = k >= 1; at(a.t, lerp(2.0, .82, k), .85, stop ? -.95 : -1.3); const l = smooth(19.85, 20.0, t), j = wob(t, 24);
  a.t.set({ ...(stop ? {} : walk(k * 2.8, .22 * (1 - k * .9))), R: key(t, [[18.8, RR], [19.35, [-.08, .92, .5]]]), look: [-.1, 0], open: t < 19.85 ? talk(t) : 0, smile: key(t, [[18.8, .8], [20.0, -.4]]), brow: [key(t, [[18.8, .5], [20.0, .9]]), key(t, [[18.8, 0], [20.0, .5]])], lid: blink(t, 1) });
  a.b.set({ R: mixA(RR, [-.08, .78, .27], l), L: mixA(RL, [.10, .84, .27], l), happy: l > .5, open: l * (.65 + j * .2), smile: 1, lean: -.14 * l, hx: -.2 * l + j * .04 * l, bob: j * .012 * l }); a.e.set({ R: mixA(RR, [-.08, .8, .28], l), L: mixA(RL, [.30, 1.02, .4], l), happy: l > .5, open: l * (.65 - j * .2), smile: 1, lean: -.1 * l, hx: -.18 * l - j * .04 * l, bob: -j * .012 * l });
  if (t < 19.85) orbit(t, 18.88, 19.85, [30, 2.6, 5.4, .1, 1.2, .4, 36], [14, 1.9, 4.7, .1, 1.35, .4, 36]); else orbit(t, 19.85, 20.75, [-14, .95, 3.1, -.6, 1.55, .3, 36], [2, 1.15, 2.8, -.62, 1.58, .3, 36], { swing: -10 });
}, (t) => { for (let i = 0; i < 3; i++) slip(t, 19.95 + i * .14, 20.75, 'HA!', { x: 1130 + i * 230, y: 170 + (i % 2) * 120, size: 84 + i * 12, rot: [-.12, .08, -.05][i], red: true }); });

shot(20.75, A, (t) => { // "it was a joke"
  reset(); trio(); at(a.t, .82, .85, -.95); const j = wob(t, 24), s = smooth(21.55, 22.6, t); A.dyn.wheel.rotation.z = -t * 9;
  a.b.set({ R: [-.08, .78, .27], L: [.10, .84, .27], happy: true, open: .5 + j * .2, smile: 1, lean: -.08, bob: j * .012 }); a.e.set({ R: key(t, [[20.7, [-.1, .9, .36]], [21.5, [-.24, 1.08, .42]]]), L: [.32, .74, .18], look: [.3, 0], hy: .3, open: talk(t), smile: .9, brow: [.6, -.2], lid: Math.max(.25, blink(t, 1.4)), tilt: wob(t, 6) * .03 });
  a.t.set({ hy: .6 * s, hx: .03, look: [0, 0], smile: lerp(-.3, -1, s), brow: [lerp(.8, .1, s), lerp(.3, 1, s)], lid: Math.max(.35 * s, t > 22.3 && t < 22.45 ? 1 : 0), open: 0, R: key(t, [[20.7, [-.08, .92, .5]], [21.5, RR]], .5), tired: s });
  if (t < 21.5) orbit(t, 20.75, 21.5, [22, 1.75, 3.4, -.3, 1.55, .4, 34], [14, 1.65, 3.1, -.25, 1.58, .4, 34], { swing: 0 }); else orbit(t, 21.5, 23.66, [-32, 1.9, 3.1, .5, 1.6, .6, 36], [2, 1.68, 1.55, .80, 1.67, .85, 38], { swing: -8, ease: 1.3 });
}, (t) => { slip(t, 20.8, 21.5, 'ZARAFAT İDİ!', { x: 1400, y: 170, size: 96, red: true, rot: .04 }); slip(t, 21.6, 22.75, 'Amerikan yumorunu başa düşmürsünüz!', { x: 760, y: 140, size: 58 }); });

shot(23.666, A, (t) => { // coat on, hat on
  reset(); const c = t > 24.95 ? a.h2 : a.h; only(c); at(c, 0, .8, .15); c.set({ R: key(t, [[23.6, RR], [24.3, [-.36, .95, .34], .2], [24.75, [-.24, 1.66, .10], .25], [25.12, RR, .2]]), brow: [key(t, [[23.6, .1], [25, -.2]]), key(t, [[23.6, .8], [24.9, -.8]])], lid: Math.max(.2, blink(t, 1.2)), open: talk(t) * .9, smile: key(t, [[23.6, -.5], [25, .1]]), L: [.12, .84, .26], wind: .1 });
  A.model.updateMatrixWorld(true); const k = smooth(24.72, 24.95, t), top = c.head.getWorldPosition(V(0, 0, 0)), h = c.handPos(-1).add(V(-.10, -.16, .10)); loose.visible = t > 24.25 && t <= 24.95; loose.position.copy(t < 24.4 ? h.clone().add(V(-.7 * (24.4 - t) / .15, 0, 0)) : h).lerp(top, k); loose.rotation.set((1 - k) * 1.0, c.root.rotation.y * k, 0); 
  orbit(t, 23.666, 25.2, [-22, 1.35, 3.3, 0, 1.55, .8, 36], [14, 1.55, 2.6, 0, 1.68, .8, 36]);
});

const crowd = (S, t, o = 0) => S.walkers.forEach((w, i) => { const d = i % 2 ? -1 : 1, an = d * ((t % 60 - o) * .24 - .75) + (i - 1) * .55, r = 2.75 - .3 * (i % 2); w.at(Math.sin(an) * r, -Math.cos(an) * r, Math.atan2(d * Math.cos(an), d * Math.sin(an)), .95); w.set({ ...walk(t * 1.35 + i, .22), smile: .4, lid: blink(t, i) }); });
shot(25.2, E, (t) => { // walks round the little New York
  crowd(E, t, 25); const u = t - 25.2, an = -.75 + u * .62, r = 1.5; at(eT, Math.sin(an) * r, Math.cos(an) * r + .1, an + Math.PI / 2); eT.set({ ...walk(u * 2.5, .25), brow: [-.1, -.8], hy: -.55, open: talk(t), smile: key(t, [[25, -.5], [25.95, .9]]), lid: Math.max(.15, blink(t)), wind: .8 });
  orbit(t, 25.2, 26.7, [-34, 3.6, 7.8, 0, 1.2, 0, 38], [6, 1.5, 4.6, .1, 1.5, .8, 38], { ease: 2 });
}, (t) => plate(pop(t, 25.3, 26.65), 'MƏN GETDİM!', { x: 1470, y: 150, size: 68 }));

shot(26.7, G, (t) => { // his own current
  const on = t > 27.4; at(T.G, -.75, .55, .35); motor.wheel.rotation.z = -14 * Math.max(0, t - 27.35) ** 1.6; motor.position.y = on ? Math.abs(wob(t, 40)) * .012 : 0; gfx.clear(); G.keyLight.intensity = on ? 2.0 : 3.1; gl1.intensity = on ? 9 + 5 * wob(Math.floor(t * 14), 2.3) : 0;
  if (on) { const k0 = Math.floor(t * 14); for (let i = 0; i < 6; i++) { const R = rnd(k0 * 5 + i), an = R() * Math.PI, r = 1.0 + R() * .9; bolt(gfx, V(1.05 + Math.cos(an) * .42, .62 + Math.sin(an) * .42, .1), V(1.05 + Math.cos(an) * r, .62 + Math.sin(an) * r, .3 * R()), k0 * 9 + i, .012); } }
  T.G.set({ L: key(t, [[26.7, RL], [27.2, [.42, 1.12, .36]]]), R: key(t, [[26.7, [-.12, 1.0, .3]], [27.2, [-.26, .74, .14]]]), hy: key(t, [[26.7, 0], [27.2, .4], [28.0, -.2]]), open: talk(t), smile: 1, brow: [.4, -.7], lid: Math.max(.12, blink(t, .9)), hz: wob(t, 5) * .04, wind: on ? .6 : 0 });
  orbit(t, 26.7, 28.87, [-36, 1.5, 3.4, -.5, 1.55, .3, 36], [14, 1.7, 5.4, .2, 1.3, .1, 38], { ease: 1.8 });
}, (t) => plate(pop(t, 28.0, 28.87), 'EDİSONA RƏQİB!', { size: 74 }));

shot(28.869, F, (t) => { // digging
  crowd(F, t, 29.5); ffx.clear(); fl.intensity = 0; sh.visible = true; const p = ((t - 28.77) / .95) % 1, s = p < .4 ? smooth(0, .4, p) : 1 - smooth(.55, .95, p); at(fT, .15, 1.35, -.35, -.5); fT.shadow.visible = false;
  fT.set({ R: [-.24, lerp(.60, 1.0, s), lerp(.42, .36, s)], L: [.14, lerp(.86, 1.16, s), lerp(.32, .26, s)], lean: lerp(.34, .02, s), hx: lerp(-.16, 0, s), twist: s * -.3, brow: [.1, .3], open: talk(t), smile: -.3, lid: blink(t), wind: s * .5 });
  F.model.updateMatrixWorld(true); const l = fT.handPos(1), r = fT.handPos(-1), d0 = r.clone().sub(l).normalize(); sh.position.copy(r).addScaledVector(d0, .05); sh.quaternion.setFromUnitVectors(V(0, -1, 0), d0);
  clods.forEach((c, i) => { const q = (p - .36) / .55; c.visible = q > 0 && q < 1; c.position.set(lerp(-.45, -1.85 + (i % 4) * .12, q) + (i % 3) * .05, .95 + q * 1.7 - q * q * 2.2 + (i % 5) * .05, lerp(1.75, .85 + (i % 3) * .12, q)); });
  orbit(t, 28.869, 32.05, [38, 3.1, 6.6, 0, 1.0, .6, 38], [-12, 1.6, 4.0, -.1, 1.15, 1.2, 38], { ease: 1.5 });
}, (t) => plate(pop(t, 31.0, 32.05), 'GÜNƏ 2 $', { x: 1500, y: 150, size: 88 }));

shot(32.05, F, (t) => { // electricity in the head, a shovel in the hand; the case closes on a wide view
  crowd(F, t, 29.5); clods.forEach((c) => { c.visible = false; }); at(fT, .15, 1.35, .05, -.25); fT.shadow.visible = false; const sad = smooth(33.45, 33.75, t), up = key(t, [[32, 0], [33.5, 1]], .3);
  fT.set({ R: [-.32, lerp(.72, 1.08, up), .32], L: key(t, [[32, [.24, 1.45, .26]], [33.4, RL]]), look: [-.3 * sad, lerp(.3, 0, sad)], hx: lerp(-.1, .04, sad), hy: -sad * .3, brow: [lerp(1, .3, sad), .7 * sad], open: talk(t), smile: lerp(.9, -.9, sad), lid: Math.max(sad * .3, blink(t, .5)), wind: .6 * (1 - sad) });
  F.model.updateMatrixWorld(true); sh.visible = true; sh.position.copy(fT.handPos(-1)).add(V(0, .1, .06)); sh.quaternion.identity(); sh.rotateZ(Math.PI + .06); ffx.clear(); fl.intensity = 0;
  if (t < 33.4) { const k0 = Math.floor(t * 14), hc = fT.head.getWorldPosition(V(0, 0, 0)).add(V(0, .12, 0)); fl.position.copy(hc).add(V(0, .7, .5)); fl.intensity = 4 + (k0 % 3) * 3; for (let i = 0; i < 6; i++) { const R = rnd(k0 * 11 + i), an = Math.PI * (-.05 + 1.1 * (i + R()) / 6); bolt(ffx, hc.clone().add(V(Math.cos(an) * .34, Math.sin(an) * .32, 0)), hc.clone().add(V(Math.cos(an) * (.8 + R() * .3), Math.sin(an) * (.72 + R() * .22), .1)), k0 * 13 + i, .010); } }
  if (t < 33.45) orbit(t, 32.05, 33.45, [-20, 1.2, 3.3, .1, 1.5, 1.35, 36], [6, 1.45, 2.7, .1, 1.55, 1.35, 36], { swing: 0 }); else orbit(t, 33.45, END, [8, 1.5, 3.2, .05, 1.35, 1.35, 36], [24, 3.4, 8.4, 0, 1.1, 0, 38], { swing: 0, ease: 1 });
});

window.DUR = END;
window.frame = (t, q = .94) => {
  const s = SH[Math.max(0, SH.findLastIndex((x) => t >= x.t0 - 1e-4))]; g.setTransform(PR, 0, 0, PR, 0, 0); s.scene.dust.position.set(wob(t, .3) * .3, (t * .05) % 1, 0); s.draw(t); s.scene.updateMatrixWorld(true); gl.render(s.scene, cam);
  g.drawImage(gl.domElement, 0, 0, W, H); const v = g.createRadialGradient(W / 2, H / 2, H * .5, W / 2, H / 2, W * .62); v.addColorStop(0, 'rgba(4,10,14,0)'); v.addColorStop(1, 'rgba(4,10,14,.38)'); g.fillStyle = v; g.fillRect(0, 0, W, H); s.over?.(t); captions(t); return out.toDataURL('image/jpeg', q);
};
window.ready = true;

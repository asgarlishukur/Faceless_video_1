// Sets: bright, full-frame places (workshop, ship engine room, colour stages, dynamo hall, New York street, ditch).
import * as THREE from 'three';
import { V, mat, mesh, box, cyl, ball, tube, lathe, canvasTex, rnd, dynamo, bulb, clock } from './kit.js';
import { Character } from './people.js';
import { PASSERS } from './look.js';

export function lights(s, { key = 2.6, keyC = '#FFF1DC', sky = '#EAF0FF', ground = '#B08A68', hemi = 1.15, pos = [3.2, 5.2, 4.2], size = 4.5, at = [0, .8, 0], rim = .7, rimC = '#BFD6FF' } = {}) {
  s.hemi = new THREE.HemisphereLight(sky, ground, hemi); s.add(s.hemi);
  const k = new THREE.DirectionalLight(keyC, key); k.position.set(...pos).add(V(...at)); k.target.position.set(...at); s.add(k, k.target);
  k.castShadow = true; k.shadow.mapSize.set(2048, 2048); k.shadow.radius = 7; k.shadow.bias = -.0004; k.shadow.normalBias = .025;
  Object.assign(k.shadow.camera, { left: -size, right: size, top: size, bottom: -size, near: .5, far: 22 });
  const r = new THREE.DirectionalLight(rimC, rim); r.position.set(-4, 3.5, -4); s.add(r); s.keyLight = k; s.environmentIntensity = .35; return s;
}
// painted corner shading: cheap, stable ambient occlusion for walls and floors
export const shade = (w, h, base, draw) => new THREE.MeshStandardMaterial({ roughness: .9, map: canvasTex(w, h, (g) => { g.fillStyle = base; g.fillRect(0, 0, w, h); draw?.(g, w, h); }) });
export const edge = (g, x0, y0, x1, y1, a, w, h, c = '60,34,20') => { const q = g.createLinearGradient(x0, y0, x1, y1); q.addColorStop(0, `rgba(${c},${a})`); q.addColorStop(1, `rgba(${c},0)`); g.fillStyle = q; g.fillRect(0, 0, w, h); };
export const contact = (p, x, z, r = .34, a = .42) => {
  const t = canvasTex(128, 128, (g) => { const q = g.createRadialGradient(64, 64, 6, 64, 64, 64); q.addColorStop(0, `rgba(40,20,20,${a})`); q.addColorStop(1, 'rgba(40,20,20,0)'); g.fillStyle = q; g.fillRect(0, 0, 128, 128); });
  const m = new THREE.Mesh(new THREE.PlaneGeometry(r * 2, r * 2), new THREE.MeshBasicMaterial({ map: t, transparent: true, depthWrite: false })); m.rotation.x = -Math.PI / 2; m.position.set(x, .006, z); p.add(m); return m;
};

export function workshop() {
  const s = lights(new THREE.Scene(), { at: [0, .8, 0], size: 4.6, pos: [3.6, 5.2, 4.6] }); s.background = new THREE.Color('#E3B98A');
  const wall = shade(2048, 900, '#E9C393', (g, w, h) => {
    g.fillStyle = '#2F6F69'; g.fillRect(0, h * .70, w, h * .30); g.fillStyle = '#8A5430'; g.fillRect(0, h * .69, w, h * .025);
    g.fillStyle = 'rgba(10,40,40,.28)'; for (let i = 0; i < 44; i++) g.fillRect(i * w / 44, h * .72, 4, h * .3);
    edge(g, 0, h, 0, h * .8, .45, w, h); edge(g, 0, 0, 0, h * .25, .28, w, h); edge(g, 0, 0, w * .12, 0, .32, w, h); edge(g, w, 0, w * .88, 0, .32, w, h);
  });
  const W = mesh(new THREE.PlaneGeometry(9, 4), wall, s, [0, 2, -2.2]); W.castShadow = false;
  for (const k of [-1, 1]) { const q = mesh(new THREE.PlaneGeometry(7, 4), wall, s, [k * 4.5, 2, 1.3], [0, -k * Math.PI / 2, 0]); q.castShadow = false; }
  const fl = shade(1536, 1024, '#C98F5C', (g, w, h) => { for (let i = 0; i < 16; i++) { g.fillStyle = i % 2 ? 'rgba(90,45,20,.10)' : 'rgba(255,220,170,.08)'; g.fillRect(0, i * h / 16, w, h / 16); g.fillStyle = 'rgba(70,35,20,.45)'; g.fillRect(0, i * h / 16, w, 4); g.fillRect(((i * 397) % 1000) / 1000 * w, i * h / 16, 4, h / 16); } edge(g, 0, 0, 0, h * .14, .5, w, h); });
  mesh(new THREE.PlaneGeometry(9, 7), fl, s, [0, 0, 1.3], [-Math.PI / 2, 0, 0]);
  // tall windows with a sky that can change through the night
  s.sky = new THREE.MeshBasicMaterial({ color: '#8FD0F2' });
  for (const x of [-2.55, 2.55]) {
    const p = new THREE.Mesh(new THREE.PlaneGeometry(1.25, 1.7), s.sky); p.position.set(x, 2.1, -2.17); s.add(p);
    for (const [w, h, dx, dy] of [[1.45, .12, 0, .88], [1.6, .14, 0, -.9], [.12, 1.8, -.66, 0], [.12, 1.8, .66, 0], [.05, 1.7, 0, 0], [1.25, .05, 0, .28], [1.25, .05, 0, -.3]]) box(s, w, h, .12, '#F6EBD6', [x + dx, 2.1 + dy, -2.13]);
  }
  s.clock = clock(s, .36, [0, 2.75, -2.12]);
  // shelf with lamps
  for (const y of [1.62, 2.08]) { box(s, 1.9, .06, .3, '#7A4426', [0, y, -2.02]); for (let i = 0; i < 6; i++) if (y < 2 || i % 2) { cyl(s, .055, .065, .06, '#5A3420', [-.75 + i * .3, y + .06, -2.0]); bulb(s, [-.75 + i * .3, y + .14, -2.0], (i + (y > 2 ? 1 : 0)) % 3 !== 0); } }
  s.dyn = dynamo(s); s.dyn.position.set(-2.2, 0, -.75); s.dyn.rotation.y = .7; contact(s, -2.2, -.75, 1, .5);
  // bench with tools
  const b = new THREE.Group(); s.add(b); b.position.set(2.75, 0, -1.25); s.bench = b;
  box(b, 2, .1, .85, '#B87443', [0, .86, 0]); for (const x of [-.85, .85]) for (const z of [-.3, .3]) box(b, .12, .82, .12, '#7A4426', [x, .41, z]); box(b, 1.7, .06, .6, '#8A5230', [0, .3, 0]); contact(b, 0, 0, 1.2, .5);
  cyl(b, .1, .1, .22, '#3E7A6A', [-.7, 1.02, .05]); bulb(b, [-.35, .96, .1]); box(b, .34, .2, .26, '#7E2F2A', [.2, 1.01, -.1]); cyl(b, .13, .13, .09, '#E08A3C', [.68, .955, .05]); cyl(b, .05, .05, .2, '#D8B25A', [.68, 1.05, .05]);
  // hanging lamps
  for (const x of [-1.5, 1.5]) { cyl(s, .008, .008, 1.1, '#2B2430', [x, 3.6, -.6]); lathe(s, [[.03, .12], [.08, .1], [.24, -.02], [.25, -.04]], new THREE.MeshStandardMaterial({ color: '#1F5C5A', side: THREE.DoubleSide, roughness: .4 }), [x, 3.03, -.6]); bulb(s, [x, 2.93, -.6]).rotation.x = Math.PI; }
  return s;
}

export function ship() {
  const s = lights(new THREE.Scene(), { key: 1.9, keyC: '#FFD9A0', hemi: .75, sky: '#9FC4E8', ground: '#4A5A70', rimC: '#FF9C5A', rim: 1.1 }); s.background = new THREE.Color('#2C4058');
  const wall = shade(2048, 900, '#4A7C88', (g, w, h) => { for (let i = 1; i < 6; i++) { g.fillStyle = '#3F6079'; g.fillRect(i * w / 6 - 4, 0, 8, h); for (let k = 0; k < 14; k++) for (const o of [-26, 26]) { g.fillStyle = '#7A9CB5'; g.beginPath(); g.arc(i * w / 6 + o, k * h / 14 + 30, 8, 0, 7); g.fill(); } } g.fillStyle = '#D9A441'; g.fillRect(0, h * .74, w, 22); edge(g, 0, h, 0, h * .75, .6, w, h, '10,20,40'); edge(g, 0, 0, 0, h * .3, .5, w, h, '10,20,40'); });
  mesh(new THREE.PlaneGeometry(8, 3.6), wall, s, [0, 1.8, -1.8]).castShadow = false;
  mesh(new THREE.PlaneGeometry(8, 6), shade(1024, 768, '#6A5A50', (g, w, h) => { for (let i = 0; i < 14; i++) { g.fillStyle = 'rgba(20,15,20,.4)'; g.fillRect(0, i * h / 14, w, 5); } edge(g, 0, 0, 0, h * .2, .55, w, h, '10,10,30'); }), s, [0, 0, 1.2], [-Math.PI / 2, 0, 0]);
  s.sky = new THREE.MeshBasicMaterial({ color: '#16294A' }); s.sea = new THREE.MeshBasicMaterial({ color: '#0F3A5C' }); s.waves = [];
  for (const x of [-1.9, 0, 1.9]) {
    const p = new THREE.Mesh(new THREE.CircleGeometry(.4, 48), s.sky); p.position.set(x, 2.15, -1.785); s.add(p);
    const w = new THREE.Mesh(new THREE.CircleGeometry(.4, 48, Math.PI, Math.PI), s.sea); w.position.set(x, 2.15, -1.78); s.add(w); s.waves.push(w);
    mesh(new THREE.TorusGeometry(.43, .065, 18, 60), mat('#E2AE45', { roughness: .32, metalness: .55 }), s, [x, 2.15, -1.76]);
  }
  tube(s, [[-4, 2.95, -1.5], [-1, 2.95, -1.5], [1, 2.95, -1.5], [4, 2.95, -1.5]], .07, '#C97B3A'); tube(s, [[-3.1, 3.4, -1.45], [-3.1, 1.5, -1.45], [-3.1, 0, -1.45]], .09, '#C97B3A');
  s.dyn = dynamo(s); s.dyn.position.set(.75, 0, -.5); s.dyn.rotation.y = -.28; contact(s, .75, -.5, 1, .6);
  s.smoke = []; for (let i = 0; i < 9; i++) { const b = ball(s, .16, new THREE.MeshStandardMaterial({ color: '#5A5560', transparent: true, opacity: .8, roughness: 1 })); b.castShadow = false; s.smoke.push(b); }
  s.fx = new THREE.Group(); s.add(s.fx); return s;
}

/** One-colour studio: curved backdrop, big 3D letters. */
export function stage(color, floor) {
  const s = lights(new THREE.Scene(), { hemi: 1.3, sky: '#FFFFFF', ground: color, key: 2.4, size: 5 }); s.background = new THREE.Color(color);
  const m = new THREE.MeshStandardMaterial({ color, roughness: 1, side: THREE.DoubleSide });
  const c = mesh(new THREE.CylinderGeometry(7, 7, 9, 72, 1, true, Math.PI / 2, Math.PI), m, s, [0, 4.5, 2.5]); c.castShadow = false;
  const f = mesh(new THREE.CircleGeometry(7.2, 72), new THREE.MeshStandardMaterial({ color: floor, roughness: .55 }), s, [0, 0, 2.5], [-Math.PI / 2, 0, 0]); f.castShadow = false; return s;
}

export function hall() { // 24 machines
  const s = lights(new THREE.Scene(), { size: 8, pos: [4, 7, 5], at: [0, 0, -2] }); s.background = new THREE.Color('#D79A63'); s.fog = new THREE.Fog('#D79A63', 9, 21);
  mesh(new THREE.PlaneGeometry(30, 30), shade(1024, 1024, '#C98F5C', (g, w, h) => { for (let i = 0; i < 40; i++) { g.fillStyle = 'rgba(70,35,20,.35)'; g.fillRect(0, i * h / 40, w, 3); } }), s, [0, 0, -6], [-Math.PI / 2, 0, 0]);
  s.dyns = []; const proto = dynamo(new THREE.Group());
  for (let r = 0; r < 4; r++) for (let c = 0; c < 6; c++) { const d = proto.clone(); d.position.set((c - 2.5) * 1.55, 0, -r * 1.75 - .6); s.add(d); d.wheelRef = d.children.flatMap((q) => q.children).find((q) => q.type === 'Group'); s.dyns.push(d); }
  return s;
}

export function facade(p, x, w, h, col, trim, z = -3.2, seed = 1) {
  const g = new THREE.Group(); p.add(g); g.position.set(x, 0, z); const R = rnd(seed);
  box(g, w, h, 1.2, new THREE.MeshStandardMaterial({ color: col, roughness: .95 }), [0, h / 2, -.6], null, .03);
  box(g, w + .18, .2, 1.4, trim, [0, h, -.55]); box(g, w + .06, .1, 1.3, trim, [0, h - .28, -.55]);
  const n = Math.round(w / .85), fl = Math.floor((h - 1.9) / 1.15);
  for (let f = 0; f < fl; f++) for (let i = 0; i < n; i++) { const wx = (i - (n - 1) / 2) * w / n, wy = 2.35 + f * 1.15; box(g, .5, .78, .06, trim, [wx, wy, .01]); box(g, .38, .64, .07, mat(R() > .3 ? '#6FA9C9' : '#FFD98A', { roughness: .2 }), [wx, wy, .02], null, .01); box(g, .38, .03, .08, trim, [wx, wy, .03]); box(g, .62, .08, .16, trim, [wx, wy - .42, .05]); }
  box(g, w * .92, 1.25, .08, '#4A2E26', [0, .85, .02]); box(g, w * .5, .95, .1, mat('#8FC4D8', { roughness: .15 }), [-w * .17, .88, .03]); box(g, .5, 1.2, .1, trim, [w * .27, .72, .03]); ball(g, .03, '#E8C15A', [w * .27 + .17, .7, .1]);
  const aw = canvasTex(256, 64, (q) => { for (let i = 0; i < 8; i++) { q.fillStyle = i % 2 ? '#F7F2E8' : trim; q.fillRect(i * 32, 0, 32, 64); } });
  mesh(new THREE.BoxGeometry(w * .9, .04, .62), new THREE.MeshStandardMaterial({ map: aw, roughness: .9 }), g, [0, 1.62, .28], [.42, 0, 0]); return g;
}
export function street() {
  const s = lights(new THREE.Scene(), { hemi: 1.35, sky: '#D9ECFF', ground: '#C09A78', key: 2.9, size: 6.2, pos: [4.5, 6.5, 5] }); s.background = new THREE.Color('#86CDF2'); s.fog = new THREE.Fog('#A9DBF2', 11, 26);
  const cob = shade(2048, 1024, '#A7A2A0', (g, w, h) => { const R = rnd(4); for (let y = 0; y < 26; y++) for (let x = 0; x < 46; x++) { const v = 150 + R() * 34 | 0; g.fillStyle = `rgb(${v + 6},${v},${v - 4})`; g.beginPath(); g.roundRect(x * w / 46 + (y % 2 ? 22 : 0) + 2, y * h / 26 + 2, w / 46 - 5, h / 26 - 5, 9); g.fill(); } });
  mesh(new THREE.PlaneGeometry(18, 7), cob, s, [0, 0, 1.6], [-Math.PI / 2, 0, 0]); box(s, 18, .14, 1.5, '#D8CBB8', [0, .05, -2.5], null, .03);
  [['#A8483A', '#F0E0C4', 4.6], ['#D9A05B', '#2E5A56', 5.7], ['#8C4A3A', '#E8C9A0', 5.0], ['#3F7C78', '#F0E0C4', 6.0], ['#C46A48', '#5A2E28', 4.8]].forEach(([c, t, h], i) => facade(s, (i - 2) * 3.05, 2.95, h, c, t, -3.2, i + 2));
  for (const x of [-3.1, 2.9]) { cyl(s, .045, .06, 2.3, '#24303A', [x, 1.25, -1.95]); cyl(s, .11, .13, .22, '#24303A', [x, .2, -1.95]); box(s, .24, .32, .24, new THREE.MeshStandardMaterial({ color: '#FFF0B8', emissive: '#FFC860', emissiveIntensity: .5 }), [x, 2.55, -1.95]); mesh(new THREE.ConeGeometry(.23, .18, 4), '#24303A', s, [x, 2.8, -1.95], [0, Math.PI / 4, 0]); }
  for (const [x, y, z, r] of [[-5, 7.4, -9, .8], [-4.2, 7.6, -9, 1], [-3.3, 7.35, -9, .7], [4, 8, -9, .9], [5, 7.9, -9, 1.1], [5.9, 7.75, -9, .7]]) { const c = ball(s, r, new THREE.MeshBasicMaterial({ color: '#fff', fog: false }), [x, y, z], [1.2, .6, .5]); c.castShadow = false; }
  s.walkers = PASSERS.map((p) => new Character(s, p));
  return s;
}
export function ditch(s) { // dirt trench in front of the street
  const g = new THREE.Group(); s.add(g); const dirt = mat('#8A5A38', { roughness: 1 }), dark = mat('#5E3A26', { roughness: 1 });
  const m = new THREE.Mesh(new THREE.PlaneGeometry(4.6, 1.5), new THREE.MeshStandardMaterial({ color: '#4A2C1E', roughness: 1 })); m.rotation.x = -Math.PI / 2; m.position.set(0, .012, .75); m.receiveShadow = true; g.add(m);
  const R = rnd(9); for (let i = 0; i < 90; i++) { const a = i / 90 * Math.PI * 2, r = .1 + R() * .13; const b = mesh(new THREE.DodecahedronGeometry(r, 1), R() > .4 ? dirt : dark, g, [Math.cos(a) * 2.35, r * .25, .75 + Math.sin(a) * .8]); b.rotation.set(R() * 3, R() * 3, 0); }
  for (let i = 0; i < 70; i++) { const a = R() * 7, q = R(), r = .12 + R() * .14; mesh(new THREE.DodecahedronGeometry(r, 1), R() > .35 ? dirt : dark, g, [-2.2 + Math.cos(a) * q * .75, (1 - q) * .62, .1 + Math.sin(a) * q * .5]).rotation.set(R() * 3, R() * 3, 0); }
  g.dirt = dirt; return g;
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
export function board(m) { // chalkboard with tally marks
  const g = new THREE.Group(); m.add(g); const t = canvasTex(1200, 760, () => {}); mesh(new THREE.PlaneGeometry(2.1, 1.33), new THREE.MeshStandardMaterial({ map: t, roughness: .95 }), g, [0, 1.62, .035]); box(g, 2.26, 1.49, .06, '#8A5430', [0, 1.62, 0]); for (const x of [-.85, .85]) box(g, .07, 2.3, .07, '#5E3622', [x, 1.15, -.06], [.05, 0, 0]);
  g.tally = (n) => t.redraw((q, w, h) => { q.fillStyle = '#17302E'; q.fillRect(0, 0, w, h); q.strokeStyle = '#F2EBDD'; q.lineCap = 'round'; q.lineWidth = 7; for (let i = 0; i < n; i++) { const k = i / 5 | 0, x = 50 + (k % 15) * 74, y = 50 + (k / 15 | 0) * 136; q.beginPath(); if (i % 5 < 4) { q.moveTo(x + (i % 5) * 13, y + (i * 7 % 5)); q.lineTo(x + (i % 5) * 13 - 3, y + 92); } else { q.moveTo(x - 10, y + 72); q.lineTo(x + 50, y + 20); } q.stroke(); } }); g.tally(0); return g;
}

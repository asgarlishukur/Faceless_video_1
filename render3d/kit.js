// 3D kit: helpers, limbs, props. Everything is built from code (three.js, MIT), no models or images.
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';

export const V = (x, y, z) => new THREE.Vector3(x, y, z);
export const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const lerp = (a, b, k) => a + (b - a) * k;
export const smooth = (a, b, x) => { const k = clamp((x - a) / (b - a)); return k * k * (3 - 2 * k); };
export const rnd = (seed) => { let s = seed * 9301 + 49297; return () => { s = (s * 16807 + 11) % 2147483647; return s / 2147483647; }; };
const mix = (a, b, k) => Array.isArray(a) ? a.map((v, i) => lerp(v, b[i], k)) : lerp(a, b, k);
const backOut = (k) => { const c = 1.4; return 1 + (c + 1) * (k - 1) ** 3 + c * (k - 1) ** 2; };
/** Keyframes [[time, value, moveSeconds?], ...]: holds each value and moves to it (with a little overshoot) from `time`. */
export function key(t, frames, dur = 0.28, over = true) {
  let v = frames[0][1];
  for (let i = 1; i < frames.length; i++) {
    const [t0, to, d = dur] = frames[i];
    if (t <= t0) break;
    const k = clamp((t - t0) / d);
    v = mix(v, to, over ? backOut(k) : k * k * (3 - 2 * k));
  }
  return v;
}

const cache = new Map();
export function mat(color, o = {}) {
  const id = color + JSON.stringify(o);
  if (!cache.has(id)) cache.set(id, new THREE.MeshStandardMaterial({ color, roughness: 0.72, metalness: 0, ...o }));
  return cache.get(id);
}
export function mesh(geo, m, parent, pos, rot) {
  const o = new THREE.Mesh(geo, typeof m === 'string' ? mat(m) : m);
  o.castShadow = o.receiveShadow = true;
  if (pos) o.position.set(...pos);
  if (rot) o.rotation.set(...rot);
  parent?.add(o);
  return o;
}
export const box = (p, w, h, d, m, pos, rot, r = 0.02) =>
  mesh(new RoundedBoxGeometry(w, h, d, 3, Math.min(r, w / 2.01, h / 2.01, d / 2.01)), m, p, pos, rot);
export const cyl = (p, r1, r2, h, m, pos, rot, seg = 40) => mesh(new THREE.CylinderGeometry(r1, r2, h, seg), m, p, pos, rot);
export const ball = (p, r, m, pos, sc) => { const o = mesh(new THREE.SphereGeometry(r, 40, 28), m, p, pos); if (sc) o.scale.set(...sc); return o; };
export const tube = (p, pts, r, m, seg = 40) =>
  mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts.map((q) => V(...q))), seg, r, 12), m, p);
export function lathe(p, pts, m, pos, seg = 64) {
  const curve = new THREE.CatmullRomCurve3(pts.map(([x, y]) => V(x, y, 0)), false, 'catmullrom', 0.35);
  return mesh(new THREE.LatheGeometry(curve.getPoints(48).map((q) => new THREE.Vector2(Math.max(0, q.x), q.y)), seg, -Math.PI, Math.PI * 2), m, p, pos);
}
export function canvasTex(w, h, draw) {
  const c = document.createElement('canvas'); c.width = w; c.height = h;
  const g = c.getContext('2d'); draw(g, w, h);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
  t.redraw = (f) => { g.clearRect(0, 0, w, h); f(g, w, h); t.needsUpdate = true; };
  return t;
}
/** A limb of two bones that always bends naturally towards `hint`. */
export class Limb {
  constructor(parent, r, len, m, r2 = r * 0.88) {
    this.len = len; this.g = new THREE.Group(); parent.add(this.g);
    const geo = (a, b) => new THREE.CylinderGeometry(b, a, 1, 28, 1).translate(0, 0.5, 0);
    const mid = (r + r2) / 2;
    this.a = mesh(geo(r, mid), m, this.g); this.b = mesh(geo(mid, r2), m, this.g);
    this.j0 = ball(this.g, r, m); this.j1 = ball(this.g, mid, m); this.j2 = ball(this.g, r2, m);
  }
  set(from, to, hint) {
    const d = to.clone().sub(from), L = this.len, dist = Math.min(d.length(), L * 1.995);
    d.normalize(); const end = from.clone().addScaledVector(d, dist);
    const h = Math.sqrt(Math.max(0, L * L - dist * dist / 4));
    const side = hint.clone().addScaledVector(d, -hint.dot(d)).normalize();
    const el = from.clone().addScaledVector(d, dist / 2).addScaledVector(side, h);
    this.bone(this.a, from, el); this.bone(this.b, el, end);
    this.j0.position.copy(from); this.j1.position.copy(el); this.j2.position.copy(end);
    return { end, dir: end.clone().sub(el).normalize() };
  }
  bone(m, a, b) {
    const d = b.clone().sub(a); m.position.copy(a); m.scale.set(1, d.length(), 1);
    m.quaternion.setFromUnitVectors(V(0, 1, 0), d.normalize());
  }
}

const iron = () => mat('#2E4A46', { roughness: .42, metalness: .35 }), brass = () => mat('#E2AE45', { roughness: .32, metalness: .55 });
/** Edison's 1880s bipolar dynamo ("long-legged Mary-Ann"): two tall coils, yoke, spinning wheel. */
export function dynamo(parent, coil = '#B8672E') {
  const g = new THREE.Group(); parent.add(g);
  box(g, 1.15, .14, .75, '#7A4A2A', [0, .07, 0]); box(g, .95, .12, .6, iron(), [0, .2, 0]);
  box(g, .34, .36, .5, iron(), [-.27, .42, 0], null, .05); box(g, .34, .36, .5, iron(), [.27, .42, 0], null, .05);
  const turns = []; for (let i = 0; i <= 22; i++) turns.push(new THREE.Vector2(.152 + (i % 2) * .014, i / 22 * .62));
  for (const s of [-1, 1]) { mesh(new THREE.LatheGeometry(turns, 40), mat(coil, { roughness: .42, metalness: .15 }), g, [s * .27, .62, 0]); for (const y of [.62, 1.24]) cyl(g, .19, .19, .035, brass(), [s * .27, y, 0]); }
  box(g, .92, .2, .42, iron(), [0, 1.36, 0], null, .06); for (const s of [-1, 1]) ball(g, .045, brass(), [s * .27, 1.48, 0]);
  const w = new THREE.Group(); w.position.set(0, .45, 0); g.add(w);
  cyl(w, .13, .13, .56, '#B87333', [0, 0, 0], [Math.PI / 2, 0, 0]); cyl(w, .045, .045, 1.05, mat('#B8BEC8', { metalness: .6, roughness: .3 }), [0, 0, .06], [Math.PI / 2, 0, 0]);
  cyl(w, .09, .09, .1, brass(), [0, 0, .34], [Math.PI / 2, 0, 0]);
  const wheel = new THREE.Group(); wheel.position.z = .47; w.add(wheel);
  mesh(new THREE.TorusGeometry(.27, .042, 16, 56), '#D9A441', wheel); for (let i = 0; i < 3; i++) box(wheel, .52, .045, .035, '#D9A441', null, [0, 0, i * Math.PI / 3], .012); cyl(wheel, .065, .065, .09, brass(), null, [Math.PI / 2, 0, 0]);
  g.wheel = wheel; return g;
}
/** Tesla's two-phase induction motor, friendly version. */
export function acMotor(parent) {
  const g = new THREE.Group(); parent.add(g);
  box(g, .95, .1, .6, '#7A4A2A', [0, .05, 0]); for (const s of [-1, 1]) box(g, .16, .2, .42, iron(), [s * .27, .18, 0], null, .04);
  mesh(new THREE.TorusGeometry(.37, .12, 24, 64), mat('#2F6FB5', { roughness: .4 }), g, [0, .62, 0]).scale.z = 1.5;
  for (let i = 0; i < 4; i++) { const a = i * Math.PI / 2 + Math.PI / 4, c = new THREE.Group(); c.position.set(Math.cos(a) * .37, .62 + Math.sin(a) * .37, 0); c.rotation.z = a; g.add(c); for (let k = -3; k <= 3; k++) { const r = mesh(new THREE.TorusGeometry(.142, .019, 10, 36), mat('#E08A3C', { roughness: .35, metalness: .3 }), c, [0, k * .038, 0], [Math.PI / 2, 0, 0]); r.scale.y = 1.45; } }
  const w = new THREE.Group(); w.position.y = .62; g.add(w); cyl(w, .19, .19, .34, '#D9DEE6', null, [Math.PI / 2, 0, 0]);
  for (let i = 0; i < 6; i++) box(w, .06, .15, .02, '#C8322E', [Math.cos(i * Math.PI / 3) * .11, Math.sin(i * Math.PI / 3) * .11, .172], [0, 0, i * Math.PI / 3 - Math.PI / 2], .008);
  cyl(w, .035, .035, .7, brass(), null, [Math.PI / 2, 0, 0]); g.wheel = w; return g;
}
export function bulb(parent, pos, on = true) {
  const g = new THREE.Group(); parent.add(g); g.position.set(...pos);
  lathe(g, [[0, .15], [.045, .14], [.075, .09], [.06, .03], [.034, 0]], on ? new THREE.MeshStandardMaterial({ color: '#FFE9A8', emissive: '#FFC24A', emissiveIntensity: 1.5, roughness: .3 }) : mat('#EAF2F5', { roughness: .15 }), null, 32); cyl(g, .034, .03, .05, brass(), [0, -.022, 0]); return g;
}
export function clock(parent, r, pos) {
  const g = new THREE.Group(); parent.add(g); g.position.set(...pos);
  mesh(new THREE.TorusGeometry(r, r * .085, 20, 80), '#5A3420', g); const f = cyl(g, r, r, .03, '#FBF4E2', null, [Math.PI / 2, 0, 0], 72); f.castShadow = false;
  for (let i = 0; i < 12; i++) { const a = i * Math.PI / 6, b = i % 3 === 0; box(g, r * (b ? .06 : .035), r * (b ? .17 : .1), .012, '#2B2430', [Math.sin(a) * r * .82, Math.cos(a) * r * .82, .02], [0, 0, -a], .004); }
  const hand = (len, w, c, z) => { const h = new THREE.Group(); h.position.z = z; g.add(h); box(h, w, len, .014, c, [0, len * .42, 0], null, .006); return h; };
  const hh = hand(r * .52, r * .085, '#2B2430', .03), mh = hand(r * .78, r * .055, '#C8322E', .046); cyl(g, r * .07, r * .07, .06, '#2B2430', [0, 0, .03], [Math.PI / 2, 0, 0]);
  g.setTime = (h) => { hh.rotation.z = -h / 12 * Math.PI * 2; mh.rotation.z = -h * Math.PI * 2; }; return g;
}
/** Jagged glowing bolt between two points; `seed` changes its shape. */
export function bolt(g, a, b, seed, r = .016, color = '#BFE4FF') {
  const R = rnd(seed), n = 9, d = b.clone().sub(a), amp = d.length() * .1, pts = [];
  for (let i = 0; i <= n; i++) { const e = i === 0 || i === n ? 0 : amp; pts.push(a.clone().addScaledVector(d, i / n).add(V((R() - .5) * 2 * e, (R() - .5) * 2 * e, (R() - .5) * e))); }
  const path = new THREE.CurvePath(); for (let i = 0; i < n; i++) path.add(new THREE.LineCurve3(pts[i], pts[i + 1]));
  const m = new THREE.Mesh(new THREE.TubeGeometry(path, n * 3, r, 6), new THREE.MeshBasicMaterial({ color })); g.add(m);
  const halo = new THREE.Mesh(new THREE.TubeGeometry(path, n * 3, r * 3.2, 8), new THREE.MeshBasicMaterial({ color: '#4FA8FF', transparent: true, opacity: .28, depthWrite: false })); g.add(halo);
}

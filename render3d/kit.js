// Soft 3D cartoon kit: characters, hair, faces, props. Everything is built from code (three.js, MIT), no models or images.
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
class Limb {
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

const HR = 0.34; // head radius
/** Hair/beard shell: a sphere pushed out where `cover(dir)` > 0, so edges are soft and thick like clay. */
function shell(parent, m, cover, sx = 1, sy = 1, sz = 1) {
  const geo = new THREE.SphereGeometry(1, 220, 160), p = geo.attributes.position, d = V(0, 0, 0);
  for (let i = 0; i < p.count; i++) {
    d.fromBufferAttribute(p, i).normalize();
    const r = HR * (0.955 + cover(d.x, d.y, d.z, Math.atan2(Math.abs(d.x), d.z)));
    p.setXYZ(i, d.x * r * sx, d.y * r * sy, d.z * r * sz);
  }
  geo.computeVertexNormals();
  return mesh(geo, m, parent);
}
const curve = (a, pts) => { for (let i = 1; i < pts.length; i++) if (a <= pts[i][0]) return lerp(pts[i - 1][1], pts[i][1], smooth(pts[i - 1][0], pts[i][0], a)); return pts.at(-1)[1]; };
const HAIR = {
  center_part: (x, y, z, a) => {
    const line = curve(a, [[0, .74], [.35, .63], [.8, .42], [1.12, .2], [1.32, -.16], [1.72, -.16], [2, -.4], [3.15, -.55]]);
    const k = smooth(0, .09, y - line);
    const strands = .010 * Math.sin(z * 34 + 5 * Math.abs(x)) * smooth(.1, .35, Math.abs(x)) + .006 * Math.sin(z * 71 + 2);
    return k * (.125 + .05 * Math.exp(-(((Math.abs(x) - .42) / .25) ** 2)) + strands) - k * .10 * Math.exp(-((x / .035) ** 2)) * smooth(-.35, 0, z);
  },
  side_part: (x, y, z, a) => {
    const line = curve(a, [[0, .60], [.5, .52], [.95, .36], [1.15, .2], [1.32, -.12], [1.72, -.12], [2, -.4], [3.15, -.55]]);
    const k = smooth(0, .09, y - line);
    return k * (.13 + .07 * smooth(-.5, .5, x) * smooth(.3, .9, y) + .012 * Math.sin(x * 26 + z * 13)) - k * .09 * Math.exp(-(((x + .36) / .035) ** 2)) * smooth(-.2, .1, z);
  },
  slick: (x, y, z, a) => {
    const line = curve(a, [[0, .56], [.6, .5], [1.1, .22], [1.32, -.1], [1.72, -.1], [2, -.4], [3.15, -.5]]);
    return smooth(0, .09, y - line) * (.12 + .012 * Math.sin(x * 40));
  },
};

function drawSuit(g, w, h, o) {
  const X = (m) => w / 2 + m * w / 1.5, Y = (m) => h * (1 - m / .56);
  const poly = (c, pts, st) => { g.beginPath(); pts.forEach(([x, y], i) => g[i ? 'lineTo' : 'moveTo'](X(x), Y(y))); g.closePath(); g.fillStyle = c; g.fill(); if (st) { g.strokeStyle = st; g.lineWidth = 5; g.lineJoin = 'round'; g.stroke(); } };
  const dot = (x, y, c, r = 8) => { g.beginPath(); g.arc(X(x), Y(y), r, 0, 7); g.fillStyle = c; g.fill(); };
  g.fillStyle = o.color; g.fillRect(0, 0, w, h);
  if (o.style === 'overalls') {
    g.fillStyle = o.shirt; g.fillRect(0, 0, w, h);
    g.fillStyle = 'rgba(120,90,60,.16)'; for (let i = 0; i < 40; i++) g.fillRect(i * w / 40, 0, 5, h);
    g.fillStyle = o.color; g.fillRect(0, Y(.17), w, h);
    poly(o.color, [[-.14, .1], [-.13, .37], [.13, .37], [.14, .1]], o.dark);
    for (const s of [-1, 1]) { poly(o.color, [[s * .13, .32], [s * .08, .32], [s * .10, .56], [s * .16, .56]]); dot(s * .105, .335, '#E8C15A', 11); }
    poly(o.dark, [[-.07, .19], [-.07, .29], [.07, .29], [.07, .19]]);
    return;
  }
  if (o.vest) poly(o.vest, [[-.105, -.02], [-.13, .56], [.13, .56], [.105, -.02]]);
  poly('#F7F2E8', [[0, .27], [-.105, .56], [.105, .56]]);
  if (o.tie) { poly(o.tie, [[-.02, .5], [-.032, .33], [0, .28], [.032, .33], [.02, .5]]); poly(o.tie, [[-.03, .545], [-.02, .495], [.02, .495], [.03, .545]], 'rgba(0,0,0,.25)'); }
  for (const y of [.22, .15, .08]) dot(0, y, o.button || '#D8B25A', 9);
  for (const s of [-1, 1]) {
    poly(o.lapel, [[s * .10, .57], [s * .045, .25], [s * .105, .16], [s * .165, .37], [s * .125, .385], [s * .165, .43], [s * .16, .57]], 'rgba(0,0,0,.28)');
    if (o.vest) { g.strokeStyle = 'rgba(0,0,0,.28)'; g.lineWidth = 5; g.beginPath(); g.moveTo(X(s * .105), Y(.17)); g.lineTo(X(s * .12), Y(-.02)); g.stroke(); }
  }
  if (o.hanky) poly('#F7F2E8', [[.17, .33], [.175, .37], [.19, .345], [.205, .375], [.22, .33]]);
}

export class Character {
  constructor(parent, look) {
    this.look = look; const L = look, sk = mat(L.skin, { roughness: 0.62 });
    this.root = new THREE.Group(); parent.add(this.root);
    this.body = new THREE.Group(); this.root.add(this.body);
    const st = L.stout || 1, cloth = mat(L.color, { roughness: .85 }), pants = mat(L.pants || L.color, { roughness: .85 });
    this.st = st;
    const tex = canvasTex(1536, 580, (g, w, h) => drawSuit(g, w, h, L));
    const torsoMat = new THREE.MeshStandardMaterial({ map: tex, roughness: .85 });
    this.torso = new THREE.Group(); this.body.add(this.torso); this.torso.position.y = .58;
    const long = L.coat;
    const t = lathe(this.torso, [[.0, 0], [.19 * st, .0], [.215 * st, .06], [.222 * st, .2], [.205 * st, .34], [.19 * (st + 1) / 2, .46], [.13, .54], [.07, .56]], torsoMat);
    t.scale.z = .84;
    const uv = t.geometry.attributes.uv, ps = t.geometry.attributes.position;
    for (let i = 0; i < uv.count; i++) uv.setY(i, clamp(ps.getY(i) / .56));
    if (long) { this.skirt = lathe(this.torso, [[.205, .09], [.225, 0], [.25, -.12], [.275, -.27], [.262, -.285], [.2, -.27]], cloth); this.skirt.scale.z = .86; this.skirt.material = cloth.clone(); this.skirt.material.side = THREE.DoubleSide;
      box(this.skirt, .012, .3, .012, L.lapel, [0, -.12, .252], [-.17, 0, 0]);
    } else ball(this.torso, .19 * st, pants, [0, 0, 0], [1, .55, .84]);
    cyl(this.torso, .075, .085, .1, sk, [0, .57, 0]);
    if (L.style !== 'overalls') { const c = mesh(new THREE.TorusGeometry(.088, .022, 14, 40), '#F7F2E8', this.torso, [0, .553, .004], [Math.PI / 2 + .1, 0, 0]); c.scale.y = .95; }
    if (L.bow) for (const s of [-1, 1]) { const b = mesh(new THREE.ConeGeometry(.042, .085, 20), L.bow, this.torso, [s * .045, .525, .115], [0, 0, s * Math.PI / 2]); b.scale.z = .5; }
    if (L.bow) ball(this.torso, .021, L.bow, [0, .525, .125]);
    if (L.chain) tube(this.torso, [[.03, .15, .185 * st], [.09, .115, .183 * st], [.15, .15, .155 * st]], .006, mat('#E0B040', { metalness: .6, roughness: .35 }));
    const sleeve = L.style === 'overalls' ? mat(L.shirt) : cloth;
    this.arms = [-1, 1].map((s) => {
      const limb = new Limb(this.torso, .072, .262, sleeve, .062), hand = new THREE.Group(); this.torso.add(hand);
      cyl(hand, .064, .064, .035, L.style === 'overalls' ? L.shirt : '#F7F2E8', [0, .008, 0]);
      const hm = L.gloves ? mat('#FBFAF5') : sk;
      ball(hand, .066, hm, [0, .062, 0], [.92, 1.05, .8]);
      ball(hand, .026, hm, [-s * .05, .055, .032], [.9, 1.35, .9]);
      return { s, limb, hand };
    });
    this.legs = [-1, 1].map((s) => {
      const limb = new Limb(this.body, .088, .275, pants, .078), shoe = new THREE.Group(); this.body.add(shoe);
      const u = ball(shoe, .1, L.shoes || '#2A2228', [0, .012, .045], [.82, .62, 1.38]); u.material = mat(L.shoes || '#2A2228', { roughness: .35 });
      box(shoe, .15, .025, .25, '#15121A', [0, -.035, .045], null, .012);
      return { s, limb, shoe };
    });
    this.buildHead(L, sk);
    this.set({});
  }

  buildHead(L, sk) {
    this.neck = new THREE.Group(); this.neck.position.y = .60; this.torso.add(this.neck);
    const H = this.head = new THREE.Group(); H.position.y = .29; this.neck.add(H);
    const jaw = L.jaw || 1;
    const hg = new THREE.SphereGeometry(HR, 64, 48), p = hg.attributes.position;
    const shape = (x, y, z) => { const k = 1 + (jaw - 1) * smooth(.1, -.8, y / HR); return [x * .97 * k, y * 1.04, z * .95]; };
    for (let i = 0; i < p.count; i++) p.setXYZ(i, ...shape(p.getX(i), p.getY(i), p.getZ(i)));
    hg.computeVertexNormals(); mesh(hg, sk, H);
    const surf = (x, y, out = 0) => { const q = shape(x, y, Math.sqrt(Math.max(0, HR * HR - x * x - y * y))); return [q[0], q[1], q[2] + out]; };
    this.surf = surf;
    for (const s of [-1, 1]) { ball(H, .07, sk, [s * .325, -.015, -.01], [.55, 1, .8]); ball(H, .04, mat(new THREE.Color(L.skin).multiplyScalar(.82).getStyle()), [s * .352, -.015, .012], [.4, 1, .75]); }
    const nose = L.nose === 'long' ? [[.040, .036, .062], -.045] : [[.05, .042, .045], -.045];
    ball(H, 1, sk, surf(0, nose[1], .02), nose[0]);
    if (L.nose === 'long') ball(H, 1, sk, surf(0, -.005, .004), [.026, .055, .034]);
    // eyes
    this.eyes = [-1, 1].map((s) => {
      const g = new THREE.Group(); g.position.set(...surf(s * .115, .055, -.045)); g.rotation.y = s * .2; H.add(g);
      const e = new THREE.Group(); e.scale.set(.074, .088, .066); g.add(e);
      const cap = (r, ang, m) => mesh(new THREE.SphereGeometry(r, 36, 18, 0, Math.PI * 2, 0, ang).rotateX(Math.PI / 2), m, null);
      mesh(new THREE.SphereGeometry(1, 40, 30), mat('#FFFFFF', { roughness: .25 }), e);
      const look = new THREE.Group(); e.add(look);
      for (const c of [cap(1.012, .60, mat(L.eye || '#5A3A22', { roughness: .3 })), cap(1.024, .40, mat('#120C10', { roughness: .2 }))]) { c.castShadow = false; look.add(c); }
      const hl = cap(1.04, .15, new THREE.MeshBasicMaterial({ color: '#fff' })); hl.rotation.set(-.32, .26, 0); hl.castShadow = false; look.add(hl);
      const lid = mesh(new THREE.SphereGeometry(1.09, 36, 20, 0, Math.PI * 2, 0, Math.PI / 2), sk.clone(), e); lid.material.side = THREE.DoubleSide; lid.castShadow = false;
      mesh(new THREE.TorusGeometry(1.08, .04, 8, 48), mat('#7A4030'), lid, null, [Math.PI / 2, 0, 0]).castShadow = false; // lash line
      const arc = new THREE.Group(); H.add(arc);
      const pts = []; for (let i = 0; i <= 10; i++) { const a = i / 10 * Math.PI, x = s * .115 + Math.cos(a) * .062; pts.push(surf(x, .03 + Math.sin(a) * .05, .004)); }
      tube(arc, pts, .0115, '#1A1014').castShadow = false;
      const bg = new THREE.Group(); H.add(bg);
      const bw = L.bushy ? .026 : .0165, bp = []; for (let i = 0; i <= 8; i++) { const u = i / 8 - .5; bp.push([u * .15, .012 - u * u * .09, 0]); }
      const b = tube(bg, bp, bw, L.brow || L.hairColor); b.scale.z = .7; for (const q of [bp[0], bp.at(-1)]) ball(bg, bw, L.brow || L.hairColor, q, [1, 1, .7]);
      return { s, g, e, look, lid, arc, bg };
    });
    // mouth (redrawn every frame on a skin-tight patch)
    this.mouthTex = canvasTex(512, 512, () => {});
    const mg = new THREE.SphereGeometry(HR * 1.004, 60, 48, 0, Math.PI), mp = mg.attributes.position, mu = mg.attributes.uv;
    for (let i = 0; i < mp.count; i++) { mu.setXY(i, mp.getX(i) / HR * .72 + .5, (mp.getY(i) + .17) / HR * .72 + .5); mp.setXYZ(i, ...shape(mp.getX(i), mp.getY(i), mp.getZ(i))); }
    mg.computeVertexNormals();
    const mm = mesh(mg, new THREE.MeshStandardMaterial({ map: this.mouthTex, transparent: true, roughness: .6, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2 }), H); mm.castShadow = false;
    // hair
    const hm = mat(L.hairColor, { roughness: L.gloss ?? .5 });
    this.hair = shell(H, hm, HAIR[L.hair], 1, 1.06, .98);
    if (L.stubble) shell(H, mat(L.stubble, { roughness: 1 }), (x, y, z, a) => smooth(-.28, -.42, y) * smooth(-.35, 0, z) * .058, .97 * 1, 1.04, .95);
    if (L.mustache) {
      const big = L.mustache === 'walrus', y0 = -.105;
      for (const s of [-1, 1]) {
        const pts = big ? [[0, y0 + .012], [s * .05, y0 + .005], [s * .1, y0 - .03], [s * .125, y0 - .08]] : [[0, y0 + .004], [s * .045, y0 + .006], [s * .09, y0 - .016], [s * .128, y0 - .012]];
        const c = new THREE.CatmullRomCurve3(pts.map(([x, y]) => V(...surf(x, y, .012))));
        for (let i = 0; i <= 26; i++) { const u = i / 26, r = big ? .036 * (1 - .45 * u * u) : .023 * (1 - .75 * u ** 1.6) + .003; const q = c.getPoint(u); ball(H, r, hm, [q.x, q.y, q.z], [1, 1.05, .8]); }
      }
    }
    if (L.hat) this.hat = makeHat(H, L.hat, L.hatColor);
  }

  drawMouth(open, smile, wide = 1) {
    const W = 512, w = (62 + 16 * Math.max(0, smile)) * wide, o = clamp(open) * 62;
    this.mouthTex.redraw((g) => {
      g.lineCap = g.lineJoin = 'round';
      const cx = W / 2, cy = W / 2, c = -smile * 24;
      g.beginPath(); g.moveTo(cx - w, cy + c); g.quadraticCurveTo(cx, cy - c * .9, cx + w, cy + c);
      if (o > 5) {
        g.bezierCurveTo(cx + w * .85, cy + o * 1.7 + Math.max(0, -c) * .6, cx - w * .85, cy + o * 1.7 + Math.max(0, -c) * .6, cx - w, cy + c); g.closePath();
        g.fillStyle = '#5E1420'; g.fill(); g.save(); g.clip();
        g.fillStyle = '#E4606A'; g.beginPath(); g.ellipse(cx, cy + o * 1.35 + 14, w * .62, o * .55, 0, 0, 7); g.fill();
        g.fillStyle = '#fff'; g.beginPath(); g.moveTo(cx - w, cy + c); g.quadraticCurveTo(cx, cy - c * .9, cx + w, cy + c); g.lineTo(cx + w, cy + c + 6); g.quadraticCurveTo(cx, cy - c * .9 + 26, cx - w, cy + c + 6); g.fill(); g.restore();
      }
      g.strokeStyle = '#4A1420'; g.lineWidth = o > 5 ? 7 : 12; g.stroke();
    });
  }

  /** Pose in body space: hands L/R (x: +left), feet FL/FR, head turn hy/hx/hz, look [x,y], lid 0..1, brow [raise, angle], mouth, smile. */
  set(p) {
    const q = { L: [.3, .62, .06], R: [-.3, .62, .06], FL: [.105, .05, 0], FR: [-.105, .05, 0], hy: 0, hx: 0, hz: 0, look: [0, 0], lid: 0, brow: [0, 0], open: 0, smile: .3, happy: false, bob: 0, lean: 0, tilt: 0, twist: 0, ...p };
    this.torso.position.y = .58 + q.bob; this.torso.rotation.set(q.lean, q.twist, q.tilt);
    const off = V(0, .58, 0);
    for (const a of this.arms) {
      const to = V(...(a.s > 0 ? q.L : q.R)).sub(off), from = V(a.s * (.20 + .02 * (this.st - 1)), .44, 0);
      const { end, dir } = a.limb.set(from, to, V(a.s * .9, -.7, -.75));
      a.hand.position.copy(end); a.hand.quaternion.setFromUnitVectors(V(0, 1, 0), dir);
    }
    for (const l of this.legs) {
      const f = V(...(l.s > 0 ? q.FL : q.FR)), hip = V(l.s * .1, .58 + q.bob, 0);
      const { end } = l.limb.set(hip, f.clone().add(V(0, .03, 0)), V(0, 0, 1)); l.shoe.position.copy(end).add(V(0, -.03, 0)); l.shoe.rotation.x = (l.s > 0 ? q.toeL : q.toeR) || 0;
    }
    this.neck.rotation.set(q.hx, q.hy, q.hz);
    for (const e of this.eyes) {
      e.g.visible = !q.happy; e.arc.visible = q.happy;
      e.look.rotation.set(-q.look[1] * .5, q.look[0] * .6, 0); e.lid.rotation.x = lerp(-.75, .85, clamp(q.lid));
      const by = .178 + q.brow[0] * .035; e.bg.position.set(...this.surf(e.s * .118, by, .008)); e.bg.rotation.set(-.5, e.s * .38, -e.s * q.brow[1] * .5);
    }
    this.drawMouth(q.open, q.smile, q.wide);
    return this;
  }
  headPos() { return this.head.localToWorld(V(0, .42, 0)); }
  handPos(s) { return this.arms[s > 0 ? 1 : 0].hand.localToWorld(V(0, .07, 0)); }
  at(x, z, ry = 0, s = 1, y = 0) { this.root.position.set(x, y, z); this.root.rotation.y = ry; this.root.scale.setScalar(s); return this; }
}
/** Walk cycle: phase in steps. Returns feet, hands and bob to spread into a pose. */
export function walk(ph, stride = .2) {
  const a = ph * Math.PI, f = (o) => { const s = Math.sin(a + o), c = Math.cos(a + o); return [c * stride, Math.max(0, s) * .1]; };
  const [zl, yl] = f(0), [zr, yr] = f(Math.PI);
  return { FL: [.09, .05 + yl, zl], FR: [-.09, .05 + yr, zr], toeL: yl * 2.5, toeR: yr * 2.5, L: [.3, .66 + .03 * Math.abs(zl), -zl * 1.1 + .05], R: [-.3, .66, -zr * 1.1 + .05], bob: Math.abs(Math.sin(a)) * .025 - .015, tilt: Math.sin(a) * .025 };
}
export function makeHat(p, style, color) {
  const g = new THREE.Group(); p.add(g); const m = mat(color, { roughness: .8, side: THREE.DoubleSide });
  if (style === 'bowler') {
    lathe(g, [[0, .27], [.13, .262], [.24, .2], [.29, .09], [.30, 0], [.40, -.012], [.455, .03], [.46, .042], [.44, .035], [.38, .005], [.30, .012]], m);
    cyl(g, .304, .31, .055, new THREE.Color(color).multiplyScalar(.5).getStyle(), [0, .035, 0]); g.position.set(0, .185, -.01); g.rotation.x = -.1; g.scale.set(1.04, 1.04, 1.02);
  } else {
    ball(g, .37, m, [0, .07, -.01], [1.03, .42, 1.05]); cyl(g, .345, .35, .06, m, [0, -.01, 0]);
    const b = ball(g, .24, m, [0, -.02, .27], [1.05, .12, .75]); b.rotation.x = .2; ball(g, .03, m, [0, .225, 0], [1, .5, 1]);
    g.position.set(0, .2, 0); g.rotation.x = -.1;
  }
  return g;
}

const iron = () => mat('#3D4654', { roughness: .45, metalness: .35 }), brass = () => mat('#E2AE45', { roughness: .32, metalness: .55 });
/** Edison's 1880s bipolar dynamo ("long-legged Mary-Ann"): two tall coils, yoke, spinning wheel. */
export function dynamo(parent, coil = '#C4502F') {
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
  mesh(new THREE.TorusGeometry(.27, .042, 16, 56), '#C8322E', wheel); for (let i = 0; i < 3; i++) box(wheel, .52, .045, .035, '#C8322E', null, [0, 0, i * Math.PI / 3], .012); cyl(wheel, .065, .065, .09, brass(), null, [Math.PI / 2, 0, 0]);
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

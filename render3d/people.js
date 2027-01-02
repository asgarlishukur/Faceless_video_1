// Our puppets: tall bodies, a different head shape per person, glossy bead eyes, cheek paint. The hero always wears the channel's yellow scarf.
import * as THREE from 'three';
import { V, clamp, lerp, smooth, mat, mesh, box, cyl, ball, tube, lathe, canvasTex, Limb } from './kit.js';
import { HAIR_MORE, drawBody, drawTie, dressUp, hat } from './wardrobe.js';

const HR = .30, HIP = .74, REF = .58; // hand positions are written for a body whose hips are at REF
const curve = (a, pts) => { if (a <= pts[0][0]) return pts[0][1]; for (let i = 1; i < pts.length; i++) if (a <= pts[i][0]) return lerp(pts[i - 1][1], pts[i][1], smooth(pts[i - 1][0], pts[i][0], a)); return pts.at(-1)[1]; };
// width of the face from chin (-1) to crown (1), height, boxiness
const FACE = {
  long: { w: [[-1, .60], [-.55, .76], [0, .86], [.6, .90], [1, .86]], h: 1.30, n: 2.25, d: .92 },
  square: { w: [[-1, 1.05], [-.5, 1.10], [.2, 1.0], [1, .96]], h: 1.10, n: 2.9, d: .95 },
  round: { w: [[-1, .82], [-.5, .98], [.1, 1.0], [1, .94]], h: 1.10, n: 2.15, d: .97 },
  pear: { w: [[-1, 1.12], [-.45, 1.16], [.2, .90], [1, .74]], h: 1.20, n: 2.2, d: 1.0 },
};
const HAIR = {
  ...HAIR_MORE,
  center_part: (x, y, z, a) => {
    const line = curve(a, [[0, .72], [.35, .60], [.8, .40], [1.12, .2], [1.32, -.10], [1.72, -.10], [2, -.4], [3.15, -.55]]), k = smooth(0, .08, y - line);
    return k * (.12 + .07 * Math.exp(-(((Math.abs(x) - .45) / .28) ** 2)) + .016 * Math.sin(z * 30 + 5 * Math.abs(x)) * smooth(.1, .35, Math.abs(x))) - k * .11 * Math.exp(-((x / .035) ** 2)) * smooth(-.35, 0, z);
  },
  tuft: (x, y, z, a) => { // high forehead, wild sides, one loose lock
    const line = curve(a, [[0, .86], [.5, .74], [.95, .42], [1.15, .1], [1.35, -.12], [1.75, -.12], [2, -.35], [3.15, -.5]]), k = smooth(0, .09, y - line);
    return k * (.12 + .12 * Math.exp(-(((y - .25) / .3) ** 2)) * smooth(.5, .85, Math.abs(x)) + .022 * Math.sin(y * 24 + z * 9) + .10 * Math.exp(-(((x + .15) / .2) ** 2)) * smooth(.75, .95, y));
  },
  slick: (x, y, z, a) => smooth(0, .09, y - curve(a, [[0, .56], [.6, .5], [1.1, .22], [1.32, -.1], [1.72, -.1], [2, -.4], [3.15, -.5]])) * (.12 + .012 * Math.sin(x * 40)),
};
const weave = canvasTex(128, 128, (g) => { g.fillStyle = '#808080'; g.fillRect(0, 0, 128, 128); for (let y = 0; y < 16; y++) for (let x = 0; x < 16; x++) { g.fillStyle = (x + y) % 2 ? '#a8a8a8' : '#5c5c5c'; g.fillRect(x * 8 + 1, y * 8 + 1, 6, 6); } });
weave.colorSpace = THREE.NoColorSpace; weave.wrapS = weave.wrapT = THREE.RepeatWrapping; weave.repeat.set(5, 4);
const tweed = new Map(); const cloth = (c) => { if (!tweed.has(c)) tweed.set(c, new THREE.MeshStandardMaterial({ color: c, roughness: .95, bumpMap: weave, bumpScale: 1.6 })); return tweed.get(c); };
const SILK = () => mat('#FFB90A', { roughness: .32 });

function drawSuit(g, w, h, o) {
  const X = (m) => w / 2 + m * w / 1.5, Y = (m) => h * (1 - m / .56);
  const poly = (c, pts, st) => { g.beginPath(); pts.forEach(([x, y], i) => g[i ? 'lineTo' : 'moveTo'](X(x), Y(y))); g.closePath(); g.fillStyle = c; g.fill(); if (st) { g.strokeStyle = st; g.lineWidth = 5; g.lineJoin = 'round'; g.stroke(); } };
  const dot = (x, y, c, r = 8) => { g.beginPath(); g.arc(X(x), Y(y), r, 0, 7); g.fillStyle = c; g.fill(); };
  if (o.kind && !['suit', 'work'].includes(o.kind)) return drawBody(g, w, h, o, X, Y);
  g.fillStyle = o.color; g.fillRect(0, 0, w, h);
  if (o.stripe) { g.fillStyle = o.stripe; for (let i = 0; i < 48; i++) g.fillRect(i * w / 48, 0, 4, h); }
  if (o.style === 'work') { // rolled shirt, leather braces
    g.fillStyle = o.shirt; g.fillRect(0, 0, w, h); g.fillStyle = 'rgba(90,60,40,.18)'; for (let i = 0; i < 30; i++) g.fillRect(i * w / 30, 0, 12, h);
    g.fillStyle = o.color; g.fillRect(0, Y(.10), w, h); g.fillStyle = '#4A2E1E'; g.fillRect(0, Y(.115), w, 22); poly('#D9A441', [[-.03, .075], [-.03, .125], [.03, .125], [.03, .075]]);
    for (const s of [-1, 1]) poly('#6A3E22', [[s * .085, .10], [s * .12, .10], [s * .15, .56], [s * .11, .56]]); return;
  }
  poly(o.vest, [[-.095, -.02], [-.125, .56], [.125, .56], [.095, -.02]]); poly('#EFE3CC', [[0, .30], [-.09, .56], [.09, .56]]);
  if (o.kind && !o.bow && !o.scarf) drawTie(g, X, Y, o);
  for (const s of [-1, 1]) for (const y of [.06, .13, .20, .27]) dot(s * .035, y, '#D9A441', 8); // double-breasted waistcoat
  for (const s of [-1, 1]) { poly(o.lapel, [[s * .10, .57], [s * .07, .3], [s * .115, .12], [s * .19, .33], [s * .15, .57]], 'rgba(0,0,0,.35)'); }
}

export class Character {
  constructor(parent, look) {
    this.look = look; const L = look, sk = mat(L.skin, { roughness: .55 }), hm = mat(L.hairColor, { roughness: L.gloss ?? .6 }), st = this.st = L.stout || .92, suit = cloth(L.color), pants = cloth(L.pants);
    this.root = new THREE.Group(); parent.add(this.root);
    this.torso = new THREE.Group(); this.root.add(this.torso);
    const tm = new THREE.MeshStandardMaterial({ map: canvasTex(1536, 580, (g, w, h) => drawSuit(g, w, h, L)), roughness: .95 });
    const belly = L.belly || 0, t = lathe(this.torso, [[0, 0], [.15 * st, 0], [(.165 + belly) * st, .07], [(.17 + belly) * st, .18], [.175 * st, .32], [.185 * st, .43], [.15, .52], [.06, .56]], tm); t.scale.z = .8;
    const uv = t.geometry.attributes.uv, ps = t.geometry.attributes.position; for (let i = 0; i < uv.count; i++) uv.setY(i, clamp(ps.getY(i) / .56));
    ball(this.torso, .155 * st, pants, [0, -.01, 0], [1, .5, .8]);
    if (L.coat) { // frock coat, open at the front
      const len = L.coat, m = suit.clone(); m.side = THREE.DoubleSide; const pts = [[.17 * st, .1], [.19 * st, 0], [.215 * st, -len * .5], [.25 * st, -len]].map(([x, y]) => new THREE.Vector2(x, y));
      const sk2 = mesh(new THREE.LatheGeometry(pts, 48, .42, Math.PI * 2 - .84), m, this.torso); sk2.scale.z = .84;
    }
    if (L.skirt) { // dress, robe, tunic
      const n = L.skirt, flare = L.kind === 'dress' ? .17 : .08, m = suit.clone(); m.side = THREE.DoubleSide;
      const q = mesh(new THREE.LatheGeometry([[(.168 + belly) * st, .1], [(.18 + belly) * st, 0], [.20 * st + flare * .5, -n * .5], [.21 * st + flare, -n]].map(([x, y]) => new THREE.Vector2(x, y)), 64), m, this.torso); q.scale.z = .84;
      const a = q.geometry.attributes.position; for (let i = 0; i < a.count; i++) { const w = 1 + .05 * Math.sin(Math.atan2(a.getX(i), a.getZ(i)) * 12) * clamp(-a.getY(i) / n); a.setXYZ(i, a.getX(i) * w, a.getY(i), a.getZ(i) * w); } q.geometry.computeVertexNormals();
      const e = mesh(new THREE.TorusGeometry(.21 * st + flare, .014, 8, 64), L.trim, this.torso, [0, -n + .02, 0], [Math.PI / 2, 0, 0]); e.scale.y = .84;
    }
    cyl(this.torso, .052, .062, .13, sk, [0, .58, 0]);
    if (L.scarf) { // channel signature (wider and lower on a broad, short-necked body)
      const wide = L.stout === 1.24;
      for (const [y, r, k] of wide ? [[.485, .158, 0], [.525, .135, .5]] : [[.545, .098, 0], [.578, .088, .5]]) { const q = mesh(new THREE.TorusGeometry(r, wide ? .044 : .034, 14, 40), SILK(), this.torso, [0, y, .004], [Math.PI / 2 + .12, 0, k]); q.scale.y = .95; }
      ball(this.torso, wide ? .056 : .042, SILK(), wide ? [.04, .455, .185] : [.035, .53, .115], [1.1, .95, .8]);
      this.tails = [[.02, .20, .2], [.075, .15, -.25]].map(([x, len, r]) => { const g = new THREE.Group(); g.position.set(x, wide ? .45 : .52, wide ? .2 : .125); this.torso.add(g); const q = box(g, .062, len, .018, SILK(), [0, -len / 2, .012], [-.06, 0, r], .009); q.scale.x = 1.05; return g; });
    } else if (L.kind === 'dress' || L.bare || L.kind === 'shirt') { /* open neck */ } else { const c = mesh(new THREE.TorusGeometry(.072, .02, 14, 40), '#EFE3CC', this.torso, [0, .553, .004], [Math.PI / 2 + .1, 0, 0]); if (L.bow || !L.kind) for (const s of [-1, 1]) { const b = mesh(new THREE.ConeGeometry(.036, .08, 18), L.bow, this.torso, [s * .042, .53, .1], [0, 0, s * Math.PI / 2]); b.scale.z = .5; } c.scale.y = .95; }
    const slv = L.bare || L.bareArms ? sk : L.style === 'work' ? mat(L.shirt, { roughness: .95 }) : L.sleeve ? cloth(L.sleeve) : suit, cuff = L.bare || L.bareArms || L.short ? sk : L.style === 'work' ? slv : L.kind && L.kind !== 'suit' ? mat(L.trim) : '#EFE3CC', glove = L.acc?.boxing_gloves ? mat('#C8322E', { roughness: .3 }) : L.acc?.gloves ? mat(L.acc.gloves.color || '#EFE7D8') : sk;
    this.arms = [-1, 1].map((s) => {
      const limb = new Limb(this.torso, L.kind === 'space' ? .078 : .056, .275, slv, L.kind === 'space' ? .066 : .05), hand = new THREE.Group(); this.torso.add(hand);
      if (L.short) { limb.b.material = limb.j2.material = sk; }
      cyl(hand, L.kind === 'space' ? .074 : .056, L.kind === 'space' ? .07 : .052, .045, cuff, [0, .006, 0]);
      if (L.acc?.boxing_gloves) { ball(hand, .1, glove, [0, .09, .01], [1, 1.1, .95]); return { s, limb, hand }; }
      ball(hand, .048, glove, [0, .058, 0], [1, 1.05, .62]);
      for (let i = 0; i < 4; i++) mesh(new THREE.CapsuleGeometry(.0135, .042, 5, 12), glove, hand, [(i - 1.5) * .024, .112 - .006 * Math.abs(i - 1.4), .008], [.35, 0, -(i - 1.5) * .1]);
      mesh(new THREE.CapsuleGeometry(.015, .035, 5, 12), glove, hand, [-s * .052, .066, .012], [.2, 0, s * .75]);
      return { s, limb, hand };
    });
    this.legs = [-1, 1].map((s) => {
      const limb = new Limb(this.root, L.kind === 'space' ? .095 : .068, .345, L.woman && L.skirt && L.skirt < .6 ? sk : pants, .05), shoe = new THREE.Group(); this.root.add(shoe);
      if (L.shorts) { limb.b.material = limb.j2.material = sk; } if (L.boots) limb.b.material = limb.j2.material = mat(L.boots, { roughness: .3 }); const m = mat(L.shoes || '#1E1614', { roughness: .22 }); ball(shoe, .1, m, [0, .015, .02], [.62, .58, .9]); ball(shoe, .1, m, [0, .0, .09], [.6, .42, 1.15]); box(shoe, .115, .022, .26, '#120C0A', [0, -.036, .05], null, .01); box(shoe, .1, .05, .075, '#120C0A', [0, -.025, -.045], null, .01);
      return { s, limb, shoe };
    });
    this.buildHead(L, sk, hm); if (L.kid < 1) this.neck.scale.setScalar(1 + (1 - L.kid) * .75); this.size = (L.kid || 1) * (L.tall || 1); this.joined = L.joined; this.set({});
  }

  buildHead(L, sk, hm) {
    const F = FACE[L.face];
    this.neck = new THREE.Group(); this.neck.position.y = .60; this.torso.add(this.neck);
    const H = this.head = new THREE.Group(); H.position.y = HR * F.h * .93; this.neck.add(H);
    const shape = (x, y, z) => { // from the unit ball to this person's head
      const l = Math.hypot(x, y, z) || 1, a = [x / l, y / l, z / l], q = l / (Math.abs(a[0]) ** F.n + Math.abs(a[1]) ** F.n + Math.abs(a[2]) ** F.n) ** (1 / F.n), w = curve(a[1], F.w);
      return [a[0] * q * w, a[1] * q * F.h, a[2] * q * F.d * lerp(1, w, .5)];
    };
    const wrap = (geo, r) => { const p = geo.attributes.position, d = V(0, 0, 0); for (let i = 0; i < p.count; i++) { d.fromBufferAttribute(p, i).normalize(); const k = HR * r(d.x, d.y, d.z); p.setXYZ(i, ...shape(d.x * k, d.y * k, d.z * k)); } geo.computeVertexNormals(); return geo; };
    mesh(wrap(new THREE.SphereGeometry(1, 72, 56), () => 1), sk, H);
    const surf = this.surf = (x, y, out = 0) => { const q = shape(x * HR, y * HR, HR * Math.sqrt(Math.max(0, 1 - x * x - y * y))); return [q[0], q[1], q[2] + out]; };
    const ear = shape(HR, 0, 0)[0], dark = mat('#' + new THREE.Color(L.skin).multiplyScalar(.72).getHexString());
    for (const s of [-1, 1]) { ball(H, .06, sk, [s * ear * .99, -.01, -.02], [.45, 1.15, .75]); ball(H, .034, dark, [s * (ear + .018), -.008, -.006], [.35, 1.1, .7]); }
    if (L.nose === 'long') { const q = tube(H, [surf(0, .20, -.012), surf(0, .02, .03), surf(0, -.13, .062)], .023, sk); ball(H, .034, sk, surf(0, -.15, .052), [.95, .85, 1.1]); q.scale.x = .9; } else ball(H, 1, L.nose === 'red' ? mat('#E08A6A', { roughness: .5 }) : sk, surf(0, -.08, .035), L.nose === 'wide' ? [.085, .058, .062] : L.nose === 'red' || !L.woman ? [.062, .055, .066] : [.045, .042, .052]);
    const cheek = new THREE.MeshStandardMaterial({ color: '#E4694F', transparent: true, opacity: .42, roughness: .8, depthWrite: false });
    for (const s of [-1, 1]) { const c = ball(H, .05, cheek, surf(s * .56, -.24, -.008), [1, .8, .22]); c.rotation.y = s * .62; c.castShadow = false; }
    // bead eyes
    const bead = mat('#0D0A10', { roughness: .08 }), wh = new THREE.MeshBasicMaterial({ color: '#fff' });
    this.eyes = [-1, 1].map((s) => {
      const g = new THREE.Group(); H.add(g); const e = new THREE.Group(); g.add(e); ball(e, 1, bead, null, L.eyes === 'almond' ? [.038, .036, .02] : [.033, .047, .02]); const h = ball(e, .0105, wh, [-.009, .017, .0175]), h2 = ball(e, .005, wh, [.01, -.014, .018]); h.castShadow = h2.castShadow = false;
      const arcOf = (up) => { const a = new THREE.Group(); H.add(a); const p = []; for (let i = 0; i <= 10; i++) { const u = i / 10 * 2 - 1; p.push(surf(s * .36 + u * .14, .07 + up * (1 - u * u) * .11, .006)); } tube(a, p, .0095, bead).castShadow = false; return a; };
      const bag = new THREE.Group(); H.add(bag); const bp = []; for (let i = 0; i <= 8; i++) { const u = i / 8 * 2 - 1; bp.push(surf(s * .37 + u * .13, -.09 - (1 - u * u) * .05, .001)); } tube(bag, bp, .0055, dark).castShadow = false;
      const b = new THREE.Group(); H.add(b); const w = L.bushy ? (L.woman ? .0165 : .021) : .013, r = L.brow ? mat(L.brow, { roughness: .9 }) : hm, q = []; for (let i = 0; i <= 8; i++) { const u = i / 8 - .5; q.push([u * .125, -u * u * .05, 0]); } tube(b, q, w, r); for (const z of [q[0], q.at(-1)]) ball(b, w, r, z); if (L.joined) tube(b, [[-s * .058, -.010, .0], [-s * .085, -.017, .010], [-s * .112, -.022, .016]], w * .72, r, 8); // eyebrows that meet over the nose
      return { s, g, e, happy: arcOf(1), shut: arcOf(-.35), bag, b };
    });
    this.mouthTex = canvasTex(512, 512, () => {}); this.mouthY = L.mustache ? -.46 : -.42;
    const mg = new THREE.SphereGeometry(1, 60, 48, 0, Math.PI), p0 = mg.attributes.position.clone(); wrap(mg, () => 1.006); const mu = mg.attributes.uv; for (let i = 0; i < mu.count; i++) mu.setXY(i, p0.getX(i) * .75 + .5, (p0.getY(i) - this.mouthY) * .75 + .5);
    const mm = mesh(mg, new THREE.MeshStandardMaterial({ map: this.mouthTex, transparent: true, roughness: .6, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2 }), H); mm.castShadow = false;
    mesh(wrap(new THREE.SphereGeometry(1, 220, 160), (x, y, z) => .955 + HAIR[L.hair](x, y, z, Math.atan2(Math.abs(x), z)) * (L.hat && !['tiara', 'laurel', 'crown', 'cobra', 'band', 'gold_laurel', 'space_helmet', 'diving_helmet', 'velvet_bow', 'pillbox', 'flower_crown'].includes(L.hat) ? 1 - .85 * (['headscarf', 'nun_veil', 'nemes'].includes(L.hat) ? 1 : L.woman && L.hat === 'boater' ? smooth(.66, .80, y) : (L.kind ? smooth(.30, .46, y) : smooth(.50, .62, y))) : 1)), hm, H);
    if (L.stubble) mesh(wrap(new THREE.SphereGeometry(1, 120, 90), (x, y, z) => .955 + .055 * smooth(-.30, -.42, y) * smooth(-.35, 0, z)), mat(L.stubble, { roughness: 1 }), H);
    if (['full', 'walrus', 'small'].includes(L.mustache)) { // thick brush over the lip
      const wd = { full: .27, walrus: .34, small: .09 }[L.mustache], dr = L.mustache === 'walrus' ? .15 : .05, rr = L.mustache === 'walrus' ? .036 : .029;
      for (const s of [-1, 1]) for (let i = 0; i <= 16; i++) { const u = i / 16; ball(H, rr * (1 - .5 * u * u), hm, surf(s * wd * u, -.27 - dr * u * u, .008), [1, 1.15, .75]); }
    } else if (L.mustache === 'dali') for (const s of [-1, 1]) { // waxed, thin, the points stand up to the cheekbones and away from the face
      const c = new THREE.CatmullRomCurve3([[0, -.285, .012], [.14, -.275, .02], [.30, -.315, .035], [.43, -.255, .06], [.49, -.12, .09], [.455, .02, .11]].map(([x, y, o]) => V(...surf(s * x, y, o)))); for (let i = 0; i <= 60; i++) { const u = i / 60, q = c.getPoint(u); ball(H, .025 * (1 - u) ** .8 + .0055, hm, [q.x, q.y, q.z], [1, 1.05, .85]); }
    } else if (L.mustache) for (const s of [-1, 1]) {
      const big = L.mustache === 'handlebar', slim = L.mustache === 'thin' ? .6 : 1, pts = big ? [[0, -.27], [s * .20, -.27], [s * .40, -.36], [s * .52, -.24], [s * .50, -.14]] : [[0, -.285], [s * .13, -.27], [s * .27, -.33], [s * .38, -.30]];
      const c = new THREE.CatmullRomCurve3(pts.map(([x, y]) => V(...surf(x, y, .012)))); for (let i = 0; i <= 34; i++) { const u = i / 34, r = big ? .030 * (1 - .78 * u) + .003 : .0195 * slim * (1 - .8 * u ** 1.5) + .0025, q = c.getPoint(u); ball(H, r, hm, [q.x, q.y, q.z], [1, 1.05, .8]); }
    }
    if (L.chops) for (const s of [-1, 1]) for (let i = 0; i < 6; i++) { const q = shape(s * HR * .93, HR * (.05 - i * .11), HR * .18); ball(H, .045 - Math.abs(i - 3) * .005, hm, q, [.6, 1, 1.1]); }
    if (L.kind) dressUp(this, L, hm, wrap, shape); else if (L.hat) makeHat(H, L.hat, L.hatColor, L.face);
  }

  drawMouth(open, smile) {
    const w = 84 + 22 * Math.max(0, smile), o = clamp(open) * 74, cx = 256, cy = 256, c = -smile * 24;
    this.mouthTex.redraw((g) => {
      g.lineCap = g.lineJoin = 'round'; g.beginPath(); g.moveTo(cx - w, cy + c); g.quadraticCurveTo(cx, cy - c * .9, cx + w, cy + c);
      if (o > 5) { const d = cy + o * 1.6 + Math.max(0, -c) * .6; g.bezierCurveTo(cx + w * .8, d, cx - w * .8, d, cx - w, cy + c); g.closePath(); g.fillStyle = '#3A0D16'; g.fill(); g.save(); g.clip(); g.fillStyle = '#C9484F'; g.beginPath(); g.ellipse(cx, cy + o * 1.35 + 16, w * .6, o * .5, 0, 0, 7); g.fill(); g.fillStyle = '#F6EDDA'; g.beginPath(); g.moveTo(cx - w, cy + c - 4); g.quadraticCurveTo(cx, cy - c * .9 - 4, cx + w, cy + c - 4); g.lineTo(cx + w, cy + c + 8); g.quadraticCurveTo(cx, cy - c * .9 + 30, cx - w, cy + c + 8); g.fill(); g.restore(); }
      g.strokeStyle = this.look.lips || '#3A0D16'; g.lineWidth = this.look.lips ? (o > 5 ? 15 : 20) : o > 5 ? 7 : 11; g.stroke(); if (this.look.lips && o <= 5) { g.strokeStyle = 'rgba(60,10,20,.7)'; g.lineWidth = 4; g.stroke(); }
    });
  }

  /** Pose. Hands L/R [x, y, z] (x: + = his left), feet FL/FR, head hy/hx/hz, look [x, y], lid 0..1, brow [raise, worried], open/smile mouth. */
  set(p) {
    const q = { L: [.27, .60, .06], R: [-.27, .60, .06], FL: [.09, .05, 0], FR: [-.09, .05, 0], hy: 0, hx: 0, hz: 0, look: [0, 0], lid: 0, brow: [0, 0], open: 0, smile: .3, happy: false, bob: 0, lean: 0, tilt: 0, twist: 0, tired: 0, wind: 0, ...p };
    this.torso.position.y = HIP + q.bob; this.torso.rotation.set(q.lean, q.twist, q.tilt);
    for (const a of this.arms) { const { end, dir } = a.limb.set(V(a.s * (.17 * (this.st + 1) / 2 + .01), .44, 0), V(...(a.s > 0 ? q.L : q.R)).sub(V(0, REF, 0)), V(a.s * .9, -.7, -.75)); a.hand.position.copy(end); a.hand.quaternion.setFromUnitVectors(V(0, 1, 0), dir); }
    if (this.cane) this.cane.quaternion.copy(this.arms[1].hand.quaternion).invert().multiply(new THREE.Quaternion(1, 0, 0, 0)); // a cane always hangs straight down
    for (const l of this.legs) { const { end } = l.limb.set(V(l.s * .078 * this.st, HIP + q.bob, 0), V(...(l.s > 0 ? q.FL : q.FR)).add(V(0, .03, 0)), V(0, 0, 1)); l.shoe.position.copy(end).add(V(0, -.03, 0)); l.shoe.rotation.set((l.s > 0 ? q.toeL : q.toeR) || 0, l.s * .22, 0); }
    this.tails?.forEach((g, i) => g.rotation.set(-q.wind * .9 - .05, 0, Math.sin(q.wind * 9 + i) * .15 * q.wind));
    this.neck.rotation.set(q.hx, q.hy, q.hz);
    for (const e of this.eyes) {
      const shut = q.lid > .8 && !q.happy; e.g.visible = !shut && !q.happy; e.happy.visible = q.happy; e.shut.visible = shut; e.bag.visible = (q.tired > .3 || this.look.elder) && !q.happy;
      e.g.position.set(...this.surf(e.s * .36 + q.look[0] * .1, .07 + q.look[1] * .09, 0)); e.g.rotation.y = e.s * .3; e.e.scale.y = 1 - .75 * clamp(q.lid);
      e.b.position.set(...this.surf(e.s * .36, .33 + q.brow[0] * .10 - .10 * clamp(q.lid), .012)); e.b.rotation.set(-.3, e.s * .32, -e.s * q.brow[1] * (this.joined && q.brow[1] < 0 && q.brow[1] > -.8 ? .2 : .55));
    }
    this.drawMouth(q.open, q.smile); return this;
  }
  headPos(y = .42) { return this.head.localToWorld(V(0, y, 0)); }
  handPos(s) { return this.arms[s > 0 ? 1 : 0].hand.localToWorld(V(0, .08, 0)); }
  at(x, z, ry = 0, s = 1, y = 0) { this.root.position.set(x, y, z); this.root.rotation.y = ry; this.root.scale.setScalar(s); return this; }
}
/** Long-legged walk; `ph` in steps. */
export function walk(ph, stride = .25) {
  const a = ph * Math.PI, f = (o) => [Math.cos(a + o) * stride, Math.max(0, Math.sin(a + o)) * .12], [zl, yl] = f(0), [zr, yr] = f(Math.PI);
  return { FL: [.075, .05 + yl, zl], FR: [-.075, .05 + yr, zr], toeL: yl * 2.5, toeR: yr * 2.5, L: [.27, .64, -zl * 1.1 + .05], R: [-.27, .64, -zr * 1.1 + .05], bob: Math.abs(Math.sin(a)) * .03 - .03, tilt: Math.sin(a) * .025, wind: .5 };
}
export const makeHat = hat;

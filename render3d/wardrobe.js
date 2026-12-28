// Turns a scenes.json cast look into a 3D puppet: body drawings, hair, beards, hats and accessories.
import * as THREE from 'three';
import { V, smooth, mat, mesh, box, cyl, ball, tube, lathe, rnd, canvasTex } from './kit.js';

const dk = (c, k = .6) => '#' + new THREE.Color(c).multiplyScalar(k).getHexString();
const two = (color, o = {}) => mat(color, { side: THREE.DoubleSide, roughness: .85, ...o });
export const GOLD = () => mat('#F2BC48', { roughness: .3, metalness: .32 }), STEEL = () => mat('#B9C2C8', { roughness: .32, metalness: .6 });

// ---------- hair: height above the skull for a direction on the head (x side, y up, z front, a = angle from the front) ----------
const line = (a, pts) => { if (a <= pts[0][0]) return pts[0][1]; for (let i = 1; i < pts.length; i++) if (a <= pts[i][0]) return pts[i - 1][1] + (pts[i][1] - pts[i - 1][1]) * smooth(pts[i - 1][0], pts[i][0], a); return pts.at(-1)[1]; };
const cap = (front, side, back, thick, tex) => (x, y, z, a) => smooth(0, .08, y - line(a, [[0, front], [.6, front - .05], [1.1, front - .3], [1.32, side], [1.72, side], [2, side - .3], [3.15, back]])) * (thick + (tex ? tex(x, y, z, a) : 0));
const curls = (k, f) => (x, y, z) => k * Math.abs(Math.sin(x * f) * Math.sin(y * f + 1) + Math.sin(z * f + 2) * .6);
export const HAIR_MORE = {
  side_part: (x, y, z, a) => cap(.56, -.08, -.5, .11)(x, y, z, a) * (1 + .9 * Math.exp(-(((x - .12) / .3) ** 2)) * smooth(.4, .8, y) - .75 * Math.exp(-(((x + .34) / .035) ** 2)) * smooth(-.4, .1, z)),
  close_crop: cap(.60, -.02, -.42, .065), fade: cap(.62, .25, .1, .07), receding: cap(.86, -.05, -.45, .085),
  bald: (x, y, z, a) => smooth(0, .1, y + .15) * smooth(.34, .12, y) * smooth(1.05, 1.35, a) * .085,
  short_curly: cap(.56, -.1, -.45, .10, curls(.05, 15)), big_curls: cap(.55, -.35, -.75, .26, curls(.10, 9)), wild: cap(.66, -.2, -.6, .22, (x, y, z) => .11 * Math.sin(y * 17 + x * 11) * Math.sin(z * 13 + 2)),
  shaggy: cap(.48, -.35, -.75, .16, (x, y, z) => .035 * Math.sin(x * 22 + z * 14)), bowl: cap(.36, -.15, -.35, .15), long: cap(.58, -.65, -1, .13, (x, y, z) => .02 * Math.sin(z * 26 + x * 9)),
  shaved: () => 0, sidelock: () => 0,
  updo: cap(.58, -.05, -.5, .12, (x, y, z) => .012 * Math.sin(x * 34)), bob: cap(.46, -.6, -.8, .19, (x, y) => .02 * Math.sin(y * 20)),
};
const HAIR = { close_crop: 'close_crop', slick_back: 'slick', center_part: 'center_part', curly_bob: 'big_curls', set_curls: 'short_curly', waved_bob: 'bob', cleo_bob: 'bob', long_wavy: 'long', tuft: 'tuft', braids: 'long' };
const LONG = new Set(['long', 'long_wavy', 'braids']);
const MUSTACHE = { true: 'full', neat: 'neat', pencil: 'thin', thin: 'thin', handlebar: 'handlebar', kaiser: 'handlebar', walrus: 'walrus', drooping: 'walrus', toothbrush: 'small' };
export const BEARDS = ['stubble', 'full', 'long', 'goatee', 'pointed', 'wispy', 'patchy', 'whiskers'];
const BODY = { suit: 'suit', long_coat: 'suit', coat_dress: 'dress', dress: 'dress', gown: 'dress', uniform: 'uniform', fatigues: 'uniform', siren_suit: 'uniform', robe: 'robe', deel: 'robe', tunic: 'robe', toga: 'robe', surcoat: 'surcoat', chokha: 'chokha', armor: 'armor', roman_armor: 'armor', overalls: 'work', kilt: 'kilt', wraps: 'wraps' };
const HATS = { top_hat: 'topper', topper: 'topper', bowler: 'bowler', flat_cap: 'cap', cap: 'cap', fedora: 'fedora', homburg: 'fedora', military_cap: 'peaked', aviator: 'aviator', headscarf: 'headscarf', coif: 'headscarf', ladies_hat: 'ladies_hat', pillbox: 'pillbox', turban: 'turban', kabalak: 'turban', qizilbash_taj: 'taj', fur_hat: 'fur', papaq: 'fur', kalpak: 'fur', khan_hat: 'fur', fez: 'fez', beret: 'beret', crown: 'crown', open_crown: 'crown', isis_crown: 'crown', tiara: 'tiara', diadem: 'tiara', uraeus: 'tiara', laurel: 'laurel', nemes: 'nemes', mongol_helmet: 'helmet', nasal_helm: 'helmet', helmet: 'helmet', straw: 'fedora', khepresh: 'khepresh', hedjet: 'hedjet', pschent: 'pschent', vulture_crown: 'vulture', cobra_band: 'cobra', horned_helmet: 'horned', hittite_hat: 'hittite' };
const HAT_TOP = { khepresh: .34, hedjet: .52, pschent: .54, vulture: .42, hittite: .40, horned: .32 }; // metres above the head, for the camera
export const SUPPORTED = { hair: [...new Set([...Object.keys(HAIR), ...Object.keys(HAIR_MORE)])], mustache: Object.keys(MUSTACHE).filter((k) => k !== 'true'), beard: BEARDS, outfit: Object.keys(BODY), hat: Object.keys(HATS), accessories: ['bow_tie', 'cane', 'gloves', 'necklace', 'pearls', 'usekh', 'earrings', 'medals', 'epaulettes', 'sash', 'sword', 'longsword', 'cigar', 'pipe', 'glasses', 'scarf', 'false_beard', 'crook'] };

const pick = (id, list) => { let h = 7; for (const c of id) h = (h * 31 + c.charCodeAt(0)) >>> 0; return list[h % list.length]; };
/** scenes.json look -> puppet look. `hero` = this person tells the story and wears the channel's yellow scarf. */
export function fromCast(id, look, hero) {
  const o = look.outfit || {}, st = (v) => (typeof v === 'string' ? { style: v } : v || {}), hair = st(look.hair), hat = st(look.hat), woman = !!(look.lashes || look.lips), acc = {}, shirt = look.shirt;
  for (const a of look.accessories || []) { const q = typeof a === 'string' ? { item: a } : a; acc[q.item] = q; }
  const kind = o.style ? BODY[o.style] || 'suit' : shirt ? 'shirt' : 'suit', hs = hair.style || 'side_part', col = o.color || shirt?.color || '#4A5A6A', pants = o.pants || look.pants?.color || (kind === 'kilt' ? look.skin || '#EDB992' : kind === 'wraps' ? col : kind === 'suit' ? dk(col, .72) : '#2E2A34');
  const L = {
    kind, woman, skin: look.skin || '#EDB992', kid: look.age === 'kid' ? .66 : look.age === 'teen' ? .86 : 1, elder: look.age === 'elder',
    face: look.face || (look.build === 'stout' ? pick(id, ['square', 'pear']) : look.age === 'kid' || woman ? 'round' : look.nose === 'long' || look.build === 'tall' ? 'long' : pick(id, ['square', 'long', 'round', 'pear'])),
    hair: HAIR[hs] || hs, long: LONG.has(hs), bun: hs === 'updo', hairColor: hair.color || '#2A1C18', gloss: .5, nose: look.nose === 'wide' ? 'wide' : look.nose === 'long' ? 'long' : '', eyes: look.eyes, eyeColor: look.eye_color,
    mustache: look.mustache ? MUSTACHE[look.mustache] || 'full' : null, beard: look.beard, bushy: look.brows === 'bushy', brow: look.brow_color, lips: look.lips, lashes: look.lashes,
    stout: look.build === 'stout' ? 1.2 : look.build === 'strong' ? 1.12 : woman ? .84 : undefined, belly: look.build === 'stout' ? .055 : 0, tall: look.build === 'tall' ? 1.05 : 1,
    color: col, trim: o.trim || shirt?.trim || '#EFE3CC', lapel: dk(col, .72), vest: o.vest || dk(col, .8), pants, shoes: look.shoes, tie: o.tie || (typeof o.trim === 'string' && o.trim !== '#F4EFE6' ? o.trim : '#7E2F2A'), belt: o.belt || '#5A3A22', cross: o.cross, stripe: o.stripe, cape: o.cape,
    coat: o.style === 'long_coat' ? .42 : kind === 'suit' ? .14 : 0, skirt: { dress: o.length === 'floor' || o.style === 'gown' ? .70 : .50, robe: .56, surcoat: .46, chokha: .44, armor: .20, kilt: .34 }[kind] || (o.style === 'uniform' ? .12 : 0), sleeve: o.sleeve || (kind === 'surcoat' ? '#9AA4AA' : null), bareArms: kind === 'dress' && o.sleeves !== 'long' && o.style !== 'coat_dress', short: kind === 'shirt' && (shirt?.style || 'tshirt') === 'tshirt', bare: shirt?.style === 'bare' || kind === 'kilt', hatTop: HAT_TOP[HATS[hat.style]], lock: hs === 'sidelock', shorts: look.pants?.style === 'shorts', shirt, number: shirt?.number,
    hat: hat.style ? HATS[hat.style] || 'cap' : null, hatColor: hat.color || hat.cloth || '#2A2622', plume: hat.plume, glasses: look.glasses || acc.glasses?.style || (acc.glasses ? 'round' : null), acc, bow: acc.bow_tie ? acc.bow_tie.color || '#24222E' : null, scarf: look.scarf ?? hero,
  };
  if (kind === 'work') Object.assign(L, { style: 'work', shirt: o.shirt || '#D8C3A0', pants: col });
  return L;
}

/** Front of the body, painted on the torso texture. X/Y in metres (0,0 = belly line in front). */
export function drawBody(g, w, h, o, X, Y) {
  const poly = (c, pts, st) => { g.beginPath(); pts.forEach(([x, y], i) => g[i ? 'lineTo' : 'moveTo'](X(x), Y(y))); g.closePath(); g.fillStyle = c; g.fill(); if (st) { g.strokeStyle = st; g.lineWidth = 5; g.stroke(); } };
  const dot = (x, y, c, r = 9) => { g.beginPath(); g.arc(X(x), Y(y), r, 0, 7); g.fillStyle = c; g.fill(); }, belt = (c, y = .10, t = 34) => { g.fillStyle = c; g.fillRect(0, Y(y), w, t); }, k = o.kind;
  g.fillStyle = o.bare ? o.skin : o.color; g.fillRect(0, 0, w, h);
  if (k === 'uniform') {
    poly(dk(o.color, .8), [[-.012, 0], [-.012, .56], [.012, .56], [.012, 0]]); for (let i = 0; i < 6; i++) dot(0, .1 + i * .075, '#E8B43C', 11); g.fillStyle = o.trim; g.fillRect(0, 0, w, Y(.50)); g.fillStyle = 'rgba(0,0,0,.25)'; g.fillRect(0, Y(.50), w, 5);
    for (const s of [-1, 1]) { poly(dk(o.color, .82), [[s * .05, .36], [s * .05, .28], [s * .14, .28], [s * .14, .36]], 'rgba(0,0,0,.3)'); dot(s * .095, .335, '#E8B43C', 8); } belt(o.belt, .115); poly('#E8B43C', [[-.035, .055], [-.035, .118], [.035, .118], [.035, .055]]);
  } else if (k === 'robe') {
    poly(o.trim, [[-.09, .57], [-.035, .57], [.13, .08], [.09, .08]]); poly(o.trim, [[.09, .57], [.035, .57], [-.02, .42], [0, .35]]); poly('#EFE3CC', [[-.04, .57], [.04, .57], [0, .44]]); belt(o.belt, .14, 62); belt(dk(o.belt, .7), .125, 6);
  } else if (k === 'surcoat') { const c = o.cross || o.trim; poly(c, [[-.03, .10], [-.03, .46], [.03, .46], [.03, .10]]); poly(c, [[-.12, .27], [-.12, .33], [.12, .33], [.12, .27]]); g.fillStyle = '#9AA4AA'; g.fillRect(0, 0, w, Y(.50)); belt(o.belt, .10, 30); poly('#E8B43C', [[-.03, .05], [-.03, .10], [.03, .10], [.03, .05]]); }
  else if (k === 'chokha') { poly('#EFE3CC', [[-.05, .57], [.05, .57], [0, .30]]); for (const s of [-1, 1]) for (let i = 0; i < 6; i++) { const x = s * (.055 + i * .018); poly('#E8D9B0', [[x, .30], [x, .39], [x + s * .011, .39], [x + s * .011, .30]]); poly('#E8B43C', [[x, .375], [x, .395], [x + s * .011, .395], [x + s * .011, .375]]); } belt('#2A1C14', .10, 26); for (let i = -4; i <= 4; i++) dot(i * .03, .085, '#D9DEE6', 7); }
  else if (k === 'armor') { for (let r = 0; r < 12; r++) for (let c = 0; c < 40; c++) { const x = (c + (r % 2) / 2) * w / 40, y = r * h / 12; g.fillStyle = r % 2 ? dk(o.color, .9) : o.color; g.beginPath(); g.roundRect(x, y, w / 40 - 3, h / 12 + 8, [0, 0, 14, 14]); g.fill(); g.strokeStyle = 'rgba(0,0,0,.35)'; g.lineWidth = 3; g.stroke(); } belt(o.belt, .10, 36); dot(0, .07, '#E8B43C', 24); }
  else if (k === 'dress') { poly(o.skin, [[-.085, .57], [-.05, .47], [0, .445], [.05, .47], [.085, .57]]); g.strokeStyle = o.trim; g.lineWidth = 14; g.beginPath(); g.moveTo(X(-.09), Y(.57)); g.quadraticCurveTo(X(0), Y(.30), X(.09), Y(.57)); g.stroke(); belt(o.trim, .13, 24); for (let i = 0; i < 4; i++) dot(0, .18 + i * .06, o.trim, 7); }
  else if (k === 'kilt') { g.strokeStyle = 'rgba(80,30,10,.35)'; g.lineWidth = 6; for (const s of [-1, 1]) { g.beginPath(); g.moveTo(X(s * .015), Y(.33)); g.quadraticCurveTo(X(s * .08), Y(.28), X(s * .12), Y(.36)); g.stroke(); } g.fillStyle = o.color; g.fillRect(0, Y(.10), w, h); belt(o.trim, .13, 34); }
  else if (k === 'wraps') { for (let i = -4; i < 30; i++) { g.strokeStyle = i % 2 ? 'rgba(110,75,40,.45)' : 'rgba(255,246,220,.55)'; g.lineWidth = 9; g.beginPath(); g.moveTo(0, i * 24); g.bezierCurveTo(w * .3, i * 24 + 50, w * .6, i * 24 - 40, w, i * 24 + (i % 3) * 14); g.stroke(); } }
  else if (k === 'shirt') {
    if (o.bare) { g.strokeStyle = 'rgba(80,30,10,.35)'; g.lineWidth = 6; for (const s of [-1, 1]) { g.beginPath(); g.moveTo(X(s * .015), Y(.33)); g.quadraticCurveTo(X(s * .08), Y(.28), X(s * .12), Y(.36)); g.stroke(); } }
    else { if (o.shirt?.stripes) { g.fillStyle = o.shirt.stripes; for (let i = 0; i < 16; i += 2) g.fillRect(i * w / 16, 0, w / 16, h); } poly(o.trim, [[-.07, .57], [.07, .57], [0, .47]]); poly(o.skin, [[-.045, .57], [.045, .57], [0, .495]]); if (o.number != null) { g.fillStyle = o.shirt?.stripes ? '#17110F' : o.trim; g.font = '150px Alfa'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(o.number, X(0), Y(.27)); } }
    belt(o.pants, .05, 200); if (o.shirt?.band || o.acc?.champ_belt) belt(o.shirt?.band || '#E8B43C', .06, 34);
  }
  if (o.acc?.usekh) ['#E8B43C', '#2F6FB5', '#E8B43C', '#C8432E', '#2F8A7A', '#E8B43C'].forEach((c, i) => { g.fillStyle = c; g.fillRect(0, Y(.56 - i * .024), w, h * .024 / .56 + 2); }); // broad collar
}
/** Suit front (tie instead of a bow when the look has none). */
export function drawTie(g, X, Y, o) { const q = (c, pts) => { g.beginPath(); pts.forEach(([x, y], i) => g[i ? 'lineTo' : 'moveTo'](X(x), Y(y))); g.closePath(); g.fillStyle = c; g.fill(); }; q(o.tie, [[-.022, .54], [.022, .54], [.015, .49], [.034, .33], [0, .295], [-.034, .33], [-.015, .49]]); q(dk(o.tie, .75), [[-.015, .49], [.015, .49], [.018, .475], [-.018, .475]]); }

const torus3 = (p, r, m, pos) => mesh(new THREE.TorusGeometry(r, .012, 8, 24), m, p, pos, [Math.PI / 2, 0, 0]);
const beardShape = (k) => (x, y, z) => {
  const front = smooth(-.3, .05, z), low = smooth(-.18, -.34, y), hole = 1 - Math.exp(-(((x / .30) ** 2 + ((y + .44) / .10) ** 2) ** 2)), side = smooth(.32, .5, Math.abs(x));
  if (k === 'goatee' || k === 'pointed' || k === 'wispy') return (.03 + (k === 'wispy' ? .05 : .17) * smooth(.42, .22, Math.abs(x)) * smooth(-.46, -.62, y) * front);
  if (k === 'whiskers') return .02 + .13 * side * smooth(.15, -.05, y) * smooth(-.75, -.55, y) * front;
  const t = { full: .15, long: .19, patchy: .08, stubble: .055 }[k] || .12; return (t * Math.max(low * (1 - .35 * side), side * .5 * smooth(.12, -.05, y)) * hole + (k === 'stubble' ? 0 : .025 * Math.sin(x * 26) * Math.sin(y * 24) * low * hole)) * front;
};
/** Everything that is added on top of the bare puppet. c = Character, wrap/surf/shape = its head geometry helpers. */
export function dressUp(c, L, hm, wrap, shape) {
  const H = c.head, T = c.torso, HR = .30, A = L.acc || {}, f = (x, y, out) => V(...c.surf(x, y, out)), top = shape(0, HR, 0)[1];
  if (L.beard) {
    mesh(wrap(new THREE.SphereGeometry(1, 150, 110), (x, y, z) => .955 + beardShape(L.beard)(x, y, z)), L.beard === 'stubble' ? mat(dk(L.skin, .74), { roughness: 1 }) : hm, H);
    if (L.beard === 'long' || L.beard === 'pointed') { const n = L.beard === 'long' ? 9 : 6, chin = shape(0, -HR * .93, HR * .35); for (let i = 0; i < n; i++) ball(H, (L.beard === 'long' ? .115 : .06) * (1 - i / n * .72), hm, [0, chin[1] - i * .036, chin[2] + .05 - i * .004], [1, 1, .7]); }
  }
  if (L.lock) { const x = -shape(HR, 0, 0)[0] - .01; for (let i = 0; i < 8; i++) ball(H, .062 - i * .0035, hm, [x - Math.sin(i * .35) * .03, .20 - i * .062, .02 + (i > 6 ? .03 : 0)], [.8, .85, .95]); torus3(H, .05, GOLD(), [x - .02, -.13, .02]); } // prince's side braid
  if (A.false_beard) { const p = shape(0, -HR * .97, HR * .4); for (let i = 0; i < 6; i++) cyl(H, .034 + i * .002, .036 + i * .002, .034, i % 2 ? '#E8B43C' : '#2F4F8A', [0, p[1] - .01 - i * .033, p[2] + .06 + i * .006], [-.15, 0, 0]); }
  if (A.crook) { const g = c.cane = new THREE.Group(); c.arms[1].hand.add(g); cyl(g, .016, .016, .9, '#E8B43C', [0, .1, .03]); for (let i = 0; i < 6; i++) cyl(g, .0175, .0175, .05, '#2F5FA0', [0, -.2 + i * .13, .03]); const h = mesh(new THREE.TorusGeometry(.075, .016, 10, 24, Math.PI), GOLD(), g, [0, -.35, .105], [Math.PI, Math.PI / 2, 0]); void h; }
  if (L.kind === 'kilt') { const p = box(T, .13, .30, .02, L.trim, [0, -.05, .172 * L.stout + (L.belly || 0) * .8], [-.12, 0, 0], .01); for (let i = 0; i < 4; i++) box(p, .132, .022, .022, ['#2F6FB5', '#C8432E'][i % 2], [0, .1 - i * .066, .002], null, .004); }
  if (L.long) { const b = lathe(H, [[.10, top * .55], [.27, .1], [.29, -.12], [.27, -.34], [.20, -.50], [.05, -.53]], hm, [0, 0, -.09]); b.scale.z = .72; }
  if (L.bun && !L.hat) { ball(H, .125, hm, [0, top + .06, -.07], [1, .85, 1]); mesh(new THREE.TorusGeometry(.085, .014, 8, 30), mat('#7E2F2A'), H, [0, top + .0, -.06], [Math.PI / 2 - .3, 0, 0]); }
  if (L.glasses) { const m = mat(L.glasses === 'sunglasses' ? '#17131A' : '#3A2A1E', { roughness: .3, metalness: .3 }); for (const s of [-1, 1]) { const p = f(s * .36, .07, .035), r = L.glasses === 'square' ? new THREE.TorusGeometry(.078, .009, 8, 4, Math.PI * 2) : new THREE.TorusGeometry(.07, .008, 10, 40); const q = mesh(r, m, H, p.toArray(), [0, s * .28, L.glasses === 'square' ? Math.PI / 4 : 0]); if (L.glasses === 'sunglasses') { const d = mesh(new THREE.CircleGeometry(.07, 30), mat('#17131A', { roughness: .1 }), H, p.toArray(), [0, s * .28, 0]); d.castShadow = false; } q.castShadow = false; tube(H, [f(s * .58, .09, .03).toArray(), shape(s * HR * .98, HR * .1, HR * .1)], .007, m); } tube(H, [f(-.13, .10, .035).toArray(), f(0, .13, .045).toArray(), f(.13, .10, .035).toArray()], .007, m); }
  if (L.lashes) for (const e of c.eyes) for (const k of [0, 1, 2]) { const m = mesh(new THREE.CapsuleGeometry(.0042, .028, 4, 8), mat('#17110F'), e.g, [e.s * (.016 + k * .012), .046 - k * .010, .014], [0, 0, -e.s * (.35 + k * .4)]); m.castShadow = false; }
  if (A.earrings || A.pearls) for (const s of [-1, 1]) ball(H, .022, A.pearls ? mat('#FBF4E8', { roughness: .15 }) : GOLD(), [s * (shape(HR, 0, 0)[0] + .012), -.095, -.01]);
  if (A.cigar || A.pipe) { const p = f(.16, -.44, .02), d = p.clone().add(V(.05, -.01, .11)); tube(H, [p.toArray(), d.toArray()], .015, A.pipe ? '#5A3018' : '#6A4224'); if (A.pipe) cyl(H, .034, .026, .07, '#5A3018', [d.x, d.y + .025, d.z]); else ball(H, .0155, new THREE.MeshBasicMaterial({ color: '#FF7A2A' }), d.toArray()); }
  if (A.pearls || A.necklace || A.usekh) { const n = A.usekh ? 40 : 26, r = A.usekh ? .16 : .118; for (const lay of A.usekh ? [0, 1, 2] : [0]) for (let i = 0; i < n; i++) { const a = i / n * 6.283, z = Math.cos(a); ball(T, A.usekh ? .016 : .0135, A.pearls ? mat('#FBF4E8', { roughness: .15 }) : lay === 1 ? mat('#2F8FA0') : GOLD(), [Math.sin(a) * (r - lay * .025), .50 + lay * .018 - z * .035, z * (r - lay * .02) * .92 + .012]); } if (A.necklace) box(T, .045, .06, .012, GOLD(), [0, .43, .155], [-.15, 0, 0], .01); }
  if (A.epaulettes) for (const s of [-1, 1]) { const e = cyl(T, .075, .08, .028, GOLD(), [s * .19 * (L.stout || 1), .475, 0], [0, 0, -s * .3]); for (let i = 0; i < 9; i++) cyl(e, .007, .007, .05, GOLD(), [s * .03 + .06 * Math.cos(i * .7), -.035, .06 * Math.sin(i * .7)]); }
  if (A.medals) for (let i = 0; i < 3; i++) { box(T, .026, .035, .008, ['#B8443A', '#2F6FB5', '#3E8A6A'][i], [.055 + i * .034, .385, .158 - i * .012], [-.1, .3, 0], .003); cyl(T, .016, .016, .008, GOLD(), [.055 + i * .034, .352, .163 - i * .012], [Math.PI / 2, 0, -.3]); }
  if (A.sash) { const m = new THREE.Mesh(new THREE.TorusGeometry(.215, .03, 10, 60), mat(A.sash.color || '#B8443A', { roughness: .5 })); m.scale.set(1.2 * (L.stout || 1), .8 * (L.stout || 1), 1); m.position.set(0, .27, 0); m.rotation.order = 'ZXY'; m.rotation.z = .75; m.rotation.x = Math.PI / 2; m.castShadow = true; T.add(m); }
  if (L.cape) { const g = new THREE.LatheGeometry([[.10, .54], [.20, .47], [.27, .1], [.33, -.35], [.36, -.62]].map(([x, y]) => new THREE.Vector2(x, y)), 40, 1.9, 2.48); const m = mesh(g, two(L.cape), T); m.scale.set(L.stout || 1, 1, 1); ball(T, .028, GOLD(), [0, .50, .13]); }
  if (A.sword || A.longsword) { const g = new THREE.Group(); T.add(g); g.position.set(.21 * (L.stout || 1), .02, -.05); g.rotation.set(.55, 0, .1); const l = A.longsword ? .68 : .55; box(g, .045, l, .02, '#3A2418', [0, -l / 2, 0], null, .01); box(g, .05, .04, .026, GOLD(), [0, -l, 0]); box(g, .15, .022, .03, GOLD(), [0, .01, 0]); cyl(g, .014, .014, .12, '#2A1C14', [0, .07, 0]); ball(g, .022, GOLD(), [0, .14, 0]); }
  if (A.cane) { const g = c.cane = new THREE.Group(); c.arms[1].hand.add(g); cyl(g, .011, .011, .78, '#3A2418', [0, .40, .03]); ball(g, .028, GOLD(), [0, .02, .03]); }
  if (L.hat) hat(H, L.hat, L.hatColor, L.face, L.plume);
}

const K = { long: .90, square: 1.04, pear: .92, round: 1.02 }, HY = { long: .225, square: .20, pear: .20, round: .20 };
/** Hats sit on the forehead line; radius of the head there is about .25. */
export function hat(p, style, color, face = 'long', plume) {
  const g = new THREE.Group(), k = K[face]; p.add(g); const m = two(color, { roughness: .8 }), band = dk(color, .45), D = {
    topper() { lathe(g, [[0, .40], [.215, .395], [.225, .37], [.205, .2], [.225, .02], [.31, 0], [.35, .035], [.345, .04], [.30, .012], [.23, .03]], m); cyl(g, .222, .232, .06, band, [0, .06, 0]); },
    bowler() { lathe(g, [[0, .24], [.12, .232], [.215, .17], [.25, .07], [.255, 0], [.33, -.012], [.375, .025], [.37, .035], [.32, .003], [.255, .01]], m); cyl(g, .257, .262, .045, band, [0, .03, 0]); },
    cap() { ball(g, .30, m, [0, .05, -.01], [1.03, .42, 1.05]); cyl(g, .275, .28, .05, m, [0, -.01, 0]); ball(g, .19, m, [0, -.02, .22], [1.05, .12, .75]).rotation.x = .2; },
    fedora() { const c = lathe(g, [[0, .20], [.06, .205], [.15, .23], [.215, .16], [.252, .02], [.34, -.02], [.42, -.005], [.415, .008], [.34, -.006], [.25, .03]], m); c.scale.z = 1.05; cyl(g, .246, .257, .055, band, [0, .045, 0]); },
    peaked() { cyl(g, .34, .27, .09, m, [0, .12, -.01]); cyl(g, .335, .34, .02, m, [0, .172, -.01]); cyl(g, .268, .268, .075, band, [0, .035, 0]); ball(g, .2, mat('#17131A', { roughness: .15 }), [0, 0, .2], [1.05, .1, .72]).rotation.x = .32; ball(g, .03, GOLD(), [0, .10, .30], [1, 1, .5]); },
    fez() { cyl(g, .175, .235, .27, m, [0, .13, -.01]); tube(g, [[0, .27, 0], [.1, .285, .05], [.2, .22, .08], [.21, .08, .09]], .008, '#17131A'); ball(g, .025, '#17131A', [.21, .06, .09], [.8, 1.6, .8]); },
    turban() { ball(g, .2, mat('#B8443A'), [0, .16, 0], [1, .8, 1]); for (let i = 0; i < 4; i++) { const t = mesh(new THREE.TorusGeometry(.225 - i * .022, .07, 16, 50), m, g, [0, .03 + i * .058, 0], [Math.PI / 2 + (i % 2 ? .16 : -.16), i * .1, 0]); t.scale.z = 1; } ball(g, .035, GOLD(), [0, .10, .29]); },
    taj() { D.turban(); cyl(g, .045, .055, .30, '#C8322E', [0, .36, 0]); ball(g, .05, '#C8322E', [0, .51, 0]); },
    fur() { const f = lathe(g, [[0, .27], [.16, .28], [.255, .22], [.29, .1], [.28, -.03], [.22, -.05]], mat(color, { roughness: 1 })); const a = f.geometry.attributes.position, R = rnd(3); for (let i = 0; i < a.count; i++) { const q = 1 + (R() - .5) * .07; a.setXYZ(i, a.getX(i) * q, a.getY(i) + (R() - .5) * .014, a.getZ(i) * q); } f.geometry.computeVertexNormals(); },
    beret() { ball(g, .30, m, [.05, .06, -.02], [1.08, .32, 1.05]).rotation.z = -.18; cyl(g, .262, .262, .05, band, [0, -.005, 0]); ball(g, .028, GOLD(), [-.08, .06, .265], [1, 1, .4]); },
    crown() { cyl(g, .265, .255, .1, GOLD(), [0, .04, 0], null, 50); for (let i = 0; i < 9; i++) { const a = i / 9 * 6.283; mesh(new THREE.ConeGeometry(.048, .15, 12), GOLD(), g, [Math.sin(a) * .25, .15, Math.cos(a) * .25]); ball(g, .022, i % 2 ? mat('#C8322E', { roughness: .15 }) : mat('#2F6FB5', { roughness: .15 }), [Math.sin(a) * .263, .04, Math.cos(a) * .263]); ball(g, .018, GOLD(), [Math.sin(a) * .25, .23, Math.cos(a) * .25]); } ball(g, .22, mat('#8A1E2E', { roughness: 1 }), [0, .06, 0], [1, .7, 1]); },
    tiara() { mesh(new THREE.TorusGeometry(.262, .016, 10, 60), GOLD(), g, [0, .0, 0], [Math.PI / 2, 0, 0]); for (let i = -4; i <= 4; i++) { const a = i * .2, h = .15 - Math.abs(i) * .022; mesh(new THREE.ConeGeometry(.026, h, 10), GOLD(), g, [Math.sin(a) * .262, h / 2, Math.cos(a) * .262]); ball(g, .016, mat('#EAF4FF', { roughness: .08 }), [Math.sin(a) * .262, h + .012, Math.cos(a) * .262]); } },
    laurel() { for (let i = 0; i < 26; i++) { const a = .45 + i / 25 * 5.4; const b = ball(g, .045, mat('#4F8A3E'), [Math.sin(a) * .275, .01 + (i % 2) * .035, Math.cos(a) * .275], [.35, .5, 1]); b.rotation.y = a + 1.2; } },
    helmet() { lathe(g, [[0, .34], [.05, .29], [.17, .22], [.25, .1], [.275, -.03], [.29, -.035]], two('#A9B4BA', { metalness: .55, roughness: .35 })); cyl(g, .28, .285, .045, GOLD(), [0, -.01, 0]); box(g, .05, .22, .03, STEEL(), [0, -.10, .275], null, .012); if (plume) for (let i = 0; i < 7; i++) ball(g, .05 - i * .003, plume, [0, .36 + i * .025, -i * .035]); },
    aviator() { ball(g, .3, mat('#6A4224', { roughness: .6 }), [0, -.02, -.02], [1, .95, 1]).scale.z = .9; for (const s of [-1, 1]) mesh(new THREE.TorusGeometry(.075, .02, 10, 30), STEEL(), g, [s * .09, .10, .25], [-.4, s * .3, 0]); },
    headscarf() { const f = ball(g, .335, m, [0, -.10, -.055], [.98, 1.12, .95]); f.geometry = new THREE.SphereGeometry(.335, 48, 32, Math.PI / 2 + .86, Math.PI * 2 - 1.72); f.material = m; ball(g, .325, m, [0, -.01, -.03], [1, .92, 1]); mesh(new THREE.ConeGeometry(.13, .3, 20), m, g, [0, -.36, -.24], [.35, 0, 0]); ball(g, .045, m, [0, -.52, .10]); },
    ladies_hat() { lathe(g, [[0, .15], [.17, .14], [.23, .04], [.40, .0], [.47, -.03], [.465, -.018], [.39, .015]], m); cyl(g, .226, .236, .045, band, [0, .05, 0]); for (let i = 0; i < 3; i++) for (let j = 0; j < 5; j++) ball(g, .032, ['#E8646A', '#F2C230', '#FBF1DC'][i], [.17 + i * .06 + Math.cos(j * 1.256) * .03, .08 + Math.sin(j * 1.256) * .03, .20 - i * .05]); },
    pillbox() { cyl(g, .2, .215, .11, m, [0, .1, -.02]); }, 
    cobraAt(y = .05, z = .27) { tube(g, [[0, y - .05, z - .005], [0, y + .03, z + .035], [0, y + .09, z + .015], [0, y + .125, z + .05]], .017, GOLD()); ball(g, .034, GOLD(), [0, y + .045, z + .028], [1, 1.3, .45]); ball(g, .022, '#C8432E', [0, y + .125, z + .055], [.8, .7, 1.2]); },
    cobra() { cyl(g, .266, .266, .045, GOLD(), [0, .01, 0], null, 50); D.cobraAt(.05, .25); },
    nemes() { // striped royal headcloth with two lappets on the chest
      const c2 = color === '#2A2622' ? '#E8B43C' : color, one = c2 !== '#E8B43C', st = one ? m : new THREE.MeshStandardMaterial({ side: THREE.DoubleSide, roughness: .6, map: canvasTex(64, 512, (q, w, h) => { for (let i = 0; i < 26; i++) { q.fillStyle = i % 2 ? '#2F5FA0' : '#F0BE4A'; q.fillRect(0, i * h / 26, w, h / 26 + 1); } }) });
      mesh(new THREE.SphereGeometry(.335, 48, 32, Math.PI / 2 + .80, Math.PI * 2 - 1.60), st, g, [0, -.09, -.055]).scale.set(1.12, 1.12, .95); ball(g, .322, st, [0, -.01, -.03], [1, .92, 1]); cyl(g, .272, .272, .05, one ? m : GOLD(), [0, .0, .0], null, 50);
      for (const s of [-1, 1]) { const w = box(g, .15, .30, .05, st, [s * .285, -.20, .02], [0, s * -.25, s * .30], .02); void w; const l = box(g, .115, .34, .035, st, [s * .20, -.52, .155], [-.14, s * .2, s * -.05], .015); void l; } mesh(new THREE.ConeGeometry(.075, .34, 16), st, g, [0, -.42, -.25]); D.cobraAt(); },
    khepresh() { const c = lathe(g, [[0, .40], [.12, .40], [.235, .36], [.31, .25], [.315, .15], [.28, .05], [.262, -.02]], two(color === '#2A2622' ? '#2456B0' : color, { roughness: .35 })); c.scale.z = 1.05; if (color === '#2A2622') for (let r = 0; r < 4; r++) for (let i = 0; i < 22; i++) { const a = (i + r / 2) * .2856, q = [.29, .322, .305, .22][r], y = [.07, .16, .255, .36][r]; ball(g, .012, GOLD(), [Math.sin(a) * q, y, Math.cos(a) * q * 1.05]); } cyl(g, .268, .268, .04, GOLD(), [0, -.005, 0], null, 50); D.cobraAt(.07, .27); },
    hedjet() { const w = color === '#2A2622' ? '#FBF6EA' : color; lathe(g, [[0, .60], [.05, .595], [.075, .54], [.066, .47], [.11, .33], [.19, .18], [.25, .04], [.262, -.02]], two(w, { roughness: .5 })); D.cobraAt(); },
    pschent() { const st = color !== '#2A2622'; lathe(g, [[0, .60], [.05, .595], [.07, .54], [.06, .47], [.10, .33], [.17, .18], [.22, .04]], two(st ? color : '#FBF6EA', { roughness: .5 })); const r = two(st ? color : '#C8322E', { roughness: .5 }); lathe(g, [[.262, -.03], [.268, .06], [.29, .20], [.28, .20], [.255, .06]], r); box(g, .19, .42, .035, r, [0, .32, -.265], [-.14, 0, 0], .015); if (!st) tube(g, [[0, .18, .16], [0, .30, .26], [0, .40, .30], [0, .42, .24], [0, .37, .24]], .012, GOLD()); D.cobraAt(.04, .27); },
    vulture() { cyl(g, .268, .272, .09, GOLD(), [0, .02, 0], null, 50); ball(g, .262, GOLD(), [0, .03, -.02], [1, .62, 1]); for (const s of [-1, 1]) for (let i = 0; i < 5; i++) box(g, .035, .26 - i * .025, .05, i % 2 ? '#2F6FB5' : GOLD(), [s * .285, -.10 + i * .012, .11 - i * .055], [0, 0, s * .06], .012); cyl(g, .13, .12, .1, GOLD(), [0, .22, -.02]); for (const s of [-1, 1]) ball(g, .1, mat('#E8B43C', { roughness: .4 }), [s * .075, .42, -.03], [.72, 1.9, .16]); ball(g, .085, '#C8322E', [0, .33, .01], [1, 1, .3]); D.cobraAt(.05, .26); },
    horned() { D.helmet(); for (const s of [-1, 1]) tube(g, [[s * .15, .2, .02], [s * .30, .28, .03], [s * .35, .44, .04]], .028, '#F3EBDC'); ball(g, .055, GOLD(), [0, .38, 0]); },
    hittite() { lathe(g, [[0, .46], [.05, .45], [.11, .36], [.18, .22], [.245, .06], [.266, -.03]], two(color)); for (const y of [0, .10, .20]) mesh(new THREE.TorusGeometry(.262 - y * .42, .014, 8, 40), GOLD(), g, [0, y, 0], [Math.PI / 2, 0, 0]); for (const s of [-1, 1]) tube(g, [[s * .24, .02, .1], [s * .33, .08, .16], [s * .30, .17, .2]], .02, GOLD()); },
  };
  (D[style] || D.cap)(); if (plume && style !== 'helmet') { const q = tube(g, [[.18, .06, .14], [.24, .28, .06], [.2, .45, -.08]], .035, plume); q.scale.z = 1; }
  g.scale.set(k, 1, k); g.position.set(0, HY[face], -.01); g.rotation.x = -.08; return g;
}

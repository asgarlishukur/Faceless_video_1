// Acting: scenes.json poses and expressions -> puppet poses. Hands are [x, y, z] in metres, x: + = the person's left, z: forward.
import { clamp, lerp, smooth } from './kit.js';
import { walk } from './people.js';

const RL = [.27, .60, .08], RR = [-.27, .60, .08], s = Math.sin;
/** name -> (t since the pose began, absolute t) => pose */
export const POSES = {
  stand: () => ({ L: RL, R: RR }),
  wave: (u, t) => ({ R: [-.44 + s(t * 11) * .07, 1.46, .18], L: [.1, .86, .26], tilt: s(t * 5) * .02, hz: -.07 }),
  cheer: (u, t) => ({ R: [-.36, 1.5 + s(t * 11) * .05, .05], L: [.36, 1.5 - s(t * 11) * .05, .05], bob: Math.abs(s(t * 8)) * .045 }),
  point: () => ({ R: [-.13, 1.04, .56], L: [.27, .66, .1], lean: .05 }),
  talk_a: (u, t) => ({ R: [-.27 + s(t * 3.1) * .05, .98 + s(t * 4.3) * .06, .38], L: [.25, .68, .14] }),
  talk_b: (u, t) => ({ R: [-.30, .95 + s(t * 3.7) * .06, .34], L: [.30, .95 + s(t * 3.7 + 1.2) * .06, .34] }),
  talk_c: (u, t) => ({ L: [.33, 1.22 + s(t * 4) * .06, .28], R: [-.24, .72, .18], hz: .04 }),
  v_sign: () => ({ R: [-.32, 1.34, .26], L: [.2, .8, .2] }),
  guard: (u, t) => ({ R: [-.13, 1.18 + s(t * 7) * .02, .32], L: [.15, 1.24 + s(t * 7 + 1) * .02, .36], lean: .1, bob: Math.abs(s(t * 6)) * .03 - .03, FL: [.13, .05, .16], FR: [-.13, .05, -.14] }),
  punch: (u, t) => { const k = smooth(0, .12, u % .9) * (1 - smooth(.25, .5, u % .9)); return { R: [lerp(-.13, -.02, k), 1.2, lerp(.32, .56, k)], L: [.15, 1.22, .3], twist: k * .5, lean: .1 + k * .1, FL: [.13, .05, .18], FR: [-.13, .05, -.16] }; },
  kick: (u) => { const k = smooth(0, .18, u) * (1 - smooth(.4, .8, u)); return { FR: [-.09, .05 + k * .42, k * .5], R: [-.4, .9, -.1], L: [.4, .95, .2], lean: -k * .15 }; },
  handshake: (u, t) => ({ R: [.03, .92 + s(t * 13) * .03 * smooth(.2, .4, u), .54], L: [.27, .66, .08] }),
  walk: (u, t) => walk(t * 2.3),
  work: (u, t) => ({ R: [-.08, .94 + s(t * 10) * .06, .46], L: [.20, .86 - s(t * 10) * .03, .40], lean: .13, look: [0, -.25] }),
  dig: (u, t) => { const p = (t / .95) % 1, k = p < .4 ? smooth(0, .4, p) : 1 - smooth(.55, .95, p); return { R: [-.24, lerp(.60, 1.0, k), lerp(.42, .36, k)], L: [.14, lerp(.86, 1.16, k), lerp(.32, .26, k)], lean: lerp(.34, .02, k), hx: lerp(-.16, 0, k), twist: k * -.3, tool: true }; },
  think: (u, t) => ({ R: [-.03, 1.19, .28], L: [-.02, .84, .26], hz: .08, look: [.4, .6], hx: s(t * 1.5) * .03 }),
  hold: () => ({ R: [-.13, .92, .36], L: [.13, .92, .36] }), read: () => ({ R: [-.14, .84, .40], L: [.14, .84, .40], hx: .22, look: [0, -.7] }),
  salute: () => ({ R: [-.19, 1.60, .2], bob: .01 }), shrug: (u, t) => ({ R: [-.42, 1.02, .2], L: [.42, 1.02, .2], hz: .12, brow: [.6, .3], bob: s(t * 3) * .01 }),
  /** On the back on the floor, kicking (Inoki). */
  floor_kick: (u, t) => { const k = Math.max(0, s(t * 7)); return { bob: -.56, lean: -.95, hx: .55, FL: [.13, .10 + k * .30, .42 + k * .24], FR: [-.15, .16, .34], L: [.30, .66, -.34], R: [-.30, .66, -.34] }; },
  crossed: () => ({ L: [-.1, .93, .22], R: [.1, .89, .25] }), hands_hips: () => ({ L: [.20, .70, .06], R: [-.20, .70, .06], wide: true }),
  bow: (u) => { const k = smooth(0, .35, u) * (1 - smooth(1.2, 1.7, u)); return { R: [.02, .84, .26], L: [.27, .62, -.12], lean: k * .75, hx: k * .3 }; },
  laugh: (u, t) => ({ R: [-.08, .78, .24], L: [.12, .84, .24], lean: -.12 + s(t * 13) * .03, bob: Math.abs(s(t * 13)) * .025, hx: -.12, happy: true, openMin: .5 + s(t * 13) * .2 }),
  cry: (u, t) => ({ R: [-.09, 1.28, .3], L: [.09, 1.28, .3], lean: .12, hx: .2, bob: s(t * 11) * .012 }), scared: (u, t) => ({ R: [-.2, 1.28 + s(t * 30) * .01, .28], L: [.2, 1.28 - s(t * 30) * .01, .28], lean: -.12, bob: -.04 }),
  sit: () => ({ bob: -.25, FL: [.12, .05, .36], FR: [-.12, .05, .36], R: [-.14, .72, .28], L: [.14, .72, .28], seat: true }), lie: (u, t) => ({ L: [.12, .82, .22], R: [-.12, .82, .22], lie: true, bob: s(t * 1.6) * .006 }),
  ride: (u, t) => ({ R: [-.1, .84, .38], L: [.1, .84, .38], FL: [.32, .22, .1], FR: [-.32, .22, .1], bob: Math.abs(s(t * 9)) * .03, ride: true }), pray: () => ({ R: [-.02, 1.05, .34], L: [.02, 1.05, .34], hx: .24, lidMin: .9 }),
};
export const FACES = {
  neutral: { smile: .25, brow: [.05, 0] }, happy: { smile: 1, brow: [.5, 0] }, sad: { smile: -.85, brow: [.15, .95], lidMin: .22 }, surprised: { smile: 0, brow: [1, .15], openMin: .42 }, determined: { smile: .15, brow: [-.35, -.85], lidMin: .14 }, tongue: { smile: 1, brow: [.7, -.3], openMin: .5 },
  angry: { smile: -.75, brow: [-.55, -1], lidMin: .1 }, laugh: { smile: 1, happy: true, openMin: .5, brow: [.6, 0] }, tired: { smile: -.4, brow: [.2, .6], lidMin: .5, tired: 1 }, scared: { smile: -.6, brow: [.9, 1], openMin: .25 }, proud: { smile: .7, brow: [.25, -.4], lidMin: .3 }, sly: { smile: .6, brow: [-.1, -.6], lidMin: .35, hz: .06 }, asleep: { smile: .1, brow: [0, 0], lidMin: 1 },
};
const mixP = (a, b, k) => { const o = { ...b }; for (const n of ['L', 'R', 'FL', 'FR', 'look', 'brow']) { const d = { L: RL, R: RR, FL: [.09, .05, 0], FR: [-.09, .05, 0], look: [0, 0], brow: null }[n], x = a[n] || d, y = b[n] || d; if (x && y) o[n] = x.map((v, i) => lerp(v, y[i], k)); } for (const n of ['lean', 'tilt', 'twist', 'bob', 'hx', 'hy', 'hz', 'smile', 'openMin', 'lidMin', 'tired']) o[n] = lerp(a[n] || 0, b[n] || 0, k); return o; };
const ease = (k) => { const c = 1.2; return 1 + (c + 1) * (k - 1) ** 3 + c * (k - 1) ** 2; };
/** Blend from the previous pose/face into the current one (0.26 s, with a small overshoot). seq = [{ t0, name }]. */
export function blend(table, seq, t) { const i = Math.max(0, seq.findLastIndex((q) => t >= q.t0)), c = seq[i], get = (q) => { const f = table[q.name] || Object.values(table)[0]; return typeof f === 'function' ? f(Math.max(0, t - q.t0), t) : f; }; const cur = get(c); if (!i) return mixP(cur, cur, 1); const k = clamp((t - c.t0) / .26); return mixP(get(seq[i - 1]), cur, k >= 1 ? 1 : ease(k)); }

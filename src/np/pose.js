// How a person stands, runs, aims, reaches: turns recorded steps into a body with a weapon in its hands.
import { qmul, qrot, qaxis, qlerp, qpair, norm, cross, add, sub, handFrame } from './people.js';
const I = [1, 0, 0, 0], Y = a => qaxis([0, 0, 0, 0], 0, 1, 0, a), X = a => qaxis([0, 0, 0, 0], 1, 0, 0, a), Z = a => qaxis([0, 0, 0, 0], 0, 0, 1, a), mul = (a, b) => qmul([0, 0, 0, 0], a, b), rot = (q, v) => qrot([0, 0, 0], q, v), mix = (a, b, t) => qlerp([0, 0, 0, 0], a, b, t);
export { I, X, Y, Z, mul, rot, mix };
// the weapon lies along +x with its sights up; dir is where it should point
export const gunTurn = (dir, up = [0, 1, 0]) => qpair([1, 0, 0], [0, 1, 0], dir, up);
// where the palms go on the rifle, and how the hands lie there (in the rifle's own frame: forward x, up y, right z)
export const GRIP = { R: { at: [-.352, -.036, .006], d: [.80, -.42, -.36], n: [.12, .30, -.93] }, L: { at: [.03, -.016, .046], d: [.55, .22, .80], n: [.10, .95, -.30] } };

export function frames(head) { const w = head.who.rifle, a = head.arms, at = Object.fromEntries(a.bones.map((k, i) => [k, i])); void w; return { R: handFrame(a.rest, at, 'R'), L: handFrame(a.rest, at, 'L') }; }

// put a hand on a spot of the weapon
export function hold(rig, s, H, gq, gp, g, pole, chest) {
  const A = rig.at, a = A[`${s} UpperArm`], b = A[`${s} Forearm`], c = A[`${s} Hand`], q = mul(gq, qpair(H[s].d, H[s].n, g.d, g.n)), spot = add(gp, rot(gq, g.at)), goal = sub(spot, rot(q, H[s].palm)); rig.reach(a, b, c, goal, pole, chest); rig.q[c] = q; return goal;
}

const tmp = Array.from({ length: 22 }, () => [1, 0, 0, 0]), tmp2 = Array.from({ length: 22 }, () => [1, 0, 0, 0]), hip = [0, 0, 0], hip2 = [0, 0, 0];
const UP = ['Spine', 'Spine1', 'Spine2', 'Neck', 'Head', 'L Clavicle', 'R Clavicle'], LOW = ['Pelvis', 'L Thigh', 'L Calf', 'L Foot', 'L Toe0', 'R Thigh', 'R Calf', 'R Foot', 'R Toe0'];

// s: a, b (movements) with times ta, tb and mix w; swing: legs' turn; aim: up-down angle; ready 0..1 at the shoulder; kick; crouch; arm: 'rifle' | 'blade' | 'pistol'; cut: 0..1 swing of the blade; stagger: [x, z]
export function pose(rig, clips, H, s, out) {
  const A = rig.at, n = clips.nb; clips.read(s.a, s.ta, tmp, hip); if (s.w > 0) { clips.read(s.b, s.tb, tmp2, hip2); for (let i = 0; i < n; i++) qlerp(tmp[i], tmp[i], tmp2[i], s.w); for (let i = 0; i < 3; i++) hip[i] += (hip2[i] - hip[i]) * s.w; }
  const legs = Y(s.swing || 0), r = s.ready; for (let i = 0; i < n; i++) for (let e = 0; e < 4; e++) rig.q[i][e] = tmp[i][e];
  if (s.swing) { for (const k of LOW) rig.q[A[k]] = mul(legs, rig.q[A[k]]); const h = rot(legs, hip); hip[0] = h[0]; hip[2] = h[2]; }
  const blade = s.arm === 'blade', side = blade ? 0 : -.62 * r, lean = .16 + (s.lean || 0) - (s.kick || 0) * .10, st = s.stagger || [0, 0], bend = k => mul(Y(side * k), mul(X(lean * k + s.aim * .35 * k * r + st[1] * k), Z(-st[0] * k)));
  const amt = [.35, .65, 1, .55, .1, 1, 1]; UP.forEach((k, i) => { const t = bend(amt[i]); rig.q[A[k]] = blade ? mul(t, mix(rig.q[A[k]], I, .35)) : mix(mul(t, mix(rig.q[A[k]], I, .5)), t, .55 + .35 * r); });
  rig.q[A.Head] = mix(rig.q[A.Head], mul(Y(blade ? 0 : -.12 * r), mul(X(.05 + s.aim * .9), Z(blade ? 0 : -.16 * r))), .8);
  rig.root[0] = hip[0]; rig.root[1] = hip[1] - (s.duck || 0); rig.root[2] = hip[2]; rig.place(0);
  const chest = rig.q[A.Spine2];
  if (blade) {
    // the free arm keeps swinging; the other carries the blade and cuts from above
    const c = s.cut || 0, sh = rig.p[A['R UpperArm']], up = c < .35 ? c / .35 : 1 - (c - .35) / .3, k = Math.max(0, c < .35 ? up : c < .65 ? 1 : 1 - (c - .65) / .35), fall = c < .35 ? 0 : Math.min(1, (c - .35) / .2);
    const rest = add(sh, rot(chest, [-.10, -.30 + .05 * Math.sin(s.ta * 9), .30])), high = add(sh, rot(chest, [-.06, .34, .10])), low = add(sh, rot(chest, [.22, -.28, .52])), g = c > 0 ? add(high.map((v, i) => v + (low[i] - v) * fall), sub(rest, high), 1 - k) : rest, dir = norm(c > 0 ? add([0, 1.0 - 1.7 * fall, -.35 + 1.4 * fall], [.1, .75, .45], (1 - k) * 2) : [-.12, .82, .55]);
    const q = qpair(H.R.d, H.R.n, norm(cross(dir, norm(cross(dir, [1, 0, .2])))).map(v => v), norm([.9, -.1, .1])), P = add(g, rot(q, H.R.palm), 1); rig.reach(A['R UpperArm'], A['R Forearm'], A['R Hand'], g, [-.8, -.6, -.3], chest); rig.q[A['R Hand']] = q; out.q = gunTurn(dir, norm(cross([-1, 0, 0], dir))); out.p = P; return;
  }
  // rifle: from low across the body up to the shoulder
  const sh = rig.p[A['R UpperArm']], aim = norm([.42 * (1 - r), -Math.sin(s.aim) * r - .62 * (1 - r) + .03, 1]), up = norm(add([.32 * (1 - r), 1, 0], aim, -aim[1])), gq = gunTurn(aim, up), butt = add(sh, rot(chest, [.045 - .03 * (1 - r), .012 - .19 * (1 - r), .07 - .02 * (1 - r)])), gp = add(sub(butt, rot(gq, [-.62, -.05, 0])), aim, -.05 * (s.kick || 0));
  hold(rig, 'R', H, gq, gp, GRIP.R, [-.75, -.75, -.35], chest); hold(rig, 'L', H, gq, gp, GRIP.L, [.45, -1, .1], chest); out.q = gq; out.p = gp;
}

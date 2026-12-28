// The rifle in the player's own hands: sway, kick, bolt, reload, blow, throw. All of it is worked out, nothing recorded.
import * as THREE from 'three';
import { hold, gunTurn, GRIP, X, Y, Z, mul, rot, mix, I } from './pose.js';
import { qpair, norm, add, sub, cross, qrot } from './people.js';
const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v)), ease = t => t * t * (3 - 2 * t), span = (t, a, b) => ease(clamp((t - a) / (b - a)));
const HIP = { p: [.135, -.150, -.235], yaw: .028, pitch: .02, roll: -.02 }, AIM = { p: [0, -.0775, -.35], yaw: 0, pitch: 0, roll: 0 };

const HEADUP = 1;

export function createGun(P, H, light) {
  const look = [1, 1, -1, 0], grp = new THREE.Group(), m = {}; for (const k of ['gun', 'bolta', 'boltb', 'trig', 'round', 'grenade']) { m[k] = P.thing(k, light, look); m[k].matrixAutoUpdate = false; grp.add(m[k]); } m.round.visible = m.grenade.visible = false;
  const hands = P.hands(light), rig = hands.rig, A = rig.at; grp.add(hands.mesh);
  // every finger bends about its own hinge
  const hinge = {}, J = n => rig.rest[A[n]]; for (const s of 'LR') { const sp = norm(sub(J(`${s} Finger4`), J(`${s} Finger1`))); for (let i = 0; i < 5; i++) for (const j of ['', '1', '2']) { const k = `${s} Finger${i}${j}`, a = J(k), b = j === '2' ? add(a, sub(a, J(`${s} Finger${i}1`))) : J(`${s} Finger${i}${j ? 2 : 1}`), f = norm(sub(b, a)); hinge[k] = norm(cross(f, i ? H[s].n : norm(add(H[s].n.map(v => v * .5), sp, .9)))); } }
  const curl = (s, c) => { for (let i = 0; i < 5; i++) { let q = rig.q[A[`${s} Hand`]]; for (let j = 0; j < 3; j++) { const k = `${s} Finger${i}${j || ''}`, h = hinge[k], a = c[i][j] * Math.PI / 180; q = mul(q, [Math.cos(a / 2), h[0] * Math.sin(a / 2), h[1] * Math.sin(a / 2), h[2] * Math.sin(a / 2)]); rig.q[A[k]] = q; } } };
  const CR = [[20, 24, 22], [20, 40, 26], [50, 60, 40], [56, 62, 40], [58, 60, 40]], CRf = [[20, 24, 22], [28, 52, 30], [50, 60, 40], [56, 62, 40], [58, 60, 40]], CL = [[6, 14, 14], [30, 40, 26], [34, 42, 28], [36, 42, 28], [38, 42, 28]], OPEN = [[4, 8, 8], [10, 16, 12], [12, 18, 14], [16, 20, 16], [20, 24, 18]], PINCH = [[24, 30, 22], [46, 44, 24], [48, 46, 26], [56, 56, 36], [60, 60, 40]], FIST = [[26, 34, 30], [66, 78, 46], [70, 80, 46], [72, 80, 46], [72, 78, 46]];
  const mixC = (a, b, t) => a.map((r, i) => r.map((v, j) => v + (b[i][j] - v) * t));
  const S = { ads: 0, sway: [0, 0], vel: [0, 0], bobT: 0, bob: 0, kick: 0, kv: 0, up: 0, uv: 0, side: 0, sprint: 0, bolt: 1, reload: -1, melee: -1, toss: -1, draw: 0, crouch: 0 }, M4 = new THREE.Matrix4(), Mq = new THREE.Quaternion(), V = new THREE.Vector3(), ONE = new THREE.Vector3(1, 1, 1), CM = new THREE.Matrix4();
  const put = (o, p, q) => { M4.compose(V.set(p[0], p[1], p[2]), Mq.set(q[1], q[2], q[3], q[0]), ONE); o.matrix.multiplyMatrices(CM, M4); o.matrixWorld.copy(o.matrix); };
  const muzzle = new THREE.Vector3(), eject = new THREE.Vector3(); let gq = I, gp = [0, 0, 0];
  return {
    group: grp, state: S, muzzle, eject, parts: m, hands,
    get busy() { return S.reload >= 0 || S.melee >= 0 || S.toss >= 0; },
    fire(soft) { S.kv += soft ? 5.2 : 7; S.uv += soft ? 2.6 : 4.2; S.side += (Math.random() - .5) * (soft ? .5 : 1); S.bolt = 0; },
    // d: seconds since the last picture; move 0..1.3; turn: how the view moved
    update(dt, cam, o) {
      const k = 1 - Math.exp(-dt * 14); S.ads += ((o.aim && !this.busy && !o.sprint ? 1 : 0) - S.ads) * (1 - Math.exp(-dt * (o.aimSpeed || 13))); S.sprint += ((o.sprint && !this.busy ? 1 : 0) - S.sprint) * (1 - Math.exp(-dt * 9)); S.draw = Math.min(1, S.draw + dt * 2.2);
      for (let i = 0; i < 2; i++) S.sway[i] += (clamp(-o.turn[i] * 1.1, -.07, .07) - S.sway[i]) * k; const h = Math.min(dt, .033); for (let n = 0; n < 2; n++) { const e = h / 2; S.kv += (-S.kick * 420 - S.kv * 26) * e; S.kick += S.kv * e; S.uv += (-S.up * 260 - S.uv * 20) * e; S.up += S.uv * e; } S.side *= Math.exp(-dt * 8);
      S.bob += (Math.min(1.3, o.move) - S.bob) * (1 - Math.exp(-dt * 8)); S.bobT += dt * (o.sprint ? 11.5 : 8.6) * Math.min(1, o.move * 1.2); S.bolt = Math.min(1, S.bolt + dt / .24); const a = ease(S.ads), t = o.time, still = 1 - a * .86, b = S.bob * still, wx = Math.sin(S.bobT) * .011 * b, wy = -Math.abs(Math.cos(S.bobT)) * .010 * b, br = Math.sin(t * 1.5) * .0022 * (1 - a * .7);
      // reload: 0 tilt, .12-.3 bolt back, rounds go in, bolt home
      const R = S.reload >= 0 ? S.reload : -1, tilt = R >= 0 ? span(R, 0, .14) * (1 - span(R, .86, 1)) : 0, back = R >= 0 ? span(R, .12, .22) * (1 - span(R, .80, .88)) : 0, me = S.melee >= 0 ? S.melee : -1, jab = me >= 0 ? (me < .28 ? -span(me, 0, .28) * .35 : me < .45 ? -.35 + span(me, .28, .45) * 1.35 : 1 - span(me, .5, 1)) : 0, mk = me >= 0 ? span(me, 0, .2) * (1 - span(me, .7, 1)) : 0, tk = S.toss >= 0 ? span(S.toss, 0, .18) * (1 - span(S.toss, .78, 1)) : 0, sp = ease(S.sprint), dr = 1 - ease(S.draw);
      const p = [0, 1, 2].map(i => HIP.p[i] + (AIM.p[i] - HIP.p[i]) * a); p[0] += wx + S.sway[0] * .16 * still + tilt * -.03 + mk * .02 + sp * -.03; p[1] += wy + br + S.sway[1] * .14 * still - S.up * .006 + tilt * .030 - dr * .28 - tk * .20 - sp * .055 + mk * .05; p[2] += S.kick * .020 - jab * .26 + sp * .03 + tilt * .03; p[1] -= (o.crouch ? .006 : 0) * still;
      const yaw = (HIP.yaw * (1 - a)) + S.sway[0] * .7 * still + S.side * .012 + tilt * .30 + sp * .62 + mk * .5 - tk * .3, pitch = HIP.pitch * (1 - a) + S.up * .030 + S.sway[1] * .5 * still + tilt * .28 - sp * .30 - dr * .9 - tk * .5 + mk * .25 + br * 2, roll = HIP.roll * (1 - a) + tilt * -.42 + S.sway[0] * .8 * still + sp * .25 + mk * -.7 + wx * 1.5;
      const turn = mul(mul(Y(yaw), X(pitch)), Z(roll)); gq = mul(turn, gunTurn([0, 0, -1])); const pivot = [-.30, -.01, 0]; gp = add(sub(add(p, rot(gq, [.0, 0, 0])), rot(gq, pivot)), [0, 0, 0]);
      CM.copy(cam.matrixWorld); for (const n of ['gun', 'trig']) put(m[n], gp, gq);
      const cyc = S.bolt < 1 ? Math.sin(Math.min(1, S.bolt * 1.25) * Math.PI) : 0, open = Math.max(cyc, back), dx = -.088 * open; put(m.bolta, add(gp, rot(gq, [dx, 0, 0])), gq); put(m.boltb, add(gp, rot(gq, [dx, 0, 0])), gq);
      // shoulders hang from the camera, a little lower and behind
      const root = mul(Y(Math.PI), I); rig.p[A['R UpperArm']] = [.20 + a * .07, -.27 - dr * .2 - a * .11, .06 + a * .20]; rig.p[A['L UpperArm']] = [-.17, -.29 - dr * .2, .04];
      hold(rig, 'R', H, gq, gp, GRIP.R, [.55 + a * .25, -1, .25], root); let cl = CL;
      // the left hand leaves the wood to fetch rounds or a grenade
      if (R >= 0 && R < .92) {
        const n = 3, u = clamp((R - .20) / .58), q = u * n % 1, reach = u > 0 && u < 1 ? (q < .55 ? ease(q / .55) : 1 - ease((q - .55) / .45)) : 0, lv = span(R, .08, .2) * (1 - span(R, .80, .92)), dirs = { at: [-.215, .062 + (1 - reach) * .02, -.012], d: [.52, -.62, .58], n: [.55, -.30, -.78] }, far = { at: [-.10, -.16, -.10], d: [.5, .4, .5], n: [.2, .8, -.5] };
        const f = reach, w = (x, y) => x.map((v, i) => v + (y[i] - v) * f), g1 = { at: w(far.at, dirs.at), d: norm(w(far.d, dirs.d)), n: norm(w(far.n, dirs.n)) }, gg = { at: GRIP.L.at.map((v, i) => v + (g1.at[i] - v) * lv), d: norm(GRIP.L.d.map((v, i) => v + (g1.d[i] - v) * lv)), n: norm(GRIP.L.n.map((v, i) => v + (g1.n[i] - v) * lv)) };
        hold(rig, 'L', H, gq, gp, gg, [-.5, -1, .2], root); cl = mixC(CL, PINCH, lv); m.round.visible = lv > .6 && q < .62 && u > 0 && u < 1; if (m.round.visible) put(m.round, add(gp, rot(gq, [.0 + (gg.at[0] + .215), gg.at[1] + .062 - .014, gg.at[2] + .014])), gq);
      } else if (S.toss >= 0) {
        m.round.visible = false; const s = S.toss, up = span(s, .05, .38), go = span(s, .42, .60), P0 = [-.24, -.36, -.34], P1 = [-.215, -.015, -.43], P2 = [-.05, -.03, -.70], c = P0.map((v, i) => v + (P1[i] - v) * up + (P2[i] - P1[i]) * go), dn = 1 - span(s, .68, 1), cock = span(s, .30, .44) * (1 - go), d = norm([.30 - go * .1, .55 - go * .8, -.75]), ax = norm(add(add([-.22 + go * .2, 1 - go * .9, .10 + cock * .55 - go * 1.0], [0, 0, 0]), d.map(v => -v * 0))), side = norm(sub(ax, d.map(v => v * (ax[0] * d[0] + ax[1] * d[1] + ax[2] * d[2])))), n = cross(side, d).map(v => v * HEADUP), q = qpair(H.L.d, H.L.n, d, n), g = sub(add(c, [0, -(1 - dn) * .4, 0]), rot(q, H.L.palm)); rig.reach(A['L UpperArm'], A['L Forearm'], A['L Hand'], g, [-1, -.7, .1], root); rig.q[A['L Hand']] = q; cl = mixC(FIST, OPEN, go); m.grenade.visible = s < .52; if (m.grenade.visible) put(m.grenade, add(c, rot(q, [0, 0, 0])), mul(q, qpair([0, 1, 0], [1, 0, 0], norm(cross(H.L.d, H.L.n)), H.L.d)));
      } else { m.round.visible = m.grenade.visible = false; hold(rig, 'L', H, gq, gp, GRIP.L, [-.55, -1, .15], root); }
      curl('R', mixC(CR, CRf, o.trigger ? 1 : 0)); curl('L', cl); rig.place(0); const q = Mq.setFromRotationMatrix(CM), e = CM.elements; rig.fill([q.w, q.x, q.y, q.z], [e[12], e[13], e[14]]); const f = c => rot(gq, c); muzzle.set(...add(gp, f([.60, .035, 0]))).applyMatrix4(CM); eject.set(...add(gp, f([-.20, .06, .02]))).applyMatrix4(CM); return p;
    },
  };
}

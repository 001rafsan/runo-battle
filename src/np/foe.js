// The raiders as one sees them: steps that fit their speed, a rifle at the shoulder, and a body that falls by its own weight.
import * as THREE from 'three';
import { pose, frames } from './pose.js';
import { qfrom, qmul, qrot, qpair, norm, sub, add, lit } from './people.js';
const PI = Math.PI, near = a => { a %= 2 * PI; return a > PI ? a - 2 * PI : a < -PI ? a + 2 * PI : a; }, clamp = (v, a, b) => Math.min(b, Math.max(a, v)), Yq = a => [Math.cos(a / 2), 0, Math.sin(a / 2), 0], ONE = [1, 0, 0, 0];

// ---- falling: joints as balls on sticks (after Jakobsen), then turned back into bones
const J = ['Pelvis', 'Spine2', 'Neck', 'Head', 'L UpperArm', 'L Forearm', 'L Hand', 'R UpperArm', 'R Forearm', 'R Hand', 'L Thigh', 'L Calf', 'L Foot', 'R Thigh', 'R Calf', 'R Foot'], RAD = [.13, .15, .08, .11, .08, .06, .05, .08, .06, .05, .10, .07, .06, .10, .07, .06], HEAVY = [3, 3, 1.5, 1.2, 1.4, .8, .5, 1.4, .8, .5, 1.8, 1.1, .7, 1.8, 1.1, .7];
const STICK = [[0, 1], [1, 2], [2, 3], [1, 3], [1, 4], [1, 7], [4, 7], [2, 4], [2, 7], [0, 4], [0, 7], [4, 5], [5, 6], [7, 8], [8, 9], [0, 10], [0, 13], [10, 13], [1, 10], [1, 13], [10, 11], [11, 12], [13, 14], [14, 15]];
// what may not come closer than this share of its full length
const LEAST = [[10, 12, .45], [13, 15, .45], [4, 6, .38], [7, 9, .38], [0, 3, .82], [3, 10, .70], [3, 13, .70], [11, 1, .55], [14, 1, .55], [11, 14, .5]];
class Fall {
  constructor(rig, field, v, hit, scale) {
    this.rig = rig; this.f = field; this.k = scale; this.at = J.map(n => rig.at[n]); this.p = this.at.map(i => [...rig.p[i]]); this.t = 0; this.still = 0; const L = (a, b) => Math.hypot(...sub(this.p[a], this.p[b])); this.st = STICK.map(([a, b]) => [a, b, L(a, b)]); const R = rig.rest, RL = (a, b) => Math.hypot(...sub(R[this.at[a]], R[this.at[b]])) * scale; this.lo = LEAST.map(([a, b, k]) => [a, b, RL(a, b) * k]);
    this.o = this.p.map((p, i) => { const q = hit.w[i] ?? 0; return p.map((x, k) => x - (v[k] * (k === 1 ? 1 : 1) + hit.v[k] * q + (Math.random() - .5) * .5) / 60); }); this.acc = 0;
  }
  step(dt) {
    if (this.still > .8) return false; this.acc = Math.min(.06, this.acc + dt); const H = 1 / 60; while (this.acc >= H) { this.acc -= H; this.t += H; let mv = 0; const { p, o, f } = this, g = 9.8 * H * H; for (let i = 0; i < p.length; i++) { const a = p[i], b = o[i], x = a[0] - b[0], y = a[1] - b[1], z = a[2] - b[2]; b[0] = a[0]; b[1] = a[1]; b[2] = a[2]; a[0] += x * .985; a[1] += y * .985 - g; a[2] += z * .985; mv = Math.max(mv, Math.abs(x) + Math.abs(y) + Math.abs(z)); }
      // muscles go slack over the first half second: legs hold a little longer
      for (let n = 0; n < 7; n++) { for (const [a, b, l] of this.st) this.pull(a, b, l, 1); for (const [a, b, l] of this.lo) { const d = Math.hypot(p[a][0] - p[b][0], p[a][1] - p[b][1], p[a][2] - p[b][2]); if (d < l) this.pull(a, b, l, .8); } for (let i = 0; i < p.length; i++) { const a = p[i], r = RAD[i] * this.k, h = f.floor(a[0], a[2], a[1] - .1) + r; if (a[1] < h) { a[1] = h; const b = o[i], s = i === 12 || i === 15 ? .55 : .38; b[0] += (a[0] - b[0]) * s; b[2] += (a[2] - b[2]) * s; } if (n === 3) { const q = { x: a[0], z: a[2] }; if (f.push(q, r, a[1] - .3, a[1] + r)) { a[0] = q.x; a[2] = q.z; } } } }
      this.still = mv < .004 && this.t > .6 ? this.still + H : 0; } this.bones(); return true;
  }
  pull(a, b, l, s) { const p = this.p[a], q = this.p[b], x = q[0] - p[0], y = q[1] - p[1], z = q[2] - p[2], d = Math.hypot(x, y, z) || 1e-6, wa = 1 / HEAVY[a], wb = 1 / HEAVY[b], k = (d - l) / d * s / (wa + wb); p[0] += x * k * wa; p[1] += y * k * wa; p[2] += z * k * wa; q[0] -= x * k * wb; q[1] -= y * k * wb; q[2] -= z * k * wb; }
  bones() {
    const r = this.rig, A = r.at, R = r.rest, p = this.p, i = n => A[n], hips = sub(p[10], p[13]), sh = sub(p[4], p[7]), low = qpair(sub(R[i('L Thigh')], R[i('R Thigh')]), sub(R[i('Spine2')], R[0]), hips, sub(p[1], p[0])), top = qpair(sub(R[i('L UpperArm')], R[i('R UpperArm')]), sub(R[i('Neck')], R[i('Spine2')]), sh, sub(p[2], p[1])); const set = (n, q) => { r.q[A[n]] = q; }; const mid = (t) => { const o = [0, 0, 0, 0]; let s = 0; const d = low[0] * top[0] + low[1] * top[1] + low[2] * top[2] + low[3] * top[3] < 0 ? -1 : 1; for (let k = 0; k < 4; k++) { o[k] = low[k] + (top[k] * d - low[k]) * t; s += o[k] * o[k]; } s = 1 / Math.sqrt(s); return o.map(v => v * s); };
    set('Pelvis', low); set('Spine', mid(.35)); set('Spine1', mid(.7)); set('Spine2', top); set('L Clavicle', top); set('R Clavicle', top); const turn = (n, par, a, b, x, y) => { const q = r.q[A[par]], v = norm(qrot([0, 0, 0], q, sub(R[A[b]], R[A[a]]))), w = norm(sub(p[y], p[x])); set(n, qmul([0, 0, 0, 0], qfrom([0, 0, 0, 0], v, w), q)); }; turn('Neck', 'Spine2', 'Neck', 'Head', 2, 3); set('Head', r.q[A.Neck]);
    for (const [s, a, l] of [['L', 4, 10], ['R', 7, 13]]) { turn(`${s} UpperArm`, 'Spine2', `${s} UpperArm`, `${s} Forearm`, a, a + 1); turn(`${s} Forearm`, `${s} UpperArm`, `${s} Forearm`, `${s} Hand`, a + 1, a + 2); set(`${s} Hand`, r.q[A[`${s} Forearm`]]); turn(`${s} Thigh`, 'Pelvis', `${s} Thigh`, `${s} Calf`, l, l + 1); turn(`${s} Calf`, `${s} Thigh`, `${s} Calf`, `${s} Foot`, l + 1, l + 2); set(`${s} Foot`, r.q[A[`${s} Calf`]]); set(`${s} Toe0`, r.q[A[`${s} Foot`]]); }
    const k = this.k; r.root = p[0].map(v => v / k); r.place(0);
  }
}

export function createFoes(P, world, field, scene, lean) {
  const H = frames(P.head), all = new Map(), dead = [], spare = {}, probe = { box: Array.from({ length: 6 }, () => new THREE.Vector3()), fire: new Float32Array(6), neon: new Float32Array(6), sun: 0 }, S = P.clips.c, casters = new Set(), LOOK = { boss: 'chief' };
  const make = kind => { const k = LOOK[kind] || kind, l = spare[k]?.pop(); if (l) return l; const m = P.person(k), g = P.thing(k === 'rusher' ? 'machete' : 'npcgun', m.light, k === 'rusher' ? [1, .8, -1, 1] : [1, 1, -1, 1]); return { k, m, g }; };
  const free = a => { scene.remove(a.m.mesh, a.g); casters.delete(a.m.mesh); casters.delete(a.g); (spare[a.k] ??= []).push({ k: a.k, m: a.m, g: a.g }); };
  const Q = new THREE.Quaternion(), Q2 = new THREE.Quaternion(), V = new THREE.Vector3();
  return {
    all, dead, casters, H,
    // the pictures of every kind are sent to the card before the fight begins
    warm(r, cam) { const l = ['rifle', 'gunner', 'chief', 'rusher'].map(make); for (const a of l) { scene.add(a.m.mesh, a.g); } r.compile(scene, cam); for (const a of l) free(a); },
    enter(f) { const a = make(f.kind); Object.assign(a, { f, kind: f.kind, st: { a: 'idle', b: 'run', ta: Math.random() * 3, tb: Math.random(), w: 0, aim: 0, ready: 0, arm: f.kind === 'rusher' ? 'blade' : 'rifle', kick: 0, lean: 0, swing: 0, duck: 0, stagger: [0, 0] }, out: {}, sp: 0, low: 0, cry: Math.random(), px: f.x, pz: f.z }); scene.add(a.m.mesh, a.g); casters.add(a.m.mesh); casters.add(a.g); all.set(f.id, a); a.fade = 0; },
    update(dt, eye) {
      for (const a of all.values()) {
        const f = a.f, s = a.st, k = f.size, d = Math.hypot(f.x - eye.x, f.z - eye.z), mvx = (f.x - a.px) / Math.max(dt, 1e-3), mvz = (f.z - a.pz) / Math.max(dt, 1e-3); a.px = f.x; a.pz = f.z; const v = Math.min(7, Math.hypot(mvx, mvz)); a.sp += (v - a.sp) * Math.min(1, dt * 9); const sp = a.sp / k; let sw = 0, back = 1; if (sp > .35) { sw = near(Math.atan2(mvx, mvz) - f.yaw); if (Math.abs(sw) > 1.95) { back = -1; sw = near(sw + PI); } } s.swing += (clamp(sw, -1.35, 1.35) - s.swing) * Math.min(1, dt * 8);
        // standing, walking, running, sprinting: two neighbours mixed
        const G = [['idle', 0], ['walk', 1.5], ['run', 3.0], ['sprint', 5.9]]; let i = 0; while (i < 2 && sp > G[i + 1][1]) i++; let w = clamp((sp - G[i][1]) / (G[i + 1][1] - G[i][1]), 0, 1); s.a = G[i][0]; s.b = G[i + 1][0]; s.w = w * w * (3 - 2 * w);
        // both walk in step: one phase, turned by the ground covered
        const A = S[s.a], B = S[s.b], cad = i ? (A.speed / (A.n * A.dt)) : 0, stride = i ? A.speed * A.n * A.dt * (1 - s.w) + B.speed * B.n * B.dt * s.w : B.speed * B.n * B.dt; void cad; a.ph = ((a.ph || 0) + dt * back * sp / stride + 1) % 1; a.it = (a.it || Math.random() * 9) + dt; s.ta = i ? a.ph * A.n * A.dt : a.it; s.tb = a.ph * B.n * B.dt; if (f.duck > .03 && sp < .9) { s.b = 'crouch'; s.tb = a.it; s.w = f.duck; }
        s.ready = f.ready; s.aim = -f.aim * (f.kind === 'rusher' ? .3 : 1); s.cut = f.cut > 0 ? Math.min(1, f.cut) : 0; if (f.kick) { s.kick = 1; f.kick = 0; } s.kick *= Math.exp(-dt * 16); s.lean = (f.over ? .35 : 0) + (f.kind === 'rusher' && sp > 3 ? .12 : 0); const c = Math.cos(f.yaw), n = Math.sin(f.yaw), px = f.push[0] * f.stag, pz = f.push[1] * f.stag; s.stagger[0] += ((px * c - pz * n) * 1.0 - s.stagger[0]) * Math.min(1, dt * 14); s.stagger[1] += ((px * n + pz * c) * 1.0 - s.stagger[1]) * Math.min(1, dt * 14);
        pose(a.m.rig, P.clips, H, s, a.out); const y = Yq(f.yaw), pos = [f.x, f.y, f.z]; a.m.rig.fill(y, pos, k); Q.set(0, y[2], 0, y[0]); const o = a.out; a.g.quaternion.copy(Q).multiply(Q2.set(o.q[1], o.q[2], o.q[3], o.q[0])); a.g.position.copy(V.set(...o.p).multiplyScalar(k).applyQuaternion(Q)).add(V.set(...pos)); a.g.scale.setScalar(k);
        world.probes(f.x, f.z, probe); lit(a.m.light, probe); a.m.light.uL.value.y = 1; a.m.lod(d < (lean ? 5 : 13) ? 0 : 1);
        // where the parts are, for bullets
        const r = a.m.rig, T = (j, up = 0) => { const q = r.p[r.at[j]], x = q[0], z = q[2]; return [f.x + (x * c + z * n) * k, f.y + (q[1] + up) * k, f.z + (-x * n + z * c) * k]; }, hd = T('Head', .085); f.j = { head: hd, chest: T('Spine2', .06), hip: T('Pelvis'), limbs: [[T('L Thigh'), T('L Calf')], [T('L Calf'), T('L Foot')], [T('R Thigh'), T('R Calf')], [T('R Calf'), T('R Foot')], [T('L UpperArm'), T('L Forearm')], [T('L Forearm'), T('L Hand')], [T('R UpperArm'), T('R Forearm')], [T('R Forearm'), T('R Hand')]] }; if (s.arm === 'rifle') { V.set(.62, .03, 0).applyQuaternion(a.g.quaternion).multiplyScalar(k).add(a.g.position); f.j.muzzle = [V.x, V.y, V.z]; }
      }
      for (let i = dead.length - 1; i >= 0; i--) { const a = dead[i]; a.t += dt; if (a.fall.step(dt)) a.m.rig.fill(ONE, [0, 0, 0], a.fall.k); const p = a.fall.p[0]; if (a.t < 6 || a.t % 1 < dt) { world.probes(p[0], p[2], probe); lit(a.m.light, probe); } a.m.lod(Math.hypot(p[0] - eye.x, p[2] - eye.z) < (lean ? 4 : 9) ? 0 : 1); const g = a.gv; if (!g.still) { g.v[1] -= 9.8 * dt; a.g.position.x += g.v[0] * dt; a.g.position.y += g.v[1] * dt; a.g.position.z += g.v[2] * dt; Q.set(g.w[0] * dt, g.w[1] * dt, g.w[2] * dt, 1).normalize(); a.g.quaternion.premultiply(Q); const h = field.floor(a.g.position.x, a.g.position.z, a.g.position.y) + .035; if (a.g.position.y < h) { a.g.position.y = h; if (g.v[1] < -1.5) g.hit?.(a.g.position); g.v = [g.v[0] * .4, -g.v[1] * .22, g.v[2] * .4]; g.w = g.w.map(v => v * .3); V.set(1, 0, 0).applyQuaternion(a.g.quaternion); const flat = Math.atan2(-V.z, V.x); Q2.setFromEuler(new THREE.Euler(PI / 2 * g.side, flat, 0, 'YXZ')); a.g.quaternion.slerp(Q2, .55); if (Math.abs(g.v[1]) < .3) { g.still = true; a.g.quaternion.copy(Q2); } } }
        // after a while the ground takes them, out of sight if possible
        if (a.t > a.stay) { const q = (a.t - a.stay) * .22; a.m.rig.fill(ONE, [0, -q, 0], a.fall.k); a.g.position.y -= dt * .22; if (q > .55) { dead.splice(i, 1); free(a); } } }
    },
    // e: the event of a kill; the body keeps its speed and takes the push where it was hit
    kill(e, hit) {
      const a = all.get(e.id); if (!a) return; all.delete(e.id); const f = a.f, r = a.m.rig, k = f.size, y = Yq(f.yaw), pos = [f.x, f.y, f.z]; for (let i = 0; i < r.n; i++) { r.q[i] = qmul([0, 0, 0, 0], y, r.q[i]); r.p[i] = add(qrot([0, 0, 0], y, r.p[i]).map(v => v * k), pos); }
      const w = {}, F = e.force || 3, at = hit || r.p[r.at.Spine2]; J.forEach((n, i) => { const d = Math.hypot(...sub(r.p[r.at[n]], at)); w[i] = e.by === 'blast' ? .8 + Math.random() * .4 : Math.max(.12, 1 - d * 1.5); }); const dir = norm([...e.d]), v = [Math.sin(f.yaw + a.st.swing) * a.sp, 0, Math.cos(f.yaw + a.st.swing) * a.sp]; a.fall = new Fall(r, field, v, { v: [dir[0] * F, dir[1] * F * .5 + (e.by === 'blast' ? F * .55 : .4), dir[2] * F], w }, k);
      a.t = 0; a.stay = lean ? 5 : 14; a.gv = { v: [v[0] * .6 + dir[0] * F * .35, 1.2 + Math.random(), v[2] * .6 + dir[2] * F * .35], w: [(Math.random() - .5) * 5, (Math.random() - .5) * 6, (Math.random() - .5) * 5], side: Math.random() < .5 ? 1 : -1, hit: this.onDrop }; dead.push(a); if (dead.length > (lean ? 4 : 10)) { const o = dead.find(q => q.t < q.stay); if (o) o.stay = o.t; }
    },
    clear() { for (const a of all.values()) free(a); all.clear(); for (const a of dead) free(a); dead.length = 0; },
  };
}

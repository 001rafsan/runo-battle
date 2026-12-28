// The square as numbers: what stops a body, a bullet or a look, and the way from here to there. No drawing here.
export const LIMIT = { x: 18.55, z0: -19.1, z1: 19.2 }, CELL = .5;
const GX = -36, GZ = -38, NX = 138, NZ = 116;

export class Field {
  constructor(head, ground) {
    this.ground = ground; this.boxes = head.out.boxes.map(([x, y, w, d, h, r, z, mat]) => { const g = mat === 'wall' ? 0 : ground(x, -y); return { x, z: -y, a: w / 2, b: d / 2, c: Math.cos(r), s: Math.sin(r), y0: z > .3 ? z : -1, y1: (z > .3 ? z : g) + h, mat, R: Math.hypot(w, d) / 2, low: h < 1.3 && Math.min(w, d) < .95 && (mat === 'sand' || mat === 'stone') }; });
    // boxes by neighbourhood, so that a step or a ray asks only a few
    this.near = new Map(); for (const b of this.boxes) for (let i = Math.floor((b.x - b.R - 1) / 4); i <= Math.floor((b.x + b.R + 1) / 4); i++) for (let j = Math.floor((b.z - b.R - 1) / 4); j <= Math.floor((b.z + b.R + 1) / 4); j++) { const k = i * 1000 + j; (this.near.get(k) || this.near.set(k, []).get(k)).push(b); }
    this.map();
  }
  around(x, z) { return this.near.get(Math.floor(x / 4) * 1000 + Math.floor(z / 4)) || []; }
  // place in the frame of a box (x to its length, z to its depth)
  static into(b, x, z) { const X = x - b.x, Z = z - b.z; return [X * b.c - Z * b.s, X * b.s + Z * b.c]; }
  static out(b, u, v) { return [u * b.c + v * b.s, -u * b.s + v * b.c]; }
  // the highest thing one can stand on
  floor(x, z, feet, r = .2) { let y = this.ground(x, z); for (const b of this.around(x, z)) { if (b.y1 > feet + .48 || b.y1 <= y) continue; const [u, v] = Field.into(b, x, z); if (Math.abs(u) < b.a + r * .5 && Math.abs(v) < b.b + r * .5) y = b.y1; } return y; }
  // slide out of whatever is in the way
  push(p, r, feet, top, skip) { let hit = false; for (let n = 0; n < 3; n++) for (const b of this.around(p.x, p.z)) { if (b.y1 <= feet + .48 || b.y0 >= top || (skip && skip(b))) continue; const [u, v] = Field.into(b, p.x, p.z), cu = Math.max(-b.a, Math.min(b.a, u)), cv = Math.max(-b.b, Math.min(b.b, v)); let du = u - cu, dv = v - cv, d = Math.hypot(du, dv); if (d >= r) continue; if (d < 1e-5) { const eu = b.a - Math.abs(u), ev = b.b - Math.abs(v); if (eu < ev) { du = Math.sign(u) || 1; dv = 0; d = -eu; } else { du = 0; dv = Math.sign(v) || 1; d = -ev; } } else { du /= d; dv /= d; } const [ox, oz] = Field.out(b, du * (r - d), dv * (r - d)); p.x += ox; p.z += oz; hit = true; } return hit; }
  // first thing on a line: { t, n, mat } or null
  ray(o, d, max, solid) {
    let best = max, n = null, mat = null; const steps = Math.ceil(max / 3), seen = new Set();
    for (let i = 0; i <= steps; i++) { const t = i * max / steps; if (t > best + 4) break; for (const [ex, ez] of [[0, 0], [1.9, 1.9], [-1.9, 1.9], [1.9, -1.9], [-1.9, -1.9]]) for (const b of this.around(o[0] + d[0] * t + ex, o[2] + d[2] * t + ez)) { if (seen.has(b)) continue; seen.add(b); if (solid && !solid(b)) continue; const [u, v] = Field.into(b, o[0], o[2]), du = d[0] * b.c - d[2] * b.s, dv = d[0] * b.s + d[2] * b.c; let a = 0, e = best, ax = -1, sg = 0; const slab = (p, q, lo, hi, k) => { if (Math.abs(q) < 1e-7) return p >= lo && p <= hi; let s = (lo - p) / q, f = (hi - p) / q, g = -1; if (s > f) { [s, f] = [f, s]; g = 1; } if (s > a) { a = s; ax = k; sg = g; } if (f < e) e = f; return a <= e; }; if (slab(u, du, -b.a, b.a, 0) && slab(v, dv, -b.b, b.b, 1) && slab(o[1], d[1], b.y0, b.y1, 2) && a < best && ax >= 0) { best = a; mat = b.mat; if (ax === 2) n = [0, sg, 0]; else { const [x, z] = Field.out(b, ax === 0 ? sg : 0, ax === 1 ? sg : 0); n = [x, 0, z]; } } } }
    // the ground: walk along, then close in
    let a = 0; for (let t = .5; t <= best + .5; t += .5) { const T = Math.min(t, best), y = o[1] + d[1] * T; if (y < this.ground(o[0] + d[0] * T, o[2] + d[2] * T)) { let lo = a, hi = T; for (let k = 0; k < 8; k++) { const m = (lo + hi) / 2; o[1] + d[1] * m < this.ground(o[0] + d[0] * m, o[2] + d[2] * m) ? hi = m : lo = m; } if (hi < best) { best = hi; const x = o[0] + d[0] * hi, z = o[2] + d[2] * hi, h = this.ground(x, z), gx = (this.ground(x + .15, z) - h) / .15, gz = (this.ground(x, z + .15) - h) / .15, l = 1 / Math.hypot(gx, 1, gz); n = [-gx * l, l, -gz * l]; mat = h > .3 ? 'rubble' : 'ground'; } break; } a = T; if (T >= best) break; }
    return n ? { t: best, n, mat } : null;
  }
  sees(a, b) { const d = [b[0] - a[0], b[1] - a[1], b[2] - a[2]], l = Math.hypot(...d); if (l < .01) return true; const h = this.ray(a, d.map(v => v / l), l - .05); return !h; }

  // ---- the map for walking: 0 free, 1 to be climbed over, 2 closed
  map() {
    const g = this.grid = new Uint8Array(NX * NZ); for (let j = 0; j < NZ; j++) for (let i = 0; i < NX; i++) { const x = GX + (i + .5) * CELL, z = GZ + (j + .5) * CELL; let v = 0; for (const b of this.around(x, z)) { if (b.y1 < .5) continue; const [p, q] = Field.into(b, x, z), m = b.low ? .12 : .34; if (Math.abs(p) < b.a + m && Math.abs(q) < b.b + m) v = Math.max(v, b.low ? 1 : 2); } g[j * NX + i] = v; }
    // only what can be reached from the middle counts
    const free = this.reach = new Uint8Array(NX * NZ), st = [this.cell(6, 0)]; free[st[0]] = 1; while (st.length) { const c = st.pop(); for (const o of [1, -1, NX, -NX]) { const n = c + o; if (n >= 0 && n < g.length && !free[n] && g[n] < 2 && Math.abs((n % NX) - (c % NX)) < 2) { free[n] = 1; st.push(n); } } }
  }
  cell(x, z) { const i = Math.max(0, Math.min(NX - 1, Math.floor((x - GX) / CELL))), j = Math.max(0, Math.min(NZ - 1, Math.floor((z - GZ) / CELL))); return j * NX + i; }
  spot(c) { return [GX + (c % NX + .5) * CELL, GZ + (Math.floor(c / NX) + .5) * CELL]; }
  open(x, z) { const c = this.cell(x, z); return this.reach[c] && this.grid[c] === 0; }
  nearest(c) { if (this.reach[c]) return c; const i = c % NX, j = Math.floor(c / NX); for (let r = 1; r < 14; r++) for (let b = -r; b <= r; b++) for (let a = -r; a <= r; a++) { if (Math.max(Math.abs(a), Math.abs(b)) !== r) continue; const x = i + a, y = j + b; if (x >= 0 && x < NX && y >= 0 && y < NZ && this.reach[y * NX + x]) return y * NX + x; } return c; }
  // the shortest walk, as corners; crowd may add cost to cells others stand in
  path(x0, z0, x1, z1, crowd) {
    const s = this.nearest(this.cell(x0, z0)), e = this.nearest(this.cell(x1, z1)), N = NX * NZ; if (!this.cost) { this.cost = new Float32Array(N); this.from = new Int32Array(N); this.mark = new Uint32Array(N); this.done = new Uint32Array(N); this.turn = 0; } const run = ++this.turn, { cost, from, mark, done, grid, reach } = this; if (s === e) return [[x1, z1]];
    const ex = e % NX, ez = Math.floor(e / NX), H = c => { const a = Math.abs(c % NX - ex), b = Math.abs(Math.floor(c / NX) - ez); return Math.max(a, b) + .414 * Math.min(a, b); }, hk = [], hv = []; const put = (k, v) => { let i = hk.length; hk.push(k); hv.push(v); while (i) { const p = i - 1 >> 1; if (hk[p] <= k) break; hk[i] = hk[p]; hv[i] = hv[p]; i = p; } hk[i] = k; hv[i] = v; }, pop = () => { const r = hv[0], k = hk.pop(), v = hv.pop(), n = hk.length; if (n) { let i = 0; for (;;) { let c = 2 * i + 1; if (c >= n) break; if (c + 1 < n && hk[c + 1] < hk[c]) c++; if (hk[c] >= k) break; hk[i] = hk[c]; hv[i] = hv[c]; i = c; } hk[i] = k; hv[i] = v; } return r; };
    cost[s] = 0; mark[s] = run; from[s] = -1; put(H(s), s); let ok = false;
    while (hk.length) { const c = pop(); if (done[c] === run) continue; done[c] = run; if (c === e) { ok = true; break; } const i = c % NX, j = (c - i) / NX; for (let b = -1; b <= 1; b++) for (let a = -1; a <= 1; a++) { if (!a && !b) continue; const x = i + a, y = j + b; if (x < 0 || y < 0 || x >= NX || y >= NZ) continue; const n = y * NX + x; if (!reach[n] || done[n] === run) continue; if (a && b && (!reach[c + a] || !reach[c + b * NX])) continue; const w = cost[c] + (a && b ? 1.414 : 1) * (1 + (grid[n] === 1 ? 5 : 0) + (crowd ? crowd(n) : 0)); if (mark[n] !== run || w < cost[n]) { mark[n] = run; cost[n] = w; from[n] = c; put(w + H(n), n); } } }
    if (!ok) return null; const cells = []; for (let c = e; c >= 0; c = from[c]) cells.push(c); cells.reverse(); const out = []; let a = 0; while (a < cells.length - 1) { let b = Math.min(cells.length - 1, a + 24); while (b > a + 1 && !this.straight(cells[a], cells[b])) b--; out.push(this.spot(cells[b])); a = b; } out[out.length - 1] = this.reach[this.cell(x1, z1)] ? [x1, z1] : out[out.length - 1]; return out;
  }
  straight(a, b) { const [x0, z0] = this.spot(a), [x1, z1] = this.spot(b), L = Math.hypot(x1 - x0, z1 - z0), n = Math.ceil(L / .2); for (let i = 0; i <= n; i++) { const c = this.cell(x0 + (x1 - x0) * i / n, z0 + (z1 - z0) * i / n); if (this.grid[c] !== 0) return false; } return true; }
}

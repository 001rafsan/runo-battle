// RUNO Battle Zone (রণক্ষেত্র): last one standing on a shrinking map. Pure rules: no screen, no network.
// A grid of open ground and buildings with loot crates. Each turn: move up to two squares (land on a crate to open it),
// shoot someone in range (one die, buildings give cover), or heal. The storm closes in: end your turn outside the safe
// zone and you lose health. The last player alive wins. 2 to 4 players, each for themselves.
export function seeded(seed) { let a = seed >>> 0; return () => { a = (a + 0x6d2b79f5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
export const GUNS = { fist: { name: 'ঘুষি', range: 1, need: 4, dmg: 2 }, pistol: { name: 'পিস্তল', range: 2, need: 4, dmg: 3 }, shotgun: { name: 'শটগান', range: 1, need: 2, dmg: 5 }, rifle: { name: 'রাইফেল', range: 3, need: 4, dmg: 4 }, sniper: { name: 'স্নাইপার', range: 5, need: 5, dmg: 6 } };
export const LOOT = ['pistol', 'pistol', 'shotgun', 'rifle', 'rifle', 'sniper', 'armor', 'armor', 'med', 'med', 'med'];
export const RULES = { classic: { size: 7, hp: 14, every: 4, crates: 12, houses: 7, rounds: 40 }, quick: { size: 6, hp: 9, every: 3, crates: 9, houses: 5, rounds: 26 } };
const cheb = (a, b, S) => Math.max(Math.abs(a % S - b % S), Math.abs(Math.floor(a / S) - Math.floor(b / S)));
const manh = (a, b, S) => Math.abs(a % S - b % S) + Math.abs(Math.floor(a / S) - Math.floor(b / S));

export class Game {
  constructor({ n = 2, rnd = Math.random, rules = 'classic' } = {}) {
    n = Math.max(2, Math.min(4, n | 0)); const R = RULES[rules] || RULES.classic, S = R.size, N = S * S;
    Object.assign(this, { n, rnd, rules, S, every: R.every, rounds: R.rounds, round: 1, over: false, winner: -1, winners: [], gained: 0, prize: 0, phase: 'play',
      hp: Array(n).fill(R.hp), maxHp: R.hp, armor: Array(n).fill(0), gun: Array(n).fill('fist'), meds: Array(n).fill(0), alive: Array(n).fill(true), kills: Array(n).fill(0), place: Array(n).fill(0), die: 0, last: null, deaths: 0 });
    const corners = [0, N - 1, S - 1, N - S]; this.pos = [...Array(n)].map((_, p) => corners[p]);
    const free = [...Array(N).keys()].filter(i => !corners.includes(i)); const take = () => free.splice(Math.floor(rnd() * free.length), 1)[0];
    this.house = Array(N).fill(false); for (let k = 0; k < R.houses; k++) this.house[take()] = true;
    this.crate = Array(N).fill(null); for (let k = 0; k < R.crates; k++) this.crate[take()] = LOOT[Math.floor(rnd() * LOOT.length)];
    this.cx = 2 + Math.floor(rnd() * (S - 4)); this.cy = 2 + Math.floor(rnd() * (S - 4)); this.zone = S; // safe when Chebyshev distance to the centre is within zone
    this.turn = Math.floor(rnd() * n); this.first = this.turn;
  }
  safe(i) { return Math.max(Math.abs(i % this.S - this.cx), Math.abs(Math.floor(i / this.S) - this.cy)) <= this.zone; }
  occupied(i) { return this.pos.some((q, p) => this.alive[p] && q === i); }
  steps(p) { const S = this.S, out = []; for (let i = 0; i < S * S; i++) { const d = manh(this.pos[p], i, S); if (d >= 1 && d <= 2 && !this.occupied(i)) out.push(i); } return out; }
  targets(p) { const G = GUNS[this.gun[p]]; return [...Array(this.n).keys()].filter(q => q !== p && this.alive[q] && cheb(this.pos[p], this.pos[q], this.S) <= G.range); }
  needVs(p, q) { return Math.min(6, GUNS[this.gun[p]].need + (this.house[this.pos[q]] ? 1 : 0)); }
  moves() {
    if (this.over) return []; const p = this.turn, m = this.steps(p).map(to => ({ t: 'move', to }));
    for (const q of this.targets(p)) m.push({ t: 'shoot', q }); if (this.meds[p] && this.hp[p] < this.maxHp) m.push({ t: 'heal' }); m.push({ t: 'wait' }); return m;
  }
  act(p, a) {
    if (this.over || p !== this.turn || !a) return false; let res;
    if (a.t === 'move') { if (!this.steps(p).includes(a.to)) return false; res = { t: 'move', from: this.pos[p], to: a.to }; this.pos[p] = a.to;
      const c = this.crate[a.to]; if (c) { this.crate[a.to] = null; res.loot = c; if (GUNS[c]) { res.was = this.gun[p]; if (GUNS[c].dmg * (7 - GUNS[c].need) >= GUNS[this.gun[p]].dmg * (7 - GUNS[this.gun[p]].need)) this.gun[p] = c; else res.kept = true; } else if (c === 'armor') this.armor[p] = Math.min(4, this.armor[p] + 2); else this.meds[p]++; } }
    else if (a.t === 'shoot') { const q = a.q | 0; if (!this.targets(p).includes(q)) return false; const d = 1 + Math.floor(this.rnd() * 6), need = this.needVs(p, q); this.die = d;
      res = { t: 'shoot', q, die: d, need, gun: this.gun[p], from: this.pos[p], at: this.pos[q] };
      if (d >= need) { let dmg = GUNS[this.gun[p]].dmg + (d === 6 ? 1 : 0), soak = Math.min(this.armor[q], dmg); this.armor[q] -= soak; dmg -= soak; this.hp[q] -= dmg; res.hit = true; res.dmg = dmg; res.soak = soak; res.crit = d === 6;
        if (this.hp[q] <= 0) { this.kill(q, res); this.kills[p]++; res.kill = true; } }
    }
    else if (a.t === 'heal') { if (!this.meds[p] || this.hp[p] >= this.maxHp) return false; this.meds[p]--; const h = Math.min(5, this.maxHp - this.hp[p]); this.hp[p] += h; res = { t: 'heal', h }; }
    else if (a.t === 'wait') res = { t: 'wait' };
    else return false;
    this.last = { p, ...res };
    if (this.left() <= 1) { this.finish(); res.end = true; return res; }
    this.next(res); return res;
  }
  kill(q, res) { this.alive[q] = false; this.hp[q] = 0; this.deaths++; this.place[q] = this.n - this.deaths + 1; res.dead = (res.dead || []).concat(q); }
  left() { return this.alive.filter(Boolean).length; }
  next(res) {
    let q = this.turn; do { q = (q + 1) % this.n; if (q === this.first) { this.round++; if ((this.round - 1) % this.every === 0 && this.zone > 0) { this.zone--; res.shrink = this.zone; } } } while (!this.alive[q]);
    // the storm hurts whoever starts their turn outside the safe zone
    if (!this.safe(this.pos[q])) { const d = 2 + Math.max(0, this.S - 2 - this.zone) / 2 | 0; this.hp[q] -= d; res.storm = { p: q, d }; if (this.hp[q] <= 0) { this.kill(q, res); if (this.left() <= 1) { this.finish(); res.end = true; return; } return this.next(res); } }
    if (this.round > this.rounds) { this.finish(); res.end = true; return; }
    this.turn = q;
  }
  finish() {
    this.phase = 'over'; this.over = true; const live = [...Array(this.n).keys()].filter(p => this.alive[p]), top = Math.max(...live.map(p => this.hp[p]));
    this.winners = live.filter(p => this.hp[p] === top); this.winners.forEach(p => { this.place[p] = 1; }); live.filter(p => !this.winners.includes(p)).forEach(p => { this.place[p] = 2; });
    this.winner = this.winners[0]; this.turn = this.winner; this.gained = 40 + this.kills[this.winner] * 15; this.prize = this.gained;
  }
  snapshot() { const { rnd, ...s } = this; return JSON.parse(JSON.stringify(s)); }
  static fromSnapshot(s, rnd = Math.random) { const g = Object.create(Game.prototype); Object.assign(g, JSON.parse(JSON.stringify(s)), { rnd }); return g; }
}
// crates stay closed: you see there is a crate, not what is in it
export function viewFor(g) { const s = g.snapshot(); s.crate = s.crate.map(c => c ? '?' : null); return s; }
export const adopt = s => Game.fromSnapshot(s);
export function legal(g, p) { return g.over || p !== g.turn ? [] : g.moves(); }
// bots: shoot when the odds are fair, heal when hurt, stay inside the storm, go for crates while their gun is weak
export function think(g, rnd = Math.random) {
  if (g.over) return null; const p = g.turn, S = g.S, me = g.pos[p];
  const ts = g.targets(p).map(q => ({ q, v: (7 - g.needVs(p, q)) / 6 * GUNS[g.gun[p]].dmg - g.hp[q] * .05 + (g.hp[q] <= GUNS[g.gun[p]].dmg ? 2 : 0) })).sort((a, b) => b.v - a.v);
  if (g.hp[p] <= g.maxHp * .4 && g.meds[p]) return { t: 'heal' };
  if (ts.length && ts[0].v > .9 + rnd() * .4) return { t: 'shoot', q: ts[0].q };
  const steps = g.steps(p); if (!steps.length) return ts.length ? { t: 'shoot', q: ts[0].q } : { t: 'wait' };
  const enemies = [...Array(g.n).keys()].filter(q => q !== p && g.alive[q]), weak = GUNS[g.gun[p]].dmg <= 3;
  const nearZone = i => Math.max(0, Math.max(Math.abs(i % S - g.cx), Math.abs(Math.floor(i / S) - g.cy)) - Math.max(0, g.zone - 1));
  const score = i => { let v = -nearZone(i) * 3; if (g.crate[i]) v += weak ? 4 : 2; if (g.house[i]) v += 1;
    const d = Math.min(...enemies.map(q => cheb(i, g.pos[q], S))); v += weak ? -Math.max(0, 3 - d) * .8 : (d <= GUNS[g.gun[p]].range ? 2 : -d * .3); return v + rnd() * .6; };
  let best = steps[0], s = -Infinity; for (const i of steps) { const v = score(i); if (v > s) { s = v; best = i; } }
  if (ts.length && s < score(me) - .5) return { t: 'shoot', q: ts[0].q };
  return { t: 'move', to: best };
}
export function applyMove(g, p, a) { if (!a || !['move', 'shoot', 'heal', 'wait'].includes(a.t)) return false; return g.act(p, a); }
export function sanitize(m) { const t = String(m?.t || ''); if (t === 'move') return { t, to: Math.max(0, Math.min(63, m.to | 0)) }; if (t === 'shoot') return { t, q: Math.max(0, Math.min(3, m.q | 0)) }; if (t === 'heal' || t === 'wait') return { t }; return null; }
export function waitFor(g, a, res) { if (a.t === 'deal') return 1500; return a.t === 'shoot' ? 1600 + (res?.kill ? 900 : 0) : 900 + (res?.shrink != null ? 800 : 0); }
export const GAME = { id: 'battle', min: 2, max: 4, modes: [2, 3, 4], mode: 2 };
export const VARIANTS = ['classic', 'quick'];
export const create = ({ n, rnd, rules }) => new Game({ n, rnd, rules });

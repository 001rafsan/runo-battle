// The battle map on the table: a grid of ground squares, buildings for cover, closed loot crates, the storm creeping in
// as purple squares, and a fighter for every player with a health tag. Tap a glowing square to move, a marked fighter to shoot.
import { THREE, PI, V, INK, ink, lights, slab, piece, clock, hop, pulse, boardRoot, ground, hit, sign, inkText, rr, canvas, die as makeDie } from './kit3d.js';
import { toTexture } from './cards.js';
import { L } from './scene.js';

export const COL = ['#e5233a', '#1f78e0', '#1a9c48', '#f2b705'];
const W = 5.5, D = 5.5, TS = .64;
export function createBoard({ scene, camera }) {
  lights(scene);
  const root = boardRoot(scene, .25), C = clock();
  let S = 7; const at = i => V((i % S - (S - 1) / 2) * TS, .13, (Math.floor(i / S) - (S - 1) / 2) * TS);
  const paint = (g, w, h) => { g.fillStyle = '#6f8f4a'; g.fillRect(0, 0, w, h); for (let i = 0; i < 400; i++) { g.fillStyle = i % 2 ? 'rgba(0,0,0,.05)' : 'rgba(255,255,255,.05)'; g.fillRect((i * 131) % w, (i * 71) % h, 14, 8); } inkText(g, 'BATTLE ZONE', w / 2, h * .05, 36, '#ffe14a'); g.lineWidth = 10; g.strokeStyle = INK; g.strokeRect(5, 5, w - 10, h - 10); };
  slab(root, W, D, paint, { edge: '#2f3f20' });
  const grid = new THREE.Group(); root.add(grid);
  const crateTex = (() => { const [k, g] = canvas(128); g.fillStyle = '#e0a526'; g.fillRect(0, 0, 128, 128); g.strokeStyle = '#7a4a10'; g.lineWidth = 10; g.strokeRect(8, 8, 112, 112); g.beginPath(); g.moveTo(8, 8); g.lineTo(120, 120); g.stroke(); inkText(g, '?', 64, 68, 70, '#fff'); return toTexture(k); })();
  let tiles = [], storms = [], marks = [], houses = [], crates = [];
  function build(G) {
    S = G.S; grid.clear(); tiles = []; storms = []; marks = []; houses = []; crates = [];
    for (let i = 0; i < S * S; i++) {
      const t = new THREE.Mesh(new THREE.BoxGeometry(TS * .94, .04, TS * .94), new THREE.MeshLambertMaterial({ color: (i % S + Math.floor(i / S)) % 2 ? '#c9b98a' : '#bfae7c' })); t.position.copy(at(i)).setY(.15); grid.add(t); tiles.push(t);
      const s = new THREE.Mesh(new THREE.BoxGeometry(TS * .98, .05, TS * .98), new THREE.MeshBasicMaterial({ color: '#8b2fc9', transparent: true, opacity: .5, depthWrite: false })); s.position.copy(at(i)).setY(.18); s.visible = false; grid.add(s); storms.push(s);
      const m = new THREE.Mesh(new THREE.RingGeometry(.14, .22, 24).rotateX(-PI / 2), new THREE.MeshBasicMaterial({ color: '#fff36a', transparent: true, opacity: .95, depthWrite: false })); m.position.copy(at(i)).setY(.2); m.visible = false; grid.add(m); marks.push(m);
      if (G.house[i]) { const h = new THREE.Group(), b = new THREE.Mesh(new THREE.BoxGeometry(TS * .8, .32, TS * .8), new THREE.MeshLambertMaterial({ color: '#8c8f96' })), o = new THREE.Mesh(b.geometry, ink); o.scale.setScalar(1.06); h.add(o, b); h.position.copy(at(i)).setY(.32); h.scale.y = .55; grid.add(h); houses[i] = h; }
      const c = new THREE.Mesh(new THREE.BoxGeometry(.24, .2, .24), new THREE.MeshLambertMaterial({ map: crateTex })); const co = new THREE.Mesh(c.geometry, ink); co.scale.setScalar(1.12); c.add(co); c.position.copy(at(i)).add(V(.14, G.house[i] ? .4 : .14, -.14)); c.visible = !!G.crate[i]; grid.add(c); crates[i] = c;
    }
  }
  const men = COL.map(c => { const o = piece(c, 'pawn', { scale: .62 }); root.add(o); return o; });
  const tags = COL.map(c => { const s = sign(() => {}, { w: .56, h: .26, px: 160 }); root.add(s); return s; });
  const tracer = new THREE.Mesh(new THREE.CylinderGeometry(.025, .025, 1, 6).rotateX(PI / 2).translate(0, 0, .5), new THREE.MeshBasicMaterial({ color: '#fff36a' })); tracer.visible = false; root.add(tracer);
  const dice = makeDie(root, C, { size: .3 }); dice.mesh.position.set(-2.45, .3, 2.45);
  let state = null, me = 0, on = false, built = null, shown = [];
  const spot = (G, p) => at(G.pos[p]).add(V(0, G.house[G.pos[p]] ? .3 : .04, 0));
  function tag(G, p) { const key = `${G.hp[p]}:${G.armor[p]}:${G.alive[p]}`; if (shown[p] === key) return; shown[p] = key; tags[p].userData.redraw((g, w, h) => { g.fillStyle = G.alive[p] ? '#fff' : '#888'; rr(g, 5, 5, w - 10, h - 10, 18); g.fill(); g.lineWidth = 7; g.strokeStyle = INK; g.stroke(); inkText(g, '♥' + G.hp[p] + (G.armor[p] ? ' ◆' + G.armor[p] : ''), w / 2, h / 2 + 2, 40, COL[p]); }); }
  function place(G) {
    if (built !== G) { if (!built || built.S !== G.S || built.house.join() !== G.house.join()) build(G); built = G; }
    for (let i = 0; i < S * S; i++) { storms[i].visible = !G.safe(i); if (crates[i]) crates[i].visible = !!G.crate[i]; }
    for (let p = 0; p < 4; p++) { const o = men[p]; o.visible = p < G.n; tags[p].visible = p < G.n && G.alive[p]; if (p >= G.n) continue; o.position.copy(spot(G, p)); o.rotation.z = G.alive[p] ? 0 : PI / 2; tag(G, p); tags[p].position.copy(o.position).setY(o.position.y + .62); }
  }
  function glow() {
    const G = state, can = on && G && !G.over && G.turn === me; marks.forEach(m => { m.visible = false; }); men.forEach((o, p) => { o.userData.ring.visible = false; o.userData.ring.material.color.set('#fff36a'); });
    if (!G || G.over) return; men[G.turn].userData.ring.visible = true;
    if (!can) return; G.steps(me).forEach(i => { marks[i].visible = true; }); G.targets(me).forEach(q => { const r = men[q].userData.ring; r.visible = true; r.material.color.set('#ff3b3b'); });
  }
  return {
    root,
    async sync(G, viewer, { instant = false, res } = {}) {
      me = viewer; root.rotation.y = [PI / 2, -PI / 2, PI, 0][me] ?? 0; // your own corner is always the near-left one
      if (!instant && res && state) {
        const p = state.turn;
        if (res.t === 'move') { place(state); await hop(C, men[p], at(res.to).add(V(0, G.house[res.to] ? .3 : .04, 0)), { h: .35, dur: .35 }); if (res.loot) { const c = crates[res.to]; if (c) { await C.tween(.3, e => { c.position.y += .02; c.scale.setScalar(1 + e * .5); }); c.visible = false; c.scale.setScalar(1); } } }
        else if (res.t === 'shoot') { const a = spot(state, p).setY(.45), b = spot(state, res.q).setY(.45); tracer.position.copy(a); tracer.lookAt(root.localToWorld(b.clone())); tracer.scale.set(1, 1, a.distanceTo(b)); tracer.material.color.set(res.hit ? '#fff36a' : '#bbbbbb'); tracer.visible = true; await C.wait(.18); tracer.visible = false;
          if (res.hit) { const o = men[res.q], x = o.position.clone(); await C.tween(.25, e => { o.position.x = x.x + Math.sin(e * PI * 6) * .05; }); o.position.copy(x); } }
        else if (res.t === 'heal') { const o = men[p]; await C.tween(.4, e => { o.scale.setScalar(.62 * (1 + Math.sin(e * PI) * .25)); }); }
        if (res.dead) for (const q of res.dead) { const o = men[q]; await C.tween(.4, e => { o.rotation.z = e * PI / 2; }); }
      }
      state = G; place(G); glow();
    },
    hilite(G, viewer, v) { me = viewer; state = G; on = v; glow(); },
    pointer(type, { x, y, G, can, choose }) {
      if (!can || !on || !G || G.over || G.turn !== me) return type === 'move' ? '' : false;
      const q = hit(camera, men.slice(0, G.n), x, y), shoot = q >= 0 && G.targets(me).includes(q);
      let i = -1; if (!shoot) { const p = ground(camera, root, x, y, .17); if (p) { const c = Math.round(p.x / TS + (S - 1) / 2), r = Math.round(p.z / TS + (S - 1) / 2); if (c >= 0 && r >= 0 && c < S && r < S) i = r * S + c; } }
      const step = i >= 0 && G.steps(me).includes(i);
      if (type === 'move') return shoot ? 'crosshair' : step ? 'pointer' : '';
      if (type !== 'down') return false; if (shoot) { choose({ t: 'shoot', q }); return true; } if (step) { choose({ t: 'move', to: i }); return true; } return false;
    },
    screen(i, who) { const o = who != null ? men[who] : tiles[i]; const w = o.getWorldPosition(V(0, 0, 0)).project(camera); return [(w.x + 1) / 2 * innerWidth, (1 - w.y) / 2 * innerHeight]; },
    async roll(v, ms) { await dice.roll(v, ms); },
    show(v) { dice.show(v); },
    update(dt, T) { root.scale.setScalar(L.tall ? .9 : 1); root.position.z = L.tall ? -.5 : .25; C.update(dt); pulse(men, T); const inv = root.quaternion.clone().invert(); tags.forEach(s => s.quaternion.copy(inv).multiply(camera.quaternion)); const k = 1 + Math.sin(T * 6) * .12; marks.forEach(m => { if (m.visible) m.scale.set(k, 1, k); }); storms.forEach(s => { if (s.visible) s.material.opacity = .42 + Math.sin(T * 3) * .08; }); },
    clear() { on = false; glow(); },
  };
}

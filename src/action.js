// RUNO Battle Zone in 3D: everyone lands on the island with a paint blaster. Move (WASD / stick), aim with the mouse and
// click to fire (on a phone the fire button aims at the nearest rival in sight), R or the button to reload. Crates and walls
// stop shots, green kits heal, yellow boxes are ammo. The storm ring shrinks: outside it you lose health. Last one standing wins.
import * as THREE from 'three';
import { createAct, bn, outline, lam, dir } from './act.js';
import { hero } from './hero.js';

const R = 78, COLORS = ['#ff4d6d', '#4aa3ff', '#3fd06a', '#ffd84a', '#b66bf0', '#ff9a2e'];
export function start(o) {
  const touch = matchMedia('(hover: none), (pointer: coarse)').matches, quick = o.rules === 'quick';
  const A = createAct({ back: o.back, sfx: o.sfx, map: true, bg: '#a9dcff', fog: [60, 170], buttons: [{ id: 'reload', label: 'রিলোড', cls: 'blue' }, { id: 'fire', label: 'গুলি', cls: 'red' }], help: touch ? 'স্টিক: হাঁটো · গুলি বোতাম: কাছের শত্রুকে নিজে তাক করে' : 'WASD হাঁটো · মাউসে তাক · ক্লিক গুলি · R রিলোড' });
  const { scene, camera, input } = A;
  A.sun.shadow.camera.left = A.sun.shadow.camera.bottom = -45; A.sun.shadow.camera.right = A.sun.shadow.camera.top = 45; A.sun.shadow.camera.updateProjectionMatrix();
  // ---- island
  const island = new THREE.Mesh(new THREE.CylinderGeometry(R + 6, R + 10, 4, 48), lam('#6cbf55')); island.position.y = -2; island.receiveShadow = true; scene.add(island);
  const sand = new THREE.Mesh(new THREE.CylinderGeometry(R + 12, R + 14, 3.6, 48), lam('#e8d79a')); sand.position.y = -2.3; scene.add(sand);
  const sea = new THREE.Mesh(new THREE.PlaneGeometry(800, 800), lam('#2f86d0')); sea.rotation.x = -Math.PI / 2; sea.position.y = -1.2; scene.add(sea);
  const boxes = []; // obstacles: { x, z, w, d, h }
  function block(x, z, w, d, h, color, rot = 0) { const m = outline(new THREE.Mesh(new THREE.BoxGeometry(w, h, d), lam(color)), 1.03); m.position.set(x, h / 2, z); m.castShadow = m.receiveShadow = true; scene.add(m); if (rot) { m.rotation.y = Math.PI / 2; [w, d] = [d, w]; } boxes.push({ x, z, w, d, h }); return m; }
  const rnd = () => (Math.random() - .5) * 2;
  for (let k = 0; k < 9; k++) { const a = k / 9 * Math.PI * 2 + rnd() * .3, r = 18 + Math.random() * 48, x = Math.cos(a) * r, z = Math.sin(a) * r; // houses
    block(x, z, 9, 7, 4.5, ['#f0e3a8', '#d9a99b', '#b7c9d6', '#c7d9b5'][k % 4]); const roof = outline(new THREE.Mesh(new THREE.ConeGeometry(6.6, 3, 4), lam('#c4142f')), 1.03); roof.position.set(x, 6, z); roof.rotation.y = Math.PI / 4; roof.scale.z = .8; scene.add(roof); }
  for (let k = 0; k < 46; k++) { const a = Math.random() * Math.PI * 2, r = 6 + Math.random() * (R - 10), x = Math.cos(a) * r, z = Math.sin(a) * r; if (boxes.some(b => Math.abs(b.x - x) < b.w / 2 + 3 && Math.abs(b.z - z) < b.d / 2 + 3)) continue;
    const t = Math.random(); if (t < .45) block(x, z, 2.2, 2.2, 2.2, '#b8834a'); else if (t < .7) block(x, z, 7, 1, 2.4, '#9aa0a8', Math.random() < .5); else { const tr = outline(new THREE.Mesh(new THREE.ConeGeometry(2.2, 6, 7), lam('#2f8a3c')), 1.04); tr.position.set(x, 4, z); tr.castShadow = true; const st = new THREE.Mesh(new THREE.CylinderGeometry(.4, .5, 2, 6), lam('#7a5232')); st.position.set(x, 1, z); scene.add(tr, st); boxes.push({ x, z, w: 1, d: 1, h: 6 }); } }
  const inBox = (x, z, pad = 0, y = 1) => boxes.find(b => y < b.h && Math.abs(x - b.x) < b.w / 2 + pad && Math.abs(z - b.z) < b.d / 2 + pad);
  // the storm ring
  const ring = new THREE.Mesh(new THREE.CylinderGeometry(1, 1, 40, 64, 1, true), new THREE.MeshBasicMaterial({ color: '#8a3cff', transparent: true, opacity: .28, side: THREE.DoubleSide, depthWrite: false })); ring.position.y = 18; scene.add(ring);
  // ---- fighters
  const total = quick ? 6 : Math.min(10, 6 + o.mode), crew = [o.char, ...o.bots, ...o.bots, ...o.bots].slice(0, total);
  const gunGeo = new THREE.BoxGeometry(.14, .14, .6), gunMat = lam('#2a2a2a');
  const F = crew.map((c, k) => { const h = hero(c, { scale: 1.15 }); const gun = new THREE.Mesh(gunGeo, gunMat); gun.position.set(0, -.32, .25); h.userData.arms[1].add(gun); scene.add(h);
    const tag = k ? (o.botName(c) + (k >= o.bots.length + 1 ? ' ২' : '')) : (o.name || 'তুমি'); return { h, k, name: tag, color: COLORS[k % 6], bot: k > 0, x: 0, z: 0, face: 0, hp: 100, ammo: 12, mag: 12, cd: 0, reload: 0, alive: true, kills: 0, aimErr: .14 + Math.random() * .16, target: null, wander: { x: 0, z: 0 }, think: 0, hurt: 0 }; });
  const me = F[0]; if (import.meta.env.DEV && localStorage.getItem('runo-auto')) me.bot = true; // test hook: a bot plays for you
  // pickups
  const picks = []; const kitGeo = new THREE.BoxGeometry(1, 1, 1);
  function spawnPick(kind) { const a = Math.random() * Math.PI * 2, r = Math.random() * zone.r * .9, x = zone.x + Math.cos(a) * r, z = zone.z + Math.sin(a) * r; if (inBox(x, z, 1)) return; const m = outline(new THREE.Mesh(kitGeo, new THREE.MeshLambertMaterial({ color: kind === 'hp' ? '#3fd06a' : '#ffd84a', emissive: kind === 'hp' ? '#063' : '#540' })), 1.08); m.position.set(x, .8, z); scene.add(m); picks.push({ m, kind, x, z }); }
  // bullets
  const shots = [], shotGeo = new THREE.SphereGeometry(.22, 8, 6);
  function fire(f, ax, az) { if (f.cd > 0 || f.reload > 0 || !f.alive) return; if (f.ammo <= 0) { startReload(f); return; } f.cd = .2; f.ammo--; const a = Math.atan2(ax - f.x, az - f.z) + (f.bot ? rnd() * f.aimErr : 0); f.face = a;
    const m = new THREE.Mesh(shotGeo, new THREE.MeshBasicMaterial({ color: f.color })); m.position.set(f.x + Math.sin(a) * .9, 1.15, f.z + Math.cos(a) * .9); scene.add(m); shots.push({ m, vx: Math.sin(a) * 55, vz: Math.cos(a) * 55, t: .75, by: f });
    if (f === me) o.sfx?.tick?.(); else if (Math.hypot(f.x - me.x, f.z - me.z) < 30) o.sfx?.card?.(); }
  function startReload(f) { if (f.reload > 0 || f.ammo === f.mag) return; f.reload = 1.3; if (f === me) A.toast('রিলোড...', 900); }
  let zone, phase, over, started, T0, place;
  function reset() {
    zone = { x: 0, z: 0, r: R, to: R, tx: 0, tz: 0, wait: quick ? 14 : 22, shrinkT: 0 }; phase = 0; over = false; started = false; T0 = 0; place = 0;
    F.forEach((f, k) => { const a = k / F.length * Math.PI * 2 + .3, r = 42 + Math.random() * 26; let x = Math.cos(a) * r, z = Math.sin(a) * r; while (inBox(x, z, 1.2)) { x += 2; } Object.assign(f, { x, z, hp: 100, ammo: 12, alive: true, kills: 0, cd: 0, reload: 0, face: a + Math.PI, hurt: 0 }); f.h.visible = true; f.h.rotation.set(0, 0, 0); });
    for (const p of picks.splice(0)) scene.remove(p.m); for (let k = 0; k < 14; k++) spawnPick(k % 2 ? 'hp' : 'ammo');
    for (const s of shots.splice(0)) scene.remove(s.m);
    A.countdown().then(() => { started = true; A.toast(`${bn(F.length)} জন দ্বীপে নামল! শেষ পর্যন্ত টিকে থাকো`, 2500); });
  }
  function hurt(f, dmg, by) { if (!f.alive) return; f.hp -= dmg; f.hurt = .15; if (f === me) o.sfx?.no?.();
    if (f.hp <= 0) { f.alive = false; f.hp = 0; if (by) by.kills++; const left = F.filter(x => x.alive).length; if (f === me) { place = left + 1; endGame(false); } else { A.toast(`${by ? by.name : 'ঝড়'} → ${f.name} আউট · বাকি ${bn(left)} জন`, 1500); if (by === me) o.sfx?.special?.(); }
      if (left === 1 && me.alive) { place = 1; endGame(true); } } }
  function endGame(win) { if (over) return; over = true; A.big(win ? 'জয়ী!' : 'আউট!', 1200);
    setTimeout(() => A.result({ title: win ? 'তুমি শেষ পর্যন্ত টিকে গেলে!' : `তুমি ${bn(place)} নম্বরে`, win, rows: [['অবস্থান', `${bn(place)} / ${bn(F.length)}`], ['তোমার কিল', bn(me.kills)], ['টিকে থাকার সময়', bn(Math.round(T0)) + ' সেকেন্ড'], ['সেরা শিকারি', [...F].sort((a, b) => b.kills - a.kills)[0].name]], again: reset }), 1300); }
  function moveF(f, vx, vz, dt) { const nx = f.x + vx * dt, nz = f.z + vz * dt; if (!inBox(nx, f.z, .55)) f.x = nx; if (!inBox(f.x, nz, .55)) f.z = nz; const d = Math.hypot(f.x, f.z); if (d > R + 4) { f.x *= (R + 4) / d; f.z *= (R + 4) / d; } }
  const sight = (a, b) => { const n = Math.ceil(Math.hypot(b.x - a.x, b.z - a.z) / 1.5); for (let i = 1; i < n; i++) { const t = i / n; if (inBox(a.x + (b.x - a.x) * t, a.z + (b.z - a.z) * t, 0, 1.2)) return false; } return true; };
  const ground = new THREE.Plane(new THREE.Vector3(0, 1, 0), -1.1), rc = new THREE.Raycaster(), aimPt = new THREE.Vector3();
  A.loop((dt, t) => {
    if (started && !over) {
      T0 += dt;
      // the storm
      if (zone.wait > 0) { zone.wait -= dt; if (zone.wait <= 0) { zone.to = Math.max(6, zone.r * .58); const a = Math.random() * Math.PI * 2, s = (zone.r - zone.to) * .6 * Math.random(); zone.tx = zone.x + Math.cos(a) * s; zone.tz = zone.z + Math.sin(a) * s; zone.shrinkT = quick ? 10 : 16; phase++; A.toast('ঝড়ের বৃত্ত ছোট হচ্ছে! ভেতরে যাও', 2000); o.sfx?.whoosh?.(); } }
      else if (zone.shrinkT > 0) { const k = Math.min(1, dt / zone.shrinkT); zone.r += (zone.to - zone.r) * k; zone.x += (zone.tx - zone.x) * k; zone.z += (zone.tz - zone.z) * k; zone.shrinkT -= dt; if (zone.shrinkT <= 0) { zone.r = zone.to; zone.wait = quick ? 12 : 18; } }
      for (const f of F) if (f.alive && Math.hypot(f.x - zone.x, f.z - zone.z) > zone.r) { f.stormT = (f.stormT || 0) + dt; if (f.stormT > .5) { f.stormT = 0; hurt(f, 3 + phase * 2, null); } }
      // you
      if (me.alive && !me.bot) { const d = dir(input), fwd = 1; const vx = d.x * 7.5 * fwd, vz = -d.y * 7.5; moveF(me, vx, vz, dt);
        let ax = null, az = null;
        if (input.mouse.on) { rc.setFromCamera(new THREE.Vector2(input.mouse.x, input.mouse.y), camera); if (rc.ray.intersectPlane(ground, aimPt)) { ax = aimPt.x; az = aimPt.z; me.face = Math.atan2(ax - me.x, az - me.z); } }
        else { const foe = F.filter(f => f.alive && f !== me && Math.hypot(f.x - me.x, f.z - me.z) < 26 && sight(me, f)).sort((a, b) => Math.hypot(a.x - me.x, a.z - me.z) - Math.hypot(b.x - me.x, b.z - me.z))[0]; if (foe) { ax = foe.x; az = foe.z; me.face = Math.atan2(ax - me.x, az - me.z); } else if (Math.hypot(d.x, d.y) > .2) me.face = Math.atan2(vx, vz); }
        if ((input.mouse.down && input.mouse.on) || input.held.fire || input.keys.has(' ')) { if (ax == null) { ax = me.x + Math.sin(me.face) * 10; az = me.z + Math.cos(me.face) * 10; } fire(me, ax, az); }
        if (input.pressed.r || input.pressed.reload) startReload(me); }
      // bots
      for (const f of F) { if (!f.bot || !f.alive) continue; f.think -= dt;
        if (f.think <= 0) { f.think = .4 + Math.random() * .4; const foes = F.filter(g => g.alive && g !== f && Math.hypot(g.x - f.x, g.z - f.z) < 24 && sight(f, g)); f.target = foes.sort((a, b) => Math.hypot(a.x - f.x, a.z - f.z) - Math.hypot(b.x - f.x, b.z - f.z))[0] || null;
          const outside = Math.hypot(f.x - zone.x, f.z - zone.z) > zone.r * .85, kit = f.hp < 50 && picks.find(p => p.kind === 'hp' && Math.hypot(p.x - f.x, p.z - f.z) < 25);
          if (outside) f.wander = { x: zone.x + rnd() * zone.r * .3, z: zone.z + rnd() * zone.r * .3 }; else if (kit) f.wander = { x: kit.x, z: kit.z }; else if (!f.target && Math.random() < .3) { const a = Math.random() * Math.PI * 2, r = Math.random() * zone.r * .8; f.wander = { x: zone.x + Math.cos(a) * r, z: zone.z + Math.sin(a) * r }; } f.strafe = Math.random() < .5 ? 1 : -1; }
        let vx = 0, vz = 0; const g = f.target;
        if (g && g.alive) { const dx = g.x - f.x, dz = g.z - f.z, d = Math.hypot(dx, dz); f.face = Math.atan2(dx, dz); const sx = -dz / d * f.strafe, sz = dx / d * f.strafe, cl = d > 16 ? 1 : d < 8 ? -1 : 0; vx = (sx + dx / d * cl) * 5; vz = (sz + dz / d * cl) * 5; if (Math.random() < dt * 1.7) fire(f, g.x, g.z); if (f.ammo <= 0) startReload(f); }
        else { const dx = f.wander.x - f.x, dz = f.wander.z - f.z, d = Math.hypot(dx, dz); if (d > 1.5) { vx = dx / d * 6; vz = dz / d * 6; f.face = Math.atan2(vx, vz); } }
        const bx = f.x, bz = f.z; moveF(f, vx, vz, dt); if (Math.hypot(f.x - bx, f.z - bz) < Math.hypot(vx, vz) * dt * .3 && (vx || vz)) { f.strafe *= -1; f.wander = { x: f.x + rnd() * 10, z: f.z + rnd() * 10 }; } f.moving = Math.hypot(vx, vz) > .5; }
      for (const f of F) { f.cd -= dt; if (f.reload > 0) { f.reload -= dt; if (f.reload <= 0) f.ammo = f.mag; } f.hurt -= dt; }
      // shots
      for (let i = shots.length - 1; i >= 0; i--) { const s = shots[i]; s.t -= dt; s.m.position.x += s.vx * dt; s.m.position.z += s.vz * dt; const x = s.m.position.x, z = s.m.position.z; let gone = s.t <= 0 || !!inBox(x, z, 0, 1.15);
        if (!gone) for (const f of F) if (f.alive && f !== s.by && Math.hypot(f.x - x, f.z - z) < .75) { hurt(f, f === me && s.by.bot ? 14 : 22, s.by); gone = true; break; }
        if (gone) { scene.remove(s.m); shots.splice(i, 1); } }
      // pickups
      for (let i = picks.length - 1; i >= 0; i--) { const p = picks[i]; p.m.rotation.y = t * 2; p.m.position.y = .8 + Math.sin(t * 3 + i) * .15; for (const f of F) if (f.alive && Math.hypot(f.x - p.x, f.z - p.z) < 1.3) { if (p.kind === 'hp') { if (f.hp >= 100) continue; f.hp = Math.min(100, f.hp + 40); } else { f.mag = Math.min(24, f.mag + 4); f.ammo = f.mag; } if (f === me) { o.sfx?.special?.(); A.toast(p.kind === 'hp' ? 'স্বাস্থ্য +৪০' : 'গুলি বাড়ল!', 900); } scene.remove(p.m); picks.splice(i, 1); break; } }
      if (Math.random() < dt * .25 && picks.length < 16) spawnPick(Math.random() < .5 ? 'hp' : 'ammo');
    }
    // draw fighters
    for (const f of F) { const h = f.h; if (!f.alive) { if (h.visible) { h.rotation.x = Math.min(Math.PI / 2, h.rotation.x + dt * 5); if (h.rotation.x >= Math.PI / 2) h.userData.gone = (h.userData.gone || 0) + dt; if (h.userData.gone > 1.5) { h.visible = false; h.userData.gone = 0; } } continue; }
      h.position.set(f.x, 0, f.z); h.rotation.y = f.face; const moving = f === me ? Math.hypot(dir(input).x, dir(input).y) > .1 : f.moving; h.pose(f.hurt > 0 ? 'hit' : 'aim', t, moving ? 1.1 : 0); if (!moving) h.userData.legs.forEach(l => { l.rotation.x = 0; }); }
    // camera: high behind you, looking down
    const tall = innerWidth / innerHeight < .9; camera.position.set(me.x, tall ? 16 : 14.5, me.z + (tall ? 9.5 : 11)); camera.lookAt(me.x, 0, me.z - 1.5);
    A.sun.position.set(me.x + 20, 50, me.z + 15); A.sun.target.position.set(me.x, 0, me.z);
    ring.scale.set(zone.r, 1, zone.r); ring.position.x = zone.x; ring.position.z = zone.z;
    const left = F.filter(f => f.alive).length;
    A.hud(`<b>স্বাস্থ্য <i>${bn(Math.max(0, Math.round(me.hp)))}</i></b><b>গুলি <i>${me.reload > 0 ? 'রিলোড' : bn(me.ammo) + '/' + bn(me.mag)}</i></b><b>বাকি <i>${bn(left)}</i> জন</b><b>কিল <i>${bn(me.kills)}</i></b>${zone.wait > 0 ? `<b>ঝড় <i>${bn(Math.ceil(zone.wait))}</i> সে</b>` : '<b><i>ঝড় আসছে!</i></b>'}`);
    const g = A.map.getContext('2d'), s = 140 / (R + 8), mx = x => 150 + x * s, mz = z => 150 + z * s; g.clearRect(0, 0, 300, 300); g.fillStyle = '#6cbf55aa'; g.beginPath(); g.arc(150, 150, R * s, 0, 7); g.fill(); g.strokeStyle = '#b66bf0'; g.lineWidth = 5; g.beginPath(); g.arc(mx(zone.x), mz(zone.z), zone.r * s, 0, 7); g.stroke();
    if (zone.wait <= 0 || zone.to < zone.r) { g.strokeStyle = '#fff'; g.lineWidth = 2; g.beginPath(); g.arc(mx(zone.tx), mz(zone.tz), zone.to * s, 0, 7); g.stroke(); }
    g.fillStyle = '#fff'; g.beginPath(); g.arc(mx(me.x), mz(me.z), 9, 0, 7); g.fill(); g.strokeStyle = '#17161a'; g.lineWidth = 3; g.stroke();
  });
  reset();
  return { stop: () => A.stop() };
}

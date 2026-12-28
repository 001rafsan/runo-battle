// What counts, how strong everybody is, how the waves grow, what can be won between them. Pure numbers.
export const KIND = {
  rifle: { hp: 100, speed: 3.0, score: 100, dmg: 9, name: 'রাইফেলধারী' }, rusher: { hp: 72, speed: 4.9, score: 120, dmg: 22, name: 'ঝটিকা' },
  gunner: { hp: 330, speed: 2.1, score: 300, dmg: 5, name: 'গোলন্দাজ' }, chief: { hp: 190, speed: 3.1, score: 350, dmg: 12, name: 'সর্দার' }, boss: { hp: 1150, speed: 2.5, score: 2000, dmg: 9, name: 'দস্যুরাজ' },
};
export const LEVEL = { easy: { hp: .85, hit: .62, dmg: .7, name: 'সহজ' }, normal: { hp: 1, hit: 1, dmg: 1, name: 'স্বাভাবিক' }, hard: { hp: 1.15, hit: 1.3, dmg: 1.3, name: 'কঠিন' } };
export const PLAYER = { hp: 100, mag: 12, spare: 60, gap: .20, reload: 1.95, body: 52, limb: 36, head: 170, walk: 3.7, run: 5.7, creep: 1.9, aimWalk: 2.3, jump: 4.7, g: 12.5, melee: 95, reachM: 2.3, nade: 2, focus: 5, slow: .34, slowFor: 4.6 };
// who comes in wave n, in order of coming
export function wave(n, rnd = Math.random) {
  const total = Math.min(34, 5 + Math.round(n * 1.9)), list = []; for (let i = 0; i < total; i++) { const r = rnd(); let k = 'rifle'; if (n >= 2 && r < Math.min(.42, .14 + n * .035)) k = 'rusher'; else if (n >= 4 && r > 1 - Math.min(.16, (n - 3) * .025)) k = 'gunner'; list.push(k); }
  if (n >= 3) list[Math.floor(total * .6)] = 'chief'; if (n >= 7) list[Math.floor(total * .3)] = 'chief'; if (n % 5 === 0) list[total - 1] = 'boss'; return list;
}
export const atOnce = (n, few) => Math.min(few ? 7 : 11, 3 + Math.ceil(n * .8));
export const spawnGap = n => Math.max(.7, 2.6 - n * .16);
export const hpFor = (k, n, lv) => Math.round(KIND[k].hp * LEVEL[lv].hp * (1 + Math.max(0, n - 4) * .045));
// how likely a shot finds the player: distance, movement, cover, wave
export function aimChance({ dist, moving, crouch, wave: n, burst, level, aimed }) { let p = .60 - dist * .017 + Math.min(.16, n * .014); if (moving > 4.6) p *= .48; else if (moving > 1.2) p *= .72; if (crouch) p *= .72; if (burst) p *= .55; p *= .6 + .4 * Math.min(1, aimed); return Math.max(.05, Math.min(.85, p * LEVEL[level].hit)); }
export const UPS = [
  { id: 'mag', name: 'লম্বা ম্যাগাজিন', note: 'প্রতি ভরায় আরও ৪টি গুলি', max: 3 }, { id: 'reload', name: 'চটপটে হাত', note: 'গুলি ভরা ২২% দ্রুত', max: 3 }, { id: 'power', name: 'ভারী বারুদ', note: 'গুলির আঘাত ২০% বেশি', max: 4 },
  { id: 'rate', name: 'মসৃণ বোল্ট', note: 'গুলি ছোড়া ১৮% দ্রুত', max: 3 }, { id: 'life', name: 'শক্ত বুক', note: 'সর্বোচ্চ প্রাণ +২৫, আর এখনই ভরা', max: 4 }, { id: 'heal', name: 'কাঁথার উষ্ণতা', note: 'প্রাণ ফেরে ৪০% দ্রুত', max: 3 },
  { id: 'nade', name: 'বোমার ঝোলা', note: 'হাতবোমা +২, বহন করা যায় আরও ১টি', max: 3 }, { id: 'focus', name: 'ঠান্ডা মাথা', note: 'একাগ্রতা ভরতে ১টি মাথার গুলি কম লাগে', max: 2 }, { id: 'legs', name: 'হালকা পা', note: 'চলাফেরা ৯% দ্রুত', max: 3 }, { id: 'steady', name: 'স্থির হাত', note: 'ধাক্কা ও দুলুনি ৩০% কম', max: 2 },
];
export function offer(have, rnd = Math.random) { const l = UPS.filter(u => (have[u.id] || 0) < u.max), out = []; while (l.length && out.length < 3) out.push(l.splice(Math.floor(rnd() * l.length), 1)[0]); return out; }
// the most a run of this length could honestly be worth; the server asks the same
export function honest(r) {
  const n = v => Number.isFinite(v) && v >= 0, { wave: w, score, kills, heads, shots, hits, time } = r; if (![w, score, kills, heads, shots, hits, time].every(n) || [w, kills, heads, shots, hits].some(v => !Number.isInteger(v)) || w < 1 || w > 400) return false;
  let most = 0, by = 0; for (let i = 1; i <= w; i++) { most += Math.min(34, 5 + Math.round(i * 1.9)); by += 400 * i; } if (kills > most || heads > kills || hits > shots * 2 + kills * 2) return false;
  if (time < (w - 1) * 9 + kills * .32 || shots > time * 11 + 40) return false; return score <= kills * 1250 + by + Math.floor(w / 5) * 9000 + 2000;
}

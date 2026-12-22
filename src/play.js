// What RUNO Battle Zone shows: your health, armour, gun and medkits, who is left, the storm, and heal/hide buttons
import { GUNS } from './engine.js';
import { COL } from './board.js';
const bn = n => String(n).replace(/\d/g, d => '০১২৩৪৫৬৭৮৯'[d]), CN = ['লাল', 'নীল', 'সবুজ', 'হলুদ'];
const LOOTN = { armor: 'বর্ম', med: 'মেডকিট' };
export default {
  tapRolls: false,
  badge: (G, p) => G.alive[p] ? bn(G.hp[p]) : '×',
  made: (G, p) => G.alive[p] && G.kills[p] > 0 && G.kills[p] === Math.max(...G.kills),
  color: (G, p) => COL[p],
  status(G, p, me, on) { if (!G.alive[p]) return 'আউট'; if (on && !G.over) return 'চাল দিচ্ছে'; return GUNS[G.gun[p]].name; },
  score(G, name, me) {
    const g = GUNS[G.gun[me]], left = G.alive.filter(Boolean).length, nextShrink = G.every - ((G.round - 1) % G.every);
    let h = `<b>বেঁচে আছে ${bn(left)} জন</b> · রাউন্ড ${bn(G.round)} · ঝড় ছোট হবে ${bn(nextShrink)} রাউন্ড পরে<br>তুমি (${CN[me]}): ♥${bn(G.hp[me])}${G.armor[me] ? ' · বর্ম ' + bn(G.armor[me]) : ''} · ${g.name} (পাল্লা ${bn(g.range)}, ${bn(g.need)}+ এ লাগে, ক্ষতি ${bn(g.dmg)})${G.meds[me] ? ' · মেডকিট ' + bn(G.meds[me]) : ''}`;
    if (!G.alive[me] && !G.over) h += '<br>তুমি আউট, বাকিদের খেলা দেখো';
    else if (!G.over && G.turn === me) h += G.safe(G.pos[me]) ? '<br>জ্বলজ্বলে ঘরে যাও, বা লাল দাগের শত্রুকে ছুঁয়ে গুলি করো' : '<br><b>তুমি ঝড়ের মধ্যে!</b> নিরাপদ জায়গায় যাও';
    return h;
  },
  buttons(G, me) {
    if (G.over || G.turn !== me) return [];
    const b = G.targets(me).map(q => ({ html: `গুলি: ${CN[q]}<small>${bn(G.needVs(me, q))}+ এ লাগবে</small>`, a: { t: 'shoot', q }, cls: 'red' }));
    if (G.meds[me] && G.hp[me] < G.maxHp) b.push({ label: 'মেডকিট', a: { t: 'heal' }, cls: 'green' });
    b.push({ label: 'লুকিয়ে থাকো', a: { t: 'wait' }, cls: 'alt' });
    return b;
  },
  botWait: () => 700,
  why: () => 'এখন তোমার পালা নয়',
  async show(ctx, p, a, res) {
    const { sfx } = ctx; if (!res) return;
    if (res.t === 'move') { sfx.tick(); if (res.loot) { sfx.special(); const n = GUNS[res.loot]?.name || LOOTN[res.loot]; ctx.say(p, res.kept ? `${n} পেলাম, পুরনোটাই ভালো` : `${n} পেলাম!`, 'joy'); } }
    else if (res.t === 'shoot') { if (res.hit) { sfx.boom(); ctx.say(res.q, res.soak && !res.dmg ? 'বর্মে আটকে গেল!' : `উফ! ${bn(res.dmg)} ক্ষতি`, 'cry'); if (res.crit) ctx.burst('জোরালো!', '#ffe14a'); } else { sfx.no(); ctx.say(p, 'ফসকে গেল!', 'cry'); } }
    else if (res.t === 'heal') { sfx.special(); ctx.say(p, `+${bn(res.h)} জীবন`, 'joy'); }
    else if (res.t === 'wait') ctx.say(p, 'চুপচাপ লুকিয়ে…', '');
    if (res.dead) for (const q of res.dead) { sfx.lose(); ctx.burst('আউট!', COL[q]); ctx.act(q, 'cry', 1.5); await ctx.sleep(400); }
    if (res.storm) ctx.toast(`ঝড়ে ${ctx.name(res.storm.p)}-এর ${bn(res.storm.d)} ক্ষতি`);
    if (res.shrink != null) { sfx.whoosh(); ctx.toast('ঝড় এগিয়ে আসছে: নিরাপদ এলাকা ছোট হলো'); }
    await ctx.sleep(120);
  },
  end(G) { const rows = [...Array(G.n).keys()].sort((a, b) => G.place[a] - G.place[b]).map(p => [p, G.place[p] === 1 ? 'জয়ী' : `${bn(G.place[p])} নম্বর`, `${bn(G.kills[p])} কিল · ${GUNS[G.gun[p]].name}`]); return { rows, goal: 'শেষ পর্যন্ত টিকে থাকো' }; },
};

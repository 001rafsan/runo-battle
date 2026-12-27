// What the menu, the rules page and the cards of RUNO Battle Zone say and look like
const BIG = { L: 'LOOT', S: 'STORM', Z: 'ZONE', W: 'WIN' }, SUB = { L: 'লুট', S: 'ঝড়', Z: 'নিরাপদ এলাকা', W: 'শেষজন' };
// the three fields; action.js knows which place runs each one
export const WORLDS = [
  { n: 5, label: 'ঢাকার রাস্তা', ride: 'মেট্রোর নিচে', title: 'DHAKA', en: 'Metro Street', chip: 'ভেজা রাস্তা, দোকানের আলো, মাথার ওপর মেট্রো', light: ['#c9641a', '#7a35ff'], facts: [['আড়াল', 'বাক্স, ব্যারিয়ার, কন্টেইনার'], ['দৃষ্টি', 'অনেক দূর, লম্বা সোজা রাস্তা'], ['সময়', 'সন্ধ্যা']] },
  { n: 6, label: 'হারানো মন্দির', ride: 'বৃষ্টির বনে', title: 'RUINS', en: 'Lost Temple', chip: 'কুয়াশা, লতা আর ভাঙা দেয়াল', light: ['#1f7a4a', '#7a35ff'], facts: [['আড়াল', 'দেয়াল, পাথর, গাছের গুঁড়ি'], ['দৃষ্টি', 'কম, কাছের লড়াই'], ['আবহাওয়া', 'ঝুম বৃষ্টি']] },
  { n: 7, label: 'পাহাড়ি গ্রাম', ride: 'লণ্ঠনের গলি', title: 'SAKURA', en: 'Lantern Village', chip: 'কাঠের বাড়ি, লণ্ঠন, পাহাড়', light: ['#c93a4a', '#3f8fd0'], facts: [['আড়াল', 'পিপা, ঠেলাগাড়ি, পাথরের দেয়াল'], ['দৃষ্টি', 'মাঝারি, দুপাশে দোকান'], ['সময়', 'দুপুর']] },
];
const look = level => Object.fromEntries(WORLDS.map(w => [w.n, { ...w, facts: [...w.facts, ['লড়াই', level]] }]));
export default {
  // the menu's mood (vibe.js)
  vibe: { name: 'battle', motif: 'smoke', start: 'নামো', order: WORLDS.map(w => w.n), vars: { hot: '#c8e23a', ink: '#14180a', r: '2px', skew: '-8deg', track: '0em' }, keys: [['WASD', 'হাঁটা'], ['Shift', 'দৌড়'], ['মাউস', 'তাক ও গুলি'], ['C', 'বসা'], ['R', 'গুলি ভরা'], ['1-3', 'অস্ত্র'], ['Esc', 'বিরতি']] },
  key: 'battle', tag: 'BATTLE', top: 'LAST · STANDING', piece: 'লড়াই',
  showcase: [['r', 'L'], ['p', 'S'], ['g', 'Z'], ['y', 'W'], ['b', 'L'], ['p', 'Z'], ['r', 'S'], ['g', 'W'], ['o', 'L'], ['x', 'back']],
  toss: [['r', 'L'], ['p', 'S'], ['g', 'Z'], ['y', 'W'], ['b', 'S'], ['o', 'L'], ['p', 'W'], ['g', 'Z']],
  face(g, c, v, K) { K.card(c, BIG[v] || v, v, SUB[v] || ''); },
  labels: Object.fromEntries(WORLDS.map(w => [w.n, w.label])), foe: Object.fromEntries(WORLDS.map(w => [w.n, [1]])), modes: Object.fromEntries(WORLDS.map(w => [w.n, w.ride])),
  look: { classic: look('১০ জন, শেষ জন জেতে'), quick: look('৬ জন, ঝড় দ্রুত') },
  variants: {
    classic: { name: 'ক্লাসিক', cards: '১০ জন, ধীরে ঝড়।', last: ['জয়', 'শেষ পর্যন্ত টিকে থাকো।'], word: 'BATTLE' },
    quick: { name: 'দ্রুত', cards: '৬ জন, দ্রুত ঝড়।', last: ['জয়', 'শেষ পর্যন্ত টিকে থাকো।'], word: 'BATTLE' },
  },
  rules: `<li>দশজন প্যারাশুটে নামে, শেষ পর্যন্ত যে টিকে থাকে সে জেতে। তিনটা মাঠ: <b>ঢাকার রাস্তা</b>, <b>হারানো মন্দির</b>, <b>পাহাড়ি গ্রাম</b>।</li>
<li><b>কম্পিউটারে</b>: WASD হাঁটা, Shift দৌড়, Space লাফ, C বসা, মাউসে তাকানো, <b>বাঁ ক্লিক</b> গুলি, <b>ডান ক্লিক</b> তাক, R গুলি ভরা, ১-৩ বা চাকা ঘুরিয়ে অস্ত্র বদল, Esc বিরতি।</li>
<li><b>ফোনে</b>: বাঁয়ে স্টিকে হাঁটা (পুরো ঠেললে দৌড়), স্ক্রিন টেনে তাকানো, ডানে গুলি, তাক, লাফ, বসা, ভরা, অস্ত্র। গুলি কাছের শত্রুর দিকে একটু ঝুঁকে যায়।</li>
<li><b>আড়াল</b>: বাক্স, দেয়াল, গাড়ির পেছনে দাঁড়ালে গুলি লাগে না। বসলে নিশানা ভালো হয়, দৌড়ালে খারাপ। মাথায় লাগলে দ্বিগুণ।</li>
<li><b>কুড়াও</b>: জীবনের বাক্স (+৪০), বর্ম (+৫০), শটগান (কাছে ভয়ানক), দূরপাল্লার রাইফেল (দূরবিন সহ)। হারানো শত্রুর কাছেও কিছু পড়ে থাকে।</li>
<li><b>বেগুনি ঝড়</b> দুদিক থেকে চেপে আসে। ওপরের ফিতায় সাদা ঘরটা পরের নিরাপদ জায়গা। ঝড়ের ভেতরে জীবন কমতে থাকে, বর্ম কাজ করে না।</li>
<li class="rm">ক্লাসিক: ১০ জন, ঝড় ধীরে।</li><li class="rc">দ্রুত: ৬ জন, ঝড় তাড়াতাড়ি।</li>`,
};

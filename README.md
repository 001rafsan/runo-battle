# RUNO · শেষ শো (The Last Show)

Dusk in Nilgonj. Raiders pour into the old square from four streets, the whole neighbourhood is inside the cinema, and you
are the last guard. An endless first-person fight in the browser, on phones (landscape) and computers.

Play: https://001rafsan.github.io/runo-battle/

**How it plays**

- Waves that grow: riflemen, rushers with blades, machine gunners, captains with a whistle, a warlord every fifth wave.
- A bolt rifle with a stripper clip, rifle-butt blows, grenades, cover, crouching, sprinting, jumping.
- Five shots in the head charge *Focus*: time slows down for a moment.
- After each wave choose one of three improvements for the rest of the run.
- Three difficulties, Bengali and English, a leaderboard whose results the server checks.
- Mouse and keyboard, touch, or a gamepad. The picture adjusts itself to slower machines.

**How it is made**

- `src/np/`: `battle.js` (rules, waves, raiders' thinking; no graphics, tested in Node), `world.js` (the square), `people.js`,
  `pose.js`, `foe.js` (raiders and how they fall), `gun.js` (arms and rifle), `fx.js` (fire, smoke, tracers, holes), `post.js`
  (film look), `audio.js` (every sound and the drum music are made in the browser), `ui.js`, `input.js`, `main.js`.
- `art/`: the Blender and Python scripts that build the town, bake its light, paint the people and burn the fire.
- `server/`: rooms for the older game and the checked leaderboard, one Cloudflare Worker with a Durable Object.

**The older game** (three fields and the board game with online rooms) is still here: open `classic.html` or choose it in the menu.

```
npm install
npm run dev
npm test
npm run deploy
```

People: Microsoft Rocketbox Avatars (MIT). Surfaces, props, sky: Poly Haven (CC0). Fonts: SIL OFL. Full texts: `public/licences.txt`.

# RUNO Battle Zone (রণক্ষেত্র)

A 3D last-one-standing fight that opens straight from the menu: ten people come down on parachutes, a violet storm closes in
from both ends, one is left. There is also a board game version on the RUNO table for online rooms.

**The three fields**

- **Metro Street**: a wet Dhaka street at dusk under the metro line, with shop lights, rickshaws, crates, barriers and containers.
- **Lost Temple**: a paved way through a rain forest, broken walls, stone gates, short sight.
- **Lantern Village**: wooden houses on a mountain road, barrels, carts, low stone walls.

**How it plays**

- Over the shoulder: walk, run, crouch, jump, aim. Covers stop bullets. A shot in the head counts double.
- Rifle from the start; a shotgun and a long rifle with a scope lie about, together with health and armour.
- The other fighters look for cover, fight each other, reload, retreat when hurt and run from the storm.
- Classic: ten fighters. Quick: six, and a faster storm. Phones get a stick, round buttons and a little help with aiming.

The fight is in `src/zgame.js`, covers, guns, parachutes and the storm in `src/zset.js`, sounds in `src/zsound.js`, the places in
`src/w*.js`, the people in `src/human.js` and `src/moves.js`. Players here are bots; the 3D fight is not online.

**The board game (online rooms)**: 2, 3 or 4 players on a shrinking 7x7 map. Move, open crates, shoot with one die, heal; the storm
takes a ring every few rounds.

Play: https://001rafsan.github.io/runo-battle/

```
npm install
npm run dev
npm test
npm run deploy
```

The title font is Black Ops One (SIL Open Font License, `public/fonts/title-LICENSE.txt`).

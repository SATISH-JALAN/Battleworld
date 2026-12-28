# Battleworld guide

An unofficial fan guide to Battleworld from Marvel's *Secret Wars* (2015). Not affiliated with or endorsed by Marvel or Disney.

Start with `CLAUDE.md` for the rules and `docs/` for the plan. The choices behind the app are in `docs/research/decision.md`.

## Run it

You need Node 24 and Chrome. The first time, run `npm install`.

| Command | What it does |
| --- | --- |
| `npm run dev` | Opens the app on this computer, `http://localhost:5173/` |
| `npm run phone` | The same, and prints an address for phones on your Wi-Fi |
| `npm run build` | Checks types and data, runs the tests, writes the finished site to `dist/` |
| `npm run preview` | Serves `dist/` |
| `npm run smoke` | Plays whole visits in Chrome and measures the slowest frame |

Useful addresses:

| Add to the address | Result |
| --- | --- |
| `?domain=greenland` | Opens on that domain |
| `?domain=greenland&enter&skip=comic` | Goes straight to the ground |
| `&moment=7` | Starts beside the seventh moment |
| `?quality=phone` or `?quality=laptop` | Forces a quality setting |

## Where things are

| Folder | What is in it |
| --- | --- |
| `data/` | Every fact shown to visitors, with its source |
| `src/config.ts` | Speeds, distances, light and quality numbers |
| `src/planet/`, `src/engine/`, `src/book/`, `src/explore/` | Planet, drawing, guidebook, walking |
| `src/domains/greenland/` | Everything only Greenland needs |
| `scripts/human/` | Rebuild the people: Hulks, Doc Green, the Red King, Steve Rogers and the sea Hulk |
| `scripts/sculpt/`, `scripts/blender/`, `scripts/bake/` | Rebuild the creatures, models, textures, land and sky |
| `scripts/dev/` | Take pictures of the running app and measure its speed |

## Rebuild the characters

1. **People:** `bash scripts/human/make.sh hulk out.jpg face body back` rebuilds one person and saves three studio pictures. Names: `hulk`, `doc_green`, `red_king`, `gladiator`, `sea_giant`. Allow about two minutes. Shapes, clothes and colours are recipes in `scripts/human/people.py` and `sea.py`. [scripts/human/README.md](scripts/human/README.md) explains each step.
2. **Creatures:** `SCULPT=1 bash scripts/sculpt/build.sh dinosaur bull worm snapper`. Their shapes are in `scripts/sculpt/cast.py`. Allow about a minute each.
3. `node scripts/bake/pack_people.mjs hulk worm` makes the laptop and phone versions. Always run it after step 1 or 2.
4. **The wall of skulls:** `SCULPT=1 bash scripts/sculpt/build.sh skull skull_old`, then `node scripts/bake/pack_skulls.mjs`.
5. `node scripts/dev/plates.mjs` redraws the guidebook pictures. It needs `npm run dev` running.

To look at them in the real scene, with `npm run dev` running:

- `node scripts/dev/people.mjs out.jpg laptop hulk_face,steve,king` takes close-ups. Use `phone` for the phone version. `steve@1.5@4` looks from further round, four seconds in.
- `node scripts/dev/film.mjs out.jpg laptop worms` takes a strip of frames. Also `sea`, `bulls` and `roar`.

Who stands where is in `src/domains/greenland/castlist.ts`. Names and roles come from `data/`.

## Rebuild the rest of the art

1. `blender -b -P scripts/blender/models.py` rebuilds the models.
2. `node scripts/bake/pack_models.mjs` makes them small. Always run it after step 1.
3. `python scripts/bake/terrain.py` and `python scripts/bake/sky.py` rebuild the land and sky. Allow about a minute and two minutes.
4. `python scripts/bake/materials.py` rebuilds the close-up ground, rock, bark and metal pictures. Allow about a minute. Then redraw the guidebook pictures.

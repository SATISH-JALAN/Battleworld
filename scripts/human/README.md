# How the people are made

Written recipes in, game models out. Nobody is drawn or modelled by hand, and nothing comes from a comic, a film, a photograph of an actor or another person's model of a character.

| Step | File | What it does |
| --- | --- | --- |
| 1 | `body.py` | Loads a real human body (MakeHuman's base mesh and its shape library, CC0) and bends it into a relaxed stance |
| 2 | `people.py`, `sea.py` | The recipes: how each figure differs from an average man, what the skin is like, what they wear |
| 3 | `skin.py` | Carves frown lines, folds and veins; makes the pattern of pores |
| 4 | `wardrobe.py` | Cuts clothes and armour to fit that body |
| 5 | `wear.py` | In Blender: lets the cloth fall, thickens leather and metal, works out soft shadows |
| 6 | `finish.py` | Paints the skin, eyes, hair and clothes into pictures and writes one model file |
| 7 | `portrait.py` | In Blender: photographs the result, so somebody can look at it |
| 8 | `../bake/pack_people.mjs` | Makes the laptop and phone versions, each with a light copy for far away |

## Build one figure

```
bash scripts/human/make.sh hulk hulk.jpg face chest back
node scripts/bake/pack_people.mjs hulk
```

Names: `hulk`, `gladiator` (Steve Rogers), `doc_green`, `red_king`, `sea_giant`. A full build takes one to three minutes.
Views: `face turn side body back low wide eyes chest high`.

- Eyebrows: `hairs=330` in a recipe grows them hair by hair. Without it a flat picture is used, which is fine from further away.
- Hands have thumb bones, so a closed fist looks closed. The poses are in `src/domains/greenland/acting.ts`.
- Changed only colours or hair? `SKIP_WEAR=1 bash scripts/human/make.sh hulk ...` skips the cloth.
- Changed the body or face? Delete `scripts/bake/raw/people/<name>/shape.pkl` first, as the shape is kept there.
- To see them in the real scene: `npm run dev`, then `node scripts/dev/people.mjs out.jpg laptop hulk_face,steve_face`.
- After any change, redraw the intro's pictures: `node scripts/dev/plates.mjs`.

Animals and plants are sculpted as clay instead: `scripts/sculpt/cast.py`, built with `SCULPT=1 bash scripts/sculpt/build.sh bull`, then packed with `node scripts/bake/pack_people.mjs bull`. A creature can also return `coat` (how long the hair is at each point, for fur) and `dry` (how dull the hide is).

## What you need

Blender 5.3, Python 3.12 with numpy, scipy, numba and opencv, and these CC0 downloads unpacked in `scripts/bake/raw/makehuman/`:

| Folder | File | From |
| --- | --- | --- |
| `system/` | `makehuman_system_assets_cc0.zip` (281 MB) | https://static.makehumancommunity.org/assets/assetpacks.html |
| `skins02/` | `skins02_cc0.zip` (76 MB) | the same page |
| `mpfb/` | the `master` archive (45 MB) | https://github.com/makehumancommunity/mpfb2 |

From the last one we use only the data files, which are CC0. Its program code is GPL and is not used.

## Rules for a new figure

- The name, the role and the look must come from `data/`. If the data does not say, leave it out.
- Study several pictures for general traits (a heavy brow, a wide jaw), then write our own numbers. Never trace one picture, copy an actor's face, or add a published emblem.
- Everyone wears clothes.

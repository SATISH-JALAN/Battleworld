# Filming a story

Turns the story shots the app draws live into real rendered film clips. The camera, the acting and the staging stay exactly the same: the app writes them down, Blender films them.

```
npm run dev                                  # the app must be running for the first step
node scripts/film/takes.mjs                  # camera, bones and scenery of every shot -> scripts/film/raw (not kept in the project)
python scripts/film/sky.py                   # the sky, once
blender -b --factory-startup -P scripts/film/rocks.py   # detailed stones, once
python scripts/film/make.py preview          # three frames of each shot, to look at
python scripts/film/make.py film             # everything -> public/assets/film/greenland
```

`make.py film mines` or `make.py film mines_captive` does one chapter or one shot. A finished clip is skipped. To film one again, name it and add `redo=1`. The old clip stays until the new one is ready.

| File | What it does |
| --- | --- |
| `takes.mjs` | asks the app (`demo.html`) for every frame of a shot |
| `ground.py` | ground whose cracks, footprints and grit are real shapes near the lens |
| `stage.py` | short ways to write materials, and the haze |
| `people.py` | skin, hair strands, stubble, eyes, armour |
| `creatures.py` | hides, scales and fur |
| `setting.py`, `extras.py` | ground colours, stones, plants, buildings, water, lightning, magic light |
| `look.json` | light, haze and brightness, per shot where needed |
| `shoot.py` | one shot in Blender: sets the lens opening by itself, then takes every frame |
| `grade.py` | lens glow, colour, grain, then two video files (AV1, and H.264 for older browsers) |
| `fall.py` | how somebody goes down when they are hit, and how Doc Green changes. The app fades people into light there, which looks wrong on film |
| `make.py` | runs all of it, one shot after another |

## Domains that are only watched

Nothing in the app stages these, so the film scripts do. `story=the_shield` or `story=dystopia` chooses one.

| File | What it does |
| --- | --- |
| `<domain>_plan.py` | the camera of each shot |
| `<domain>_land.py` | the ground, for `ground.py` |
| `worlds/<domain>.py` | everything that stands on it. People borrow movements recorded for Greenland |
| `rocky.py`, `shield_land.py` | stone plates, and the wall made of them |
| `ruins.py` | whole concrete buildings, then a field of damage that breaks them. Studied from photos of Hashima, Homs and Aleppo |

```
python scripts/film/shield_land.py     # the wall, once
python scripts/film/ruins.py           # the buildings, once
python scripts/film/shield_plan.py && python scripts/film/make.py film story=the_shield
```

### Most domains: one kit

The main story (`secret_wars`) has its own files: `saga_words.py` (chapters, pictures, lines and their sources), `saga.py` (what each picture shows), `saga_plan.py` (writes the story file and the plans), `saga_check.py` (finds missing parts, people and poses in a second), `worlds/saga.py` (its places and lights) and `worlds/acting.py` (poses, walks, looks and talk for its people).

`domains.py` and `domains_more.py` describe every other domain in a few lines a shot, using parts from `worlds/kit.py`: towns, castles, halls, caves, forests, airfields, smoke, crowds.

```
python scripts/film/kit_plan.py marville                  # after changing its lines
python scripts/film/make.py film story=marville
python scripts/film/ready.py marville                     # shows it in the app
```

- **Match clothes to the time.** People 0-13 wear robes. People from 100 wear today's clothes: 100-105 children, 110-119 adults, 114 and 115 in a long coat (`watchers.py`, `TODAY`). On a street give them `up=0.05`, or their shoes sink into it.
- **Match houses too.** `village`, `west`, `mud`, `hut`, or `home` for a modern family house. `suburb()` is a whole road of those.
- If the comics' look is not recorded, show the person from behind, far away or in shade.

### The main story's own tools

- After every change in `saga.py`, run `python scripts/film/saga_plan.py <chapter or shot>`. Never plan a shot again while it is being filmed.
- **Fast hands are filmed in full.** `shoot.py` measures how far every body part moves on the picture and adds real frames where it is more than 7 pixels. The list is in `raw/<shot>/frames.json`.
- **Clothes that stretch from the hand to the hip** when an arm lifts are let go by `worlds/letgo.py`. It touches only cloth that really stretches.
- **A mountain** in the ground: `peak=[(x, z, how far it reaches, height, foot)]` in the shot's land.

## Time and memory

- A frame takes 2 to 6 seconds on an RTX 3050 laptop. All of Greenland takes about 4 hours.
- **Slow shots are filmed at every second frame.** `grade.py` works out the frame between from how each spot moves. Tested against really filmed frames: the average difference was 0.3 levels out of 255, less than the picture's own grain. Fast action, water, insects and falling stone are always filmed in full. `make.py` decides, from how fast people move across the picture.
- Saving a clip runs beside the next shot's filming when more than 5 GB can still be asked for. The heavy steps in `grade.py` are compiled with numba (about 0.3 seconds a frame, 1.1 before); the first run after a change compiles for some seconds.
- One film at a time. Two at once ran out of graphics memory and were slower in total: 6 to 9 seconds a frame each, against 2.7 alone.
- **People were the slow part.** Their skin was smoothed again for every frame. It is now smoothed once, when they are loaded (`body()` in `worlds/saga.py`): 16 seconds a frame became 4. Pictures on people far away are made smaller, hair has fewer points far away, and combed hair is kept in `raw/hair`.
- "Out of GPU memory" mostly means Windows itself has run out of memory, not the card. `make.py` waits and tries again by itself. `shoot.py` with `stats=1` lists what is heavy, and `weigh=1` tells what each part costs.
- **Faces:** every main person gets a soft lamp beside the lens (`actors(..., key=0.3)`). Give more against a bright sky, `key=0` for none.
- Look at three small pictures of a shot (`preview`, half a minute) before filming it (10 minutes).
- Close other heavy programs. With less than about 6 GB free, frames take three times as long.
- Stopped halfway? Run the same command again. Finished frames are kept.

`public/assets/film/<story>/clips.json` lists the finished clips. The app plays a clip when there is one, and draws the shot live when there isn't.

Everything in these clips is our own: our models, our staging, our angles. No film frames, no published art, no actor's face.

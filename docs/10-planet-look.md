# 10. The planet: look and build

**A working version is in `planet/`.** Start from it. Do not rebuild it from scratch. This file explains why it looks as it does, how to change it, and how to move it into the main app.

## Reference

Satish supplied a still and a 15-second clip of the planet from *Avengers: Doomsday*. We match its **mood and physical logic**. No frame of the film is used or shipped.

**Geography is from the comic.** Each domain sits where the map in *Secret Wars* #2 puts it, approximately, with Greenland across the north and the Shield in the south. The outlines, terrain, seas and gaps are our own drawing. The film's planet has black chasms, and the comic's map has seas. We show both.

## What makes that image work

| Seen in the reference | Rule for us | Where it lives |
| --- | --- | --- |
| Land is broken into slabs that don't match | Every domain is a torn slab built around one or more seed points | `illustration.globe.seeds` |
| Black chasms between slabs, some hairline, some huge | Chasm width varies from a crack to a void wider than a domain | gap width in `bake.c` |
| Slabs have thickness and torn rims | Rims are raised, and rock walls show vertical scoring before going black | wall zone in `bake.c` |
| Weather stops at the cuts | Clouds belong to one slab. They stretch along it and never cross a chasm | cloud layer, per-domain rotation |
| Very bright clouds beside true black | High contrast. Do not lift the blacks | final tone curve in the shader |
| Strong light from the upper left, with over half the globe dark | The sun stays fixed to the camera, not to the planet | `sunHome` |
| Thin cyan rim with green bleeding past it | Two separate glows: tight cyan, loose uneven green | atmosphere shell |
| Tiny orange and white lights on the dark side | City grids, scattered fires, lava cracks | lights map |
| Green glow inside certain cracks and patches | Doom's power shows in some chasms, never all of them | `vein` in the shader |
| At the end, green spreads over a slab | The **Pulse**: a green wave crossing the planet | `pulse` uniforms |
| The shot opens tight on the bright limb, then pulls back | The opening camera move does the same in 5.5 seconds | `intro` |
| Almost no stars | About 70 faint stars in total | star points |

## Colour

| Part | Value |
| --- | --- |
| Space | `#000000` to `#020304` |
| Cloud in sun | near white, slightly cool |
| Air near the limb | teal, about `#1FA8C7` |
| Rim | cyan, about `#4DF2FF` |
| Doom's light | `#0DF252`, only in chasms, the outer halo and the Pulse |
| Grazing sunlight | warm orange, only along the day-night line |
| Ground | muted natural colour with 26% of the domain's own tint |

If it starts looking like a toy globe, the tint is too strong or the clouds are too thin.

## Files

```
planet/
  index.html        the working globe: Three.js, one page, no build step
  domains.json      small copy of the domain fields the globe shows
  sync.py           refreshes that copy from data/domains.json
  textures/         4k set for desktop, 2k set for phones, plus ids.png
  bake/
    export.py       data/domains.json -> domains.txt
    bake.c          makes every map from domains.txt
    pack.py         raw maps -> web textures (needs opencv-python, numpy)
```

Run it locally from `planet/`: `python3 -m http.server 8000`, then open `http://localhost:8000`. Opening the file directly will not work, because browsers block the data files.

### The maps

| File | Red | Green | Blue |
| --- | --- | --- | --- |
| `color` | ground colour | | |
| `relief` | slope, east-west | slope, north-south | height |
| `masks` | cloud | distance to the nearest edge, 0.5 = the edge | land = 1, chasm = 0 |
| `lights` | light colour | | |
| `ids.png` | domain number 1-41 | same | same |

All maps are equirectangular. Longitude -180 is at the left edge and north is at the top. The direction formula shared by the baker and the page is:

`x = cos(lat) * cos(lon)`, `y = sin(lat)`, `z = -cos(lat) * sin(lon)`

## Change the planet

1. Edit `illustration` or `sea` in `data/domains.json`. Move a domain only to match the comic's map better.
2. From `planet/bake`:

```
python3 export.py
gcc -O3 -march=native -ffast-math -fopenmp bake.c -o bake -lm
mkdir -p raw && ./bake 4096 raw/
python3 pack.py 4096 raw ../textures
python3 ../sync.py
```

| To do this | Change |
| --- | --- |
| Move or resize a domain | its `seeds`: latitude, longitude, relative size |
| Give it a longer or odder shape | add another seed |
| Change the seas | `sea`, same format |
| Change its terrain | `illustration.surface.biome_a`, `biome_b` |
| More or less weather | `illustration.surface.cloud`, 0.1 to 0.95 |
| More city lights | `illustration.surface.lights`, 0 to 1 |
| Raise it above its neighbours | `illustration.surface.lift`, 0 to 1 |
| Widen all chasms | the `gw` lines in `bake.c` |

Changing one domain slightly moves its neighbours' edges, because they share borders. Check the whole globe afterwards.

Biomes: `desert`, `jungle`, `ocean`, `temperate`, `city`, `volcanic`, `ice`, `crystal`, `dead`, `metal`.

## Behaviour already built
- Drag with inertia, pinch and wheel zoom, arrow keys, plus and minus, Escape
- Hover label, tap to fly to a domain, tap space to return
- Searchable list of all domains
- Eight-stop guided tour, and a spoiler control on each card
- Picking by one lookup in `ids.png`, with no second render
- The Pulse starts at a chosen domain, and at Doomstadt every 20 seconds when idle
- Sun swings toward the front when a domain is chosen, so dark-side domains can be read
- Reduced-motion mode: no opening move, no drift, no Pulse, instant travel
- 2k textures and a lighter mesh on small screens

## Still to build
1. **The dive.** `choose()` flies close but stops in orbit. Add a second click or an "Enter" button that continues down through cloud. See `07-technical.md`.
2. **Enter button** on finished domains.
3. **Progress glow** on domains the visitor has completed.
4. **Sound.**
5. **Level of detail near the ground.** At the closest zoom the shader adds fine noise. Below that, cloud must cover the swap to the real domain.

## Move it into the main app
- Keep the shader code and maps. Wrap the page's state in `src/planet/` with the same names.
- Expose `choose(id)`, `leave()`, `pulse(id)` and an `onArrive` event to the flow machine.
- Free all planet textures only after the domain's first frame is on screen, and reload them during the exit cloud.
- Convert maps to KTX2. Keep `ids.png` lossless and unfiltered, or picking will break at the borders.

## Acceptance checks
- [ ] A person who saw the film recognises the mood within two seconds
- [ ] No landmass outline is copied from the film or traced from the comic's map
- [ ] Neighbours match the comic's map
- [ ] No cloud crosses a chasm
- [ ] At least a third of the visible globe is close to black in the resting view
- [ ] Every domain can be found, and choosing it centres the right slab
- [ ] The Shield reads as built, not natural
- [ ] 30 fps on a mid-range Android phone, 60 fps on a laptop. **Not yet measured on real devices**
- [ ] It still looks good with the label layer hidden, for screen recordings

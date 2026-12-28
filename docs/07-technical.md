# 07. Technical plan

## Stack

| Job | Choice | Why |
| --- | --- | --- |
| Language | TypeScript, strict | Data-heavy project |
| Build | Vite | Fast, static output |
| 3D | Three.js with React Three Fiber | Scene and interface share one codebase |
| Physics | Rapier (WASM) | Character controller and good speed |
| State | Zustand | Small; can be read outside React |
| Validation | Zod | Checks JSON at build and load |
| Audio | Web Audio through Howler | Mobile unlock handled |
| Tests | Vitest, Playwright | Logic and smoke tests |
| Hosting | Any static host with a CDN | No backend in version one |

Install current stable versions that work together and commit the lockfile. Target WebGL 2. Treat WebGPU as an optional extra.

**Per-frame rule:** never set React state every frame. Game logic runs in a fixed 60 Hz step outside React and changes objects directly.

## Folders

```
src/
  app/          entry, routing, error screens
  state/        flow machine, settings, saves
  engine/       loop, input, camera, physics, assets, audio, quality
  planet/       globe, borders, picking, atmosphere, dive
  comic/        book, page curl, panels, balloons, ink shader, live last panel
  domains/
    loader.ts   loads any domain package by id
    greenland/  terrain, places, creatures, scene setup
  explore/      places, moments, life, story trail, map, progress
  characters/   player, echoes, crowds
  ui/           title, orbit labels, HUD, map, settings, share card
  data/         schemas and generated types
data/           JSON from this pack
public/assets/  compressed models, textures, sound
```

## Flow machine

`boot -> title -> orbit -> diving -> comic -> roaming -> leaving -> orbit`

Extra states: `paused`, `trial`, `error`. Only one system owns the camera at a time: orbit controls, dive, comic or player. Each handover blends position, rotation and field of view for at least 0.4 s.

## Planet
**Built.** See `planet/index.html` and `10-planet-look.md`.

- A single sphere mesh moved in and out by a height map, with one custom shader.
- Every map is baked offline from `data/domains.json`, so the shapes cost nothing at run time.
- Picking is a lookup in `ids.png`, held in memory. Do not add a second picking render.
- The land south of the Shield belongs only to the three `beyond_shield` domains.
- The sun follows the camera. Rotate the planet, not the camera, to look around.

## Dive
1. On hover: start downloading the domain's core package.
2. On click: lock input and follow a curve toward the surface.
3. Fill the view with cloud. Swap scenes there and shift the origin to the domain's local coordinates.
4. Break through the cloud into the opening comic book.

The planet and the domain never need to share a coordinate scale.

## Story films
- Each shot is a silent clip in `public/assets/film/<story>/`, as AV1 and as H.264 for browsers without AV1. `clips.json` lists them.
- Two video players take turns: one plays while the next clip loads. Only those two are ever loaded, so the size of a whole film never has to be downloaded at once.
- A missing or late clip is not an error. A walkable domain draws that shot live, and a film-only domain shows the globe.
- The code is in `src/story/`. How clips are made: `docs/14-story-films.md`.

## Domain package contract

```ts
interface DomainPackage {
  id: string;                     // matches domains.json
  loadCore(): Promise<void>;      // terrain, sky, player area
  loadRest(): Promise<void>;      // life, details, moments
  createScene(ctx: DomainContext): DomainScene;
  comic: Comic;                   // see docs/12-intro-comics.md
  places: Place[]; moments: Moment[]; life: Life[];   // from data/<id>.json
  spawn: { position: [number, number, number]; yaw: number };
  dispose(): void;                // must free all GPU memory
}
```

## Budgets (targets, not measurements)

| | Mid-range Android | Laptop |
| --- | --- | --- |
| Frame rate | 30 fps steady | 60 fps |
| Draw calls | 150 | 400 |
| Triangles on screen | 300k | 1.5M |
| Texture memory | 150 MB | 500 MB |
| Download to orbit | 3 MB (2k maps are about 2 MB) | 8 MB (4k maps are about 7 MB) |
| Greenland core / total | 8 / 25 MB | 8 / 40 MB |
| Planet visible | 5 s on 4G | 2.5 s |
| Story film, only while it is watched | about 1.2 MB a shot, 45 MB for all of Greenland | the same |

How to stay inside them:
- Instance rocks, plants and crowds. Use merged static geometry by 100 m tile.
- Use glTF with Meshopt and KTX2 textures.
- Use one shadow-casting light. Bake or fake the rest.
- Hide distance with fog. Generate terrain from a height function plus a few hand-placed features.
- Step quality down automatically: resolution scale, particles, shadows, then draw distance.

## Tests
- **Unit:** place discovery, moment order, spoiler prompt, save upgrades, domain lookup from a point on the sphere.
- **Data:** all JSON matches its schema, every id reference exists, and **every statement has a source**. The build fails if one is missing.
- **Smoke:** title to roaming with no console errors, on desktop and phone sizes.
- **Leaks:** enter and leave Greenland 10 times; geometry and texture counts return to the starting level.

Add development-only links such as `?domain=greenland&skip=comic&moment=6` and a `window.__battleworld` object for testing state.

## Privacy and safety
No tracking cookies, no third-party ads and no personal data. If analytics are added, use anonymous totals only and ask first.

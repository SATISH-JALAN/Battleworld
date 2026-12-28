# Technology research

Researched on 25 December 2026. Version numbers were read from the npm registry that day. `docs/14-research-and-blender.md`, which the request pointed to, is not in the project pack, so the method here is my own: official docs first, then the package registry, then measurements on this laptop.

## Short answer

Keep Three.js, TypeScript, Vite, Vitest and Playwright. **Drop React Three Fiber, React, Zustand, Rapier and Howler.** Keep Zod, but only for tests and builds. Stay on WebGL 2. Do the expensive work (erosion, clouds, long shadows, models) before release, in Blender and Python, so phones only have to show it.

## What I would change from `docs/07-technical.md`

| Job | Suggested in 07 | My choice | Why |
| --- | --- | --- | --- |
| 3D | Three.js + React Three Fiber | **Three.js 0.188 alone** | The planet is already plain Three.js with its own shaders. 07 also bans React state in the frame loop, which removes most of what R3F gives. R3F 10, its WebGPU version, is still beta |
| Interface | React | **Plain TypeScript and HTML** | The working planet's cards, list and tour are plain HTML already. The screens are few and small |
| Renderer | WebGL 2, WebGPU optional | **WebGL 2 only for now** | The official manual still calls WebGPURenderer experimental, and it cannot run `ShaderMaterial` or `onBeforeCompile`, which the planet uses. The same manual recommends WebGLRenderer for pure WebGL 2 apps |
| Physics | Rapier (WASM) | **A height lookup and round obstacles** | Explore mode only has walking, jumping and wading. The ground is one height map, so its height is a direct lookup. No engine to download |
| State | Zustand | **A small typed flow machine** | About ten states with clear rules. Easy to test |
| Validation | Zod at build and load | **Zod at build and test only** | The data ships with the app, so checking it on every visitor's phone adds download for nothing |
| Audio | Howler | **Web Audio directly** | Howler's last release is from September 2023. Our sound is generated in code, so there are no files to play and no licences to track |
| Textures | KTX2 | **WebP now, KTX2 later** | KTX2 uses less graphics memory. Our set fits the budget without it, and it needs an extra encoder |
| Models | glTF with Meshopt | **Same** | Current and well supported |

## The parts, one by one

### Rendering
- Three.js r188 was released on 21 December 2026 ([releases](https://github.com/mrdoob/three.js/releases)).
- The manual says WebGPURenderer is "still in an experimental state", falls back to WebGL 2 by itself, and does not support `ShaderMaterial`, `RawShaderMaterial`, `onBeforeCompile` or `EffectComposer` ([manual](https://threejs.org/manual/pages/webgpurenderer.html), read 25 December 2026).
- WebGPU itself is in all major browsers, but on Android it needs Android 12 and a Qualcomm or ARM GPU in Chrome 121 or later ([web.dev](https://web.dev/blog/webgpu-supported-major-browsers), November 2025).
- React Three Fiber: 9.8.2 is stable, 10.0.0-beta.1 is the WebGPU version ([release notes](https://newreleases.io/project/npm/@react-three/fiber/release/10.0.0-beta.1)).
- Alternatives checked: Babylon.js 9.40 and PlayCanvas 2.25 are both current. Moving would mean rewriting the planet's shaders for no visible gain.

**When to look again:** when the manual drops the word "experimental". The planet's shaders would then need porting to TSL.

### Realistic ground
- One height map for the whole domain, shaped by simulated rain and rivers, then cut into tiles with four levels of detail.
- Four close-up materials (sand, rock, forest floor, mud) blended by height and slope, and sampled at two scales to hide repeats.
- Full random tiling looks better, but one user measured a 30-35% slowdown in Godot ([godotshaders.com](https://godotshaders.com/?p=7774)). Two-scale sampling is the cheaper trade.
- [three-landscape](https://github.com/nwpointer/three-landscape) does similar blending. We need only a small part of it.
- Added 26 December 2026: wind ripples in the sand are random waves limited to one width and one direction, so they fork and join as real ones do. Mountains far away get their own simulated rain, and the smallest gullies are drawn while the app runs.
- The mud houses show rows of brick where the plaster has fallen off. The bricks are drawn by the wall's shader, so they need no extra picture. The fortress and the houses share that shader.

### Realistic sky and light
- Clouds are ray-marched once, offline, into a sky picture. The same picture lights the scene and colours the distant haze, so everything agrees.
- Long mountain shadows are also computed offline. Only shadows near the visitor are live.
- Faces in shade get a soft light from the visitor's side, the way a photographer uses a white reflector. It fades out where the sun already reaches.

### Models: Blender 5.3
- Blender 5.3 came out on 10 November 2026 ([Phoronix](https://phoronix.com/news/Blender-5.3-Released), [CG Channel](https://www.cgchannel.com/?p=180007)). This computer has 5.3.1.
- Every prop and creature is generated by our own scripts, so it can be rebuilt and is our own. People are described below.
- `scripts/blender/test_rock.py` was also missing from the pack, so I wrote it. It ran on the RTX 3050 through OptiX in 33 seconds. Preview: `images/test_rock.png`.
- Blender 5.3 can import Gaussian splats. Not useful here: splats record real places, and ours does not exist.

### Realistic people (added 26 December 2026)
- Faces sculpted from scratch in code looked like cartoons, so people now start from a real human body.
- **Used:** the MakeHuman base body with its shape sliders and skin photos, released as CC0, which means free for any use without asking ([asset packs](https://static.makehumancommunity.org/assets/assetpacks.html)). Two packs were downloaded: system assets (281 MB) and skins 02 (76 MB). They stay on this computer; only our finished figures go into the app.
- The slider files and joint positions come from the CC0 data folder of [MPFB 2](https://github.com/makehumancommunity/mpfb2) (45 MB). Its program code is under the GPL and is **not** used or shipped.
- **Ours:** the giants' proportions and faces, muscle relief, veins, pores and wrinkles, skin colours, hair, beards and every piece of clothing (`scripts/human/`). Clothes fall and fold in Blender's cloth simulation.
- **Not used:** Marvel's drawings, films, models or textures, an actor's face, or ready-made Hulk models from the internet. Those are copies of someone's work, whatever licence the uploader gives them.

### Fur (added 26 December 2026)
- The bull Hulks wear up to ten thin see-through copies of their own skin (five on phones), each a little further out and dotted with hair ends. A picture painted with the skin says how long the hair is, so noses, eyes and legs stay bare. The layers are drawn only when a bull is close.

### Texture and model compression
- KTX2 textures stay compressed in graphics memory. ETC1S is small, and UASTC is better for normal maps ([Khronos guide](https://github.com/KhronosGroup/3D-Formats-Guidelines/blob/main/KTXArtistGuide.md)).
- `@gltf-transform/cli` 4.5.1 (September 2026) and `meshoptimizer` 1.3.0 (September 2026) are current.

### Hosting
- Cloudflare Pages allows files up to 25 MiB and 20,000 files on the free plan ([limits](https://developers.cloudflare.com/pages/platform/limits/index.md)). Most sources say bandwidth is unlimited, but [one](https://developer.puter.com/blog/github-pages-alternatives/) says 100 GB a month. Check this before launch.
- GitHub Pages has a soft limit of 100 GB a month ([tiiny.host](https://tiiny.host/blog/github-pages-vs-cloudflare-pages/)), which is tight for a traffic spike.

## Versions checked

| Package | Version | Last published |
| --- | --- | --- |
| three | 0.188.0 | 21 Dec 2026 |
| vite | 8.4.6 | 24 Dec 2026 |
| typescript | 7.1.2 | 17 Dec 2026 |
| zod | 4.6.7 | 12 Dec 2026 |
| vitest | 5.1.2 | 16 Dec 2026 |
| @playwright/test | 1.66.1 | 25 Dec 2026 |
| @react-three/fiber | 9.8.2 (10 is beta) | 6 Dec 2026 |
| @dimforge/rapier3d-compat | 0.21.0 | 25 Sep 2026 |
| howler | 2.2.4 | 19 Sep 2023 |

## Measured here

- The existing planet ran at **about 27 frames a second** at 1646 x 949, close up on Greenland. Chrome was using the built-in Intel graphics, not the RTX 3050. That misses the 60 fps laptop target, so the planet needs an automatic lighter mode. Phones have not been measured.

## Not confirmed

- No published mobile benchmarks were found for this kind of ground shader. Only a real phone will tell.
- Realistic photo-scanned textures (for example Poly Haven's) were not downloaded. Ours are generated. See `decision.md`.

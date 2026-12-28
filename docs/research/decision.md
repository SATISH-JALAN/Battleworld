# Decision: what we build with, and in what order

Written 25 December 2026 for Satish. Updated 26 December 2026, when all the characters were rebuilt to look real, and 27 December 2026, when the stories became rendered film. The reasons and links behind each choice are in [technology.md](technology.md). The new Battleworld facts waiting for approval are in [facts.md](facts.md).

## The short version

- **Plain Three.js and TypeScript**, one web page, no server and no accounts.
- **Blender makes the solid things** (rocks, trees, fortress, huts, wreck, visitor and all the characters). **Code makes the large or moving things** (land, sky, water, clouds, weather, book, interface).
- The riskiest part was falling from orbit to realistic ground with no cut. The demo does it. In the finished app on this laptop, the slowest frame from the dive to the ground is 18 ms, against our limit of 100 ms.
- **No real phone has been tested yet.** That is the biggest open question, and only you can answer it. See "Try it on your phone" below.

## Final stack

| Part | Choice | What docs/07 suggested | Why it changed |
| --- | --- | --- | --- |
| 3D | Three.js 0.188 on WebGL 2 | Three.js with React Three Fiber | The planet is already plain Three.js. One less layer to download and debug |
| Interface | HTML, CSS and TypeScript | React | About a dozen small panels. React would weigh more than the interface |
| State | One small state machine we wrote | Zustand | Eight states. Tested on its own |
| Walking | Our own height lookup and simple shapes | Rapier physics | Nothing in the world needs physics. Saves about 2 MB on phones |
| Sound | Web Audio, made in code | Howler with audio files | No files to license or download |
| Data checks | Zod, in tests and before each build | Zod | Kept, but not sent to visitors |
| Models | glTF with Meshopt compression | Same | Kept |
| Textures | WebP now, KTX2 later | KTX2 | KTX2 uses less memory, but it needs a tool we don't have installed. Add it if a real phone runs short of memory |
| Lint | TypeScript's strictest settings | A linter | Windows Application Control on this laptop blocked the linter we tried, and we left that protection alone. A linter can run on the hosting service later |
| Hosting | Cloudflare Pages (suggested) | Static host | Free and holds up to traffic. Your decision, since it needs an account |

## Who makes what

| Blender | Code |
| --- | --- |
| Boulders, in two levels of detail | Shape of the land, with simulated rain wearing it down |
| Trees, leaf cards and bark | Where every rock, tree and fern goes |
| Fortress, huts, mine frames, fire bowls | Sky and clouds, calculated once and saved as a picture |
| The wrecked machine | River, lake and sea |
| The visitor's light-figure and skeleton | Walking and running movement |
| People: cloth that falls and folds, soft shade, skeletons, portraits | People: bodies, faces, muscles, veins, pores, hair and painted skin (`scripts/human/`) |
| Creatures: fewer triangles, skeletons, portraits | Creatures: sculpted like digital clay (`scripts/sculpt/`) |
| Close-up leaf, sand, mud and forest-floor pictures | Flames, smoke, dust, birds |
| Baked shade in corners | Breathing, blinking, looking at you, walking, roaring, charging, and the Thors' lightning |
| | The guidebook, its page turn and its painted look |

Every script is in `scripts/`, so any model can be rebuilt or changed. One thing was downloaded: the free MakeHuman body and skin library (CC0), which the five people start from. Everything else is generated.

## How the look stays our own

The guide keeps the facts: names, places, issue numbers and what happens, all from `data/`.

You asked for realistic characters whose faces resemble the real ones. That goes further than `CLAUDE.md` rule 2 ("no copies of Marvel's character designs") and `docs/04-characters.md`, which ask for plain outlines of light. **Your two instructions disagree, so this is what I did, and you should confirm it:**

| Docs say | We build | Why |
| --- | --- | --- |
| Characters are outlines of drifting light, with no costume or likeness (04) | Realistic figures. Story characters still **form out of drifting light** when you reach their moment, and leave the same way | You asked for hyperrealistic characters that look like the real ones |
| An intro comic with speech balloons (12) | A **guidebook** with page turns, painted pictures and a last panel that comes alive. Three speech lines are used, exactly as `data/greenland.json` words them. The rest are captions | The data already holds these lines in our own words, with sources |
| Echoes act out each moment on the spot (04, 06) | Everyone has something to do. Worms burst out of the ground and leave heaps of earth, two bulls charge, the sea Hulk rises from the lake, Devil Dinosaur roars, workers haul boulders at the mines, Doc Green points the way, and Steve stands guard. They breathe, blink and look at you | Full scenes between characters are the next big step |

I looked at pictures online only to learn what makes each character recognisable: a heavy brow, a wide jaw, short black hair, torn purple trousers. Then I sculpted our own version. Nothing was traced, no picture or model of Marvel's is in the app, and no actor's face was copied.

| Character | What you see |
| --- | --- |
| Hulks: Tribal Hulks and the people of the Mud Kingdom | Huge, scowling, short black hair, torn purple trousers. Green, grey, brown and red skin, as the data says |
| Doc Green | A calmer, older green giant with swept-back hair, in rough travelling clothes |
| The Red King | A red giant with long dark hair and a beard, a fur collar and a long cape |
| Steve Rogers, the gladiator | A fair-haired fighter with leather straps, shoulder armour and boots. **No shield, star or axe** |
| Devil Dinosaur | A large red meat-eating dinosaur |
| Sea Hulk, Bull Hulks, gamma worms, Hulk-eater plant | Built from their one-line descriptions in the data |
| Doom | Never drawn. Green light and a caption, as docs/04 asks |
| Thors | Lightning that only suggests a person, as docs/04 asks |
| Bucky Barnes | Never drawn. The data marks him as absent |

**What this means for you.** A green giant in purple trousers with the name Hulk is clearly Marvel's character, even when every part of the model is ours. For a private project that is a small risk. Before sharing the app publicly it is a real one, and worth asking a lawyer about. The figures can be switched back to pure light without rebuilding anything else.

## Risks

| Risk | How likely | What we do |
| --- | --- | --- |
| Too slow on a mid-range phone | Unknown until tested | Lower settings are already in place, and sharpness drops automatically when frames run late. Next steps would be fewer trees, then shadows off |
| Phone runs out of texture memory | Medium | Smaller pictures on phones today, KTX2 next |
| Greenland is a large first download | Medium | About 11 MB on a phone and 17 MB on a laptop, then about 1.2 MB for each film shot. It starts loading when the card opens, and the cloud and book cover the wait |
| A wrong fact slips in | Low | The build fails if a statement has no source. A person still has to check that the source really says it |
| The rights holder objects | Higher, now that the characters are recognisable | Own models, own words, no money, a clear notice, names kept in data so they are quick to change. This is not legal advice |
| Too big to finish | Medium | One walkable domain. The other 40 keep their cards |
| "Hyperrealistic" in a browser | Certain limit | Light and shade are baked in advance, which gets close. It won't match a film or a console game |

**One option for more realism:** photo-scanned rock and sand from a free CC0 library such as Poly Haven. Our own sandstone, earth and clouds were redrawn on 26 December after studying photographs of real desert cliffs, so the gain is smaller than it was. It needs your approval, because it means downloading files.

## Story films: rendered video, and what about AI video

You asked for real video instead of live 3D, because live 3D looked too much like a cartoon. That is now how the stories are told: Blender films each shot overnight with real light, real shadows and real hair, and the app plays the clips. Only the walk is still live, because a video can't be walked through.

| Way to make the shots | Look | Cost | Problem |
| --- | --- | --- | --- |
| **Blender, filmed on this laptop (used now)** | Film-like. Faces and skin are the weakest part | Free. All of Greenland takes about 4 hours | Slow to change |
| AI video from a paid service (Google Veo, Kling) | The most realistic faces | About 50 free credits a day in Google Flow, or ₹399 to ₹1,950 a month | Needs your account, and your OK to upload our pictures. The same person can look different in each shot |
| AI video on this laptop (Wan 2.2) | Between the two | Free, after a download of many GB | About 5 minutes for each second of video on this graphics card |

**Marvel characters are the risk with AI services.** Google removed AI videos of Disney and Marvel characters after a legal letter in 2025, and Disney sent one about another tool in February 2026. So a service may refuse the shots we need most.

**My suggestion:** keep Blender as the base. Then try one AI service on a single face shot, using our own rendered picture as the start. If it is clearly better and stays consistent, use it for close-ups only.

Sources: [Flow credits](https://support.google.com/flow/answer/16526234?hl=en&co=GENIE.Platform%3DAndroid), [prices in India](https://aiproducts.in/blog/google-gemini-price-in-india/), [Google and Disney characters](https://au.variety.com/2025/film/news/google-removes-ai-videos-disney-characters-cease-desist-31044), [Disney's letter about Seedance](https://deadline.com/2026/02/disney-bytedance-cease-and-desist-letter-seedance-ai-video-1236719549/), [Wan 2.2 on an RTX 3050](https://github.com/Cordux/ComfyUI-Wan2.2-workflow). Prices and speeds come from other websites, not from our own tests. Read 26 and 27 December 2026.

## Where it stands

Measured on this laptop in Chrome. Phone settings were tried in a phone-sized window, not on a phone.

| Check | Result |
| --- | --- |
| Slowest frame, from the dive to the ground | 17 ms on laptop settings and 18 ms on phone settings. The limit is 100 ms |
| Pauses that come from this laptop | Now and then the whole screen freezes for 0.1 to 0.7 s. This morning that hit about one test visit in three, in clusters. Other test runs had none. It is not the app: with nothing of ours running, an empty browser window froze 6 times in 4 minutes. When the app paused, the empty window beside it froze at the same moment in 13 cases out of 14. An earlier version of this note blamed new shaders, which was a wrong guess. We don't know which program or driver causes it. The browser test now runs an empty window alongside to tell the two apart |
| Longest freeze while Greenland loads on a very first visit | About 0.4 s, while the planet is still on screen. It was 7.3 s until the shaders were prepared the right way |
| Graphics memory after ten trips | The same after every trip, in 40 trips out of 40. A picture that the comic no longer needed is now freed as soon as you start walking |
| Frame rate while walking | 60 at all seven places we measure, on both settings |
| Download | 2 MB to the planet and 10.9 MB more for Greenland on phone settings. 6 MB and 17.2 MB on laptop settings. The story film adds about 44 MB, one shot at a time while you watch |
| Triangles in view | 191 to 291 thousand on phone settings, inside the target of 300 thousand. Up to 1.38 million on laptop settings, beside the bulls, inside 1.5 million |

Steps 1 to 6 of the plan below are built. Step 7 is mostly built. Step 8 needs you. The story films were added to the plan on 27 December: see "Story films" above.

## Plan

This follows `docs/09-roadmap.md`. Each step ends with its checks.

1. **Foundation (M0).** Project, strict types, data checks, state machine, quality settings.
2. **Planet (M1).** Move the finished planet in unchanged. Add the Enter button, "Walkable version coming" and a source list on each card.
3. **Dive (M2).** No cut, no freeze over 100 ms, and no memory growth after ten trips.
4. **Guidebook (M3).** Four pages. The last panel becomes the live view.
5. **Walk around Greenland (M4).** Nine places, ten moments, a story trail, a map, and a prompt before spoilers.
6. **Finish Greenland (M5).** Sound, a plain reading list, and speed budgets.
7. **Share (M6).** Links that open on a domain, reduced motion, credits.
8. **Launch (M7).** Needs you: a real phone test, ten readers who don't know *Secret Wars*, hosting, and the short clip.

## Try it on your phone

1. Put the phone on the same Wi-Fi as this laptop.
2. In the project folder run `npm run phone`.
3. Open `http://10.61.52.58:5173/` on the phone, choose Greenland and press **Enter**. The small speed demo is at `http://10.61.52.58:5173/demo.html`.
4. If it doesn't open, Windows Firewall is probably blocking Node. Allow it on private networks when Windows asks.
5. Tell me the phone model and the line of numbers at the bottom of the demo.

The laptop's address can change. `npm run phone` prints the current one.

## Things in the project pack to know about

- The request mentions `docs/14-research-and-blender.md` and `scripts/blender/test_rock.py`. Neither is in the folder or in the zip in Downloads, so I wrote my own method and my own test script.
- The comic files sit next to the project folder, not inside it. Keep them out of the project so they are never published by accident.

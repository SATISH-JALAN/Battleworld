# 12. Intro comics

Every walkable domain opens with a short **living comic book**. The longer **story film** comes after it (`14-story-films.md`). It retells that domain's real story. The format is app design; the content is from the comics.

## The idea

1. The dive drops into cloud. A closed comic book tumbles out of the white and opens.
2. Pages turn as the story goes on. Panels move, characters speak in balloons, and a narrator reads the captions.
3. The last page is one big panel showing the player's view of the domain.
4. The camera pushes into that panel. Ink and dots melt away, the frame passes the edges of the screen, and the player is in control.

Step 4 is the moment people will share. The picture in the last panel must match the live game camera exactly.

## Rules

- **All art is ours.** Do not use, trace, crop or repaint pages, panels or covers from any published comic, and do not ask an image tool to copy a named artist's style. The comics are used for facts only.
- **Characters are echoes here too.** Draw them as ink silhouettes filled with moving dots of light in the domain's colour. No costumes, masks, emblems, signature weapons or likenesses.
- **Doom is never drawn.** He speaks in green caption boxes with no balloon tail, and nearby colours turn green.
- **Thors are lightning.** Jagged white shapes that break the panel border.
- **Nothing invented.** Captions state facts from the data. A balloon restates what that character says in that scene, in new words. Each line carries its source.
- 12 words or fewer per line, two lines or fewer per panel.
- **No spoilers** past the first half of the domain's story.
- 30-40 seconds, 4 pages, 8-10 panels. Skippable after 2 seconds.

## Our comic style

| Part | Direction |
| --- | --- |
| Line | Thick, uneven ink outlines, heavier on the shadow side |
| Shading | Large dots and solid black shapes, no soft gradients |
| Colour | The domain's palette only: three colours, one accent, black and paper |
| Paper | Warm off-white `#F1E9D8`, faint grain, slightly worn edges |
| Printing flaw | Colour shifted 1-2 px from the line |
| Panels | Torn edges like the planet's slabs, with black gaps between them |
| Lettering | An open-licence comic font. Mixed sizes, never below 16 px on phones |

The gaps between panels match the chasms between domains. Green light sometimes shows through them.

## How the pages move

- **Page turn:** a real 3D curl, 0.8 s, following the finger if the player drags it.
- **Inside panels:** 3-5 flat layers slide at different speeds. One thing always moves: dust, smoke, eyes, grass.
- **Entrances:** panels ink themselves in, line first and colour second.
- **Balloons:** pop in with the voice. Words appear in time with speech.
- **Breaking the frame:** once per comic, something crosses out of its panel. In Greenland it is the green light of the bomb.
- **Reduced motion:** pages cross-fade, layers stay still, and the player taps to continue.

## How the art is made

Render it from the game's own models, so each new domain gets its comic cheaply:

1. A development page, `/dev/comic?domain=greenland`, loads the domain scene and poses each panel's camera and actors.
2. An ink shader draws outlines from depth and normals, then adds dots and flat colours.
3. The page saves each panel as separate layers: far, middle, near, ink effects.
4. Export WebP files to `public/assets/comics/<domain>/`. Target 1.5 MB or less per comic.
5. At run time, only the small layer files load. The full domain loads behind the comic.

The final panel is rendered live, not saved, so it can become the game view without a jump. If the domain isn't ready, hold on page 4 with its layers moving.

Before the Greenland models exist, use simple shapes through the same shader. The page turn and final push can be built and judged with grey boxes.

## Data

Each domain has a `comic` object. See `data/greenland.json`.

- `pages[].panels[].size`: `full`, `wide`, `half` or `third`
- `lines[].kind`: `caption`, `balloon`, `shout` or `doom`
- `lines[].speaker`: an id from `data/characters.json`, or `narrator`
- `lines[].source`: the issue. Required
- `at_s`: seconds from the start of the comic
- `live: true`: the panel that becomes the game

## Template for the other domains

| Page | Job | Panels |
| --- | --- | --- |
| 1 | **Where it came from:** the old storyline or Earth behind it | 1 full |
| 2 | **What it is:** the land, its people, its ruler | 3 |
| 3 | **What starts the story:** who arrives or what goes wrong | 3 |
| 4 | **The way in:** the visitor's own view | 1 full, live |

Read the domain's series before writing its comic. If a page has no source material, shorten the comic.

## Acceptance checks
- [ ] With sound off, a viewer can say what the place is, who rules it and what starts the story
- [ ] Every line matches its source in the data
- [ ] The last panel becomes gameplay with no visible jump
- [ ] Page turns stay smooth on a mid-range phone
- [ ] No published comic art, character design or quoted line appears
- [ ] Text is readable on a 390 px wide screen
- [ ] Skipping lands in the same place as watching

# 14. Story films

One film tells the whole comic, *Secret Wars* #1 to #9, as one continuous story. Each domain also has its own short film, told as "meanwhile, in this place". After a domain's film, visitors walk around it if it is walkable. A **Recap** button on the globe tells how everyone got to Battleworld, and leads into the main story.

Satish chose the domain films on 26 December 2026 and the one continuous story on 29 December 2026. They add to the plan in `01-experience.md`. The guidebook, the walk and every rule about facts stay as they were.

## What the visitor gets

| Kind | Length | Domains now |
| --- | --- | --- |
| **The main story** | About 20 minutes in ten chapters, a chapter at a time | None: it moves between domains, as the comic does |
| Full story, then a walk | 3 to 4 minutes | Greenland |
| Short film only | 15 to 50 seconds, and nearly 2 minutes for the Shield, depending on how much is recorded | The other 40 domains |
| Recap on the globe | About 3 minutes | Before *Secret Wars* |

- A narrator reads each line. Captions are always on, with the issue it comes from.
- Back, Pause, Next and a way out are always there. In Greenland, **Step in here** goes straight from the film to that place.
- Endings wait behind a card that says so.
- The last card names the comic and sends people to it. It also offers two ways on: **Go inside** (when the domain can be walked) and **Continue the story**, which turns the globe to the next domain and starts its film.
- The main story follows the comic's own order. The recap leads into it, and **Play the story** on the globe offers a new visitor the recap first, then starts it, or goes on with the chapter where the visitor left off.
- Between some of its chapters a card offers one side story: "Meanwhile, in Greenland". Nobody has to choose: after 12 seconds the main story goes on by itself. After a side story, the first choice is always the way back to the main one.
- Which side story follows which chapter is our own choice, not the comic's: `meanwhile` in `stories/path/path.json`. The same file has the order of the domain films and one sentence that leads into each. Only finished stories that the visitor has not seen are offered. Someone who skips an ending is never told it on the way.
- The last chapter of the main story, issue #9, waits behind a question.
- A picture may stay longer than its words (`least`, in seconds) so that a big moment is not cut short. `rumble` adds the sound of falling stone.
- With reduced motion, the camera moves less and clips stand still.

## Rules

1. Every line comes from `data/`, `docs/02-world-lore.md`, `src/data/tour.ts` or, for the main story, the scene notes with issue and page in `docs/research/secret-wars-scenes.md`. The line lists the exact sentences it retells, and a test checks them. See `stories/README.md`.
2. If the data has three facts, the film is short. Do not fill it with guesses.
3. Pictures show only what the line says. Anything we had to design (a wall's stone, a street's layout, what hangs in a trophy room) must never look like a story fact. When we don't know what something looked like, hide it: under a dust sheet, in fog, or as light.
4. Our own camera angles. Never follow a comic page panel by panel.
5. No actor's face, no emblem, no film frame, no published art, no copied voice.
6. In the main story the people of the comic are shown as figures that can be recognised: Doom, Reed, Strange, Thanos, Black Panther and the others. They are our own models, made from scratch. No emblem or logo, no actor's face, nothing traced or copied. (Satish, 28 and 29 December 2026. Before that, Doom was only a green light and Thors were lightning. The older domain films still show them that way.)
7. No gore. A death is shown by what is left behind, a turned head or a light, never as an injury.

## How the main story is made

1. `docs/research/secret-wars-scenes.md`: what happens on each page, in our own words, with a note on how people and places look.
2. `scripts/film/saga_words.py`: the chapters, the pictures and the lines, each with the numbers of the scenes it retells. Never edit `stories/secret_wars.json` by hand; it is written from these.
3. `scripts/human/saga.py`: the people. `bash scripts/human/make.sh doom out.jpg face body` builds one and takes a portrait.
4. `scripts/film/saga.py`: what each picture shows. `python scripts/film/saga_check.py` finds missing parts and people in a second.
5. `python scripts/film/saga_plan.py sw4`, then `python scripts/film/make.py preview sw4 story=secret_wars`, look, fix, and `film` instead of `preview`.
6. `python scripts/film/ready.py secret_wars` once every clip and recording is there.

## How a domain's film is made

1. Write `stories/<domain>.json`.
2. **Walkable domain:** the app already stages each shot live. `scripts/film/takes.mjs` writes down the camera and every movement.
   **Film-only domain:** describe each shot in a few lines in `scripts/film/domains_more.py`, using the shared parts in `worlds/kit.py`. Only a story that cannot be told with those parts needs its own `<domain>_plan.py`, `<domain>_land.py` and `worlds/<domain>.py`, as the Shield and Dystopia have.
3. Study photos of the real thing first: real canyons, real ruins, real old faces.
4. `python scripts/film/make.py preview story=<domain>`. Look at every shot. Zoom in. Fix the worst thing. Repeat.
5. `python scripts/film/make.py film story=<domain>`. A short film takes 5 to 40 minutes, Greenland took hours.
6. Check each clip for flicker and jumps, then watch it in the app on a phone-sized screen.
7. Record the voice (`scripts/voice/README.md`) and run `python scripts/film/ready.py <domain>`, which sets `"ready": true` in the story. Nothing in the app's code changes.

Details and options: `scripts/film/README.md`.

If a clip is missing, a walkable domain draws that shot live, and a film-only domain shows the globe with the caption. So a film can be shared before every clip is done.

## The voice

One storyteller reads every story: Google's Gemini voice `en-gb-storyteller-4`, recorded on the free level and kept in `public/assets/voice/`. After changing a line, record it again: `scripts/voice/README.md`. A line without a recording is read by the visitor's browser.

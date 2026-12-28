# Battleworld: project context

Read this first.

## What we are building

A free, unofficial app that helps people **understand Battleworld** from Marvel's *Secret Wars* (2015). It is a guide you can fly around and walk through. It is not a new story and not our own world.

1. **Planet:** spin it, take the tour, pick a domain. *Working. See `planet/`.*
2. **Dive:** the camera falls from orbit to the ground with no visible cut.
3. **Intro comic:** a living comic book opens the domain in 30-40 seconds. Then a **story film** tells its whole story with a narrator (`docs/14-story-films.md`).
4. **Explore:** walk through the domain in third person. Its real places and story moments are around you.
5. **Return** to orbit and pick another.

A visitor should be able to say, after two minutes in a domain: what it is, who rules it, what happens there, and which comic to read.

First release: the planet for all 41 domains, a recap, and **Greenland** in full. Other domains can have a short film before they can be walked.
Aim: ready to share before *Avengers: Secret Wars* on 17 December 2027.

## The most important rule: comics only

**Nothing about Battleworld is made up.** No invented places, people, laws, creatures, events, dialogue or motives.

- Every statement shown to visitors must come from `data/`, and every entry there lists its sources in `data/sources.json`.
- If the data doesn't say something, leave it out or say "not recorded". An empty field means unknown. **Never fill a gap from imagination or memory.**
- To add a fact, find it in a comic or a reliable reference, add the source, then add the fact.
- If sources disagree, say so in `sources_disagree`. Do not pick a winner silently.
- If you are unsure whether something is real, stop and ask Satish.

**What we do design:** the app itself. That means terrain shapes, colours, camera, interface, sound, distances between real places, and the wording of our explanations. These must never look like story facts.

## Other fixed rules

1. **Retell in our own words.** No copied dialogue, captions or passages.
2. **Our own drawings.** No published panels, covers, logos, film frames or music, and no copies of Marvel's character designs. Characters appear as *echoes* (`docs/04-characters.md`).
3. **Spoilers are opt-in.** Rulers and settings are open. Endings sit behind a labelled control.
4. **Show the fan notice** (`docs/01-experience.md`). No money: no ads, payments, donations or tokens.
5. **Comic first, film separate.** We explain the 2015 comic. Anything about the 2026 film is labelled as film.
6. **Phones count.** Everything works by touch on a mid-range Android phone.
7. **Domains are data.** A new domain needs no engine changes.

## Where to look

| Need | File |
| --- | --- |
| Visitor journey, controls, notice | `docs/01-experience.md` |
| The story of Battleworld, government, laws, glossary | `docs/02-world-lore.md` |
| All 41 domains, to read | `docs/03-domains.md` |
| All 41 domains, for code | `data/domains.json` |
| Showing characters | `docs/04-characters.md`, `data/characters.json` |
| Greenland in full | `docs/05-greenland.md`, `data/greenland.json` |
| Walking and discovering | `docs/06-explore-mode.md` |
| Stack, folders, budgets | `docs/07-technical.md` |
| Look, sound, writing | `docs/08-art-and-audio.md` |
| Build order and checks | `docs/09-roadmap.md` |
| The planet and how to re-bake it | `docs/10-planet-look.md`, `planet/` |
| Adding another domain | `docs/11-adding-a-domain.md` |
| Intro comics | `docs/12-intro-comics.md` |
| Story films and the recap | `docs/14-story-films.md`, `stories/` |
| Sources, gaps and how facts are checked | `docs/13-sources.md`, `data/sources.json` |

`docs/03-domains.md` is generated. After editing `data/domains.json`, run `python3 scripts/build_domains_md.py` and `python3 planet/sync.py`. Re-bake the planet only if `illustration` changed.

## How to work

- One milestone at a time from `docs/09-roadmap.md`. Plan, build, run its checks, stop.
- The planet works. Keep its look and move it into the app. Do not rebuild it.
- Keep numbers in config files. Type-check, lint and test before calling work done. For anything visual, take a screenshot and look at it.
- If files disagree: this file, then `data/`, then `docs/`. Report the conflict.
- Ask before adding a backend, a large dependency or anything that collects visitor data.

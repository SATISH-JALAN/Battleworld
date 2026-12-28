# 09. Roadmap

Finish and check each milestone before starting the next.

## M0. Foundation
Project setup, strict types, JSON schemas, flow machine, quality settings, tests.
- [ ] `domains.json`, `characters.json` and `greenland.json` validate during the build
- [ ] An empty scene runs on a real phone

## M1. The planet (mostly done)
- [x] All 41 domains selectable, each centred on the right land, in the positions of the comic's map
- [x] Comics-only cards, spoiler control, eight-stop tour, search
- [x] Torn borders, seas, weather, night lights, the Shield, reduced motion
- [ ] Moved into the main app behind the flow machine
- [ ] Enter button, and "Walkable version coming" for the others
- [ ] Speed measured on two real phones and one laptop
- [ ] Source list reachable from each card

## M2. The dive
Orbit to ground with a placeholder landscape, then back.
- [ ] No visible cut or freeze longer than 100 ms
- [ ] Works 10 times in a row without memory growth
- [ ] **Record a 10-second clip. If it isn't exciting, improve it before going on.**

## M3. Intro comic
Greenland's four pages with simple shapes through the ink shader, then final drawings.
- [ ] Every line matches `data/greenland.json`
- [ ] The last panel becomes the live view with no visible jump
- [ ] Pages turn smoothly on a real phone, by timer and by finger
- [ ] Clear with the sound off
- [ ] **Record planet, dive and comic as one clip**

## M4. Explore Greenland
Grey-box ground first, then places, moments and life.
- [ ] Directions match the comic's map, and the castle is visible from most of the ground
- [ ] The story trail visits all ten moments in order
- [ ] Spoiler moments ask first
- [ ] Nothing on screen lacks a source

## M4b. Story films
Added on 26 December 2026. See `14-story-films.md`.
- [x] Every spoken line traces to a recorded fact, checked by a test
- [x] Plays, pauses, skips and steps into the world, on laptop and phone sizes
- [ ] Every Greenland shot filmed and checked for flicker
- [ ] Watched from start to end by someone who hasn't read the comic

## M5. Finish Greenland
Final art, sound, narration, plain reading list for people who don't want to walk.
- [ ] A new visitor can explain Greenland after two minutes
- [ ] Meets the performance budgets

## M6. Share and polish
- [ ] A shared link opens on the right domain
- [ ] Works with captions, reduced motion and no sound
- [ ] Credits, licences and fan notice checked
- [ ] A fresh Claude session traces 20 random statements to sources and finds none missing

## M7. Launch
- [ ] 20-second vertical clip: spin, dive, comic page, last panel comes alive
- [ ] Tested by 10 people who have never read *Secret Wars*
- [ ] Host can handle a traffic spike

## After launch
Pick the next walkable domain from what visitors tap most. See `11-adding-a-domain.md`.

## Main risks

| Risk | Response |
| --- | --- |
| Something wrong or invented slips in | Sources on every fact, build check, fresh-eyes review |
| Too big to finish | One walkable domain at a time. The other 40 already have cards |
| Rights holder objects | Own drawings and words, no money, names kept in data, quick to change or remove |
| Looks poor on phones | Test on a real phone from M0 |

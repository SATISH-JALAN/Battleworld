# 11. Adding a walkable domain

A domain can also start with a short story film and no walk. That needs far less: the facts already in `data/domains.json` are enough. See `14-story-films.md`.

## Step 1. Research

Read the domain's own series, not only summaries. Most entries in `data/domains.json` rest on reference pages: `checked` says `references`. That is enough for a card, not for a walkable world.

Collect, with issue and page:

- Places, and where they are in relation to each other. Look for a map in the recap pages.
- What the land, sky, buildings and crowds look like, in words
- Who is there and what they do
- The story in 6-10 moments, in order, each tied to a place
- What the comics leave unsaid

Check each fact against `13-sources.md`. If fewer than four places are shown, the domain may work better as a comic and card without walking.

## Step 2. Data file

Copy the structure of `data/greenland.json`: `places`, `moments`, `life`, `unknown`, `comic`. Every item has a `source`.

## Step 3. Layout

- Keep the comics' directions: if the fortress is north of the mountains, keep it there.
- Shrink distances freely and label the map "Not to scale".
- Build with grey boxes first. Walk it. Fix it. Then add art.

## Step 4. Comic

Four pages from the template in `12-intro-comics.md`.

## Step 5. Check

- [ ] A second person, or a fresh Claude session, traces 10 random statements to their sources
- [ ] Every person, place and event exists in the data
- [ ] No copied art, character design or dialogue
- [ ] Endings are behind the spoiler prompt
- [ ] Someone who has never read it can explain the domain after two minutes
- [ ] It meets the budgets in `07-technical.md`

## Suggested order

Pick by what visitors tap most. These have the most to show:

| Domain | Why | Read first |
| --- | --- | --- |
| The Shield | Simple idea, huge scale, central to the ending | *Siege* #1-4, *Secret Wars* #2, #6 |
| Doomstadt | Castle Doom, the World Tree, the court | *Secret Wars* #2-9 |
| Weirdworld | Many named places | *Weirdworld* #1-5 |
| Manhattan | Two cities, New Attilan and Monster Metropolis | *Ultimate End*, *Attilan Rising* |
| Technopolis | A city that lives in armour | *Armor Wars* #1-5 |

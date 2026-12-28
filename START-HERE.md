# Start here

1. Unzip this folder.
2. Open a terminal inside `battleworld` and run `claude`, or open the folder as a project in your editor.
3. Paste prompt 1. Claude Code reads `CLAUDE.md` by itself and finds the rest.
4. One prompt at a time. Try each result on your phone before the next.

**Keep the comic files outside this folder.** The facts from them are already in `data/` and `docs/`, with sources. If the comics sit in the project, they can end up online by accident when you push or deploy. To add facts from another issue, use prompt 5.

## Prompt 1: the app and the planet

```
Read CLAUDE.md, docs/07-technical.md, docs/09-roadmap.md and docs/10-planet-look.md.

The planet in planet/ already works. Keep its look, tour, cards and data, and move it into the main app. Do not redesign it.

Do milestone M0 and the unfinished parts of M1. First show me a short plan and the files you will create, and wait for my OK. Then build it, run the checks, take screenshots at phone and laptop sizes and compare them with the original. Set up git and commit at each working step. Stop when M1 passes and tell me how to open it on my phone.
```

## Prompt 2: the dive

```
Do milestone M2 from docs/09-roadmap.md. Use a simple placeholder landscape for Greenland. The fall from orbit to ground must have no visible cut. Plan first, then build, test it 10 times in a row, and stop.
```

## Prompt 3: the intro comic

```
Read docs/12-intro-comics.md and the "comic" part of data/greenland.json. Do milestone M3 with simple shapes first. The page turn and the last panel becoming the live world matter most. All art must be original, and every line must match the data. Plan first, then build and stop.
```

## Prompt 4: explore Greenland

```
Read docs/05-greenland.md, docs/06-explore-mode.md and data/greenland.json. Do milestone M4: walk through Greenland, with its real places and story moments. Do not invent any place, person, creature or event. Plan first, then build and stop.
```

After that: `Do the next unfinished milestone in docs/09-roadmap.md. Plan first, then build, run its checks and stop.`

## Prompt 5: add facts from another comic

```
Read the comic at [path outside this project]. Follow docs/13-sources.md. List the new facts about [domain] with issue and page, in your own words. Do not copy dialogue or images. Point out anything that disagrees with data/domains.json. Wait for my OK before changing data/.
```

## If something looks made up

```
Where does "[the statement]" come from? Show me the entry in data/ and its source. If there is none, remove it.
```

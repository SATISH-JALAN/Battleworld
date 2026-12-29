# Stories

The words of the films: the recap on the globe, the main story (`secret_wars.json`), and one story for each domain.

- `secret_wars.json` is written by `scripts/film/saga_plan.py` from `scripts/film/saga_words.py`. Change the words there.
- One file per film. `src/` decides how each shot looks; the words live only here.
- `say` is what the narrator says and what the caption shows. Our own words, never the comic's.
- `facts` lists the exact sentences each line retells. Every one must exist word for word in `data/`, `docs/02-world-lore.md`, `src/data/tour.ts` or `docs/research/secret-wars-scenes.md`. A test checks this before every build.
- `source` names the issue and is shown on screen.
- `path/path.json` is the order in which stories are offered, the sentence that leads into each, and after which chapter of the main story each side story is offered (`meanwhile`). Record those lines with `record path`.
- `voice` is `doom` or `balloon` when a line restates what somebody says in that scene. Those lines must be in `data/` too, word for word.
- If a fact isn't in those files, it can't be in a story. Find it, get it approved, add it to `data/`, then write the line.

Keep a line under 24 words, and one idea per line. About 450 words make three to four minutes.

Changed a line? Its recording no longer matches. See `scripts/voice/README.md`.

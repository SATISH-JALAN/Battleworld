# 08. Art, sound and writing

This is app design, not story. The look must be our own. Do not imitate a specific comic artist, cover, panel or film.

## Visual idea: a world that doesn't fit

Every domain has its own style, and the borders are where the magic shows.

- **From orbit, the world is broken slabs over black.** The full look is in `10-planet-look.md`.
- **Borders are cuts.** A jungle stops in a straight line and a city begins. Grass, weather, light and even shadow direction change at the line.
- **Doom's green is rare.** Use it only when his power is present, so that it means danger.
- **The sky is nearly empty.** A few stars, and a sun that sometimes seems to look back.

## Style rules
- Big, readable shapes and few small details. Painted-looking textures and soft gradients.
- Strong light from behind, thick atmospheric fog, and clear silhouettes.
- Three main colours per domain plus one accent.
- Something always moves: smoke, herds, flags, water, dust.
- Always show scale with a tiny figure, bird or torch.

## Greenland palette

| Use | Colour |
| --- | --- |
| Desert | `#B5532F` |
| Jungle | `#2F5D3A` |
| Mud and fortress | `#4A3228` |
| Gamma glow (accent) | `#9BE83C` |
| Sky, day to dusk | `#F0B27A` to `#6B3A5B` |

Keep gamma yellow-green, so it never reads as Doom's colder green, `#1FA36B`.

## Interface
- Sparse and quiet. During Explore show only the place name, the context action and the map.
- Domain names in a wide, bold sans-serif with an open licence. Do not imitate Marvel or *Secret Wars* title lettering.
- Labels sit on dark translucent plates with at least 4.5:1 contrast.

## Camera
- Follow distance 5 m on foot, 9 m mounted, with a slight pull-back at speed.
- Intro comics follow `12-intro-comics.md`. The last panel uses the game camera's exact position and lens.
- Shake only for huge events, and turn it off in reduced-motion mode.

## Sound

| Layer | Direction |
| --- | --- |
| Orbit | Low hum, distant choir, a few notes per domain on hover |
| Dive | Rising wind, then sudden silence in the cloud |
| Greenland | Low drums, throat-like horns, insects, far roars |
| Thors | Air pressure drop, a half-second of silence, then thunder |
| Doom | All other sound fades, and the voice feels very close |

Use original or properly licensed music and effects. Record the source and licence of each file in `public/assets/CREDITS.md`. Never use film music. Do not clone an actor's voice.

## Narrator
Clear, warm and calm, like a good museum guide who loves this story. Present tense, short sentences. States what the comic shows and nothing more. No jokes that could be mistaken for facts.

## Words on screen
- Buttons say what they do: "Enter Greenland", "Return to orbit".
- Errors stay in plain language: "Greenland didn't load. Try again."
- Explain any Marvel term the first time it appears.
- Every fact has a small source line.
- No walls of text. One idea per card.

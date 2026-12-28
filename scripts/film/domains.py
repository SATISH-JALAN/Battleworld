"""The short films of the other domains: the words, the facts they retell, the camera and what stands in front of it.

`kit_plan.py` turns each entry into stories/<domain>.json and the plans that shoot.py films. Every fact is an exact sentence from data/domains.json;
tests/unit/story.test.ts checks that. Pictures are our own design: where the comic's look is not recorded we keep people far away, turned from us, in fog or against the light.
Places are x (east), z (south) in metres. y counts from the ground under the camera, or from the sea when `air` is set.
"""
NIGHT = dict(sun=7, fill=0.5, whole=0.17, people=0.17, gel=[0.50, 0.68, 1.10])
DUSK = dict(sun=15, whole=0.30, gel=[1.14, 0.95, 0.88])
FOG = dict(haze=13, ash=0.85, roof=0.05, fog=50, veil=1.1, whole=0.36)
SHIELD, CITY = dict(like="shield"), dict(level=6, rough=0.3)
GREEN, SNOW, ROCK = ["#4b5a2a", 0.85, 0.75], ["#cfd6dd", 0.95, 0.25], ["#6d6963", 0.85, 0.8]


def shot(name, say, facts, at, look, fov, land, parts, air=False, step=2, mark=None, **sky):
    return dict(name=name, say=[say] if isinstance(say, str) else say, facts=facts, at=at, look=look, fov=fov, land=land, parts=parts, air=air, step=step, mark=mark, sky=sky)


FILMS = {}

FILMS["the_deadlands"] = dict(title="The Deadlands", source="Marvel Zombies #1-4", read="Marvel Zombies #1-4 and Red Skull #1-3 (2015)", chapters=[
    ("The land of the zombies", False, [
        shot("land", "These are the Deadlands, beyond the Shield. It is the land of the zombies.", [["The land of the zombies beyond the Shield."]],
             [(-34, 2.0, 150), (-28, 4.6, 146)], [(2, 5, 60), (4, 9, 60)], [46, 44], SHIELD, [["wall_of_the_shield", dict(far=6)], ["horde", dict(n=260, x=-6, z=104, wide=46, deep=36, a=2.9)]], **FOG),
        shot("thrown", "When Doom condemns someone, this is where they are thrown.", [["People condemned by Doom are thrown into it."]],
             [(1.2, 1.5, 143), (0.8, 1.6, 140.6)], [(-0.6, 1.5, 120), (-0.6, 1.6, 120)], [36, 34], SHIELD, [["cast", dict(who=[("human", "guard", 0.1, 134, 3.14, 0.76, "#c49a80")])], ["horde", dict(n=110, x=0, z=103, wide=30, deep=16, a=0.0)]], **{**FOG, "haze": 16}),
    ]),
    ("Elsa Bloodstone", False, [
        shot("elsa", "Elsa Bloodstone has to survive here, and face her past with her father.", [["Elsa Bloodstone has to survive here while facing her past with her father."]],
             [(4.2, 1.7, 163), (3.0, 1.7, 158)], [(-0.4, 1.4, 146), (-0.8, 1.5, 140)], [36, 34], SHIELD, [["robed", dict(spots=[(0.2, 153, 3.05, 1.0)], kinds=[111], hair="#6e2410", cloth="#4a3a2a", over="#2b2826")], ["horde", dict(n=60, x=-14, z=120, wide=26, deep=12, a=1.2)], ["trees", dict(n=26, x=0, z=125, r=60, dead=True, clear=[(0, 150, 9)])]], **{**FOG, "haze": 19}),
    ]),
    ("The ending", True, [
        shot("panther", "In the final battle, Black Panther leads the dead against Doom.", [["In the final battle Black Panther leads the dead against Doom."]],
             [(-3.4, 1.0, 150), (-2.6, 1.1, 146)], [(1.0, 2.6, 180), (1.0, 3.0, 180)], [44, 42], SHIELD, [["cast", dict(who=[("human", "walk", 0.4, 162, 3.14, 0.80, "#121216", 0.6)])], ["horde", dict(n=240, x=0, z=195, wide=48, deep=28, a=3.14, clear=6)], ["lampgreen", {}]], **FOG),
    ]),
])

FILMS["perfection"] = dict(title="Perfection", source="Age of Ultron vs. Marvel Zombies #1-4", read="Age of Ultron vs. Marvel Zombies #1-4 (2015)", chapters=[
    ("The land of machines", False, [
        shot("land", "This is Perfection. Ultron rules here, over machines that never stop improving themselves.", [["A land of self-improving machines that keep trying to break through the Shield.", "Ultron"]],
             [(-26, 9, 120), (-20, 12, 108)], [(6, 26, -60), (6, 30, -60)], [48, 46], CITY, [["towers", dict(seed=8, step=54, high=(60, 230), tint="#5a6670", night=0.10, warm=("#ff4a30", "#ff8060", "#bfe0ff"), clear=[(0, 60, 62)], reach=560)], ["horde", dict(body="steel", n=240, x=0, z=62, wide=26, deep=42, a=0.0, k=(1.05, 1.1), speed=0.8, gap=1.7)]], air=True, haze=4.5, ash=0.9, roof=0.08, whole=0.33, soil=["#3a3c40", 0.95, 0.6], gel=[0.88, 0.96, 1.10], water=0),
        shot("shield", "They keep trying to break through the Shield.", [["A land of self-improving machines that keep trying to break through the Shield."]],
             [(24, 1.5, 58), (20, 1.8, 54)], [(0, 9, 14), (-4, 12, 14)], [54, 54], SHIELD, [["wall_of_the_shield", dict(far=8)], ["horde", dict(body="steel", n=190, x=4, z=36, wide=30, deep=17, a=3.0, k=(1.05, 1.1), speed=0.8, gap=1.6)]], haze=5, ash=0.8, roof=0.08, veil=0.6, whole=0.34),
    ]),
    ("Salvation", False, [
        shot("salvation", "Three heroes escaped. They built a hidden refuge called Salvation, on the edge of the Deadlands.", [["Three heroes who escaped Perfection built the refuge of Salvation.", "Salvation, a hidden refuge on the edge of the Deadlands"]],
             [(-15, 4.2, 47), (-11, 3.8, 41)], [(1, 2.6, 8), (1, 2.6, 8)], [44, 42], dict(level=6, hills=7, seed=4, flat=[(0, 0, 30, 60)]), [["houses", dict(kind="mud", wall="#6f6a62", lit="#ffb060", spots=[(-12, -4, 0.4, 1), (2, -12, 0.0, 1.2), (14, -3, -0.5, 1), (9, 11, -2.4, 0.9), (-7, 12, 2.6, 0.9)])], ["fires", dict(spots=[(0.6, 19, 0, 1.0)], power=1500)], ["robed", dict(spots=[(2.6, 21.5, -2.0, 1.0), (-1.6, 21.0, 2.2, 1.05), (0.4, 16.6, 0.1, 1.0)], kinds=[113, 112, 110])], ["trees", dict(n=60, r=130, least=34, dead=True, clear=[(-13, 42, 22)])], ["stones", dict(n=80, r=90, clear=[(0, 0, 22)])]], **{**NIGHT, "haze": 6, "ash": 0.8, "whole": 0.16}),
    ]),
    ("The ending", True, [
        shot("both", "Then Ultron joins forces with the zombies, and Salvation has to face them both.", [["Ultron allies with the zombies, and the refuge has to face both."]],
             [(0.6, 2.3, 31), (0.2, 2.9, 34)], [(0, 2.6, -10), (0, 2.6, -10)], [44, 46], dict(level=6, hills=4, seed=4, flat=[(0, 0, 60, 60)]), [["houses", dict(kind="mud", wall="#6f6a62", lit="#ffb060", spots=[(-13, 18, 0.4, 1), (14, 17, -0.5, 1)])], ["robed", dict(spots=[(-0.9, 21, 3.1, 1.05), (0.7, 20.6, 3.2, 1.0), (2.0, 21.4, 3.0, 1.0)], kinds=[112, 113, 110])], ["fires", dict(spots=[(-3.4, 15, 0, 1.0), (4.4, 14, 0, 1.0)], power=1500)], ["horde", dict(n=150, x=-17, z=-20, wide=17, deep=24, a=0.35, clear=9)], ["horde", dict(body="steel", n=130, x=17, z=-20, wide=17, deep=24, a=-0.35, k=(1.05, 1.1), speed=0.8, gap=1.7, clear=9)]], **{**DUSK, "haze": 7, "ash": 0.85, "whole": 0.25}),
    ]),
])

FILMS["new_xandar"] = dict(title="New Xandar", source="Infinity Gauntlet #1-5", read="Infinity Gauntlet #1-5 (2015)", chapters=[
    ("The Annihilation Wave", False, [
        shot("land", "This is New Xandar, an Earth stripped bare by an insect swarm: the Annihilation Wave.", [["An Earth stripped by the insect-like Annihilation Wave, which migrates toward the Shield every season."]],
             [(-30, 52, 230), (-16, 46, 200)], [(10, 34, 0), (10, 36, 0)], [46, 44], dict(like="dystopia"), [["ruin", {}], ["flock", dict(n=15000, x=30, z=40, y=74, wide=150, long_=760, a=-1.2)]], air=True, step=1, haze=3.4, ash=0.6, roof=0.10, veil=0.6, water=0, gel=[1.05, 1.04, 0.82]),
        shot("shield", "Every season, the swarm moves toward the Shield.", [["An Earth stripped by the insect-like Annihilation Wave, which migrates toward the Shield every season."]],
             [(60, 6, 190), (54, 8, 180)], [(-20, 46, 0), (-26, 50, 0)], [52, 50], SHIELD, [["wall_of_the_shield", dict(far=40)], ["swarm", {}]], step=1, haze=2.2, ash=0.7, roof=0.10, veil=0.75),
    ]),
    ("Anwen's family", False, [
        shot("family", "Anwen Bakian is a young Nova. She and her family survive in the ruins.", [["Anwen Bakian, a young Nova", "Anwen's family survives in the ruins while Thanos gathers the Infinity Stones."]],
             [(3.4, 1.3, 101), (2.6, 1.4, 98.6)], [(-0.4, 1.7, 88), (-0.4, 2.0, 88)], [40, 38], dict(like="dystopia"), [["ruin", {}], ["robed", dict(spots=[(0.5, 95.2, 3.2, 0.92), (-1.3, 94.4, 3.0, 1.06), (2.1, 94.4, 3.3, 0.98), (1.35, 94.9, 3.1, 0.66)], kinds=[111, 112, 113, 100], hair="#17110d")]], haze=5.5, ash=0.7, roof=0.10, veil=0.75, water=0, gel=[1.05, 1.04, 0.82]),
        shot("thanos", "Meanwhile, Thanos is gathering the Infinity Stones.", [["Anwen's family survives in the ruins while Thanos gathers the Infinity Stones."]],
             [(4.6, 1.0, 100.5), (3.8, 1.1, 99)], [(0, 2.0, 92), (0, 2.2, 92)], [42, 40], dict(like="dystopia"), [["ruin", {}], ["cast", dict(who=[("hulk", "stand", 0, 92, 0.6, 1.0, "#5b4a63")])], ["gem", dict(x=1.3, z=95.6, y=0.95, colour="#4060ff")], ["gem", dict(x=1.7, z=95.2, y=1.10, colour="#ff3a30")], ["gem", dict(x=2.1, z=94.8, y=1.0, colour="#ffc030")]], haze=6, ash=0.7, roof=0.10, veil=0.8, water=0, whole=0.28, gel=[0.98, 0.95, 1.0]),
    ]),
    ("The ending", True, [
        shot("false", "Anwen tricks him with a false stone.", [["She tricks him with a false stone."]],
             [(0.5, 0.42, 96.4), (0.4, 0.40, 95.9)], [(0, 0.20, 94), (0, 0.24, 94)], [34, 30], dict(like="dystopia"), [["ruin", {}], ["gem", dict(x=0.05, z=94.3, y=0.09, colour="#40e070", size=0.05)], ["cast", dict(who=[("hulk", "stand", -1.0, 88.5, 0.2, 1.0, "#5b4a63")])]], haze=6, ash=0.7, roof=0.10, veil=0.8, water=0, whole=0.26, gel=[1.0, 1.0, 0.9]),
    ]),
])

SAND = dict(level=6, dunes=9, seed=3, flat=[(0, 0, 150, 160)])
FILMS["egyptia"] = dict(title="Egyptia", source="Secret Wars Journal #1, #4", read="Secret Wars Journal #1 and #4 (2015)", chapters=[
    ("Two kingdoms", False, [
        shot("land", "This is Egyptia: an Upper and a Lower Kingdom, now allies. Khonshu and Bast rule it.", [["An Egyptian realm of an Upper and a Lower Kingdom, now allied.", "Khonshu and Bast"]],
             [(-150, 34, 250), (-124, 30, 226)], [(20, 34, 0), (24, 34, 0)], [40, 38], SAND, [["pyramids", dict(spots=[(0, -40, 74, 92), (150, -130, 62, 78), (-110, -190, 40, 50), (70, 70, 17, 21), (108, 76, 14, 18)])], ["houses", dict(kind="mud", wall="#a98a63", spots=[(-80 + 13 * (i % 7) + 3 * (i % 3), 96 + 14 * (i // 7), 0.2 * (i % 5), 1.0) for i in range(35)])]], air=True, step=3, haze=1.6, **{k: v for k, v in DUSK.items() if k != "whole"}),
        shot("slaves", "Its pyramids were built by enslaved mutants.", [["Pyramids built by enslaved mutants"]],
             [(-7, 1.5, 66), (-5.6, 1.6, 62)], [(3, 6, 20), (3, 9, 20)], [48, 46], SAND, [["pyramids", dict(spots=[(20, -60, 74, 92)])], ["blocks", dict(spots=[(3.5, 45, 0.0, 1.5), (9, 38, 0.3, 1.3), (-9, 30, 0.6, 1.4)])], ["robed", dict(spots=[(1.6, 49, 3.1), (3.2, 50, 3.2), (4.9, 49.2, 3.0), (6.0, 47.0, 3.4), (0.6, 46, 2.8), (-6, 36, 1.0), (-11, 35, 2.0), (10, 42, 3.0), (12, 40, 3.3), (7, 43, 2.9)], kinds=[8, 12, 9, 7, 13])], ["stones", dict(n=70, x=5, z=30, r=50, size=(0.3, 1.6), clear=[(3, 47, 6)])]], haze=1.8),
    ]),
    ("Khonshu's curfew", False, [
        shot("curfew", "Khonshu keeps a curfew, and mutants are held as slaves.", [["Khonshu keeps a curfew, and mutants are held as slaves."]],
             [(1.6, 1.7, 40), (1.0, 1.7, 36)], [(0, 4.5, 0), (0, 5.4, 0)], [48, 46], SAND, [["houses", dict(kind="mud", wall="#a98a63", spots=[(s * (8.5 + (i % 2)), 38 - i * 10, -s * 1.57, 1.0) for i in range(7) for s in (-1, 1)])], ["fires", dict(spots=[(-4.4, 22, 1.2, 0.35), (4.3, 6, 1.2, 0.35)], power=700)], ["pyramids", dict(spots=[(10, -190, 74, 92)])], ["robed", dict(spots=[(2.0, 9, 3.0), (-1.4, 7, 3.2)], kinds=[1, 9])]], **{**NIGHT, "whole": 0.15}),
        shot("court", "The two kingdoms once had a dispute. It was settled in Doom's court.", [["The dispute between the two kingdoms was settled in Doom's court."]],
             [(2.2, 1.6, 6), (1.4, 1.7, 2)], [(0, 5.0, -50), (0, 5.4, -50)], [44, 42], dict(level=6, rough=0.1), [["hall", dict(long_=66)], ["robed", dict(spots=[(-3.6, -26, 3.1), (-5.0, -24, 3.0), (-4.4, -28, 3.2), (3.8, -26, 3.1), (5.2, -25, 3.2), (4.6, -29, 3.0)], kinds=[1, 9, 3, 7])]], sun=0.0, fill=0.05, whole=0.17, people=0.17),
    ]),
])

FILMS["limbo"] = dict(title="Limbo", source="Inferno #1-5", read="Inferno #1-5 (2015)", chapters=[
    ("The city of demons", False, [
        shot("land", "This is Limbo, a Manhattan where the demons were never stopped.", [["A Manhattan where demons were never stopped."]],
             [(-40, 96, 250), (-26, 88, 226)], [(6, 50, 0), (6, 52, 0)], [44, 42], CITY, [["towers", dict(seed=11, high=(40, 200), night=0.05, tint="#6a5a50")], ["fires", dict(spots=[(-60, 60, 30, 9), (40, 20, 60, 12), (90, 90, 24, 9), (-20, -60, 90, 14), (10, 120, 0, 9), (-110, 0, 40, 12), (0, 40, 0, 8), (150, -40, 50, 16)], power=2600)], ["smoke", dict(spots=[(-60, 40, 60, 46), (60, -10, 100, 60), (-10, -90, 120, 80), (130, 40, 70, 54)], colour=(0.34, 0.13, 0.05))]], air=True, haze=4.5, ash=0.8, roof=0.07, whole=0.20, sun=5, fill=0.5, gel=[1.35, 0.72, 0.46], soil=["#2c2522", 0.95, 0.6], water=0),
        shot("sealed", "The infested part is sealed off from the rest.", [["The infested part is sealed off from the rest of the domain."]],
             [(3.0, 1.6, 74), (2.2, 1.8, 70)], [(0, 9, 20), (0, 12, 20)], [54, 52], CITY, [["towers", dict(seed=11, high=(40, 200), night=0.03, tint="#6a5a50")], ["street", dict(lines=True)], ["barrier", dict(z=34, high=12)], ["fires", dict(spots=[(-16, 14, 8, 7), (13, 6, 6, 9), (0, 10, 6, 7), (-8.5, 45, 1.0, 0.7), (8.5, 45, 1.0, 0.7)], power=2400)], ["smoke", dict(spots=[(-6, 0, 34, 24), (16, -10, 50, 32)], colour=(0.34, 0.13, 0.05))]], haze=6, ash=0.7, roof=0.07, whole=0.19, sun=4, fill=0.45, gel=[1.30, 0.74, 0.50], soil=["#2c2522", 0.95, 0.6], water=0),
    ]),
    ("Colossus and Illyana", False, [
        shot("rescue", "Once a year, Colossus leads a team inside, to rescue his sister Illyana.", [["Once a year Colossus leads a team in to rescue his sister Illyana."]],
             [(2.2, 0.9, 62), (1.5, 1.0, 58)], [(0, 2.4, 30), (0, 3.2, 30)], [42, 42], CITY, [["towers", dict(seed=11, high=(40, 200), night=0.03, tint="#6a5a50")], ["street", dict(lines=True)], ["cast", dict(who=[("human", "guard", 0.0, 51, 3.14, 1.0, "metal")])], ["robed", dict(spots=[(-2.2, 53, 3.0, 1.03), (2.3, 52.6, 3.25, 0.98), (-3.6, 51.6, 3.1, 1.0)], kinds=[118, 111, 112])], ["fires", dict(spots=[(-9, 34, 0, 4), (10, 22, 0, 6), (-4, 6, 0, 7), (6, -10, 0, 9), (-14, 14, 10, 8)], power=1700)], ["smoke", dict(spots=[(-8, 0, 26, 22), (12, -10, 40, 30)], colour=(0.34, 0.13, 0.05))]], haze=8, ash=0.7, roof=0.07, whole=0.20, people=0.17, sun=4, fill=0.5, gel=[1.30, 0.74, 0.50], soil=["#2c2522", 0.95, 0.6], water=0),
    ]),
    ("The ending", True, [
        shot("throne", ["But Illyana takes over the domain, and Colossus has to kill her.", "Then Madelyne Pryor takes her power, and the throne."], [["She takes over the domain instead, and Colossus has to kill her."], ["Madelyne Pryor takes her power and the throne."]],
             [(1.6, 1.6, 4), (0.8, 2.0, -8)], [(0, 5, -56), (0, 5.4, -56)], [42, 40], dict(level=6, rough=0.1), [["hall", dict(glow="#ff5a20", dark="#231a16", light_="#5d4a40", power=7000, fire=True)]], sun=0.0, fill=0.05, whole=0.16),
    ]),
])

JUNGLE = dict(level=7, hills=6, seed=6, cones=[(120, -760, 330, 560, 46), (-420, -900, 210, 430, 30)], splat=(0, 0.8, 0.3))
FILMS["valley_of_flame"] = dict(title="Valley of Flame", source="Secret Wars (2015)", read="No series of its own", chapters=[
    ("A prehistoric land", False, [
        shot("land", "This is the Valley of Flame, a prehistoric land of jungle and volcanoes.", [["A prehistoric land of jungle and volcanoes, similar to the Savage Land."]],
             [(-60, 62, 250), (-40, 56, 214)], [(70, 96, -500), (76, 104, -500)], [44, 42], JUNGLE, [["trees", dict(n=2600, x=10, z=-60, r=420, k=(0.9, 1.7))], ["lava", dict(x=120, z=-760, runs=11, wide=7, start=44, long_=620, power=14)], ["smoke", dict(spots=[(120, -760, 60, 90), (150, -770, 190, 150), (210, -790, 330, 210)], colour=(0.42, 0.30, 0.24), most=0.85)]], air=True, step=3, haze=1.7, soil=["#46512a", 0.85, 0.7], cliff=["#3a3230", 0.9, 0.8], whole=0.34, gel=[1.12, 0.94, 0.86]),
        shot("kind", "Devil Dinosaur's kind live here.", [["Devil Dinosaur's kind"]],
             [(-9, 1.4, 27), (-7.6, 1.6, 24)], [(1, 4.6, 4), (1.5, 5.0, 2)], [48, 46], JUNGLE, [["beast", dict(spots=[("dinosaur", "arrival_arena", 1, 3, 4, -0.9, 1.0, 0.5), ("dinosaur", "arrival_arena", 1, -11, -20, 0.5, 0.85, 0.4)])], ["trees", dict(n=210, x=0, z=-20, r=84, least=15, clear=[(3, 4, 9), (-11, -20, 8), (-4, 18, 8)], k=(0.8, 1.5))], ["grass", dict(n=3000)], ["grass", dict(n=320, kind="under", k=(0.7, 1.5))], ["lava", dict(x=120, z=-760, runs=11, wide=7, start=44, long_=620, power=14)]], haze=3, soil=["#4a4a2a", 0.8, 0.7], gel=[1.10, 0.95, 0.88], beast=[0.95, 0.42, 0.30]),
        shot("quiet", "No main story of its own is recorded in the comics we used.", [["No main story of its own is recorded in the sources used."]],
             [(30, 20, 60), (22, 26, 44)], [(110, 120, -700), (116, 130, -700)], [40, 38], JUNGLE, [["trees", dict(n=2000, x=60, z=-120, r=360, k=(0.9, 1.7))], ["lava", dict(x=120, z=-760, runs=11, wide=7, start=44, long_=620, power=16)], ["smoke", dict(spots=[(120, -760, 60, 90), (150, -770, 190, 150)], colour=(0.30, 0.16, 0.12), most=0.85)]], air=True, step=3, soil=["#46512a", 0.85, 0.7], cliff=["#3a3230", 0.9, 0.8], **{**NIGHT, "whole": 0.17, "gel": [0.80, 0.62, 0.86], "haze": 2.4}),
    ]),
])

FILMS["manhattan"] = dict(title="Manhattan", source="Ultimate End #1-5", read="Ultimate End #1-5 and Inhumans: Attilan Rising #1-5 (2015)", chapters=[
    ("Two cities in one", False, [
        shot("land", "This is Manhattan. It is really two, from two Earths, joined where the last two universes met.", [["Two Manhattans, from Earth-616 and Earth-1610, fused where the last two universes met."]],
             [(-30, 150, 420), (-12, 132, 370)], [(0, 60, 0), (0, 62, 0)], [40, 38], dict(level=6, rough=0.3, sea=[(200, 470, 40)]), [["towers", dict(seed=21, high=(40, 250), core=230, reach=640, night=0.10)]], air=True, step=3, haze=2.6, soil=["#3a3a3a", 0.95, 0.5], **DUSK),
        shot("street", "One side comes from Earth-616, and the other from Earth-1610.", [["The Earth-616 side", "The Earth-1610 side"]],
             [(1.6, 1.7, 90), (1.0, 1.9, 84)], [(0, 14, 20), (0, 20, 20)], [54, 54], dict(level=6, rough=0.2), [["towers", dict(seed=21, high=(40, 250), core=230, reach=560, night=0.05)], ["street", {}]], step=2, haze=3.4, soil=["#3a3a3a", 0.95, 0.5], **DUSK),
    ]),
    ("New Attilan", False, [
        shot("attilan", "Medusa rules from New Attilan, the city of the Inhumans.", [["Medusa, in New Attilan", "New Attilan, the Inhuman city"]],
             [(-190, 26, 190), (-160, 34, 170)], [(10, 46, 0), (10, 50, 0)], [38, 36], dict(level=9, island=(92, 34)), [["castle", dict(x=0, z=0, k=1.5, light="#d8d2c4", dark="#8c8678", roof="#4f7f96", tall=1.7, lit="#bfe8ff", seed=5)], ["towers", dict(seed=30, step=30, reach=84, high=(20, 90), core=60, tint="#a8d0dc", clear=[(0, 0, 62)], crown=True)]], air=True, step=2, haze=2.0, soil=["#66705c", 0.9, 0.5], cliff=["#6d6963", 0.95, 0.6], gel=[1.06, 0.98, 0.98]),
        shot("under", "Under the streets is another city: Monster Metropolis.", [["Monster Metropolis, underground"]],
             [(1.8, 1.7, 40), (1.0, 1.9, 35)], [(0, 6, 0), (0, 7.5, 0)], [54, 52], dict(level=6, rough=0.8), [["cave", {}], ["houses", dict(kind="village", wall="#4d4a48", roof="#2a2624", lit="#8fff9a", spots=[(s * (9 + 2 * (i % 2)), 34 - i * 11, -s * 1.57, 1.1) for i in range(6) for s in (-1, 1)])], ["fires", dict(spots=[(-4.4, 24, 1.4, 0.4), (4.4, 12, 1.4, 0.4), (-4.4, 0, 1.4, 0.4)], power=700, colour=(0.4, 1.0, 0.35))], ["robed", dict(spots=[(1.8, 14, 0.2), (-2.0, 17, 0.1), (0.4, 9, 3.0), (2.6, 5, 3.1), (-1.5, 6, 0.4)], kinds=[1, 9, 7])]], sun=0.0, fill=0.04, whole=0.15, haze=6, ash=0.8, soil=["#33302e", 0.9, 0.7]),
    ]),
    ("The ending", True, [
        shot("bolt", ["Black Bolt secretly helps the resistance.", "He clashes with Doom, and is made ruler. Medusa now leads the rebels."], [["Black Bolt secretly works with the resistance called the Voice Unheard."], ["After a clash with Doom he is made ruler and Medusa leads the rebels."]],
             [(3.0, 62.1, 6.5), (2.0, 62.3, 5.0)], [(0, 62.2, -4), (0, 62.8, -6)], [42, 40], dict(level=6, rough=0.3), [["towers", dict(seed=21, high=(40, 210), core=230, reach=560, night=0.22, clear=[(0, 0, 30)])], ["rooftop", dict(y=60)], ["cast2", dict(y=60, who=[("human", "stand", -0.6, -1.4, 3.14, 0.80, "#c49a80"), ("human", "guard", 1.6, -2.4, 2.6, 0.74, "#c49a80")])], ["lampgreen", dict(x=-10, z=-60, y=90, power=90000)]], air=True, haze=3.4, **{**NIGHT, "whole": 0.18}),
    ]),
])

ROOTS = dict(level=9, hills=9, seed=9, flat=[(0, 0, 60, 80)], mounts=(260, 620, 420), splat=(0, 0.5, 0.3))
FILMS["doomstadt"] = dict(title="Doomstadt", source="Secret Wars #1-9", read="Secret Wars #1-9 (2015)", chapters=[
    ("The capital", False, [
        shot("land", "This is Doomstadt, the capital. Above Castle Doom stands Yggdrasil, the World Tree.", [["The capital. Doom judges from a throne on Yggdrasil, the World Tree.", "Castle Doom"]],
             [(-190, 70, 300), (-160, 62, 268)], [(6, 78, 0), (6, 82, 0)], [42, 40], ROOTS, [["great_tree", dict(x=-34, z=-60, high=210, thick=19)], ["castle", dict(x=20, z=10, k=1.35, light="#6f6a61", dark="#2c2926", roof="#26332c", tall=1.35, lit="#8dffb0")], ["trees", dict(n=1500, x=-30, z=60, r=300, least=84)]], air=True, step=3, haze=1.9, soil=GREEN, cliff=["#5b5a58", 0.9, 0.8]),
        shot("throne", "God Emperor Doom judges from a throne on the tree.", [["God Emperor Doom", "Doom judges from a throne on Yggdrasil, the World Tree."]],
             [(2.0, 1.6, 6), (1.2, 1.8, 1)], [(0, 6, -56), (0, 6.6, -56)], [44, 42], dict(level=6, rough=0.1), [["hall", dict(light_="#6a5b48", dark="#2a221b")], ["robed", dict(n=26, spots=[(s * (3.2 + 1.1 * (i % 3)), -14 - 2.1 * i, 3.14) for i in range(11) for s in (-1, 1)])]], sun=0.0, fill=0.05, whole=0.17, people=0.17),
        shot("killiseum", "On the outskirts is the Killiseum, the arena of Arcade.", [["The Killiseum, Arcade's arena on the outskirts"]],
             [(-12, 2.1, 8), (-9.4, 2.9, 7.2)], [(14, 7, -10), (15, 8.5, -10)], [58, 56], dict(level=6, rough=0.4), [["arena", dict(x=0, z=0)]], haze=1.6),
    ]),
    ("The ending", True, [
        shot("battle", ["The Prophet's army marches on the castle, and the barons and the Thors join the battle.", "Reed Richards wins the power that made Doom a god."], [["The Prophet's army marches on the castle and the barons and Thors join the battle."], ["Reed Richards wins the power that made Doom a god."]],
             [(-20, 5, 176), (-12, 9, 166)], [(10, 34, 0), (12, 46, 0)], [50, 48], dict(level=9, hills=3, seed=9, flat=[(0, 60, 150, 120)], mounts=(260, 620, 420)), [["great_tree", dict(x=-34, z=-60, high=210, thick=19)], ["castle", dict(x=20, z=10, k=1.35, light="#6f6a61", dark="#2c2926", roof="#26332c", tall=1.35, lit="#8dffb0")], ["horde", dict(body="human", n=330, x=0, z=118, wide=62, deep=42, a=3.14, tints=("#c49a80", "#8a5a44", "#b58c74", "#6b4634", "#a98068"), speed=0.8, clear=7)], ["bolts", dict(spots=[(-50, 20, 60, 130), (84, 10, 70, 130), (30, -60, 100, 120)])], ["fires", dict(spots=[(-34, 60, 0, 6), (52, 66, 0, 7), (6, 48, 0, 5), (30, 20, 30, 8)], power=1500)], ["column", dict(spots=[(-34, 50, 0, 18), (56, 50, 0, 22)])]], haze=3.6, ash=0.5, soil=["#4a4634", 0.8, 0.7], cliff=["#5b5a58", 0.9, 0.8], sun=9, whole=0.24, gel=[0.82, 1.0, 0.92]),
    ]),
])

"""The pictures of the main story (scripts/film/saga_words.py has the words): where the camera is, who is there and what they do.

python scripts/film/saga_plan.py sw2 && python scripts/film/make.py preview sw2 story=secret_wars
What happens in each picture follows docs/research/secret-wars-scenes.md. Rooms, distances, light and camera are our own.
Lens heights count from the ground under the camera, unless air=True. People with a = 0 look south, toward the camera.
"""
import math

PICTURES = {}


def pic(name, at, look, fov, land, parts, air=False, step=2, mark=None, **sky):
    PICTURES[name] = dict(at=at, look=look, fov=fov, land=land, parts=parts, air=air, step=step, mark=mark, sky=sky)


def who(m, x=0, z=0, a=0.0, p="stand", **more):
    return dict(m=m, x=x, z=z, a=a, p=p, **more)


ACT = lambda *w, **k: ["actors", dict(who=list(w), **k)]
FLAT = lambda level=8, **k: dict(level=level, rough=0.12, **k)
S_, N_, E_, W_ = 0.0, math.pi, math.pi / 2, -math.pi / 2  # which way somebody looks

NIGHT = dict(sun=6, fill=0.45, whole=0.13, people=0.22, gel=[0.50, 0.68, 1.10], seen=0.07, glow=0.10)
DUSK = dict(sun=15, whole=0.30, people=0.33, gel=[1.14, 0.95, 0.88])
RED = dict(sun=9, fill=0.75, whole=0.26, people=0.30, gel=[1.45, 0.66, 0.48], haze=3.0)
ROOM = dict(sun=9, fill=0.34, whole=0.25, people=0.36, gel=[0.98, 1.0, 0.95], haze=1.2)
SEA = ["#2f4a5a", 0.6, 0.8]

# ---------------------------------------------------------------- places that come back

HALL = FLAT(9, hills=3, seed=9, flat=[(0, 0, 60, 40)])


def throne(*more, x=0, z=-9, warm=1.0, up=1.6):
    """Doom's hall among the roots of the world tree."""
    return [["paving", dict(w=64, d=64)], ["roots", dict(x=0, z=-2, r=22, high=20, n=30, thick=1.25)], ["seat", dict(x=x, z=z, up=up)], ["braziers", dict(spots=[(-5.2, -5.2), (5.2, -5.2), (-7.5, 3.0), (7.5, 3.0)], power=520 * warm, size=0.55)],
            ["lantern", dict(x=0, y=15, z=-8, power=8000, colour="#cfe8d2", size=1.6)], ["lantern", dict(x=-9, y=5.5, z=6, power=1500, colour="#9fc4d8", size=3.0)], ["lantern", dict(x=-3.0, y=4.4, z=0.5, power=1700, colour="#ffe6c4", size=1.2)], *more]  # the last lamp reaches into the hood


THORS = ["thor_old", "thor_young", "thor_man", "thor_jane"]
COURT = [["crowd", dict(models=["thor_young", "thor_man"], n=8, x=-9.5, z=-3, wide=1.2, deep=6, a=E_, p=("proud", "stand"), hold_=("hammer", "handR"), kinds=2, seed=3)], ["crowd", dict(models=["thor_man", "thor_young"], n=8, x=9.5, z=-3, wide=1.2, deep=6, a=W_, p=("stand", "proud"), hold_=("hammer", "handR"), kinds=2, seed=4)]]


def rulers(doom="throne", susan="clasped", **more):
    """Doom on the throne and Susan beside him."""
    return [who("doom", 0, -9.35, 0, doom, on="seat", **more), who("susan", 1.75, -8.7, -0.12, susan, on="seat")]


YARD = FLAT(6, hills=2, seed=4, flat=[(0, 0, 80, 60)])
DOOMGARD = [["hall", dict(long_=80, wide=14, high=19, glow="#58ff9c", throne=False, columns=9)]]
FACE = ["colossus", dict(spots=[("face", 0, -52, 0, 11, 15.5, 0, 0)], colour="#8d8a80")]  # the stone face of their god is Doom's: see stone_doom
STONE_DOOM = lambda x=0, z=-44, k=7.0, **m: who("doom", x, z, 0, "king", k=k, stone="#8f8b82", **m)

PIT = dict(level=5, rough=0.5, hills=2, seed=12, flat=[(0, 0, 40, 30)])
UNDER = [["cave", dict(r=70, high=52, n=1500, size=(15, 27))], ["colossus", dict(spots=[("face", -21, -42, 0.45, 16, 15.0, 0.20, 0.22), ("hand", 23, -38, -0.5, 14, 10.0, 0.1, -0.30), ("face", 38, -8, -1.7, 12, 12.0, -0.1, 0.4), ("both", -40, 4, 1.6, 12, 10.0, 0.0, 0.2)])], ["lantern", dict(x=-30, y=3, z=-24, power=15000, colour="#ffc890", size=4)], ["lantern", dict(x=32, y=4, z=-20, power=13000, colour="#a9c8ff", size=5)]]
DIG = [["dig", dict(r=26)], ["stones", dict(n=90, r=40, size=(0.3, 2.2))]]
OLD_SHIP = lambda **k: ["raft", dict(dict(x=0, z=-17, y=2.4, a=E_, old=1.0, lit=0.25), **k)]

ISLE = dict(level=5, rough=0.5, hills=5, seed=21, island=(130, 60), sea=[(0, 60, 220)], flat=[(0, 0, 26, 18)], splat=(0.06, 0.92, 0.02))
ISLE_SKY = dict(sun=22, whole=0.36, people=0.36, haze=3.0, gel=[0.95, 1.0, 1.06])
TREES = [["grass", dict(n=9000, r=26)], ["trees", dict(n=120, r=90, least=24, view=0.5, k=(0.7, 1.2))]]
ISLE_SHIP = lambda **k: ["raft", dict(dict(x=0, z=-15, y=2.6, a=E_, old=0.3, lit=1.0), **k)]

FIELD = dict(level=7, rough=0.45, hills=3, seed=31, flat=[(0, 0, 60, 60)])
WAR = [["fires", dict(spots=[(-13, -16, 0.1, 1.6), (12, -22, 0.1, 2.0), (22, -9, 0.1, 1.2)], power=2600)], ["column", dict(spots=[(-13, -17, 1.0, 8), (12, -23, 1.0, 11), (-50, -90, 0, 24), (60, -120, 0, 30)])], ["stones", dict(n=60, r=34, size=(0.2, 1.6))]]
WARSKY = dict(sun=10, fill=0.7, whole=0.25, people=0.30, gel=[1.10, 0.92, 0.80], haze=5.0)
WARNIGHT = dict(sun=8, fill=0.5, whole=0.20, people=0.25, gel=[0.62, 0.74, 1.05], haze=5.0)

NY = dict(level=6, rough=0.05)
CITY = [["towers", dict(seed=3, high=(50, 190), avenue=15)], ["street", dict(x0=-9, x1=9)]]
OTHER_EARTH = lambda **k: ["earth", dict(dict(x=60, y=1350, z=-1500, r=950, red=0.35, light=(0.5, -0.3, 0.5)), **k)]
TODAY = (100, 101, 102, 103, 104, 105, 110, 111, 112, 113, 114, 115)  # see watchers.TODAY
SPACE = dict(sun=20, fill=0.10, whole=0.20, people=0.30, haze=0.0, ash=0.0)

GARDEN = FLAT(6, hills=2, seed=17, flat=[(0, 0, 34, 24)], splat=(0.0, 0.96, 0.04))
GREENS = [["grass", dict(n=12000, r=24, k=(0.35, 0.7))], ["trees", dict(n=90, r=80, least=17, view=0.55, k=(0.8, 1.5))]]
STATUES = lambda x=0, z=-15, k=4.2: [ACT(who("reece", x - 4.5, z, 0.12, "stand", k=k, stone="#a7a093"), who("strange", x + 4.5, z, -0.12, "behind", k=k, stone="#aca598"), wind=0)]

# ---------------------------------------------------------------- 1. The last day

pic("sky", [(0.6, 1.7, 40), (0.2, 2.4, 33)], [(0, 9, 0), (4, 34, -30)], [48, 58], NY,
    [*CITY, OTHER_EARTH(), ["robed", dict(n=46, x=0, z=8, r=26, least=2, gap=1.1, face=(8, -300), kinds=TODAY, up=0.05)], ["column", dict(spots=[(-90, -260, 0, 40), (120, -340, 0, 50)])]], **RED)

pic("maker", [(0.9, 161.75, 3.8), (0.35, 161.72, 2.7)], [(0, 161.62, 0), (0, 161.70, 0)], [32, 27], FLAT(6),
    [["skyroom", dict(up=160, colour="#ff9a6a", r=9)], ACT(who("maker", 0, 0, 0.18, [(0, "behind"), (0.45, "behind"), (0.7, "finger"), (1, "behind")], look="cam", star=True), key=0.6)], **RED)

pic("reed", [(-1.7, 151.55, 3.6), (-0.9, 151.58, 2.5)], [(0.05, 151.5, 0), (0, 151.64, 0)], [34, 27], FLAT(6),
    [["skyroom", dict(up=150, r=9.5, colour="#9fd4ff", table=False)], ["lab", {}],
     ACT(who("reed", 0, 0, -0.25, [(0, "think"), (0.35, "think"), (0.6, "stand"), (1, "weight")], look=(-0.4, 1.2, 3.0), star=True), key=0.8)], **RED)

pic("raft", [(-7.6, 1.7, 9.2), (-5.4, 1.65, 6.4)], [(-0.6, 2.7, -3), (-0.9, 2.3, -3)], [46, 40], NY,
    [["paving", dict(w=30, d=30, light="#8b8f92", dark="#55595c", size=(3, 3))], ["raft", dict(x=0, z=-8, y=4.2, a=E_, lit=1.5)], ["towers", dict(seed=5, core=150, high=(40, 150))], OTHER_EARTH(x=-300),
     ["lantern", dict(x=-8, y=9, z=4, power=2600, colour="#ffe2b8", size=1.0)],
     ACT(who("reed", -2.6, 1.6, 2.6, [(0, "point"), (0.5, "talk"), (1, "stand")], look=(0, 2, -6), star=True), who("susan", -1.3, 1.2, -2.6, [(0, "talk"), (1, "weight")], look=0),
         who("panther", 3.4, 0.6, 2.4, path=[(0, 4.4, 3.4, 3.5), (1, 2.6, -1.4, 3.5)], walk=True), who("carol", 6.0, 1.8, 3.6, "crossed")),
     ["robed", dict(n=22, x=0, z=0.5, r=9, least=3.4, gap=0.9, face=(0, -8), kinds=TODAY, up=0.05)]], **RED)

pic("fleet", [(3, 1.9, 24), (2, 3.2, 20)], [(-4, 40, -60), (0, 58, -70)], [50, 54], NY,
    [*CITY, OTHER_EARTH(x=300, y=1500), ["warships", dict(spots=[(-60, 190, -330, 0.25, 1.0), (55, 240, -430, -0.1, 1.2), (-150, 270, -560, 0.35, 1.3), (170, 210, -520, -0.35, 1.0), (10, 330, -700, 0.0, 1.5)])],
     ACT(who("thor_jane", path=[(0, 2.2, 8, N_, 4, 0.2), (1, -3.5, -24, N_, 25, 0.7)], p="fly", air=True, hold=[("hammer", "handR")]), who("carol", path=[(0, -2.5, 4, N_, 1.5, 0.2), (0.2, -2.7, 1, N_, 4, 0.4), (1, 2.5, -30, N_, 33, 0.7)], p="fly", air=True, glow="#ffcf6a", glow_power=1.2, star=True),
         who("johnny", path=[(0, 5, -10, N_, 9, 0.3), (1, 6, -44, N_, 42, 0.7)], p="fly", air=True)), ["flames_on", dict(i=2, size=1.3)]], **RED)

pic("streets", [(-1.8, 1.35, 7.4), (-0.8, 1.4, 5.6)], [(0.6, 1.5, -3), (0.8, 1.6, -4)], [44, 42], NY,
    [["towers", dict(seed=3, high=(40, 160), avenue=15)], ["street", dict(x0=-9, x1=9)], ["fires", dict(spots=[(-7, -9, 0.1, 1.5), (7.5, -16, 0.1, 1.9), (3, -34, 0.1, 2.2)], power=2400)], ["column", dict(spots=[(-7, -10, 1, 7), (7.5, -17, 1, 9), (3, -36, 1, 12)])], ["stones", dict(n=70, r=16, size=(0.15, 1.0), clear=[(0, 4, 5)])], ["lantern", dict(x=-5, y=4.5, z=7, power=2600, colour="#ffd0a0", size=1.2)],
     ACT(who("spider", 2.6, 1.6, 2.7, [(0, "crouch"), (0.25, "windup"), (0.4, "punch"), (0.6, "guard"), (0.8, "windup"), (0.92, "punch")]), who("thor_jane", -1.6, -1.5, 2.9, [(0, "swing_up"), (0.3, "swing_down"), (0.5, "guard"), (0.75, "swing_up"), (0.95, "swing_down")], hold=[("hammer", "handR")], star=True), who("quill", 5.4, -2.6, -2.6, [(0, "ready"), (0.4, "guard"), (0.7, "punch")]),
         who("carol", path=[(0, -9, -18, 1.2, 5, 0.6), (1, 7, -12, 1.2, 6.5, 0.6)], p="fly", air=True, glow="#ffcf6a", glow_power=1.0)),
     ["crowd", dict(models=["miles", "carol", "quill"], n=26, x=0, z=-24, wide=8, deep=10, p=("punch", "guard", "windup", "flinch"), jitter=2.5, gap=1.4, seed=9)]], **(RED | dict(haze=4.0)))

pic("phoenix", [(1.8, 2.0, 11), (0.8, 2.2, 8.5)], [(0, 4.6, 0), (0, 5.2, 0)], [42, 46], NY,
    [["towers", dict(seed=3, high=(40, 160), avenue=22)], ["street", dict(x0=-11, x1=11)], ["phoenix", dict(x=0, z=-3, y=5.2, size=9)], ["stones", dict(n=50, r=16, size=(0.15, 1.0), clear=[(0, 6, 5)])],
     ACT(who("cyclops", path=[(0, 0, 0, 0, 0.2), (0.4, 0, 0, 0, 2.2), (1, 0, 0, 0, 3.6)], p=[(0, "proud"), (0.4, "halt"), (1, "smash")], air=True, hover=0.06, glow="#ff8a2e", glow_power=4.0, star=True)), ["flames_on", dict(i=0, size=1.5, power=4.0)]], **RED)

pic("scientists", [(-1.1, 1.5, 3.3), (-0.6, 1.5, 2.7)], [(1.1, 3.9, -8), (1.0, 3.9, -8)], [46, 42], NY,
    [["paving", dict(w=30, d=30, light="#8b8f92", dark="#55595c", size=(3, 3))], ["towers", dict(seed=5, core=90, high=(30, 120))], ["warships", dict(spots=[(12, 37, -95, 1.2, 0.45)], drift=(-1, -2.2, 0.5))], ["fires", dict(spots=[(14, -93, 33, 9)], power=30000)], ["column", dict(spots=[(16, -96, 37, 14)], lean=0.4)],
     ACT(who("susan", 0, 0, 2.55, [(0, "stand"), (0.35, "flinch"), (0.7, "face"), (1, "face")], look=(12, 24, -90), star=True))], **RED)

pic("light", [(-2.4, 1.6, 9.5), (-1.6, 1.7, 8)], [(0.2, 1.7, -3), (0.3, 2.0, -4)], [33, 32], NY,
    [["towers", dict(seed=3, high=(40, 160), avenue=15)], ["street", dict(x0=-9, x1=9)], ["fires", dict(spots=[(-7, -12, 0.1, 1.5), (7.5, -18, 0.1, 1.9)], power=2000)], ["column", dict(spots=[(-7, -13, 1, 7), (7.5, -19, 1, 9)])],
     ["beams", dict(spots=[(-1.6, 0, 0.05), (1.9, -1.6, 0.25), (-3.8, -5, 0.45), (4.4, -8, 0.5)], keys=((0, 0), (0.12, 1), (0.38, 1), (0.5, 0)))],
     ACT(who("spider", -1.6, 0, 0.5, [(0, "ready"), (0.15, "flinch"), (0.35, "raise")], show=[(0, 1), (0.28, 1), (0.42, 0)], light="#cfe9ff"), who("quill", 1.9, -1.6, -0.4, [(0, "guard"), (0.35, "flinch"), (0.5, "raise")], show=[(0, 1), (0.45, 1), (0.6, 0)], light="#cfe9ff", star=True),
         who("carol", -3.8, -5, 0.3, [(0, "ready"), (0.55, "raise")], show=[(0, 1), (0.66, 1), (0.8, 0)], light="#cfe9ff"), who("thor_jane", 4.4, -8, -0.3, [(0, "guard"), (0.6, "raise")], hold=[("hammer", "handR")]))], **RED)

pic("lift", [(-7, 4, 104), (-5, 9, 92)], [(0, 58, 0), (3, 118, -60)], [50, 56], NY,
    [["towers", dict(seed=3, high=(40, 150), avenue=17, core=200)], OTHER_EARTH(x=0, y=900, z=-700, r=640), ["bolts", dict(spots=[(-70, -80, 0, 380), (80, -140, 0, 420), (20, -240, 0, 460)], wide=0.5)],
     ["raft", dict(path=[(0, -2, 34, 0, E_, 0.1), (0.35, 0, 60, -8, E_ - 0.1, 0.25), (1, 8, 175, -80, E_ - 0.4, 0.5)], engine=1.0, door=False)]], **RED)

pic("torn", [(0.9, 1.45, 4.4), (0.4, 1.5, 3.4)], [(0, 1.35, -1), (0, 1.3, -1)], [44, 38], FLAT(6),
    [["noland", {}], ["inside", dict(hatch=((0, 0),), out="#ffb48a", power=7.0, broken=True, seats=False, lit=0.35)], ["fires", dict(spots=[(-2.7, -4.4, 0.1, 0.6)], power=300)],
     ACT(who("susan", 0, -0.6, N_ + 0.35, [(0, "flinch"), (0.3, "halt"), (0.6, "blast"), (1, "blast")], look=(0, 1.6, -8), star=True), who("valeria", 0.75, 1.0, N_ - 0.5, [(0, "flinch"), (1, "crouch")], look=0), who("franklin", -0.85, 0.7, N_ + 0.5, [(0, "crouch"), (1, "crouch")], look=0)),
     ["burst", dict(x=0, z=-3.2, y=1.6, size=3.2, colour="#a9dcff", keys=((0, 0), (0.45, 0.15), (0.7, 0.55), (1, 0.7)), power=0.9, lamp_=700)]], **(ROOM | dict(gel=[1.2, 0.85, 0.75])))

pic("reach", [(2.3, 1.62, 0.5), (1.9, 1.56, -0.3)], [(-0.3, 1.4, -6), (-0.1, 1.42, -7.5)], [46, 42], FLAT(6),
    [["noland", {}], ["inside", dict(hatch=((0, 0),), out="#ffd9b8", power=4.0, seats=False, lit=0.9, long_=12)],
     ACT(who("reed", 0, -1.8, N_, [(0, "ready"), (0.2, "reach_far"), (1, "reach_far")], look=(0, 1.6, -14), stretch=[(0, 1), (0.2, 1), (0.85, 5.2), (1, 5.4)], star=True), who("susan", 0.1, -11.5, 0, [(0, "blast"), (0.6, "reach")], look=0), key=(0.8, 1))], **(ROOM | dict(gel=[1.2, 0.85, 0.75])))

pic("gone", [(0.3, 1.45, 4.0), (0.1, 1.5, 3.4)], [(0, 1.3, 0), (0, 1.35, 0)], [38, 34], FLAT(6),
    [["noland", {}], ["heaven", dict(low="#ffcf9c", high="#fff8ee", mid=0.30, power=2.2)], ["burst", dict(x=0, z=-4, y=1.6, size=9, keys=((0, 0.25), (0.5, 0.6), (1, 1.0)), power=2.0, lamp_=3000)],
     ACT(who("susan", 0, 0, 0, [(0, "reach"), (0.4, "reach"), (0.7, "comfort"), (1, "comfort")], look="cam", show=[(0, 1), (0.45, 1), (0.95, 0)], star=True), who("valeria", 0.55, 0.25, -0.2, "clasped", look="cam", show=[(0, 1), (0.35, 1), (0.8, 0)]), who("franklin", -0.55, 0.2, 0.25, "stand", look="cam", show=[(0, 1), (0.3, 1), (0.75, 0)]), key=1.0)], **(SPACE | dict(whole=0.74, people=0.46)))

pic("grief", [(-0.6, 1.35, 3.6), (-0.3, 1.3, 2.7)], [(0, 1.25, 0), (0, 1.15, 0)], [40, 34], FLAT(6),
    [["inside", dict(hatch=((0, 0.1), (0.45, 1), (1, 1)), out="#ffe6cc", power=6.0, seats=True, lit=0.8, long_=12)],
     ACT(who("reed", 0, 0, 0.1, [(0, "reach"), (0.2, "held"), (0.5, "held"), (0.75, "knees"), (1, "knees")], look=(0.2, 0.3, 2.0), star=True), who("panther", 0.62, -0.42, -0.35, [(0, "reach"), (0.2, "comfort"), (0.75, "kneel2")], look=0), who("carol", -0.68, -0.40, 0.45, [(0, "reach"), (0.2, "comfort"), (1, "comfort")], look=0), who("spider", 1.7, -2.6, -0.4, [(0, "face"), (1, "stand")], look=0), key=0.35)], **ROOM)

pic("end", [(0, 0, 900), (0, 0, 820)], [(0, 0, 0), (0, 0, 0)], [40, 44], FLAT(6),
    [["noland", {}], ["heaven", dict(low="#120608", high="#05060a", mid=0.5, power=0.5, stars=70)], ["earth", dict(x=-330, y=0, z=-300, r=300, move=[(0, 0), (1, 215)], crack=1.0, red=0.5, light=(0.9, -0.5, 0.2))], ["earth", dict(x=330, y=30, z=-300, r=300, move=[(0, 0), (1, -215)], crack=1.0, red=0.5, turn=1.7, light=(-0.9, -0.5, 0.2))],
     ["burst", dict(x=0, z=-200, y=0, size=700, keys=((0, 0.05), (0.5, 0.35), (0.85, 1)), power=5.0, floor=0.0)], ["whiteout", dict(keys=((0.62, 0), (0.86, 1), (1, 1)))]], air=True, **(SPACE | dict(whole=0.27)))

# ---------------------------------------------------------------- 2. The world of God Doom

TREE = [["great_tree", dict(x=-34, z=-60, high=210, thick=19)], ["castle", dict(x=20, z=10, k=1.35, light="#6f6a61", dark="#2c2926", roof="#26332c", tall=1.35, lit="#8dffb0")]]
CAPITAL = dict(level=9, hills=9, seed=9, flat=[(0, 0, 60, 80)], mounts=(260, 620, 420), splat=(0, 0.5, 0.3))

pic("world", [(-420, 190, 520), (-250, 120, 330)], [(0, 90, -40), (0, 95, -40)], [46, 40], CAPITAL,
    [*TREE, ["houses", dict(spots=[(x, z, (x * z) % 6, 1.2) for x in range(-120, 130, 24) for z in range(90, 190, 24)], lit="#ffc27a")], ["trees", dict(n=500, r=420, least=70)]], **(DUSK | dict(sun=20, haze=2.0, whole=0.36, gel=[1.04, 1.0, 0.96])))

pic("hammer", [(-2.6, 1.45, 4.6), (-1.7, 1.5, 3.4)], [(0.0, 1.35, -1.6), (0.0, 1.4, -1.8)], [38, 36], YARD,
    [*DOOMGARD, ["hammer", dict(x=0, z=-1.2, turn=0.4)], ["bolts", dict(spots=[(0, -3.0, 1.0, 16)], wide=0.03, power=2.0e5)],
     ACT(who("thor_novice", 0.0, -1.95, S_, path=[(0, 0, -1.95, S_), (0.55, 0, -1.95, S_), (0.72, -0.2, -3.6, S_, 0.35), (0.84, -0.3, -4.6, S_, 0.0), (1, -0.3, -4.6, S_)], p=[(0, "reach"), (0.2, "work"), (0.5, "work"), (0.62, "fall"), (0.85, "lie")], star=True), who("thor_man", -2.5, -3.6, 0.7, "crossed", look=0), who("thor_young", 2.3, -3.8, -0.7, "stand", look=0, hold=[("hammer", "handR")]))], **ROOM)

pic("lifted", [(1.9, 1.2, 4.4), (1.3, 1.3, 3.6)], [(0, 1.6, 0), (0, 1.8, 0)], [40, 38], YARD,
    [*DOOMGARD, ["bolts", dict(spots=[(-3.5, -7, 0, 17), (4.5, -9, 0, 17), (0.4, -4, 2.6, 17)], wide=0.04, power=2.4e5)], ACT(who("thor_young", 0, 0, 0.1, [(0, "crouch"), (0.3, "swing_up"), (0.55, "raise"), (1, "raise")], hold=[("hammer", "handR")], star=True), key=0.9)], **ROOM)

pic("legend", [(-1.6, 1.65, 3.2), (-1.1, 1.65, 2.5)], [(0.25, 1.68, 0), (0.3, 1.72, 0)], [32, 27], YARD,
    [*DOOMGARD, ["lantern", dict(x=-0.6, y=2.6, z=3.6, power=150, colour="#ffdcb0", size=0.6)], ["braziers", dict(spots=[(-2.8, -3.6), (3.2, -3.0)], power=420)], ACT(who("thor_old", 0.55, -0.1, -0.75, [(0, "talk"), (0.35, "raise"), (0.65, "talk2"), (1, "weight")], look=1, talk=[(0.05, 0.9)], star=True), who("thor_young", -0.6, 0.2, 0.95, "stand", look=0))], **ROOM)

pic("kneel", [(0, 2.0, 11), (0, 3.0, 5)], [(0, 6.0, -30), (0, 7.2, -40)], [44, 42], YARD,
    [*DOOMGARD, ACT(STONE_DOOM(z=-34, k=6.0), wind=0), ["lantern", dict(x=0, y=5, z=-22, power=5000, colour="#9dffc0", size=2.0)], ["lantern", dict(x=-5, y=9, z=6, power=2600, colour="#ffe0b4", size=2.0)],
     ["crowd", dict(models=THORS, n=54, x=0, z=-8, wide=8, deep=15, a=N_, p=("kneel", "kneel2", "kneel"), hold_=("hammer", "handR"), jitter=0.05, gap=1.5, lane=1.2, seed=5)]], **ROOM)

pic("ride", [(2.4, 119.2, 5.4), (1.2, 119.0, 8.6)], [(-1.2, 119.3, -4), (-0.6, 119.4, -4)], [38, 34], dict(level=8, hills=16, seed=7, mounts=(200, 600, 420), splat=(0.7, 0.2, 0.1)),
    [["castle", dict(x=-60, z=-330, k=1.2, light="#a79c88", dark="#4a443a", roof="#3d5a78")], ["trees", dict(n=350, r=520, least=80)],
     ACT(who("thor_old", y=0, path=[(0, -2.2, -7.5, 0.2, 118.6, 0.8), (1, 0.3, 1.2, 0.2, 118.5, 0.8)], p="fly", air=True, hold=[("hammer", "handR")]), who("thor_young", y=0, path=[(0, 1.6, -11, 0.05, 119.2, 0.8), (1, -2.6, -2.2, 0.05, 119.0, 0.8)], p="fly", air=True, hold=[("hammer", "handR")], star=True), key=0.6)], air=True, **(DUSK | dict(sun=24, whole=0.38, gel=[1.05, 1.0, 0.95])))

pic("sinister", [(-1.8, 1.5, 4.6), (-1.1, 1.55, 3.5)], [(0.2, 1.4, 0), (0.15, 1.5, 0)], [36, 30], FLAT(7),
    [["paving", dict(w=16, d=16, light="#4c3a40", dark="#1d1418", wet=0.9)], ["crystals", dict(spots=[(-7, -9, 9, 9), (6, -12, 13, 10), (-14, -20, 22, 9), (15, -24, 26, 10), (2, -34, 34, 12), (9, -4, 4, 8), (-6, -3, 2.4, 7)], colour="#d0203c", glow=0.8)], ["lantern", dict(x=-3, y=4, z=3, power=420, colour="#ffd9d0", size=1.0)], ["lantern", dict(x=4, y=5, z=-4, power=900, colour="#ff3a50", size=1.0)],
     ACT(who("sinister", 0, 0, -0.1, [(0, "clasped"), (0.3, "talk2"), (0.6, "proud"), (1, "clasped")], look="cam", talk=[(0.25, 0.6)], star=True), who("thor_old", 1.7, -1.7, -0.3, "crossed", look=0), who("thor_young", -1.75, -1.6, 0.4, "stand", look=0, hold=[("hammer", "handR")]))], **(DUSK | dict(sun=6, whole=0.2, people=0.32, gel=[1.0, 0.85, 1.05])))

pic("castle", [(-150, 26, 210), (-96, 30, 160)], [(6, 62, 0), (4, 74, 0)], [48, 46], CAPITAL,
    [*TREE, ["houses", dict(spots=[(x + (z % 7), z, (x * z) % 6, 1.2) for x in range(-110, 70, 22) for z in range(60, 130, 22)], lit="#ffc27a")]], **(DUSK | dict(sun=18, haze=1.8, whole=0.34, gel=[1.04, 1.0, 0.96])))

pic("galactus", [(-26, 3, 92), (-18, 3, 74)], [(4, 30, 0), (4, 44, 0)], [50, 54], CAPITAL,
    [["castle", dict(x=34, z=-60, k=1.35, light="#6f6a61", dark="#2c2926", roof="#26332c", tall=1.35, lit="#8dffb0")], ACT(who("galactus", 0, 0, -0.25, [(0, "king"), (1, "weight")], k=26.0, look="cam"), wind=0), ["lantern", dict(x=0, y=66, z=6, power=120000, colour="#ff8a3a", size=4)], ["lantern", dict(x=-16, y=44, z=46, power=260000, colour="#ffd2a0", size=5)], ["fires", dict(spots=[(0.4, -0.5, 54, 11)], power=20000)], ["trees", dict(n=160, r=110, least=26, view=0.5)]], **(NIGHT | dict(sun=9, whole=0.22)))

pic("throne", [(0.0, 1.5, 9.5), (0.35, 2.3, -3.4)], [(0, 3.2, -9), (0.45, 3.1, -9)], [36, 30], HALL,
    throne(*COURT, ACT(who("doom", 0, -9.35, 0, [(0, "throne"), (0.55, "throne"), (0.8, "brood")], on="seat", star=True, look="cam"), who("susan", 1.75, -8.7, -0.12, [(0, "clasped"), (1, "weight")], on="seat", look=(0.0, 1.6, 4.0)),
                       who("valeria", 2.9, -8.2, -0.2, "clasped", on="seat"), who("franklin", 3.5, -8.4, -0.2, "stand", on="seat"))), **ROOM)

pic("sheriff", [(-1.2, 1.5, 3.4), (-0.7, 1.58, 2.5)], [(0.1, 1.5, 0), (0.05, 1.6, 0)], [32, 27], HALL,
    throne(ACT(who("strange", 0, 0, -0.15, [(0, "behind"), (0.45, "proud"), (1, "behind")], look="cam", star=True), *rulers())), **ROOM)

pic("duel", [(-3.4, 1.5, 5.6), (-2.2, 1.55, 4.6)], [(0.1, 1.35, -0.6), (0, 1.35, -0.6)], [38, 34], HALL,
    throne(*COURT, ACT(who("strange", 3.2, -4.6, -0.5, [(0, "point"), (0.3, "behind")], look=1), who("sinister", -0.7, -0.4, 0.95, [(0, "talk2"), (0.25, "pointL"), (0.5, "pointL"), (0.7, "proud")], look=2, talk=[(0.1, 0.5)], star=True), who("brian", 1.9, 0.5, -1.35, [(0, "stand"), (0.6, "flinch"), (0.8, "ready")], look=1), *rulers())), **ROOM)

pic("wins", [(3.2, 1.4, 5.0), (2.2, 1.35, 4.4)], [(0, 1.0, -0.4), (0, 1.1, -0.4)], [40, 38], HALL,
    throne(*COURT, ACT(who("brian", 0.75, 0.2, -1.4, [(0, "windup"), (0.12, "swing_up"), (0.24, "swing_down"), (0.42, "proud"), (0.78, "proud"), (0.9, "flinch")], hold=[("lightsword", "handR")], look=1, star=True), who("sinister", -0.75, -0.3, 1.4, [(0, "guard"), (0.2, "flinch"), (0.32, "fall"), (0.42, "lie"), (0.68, "lie"), (0.84, "crouch"), (1, "stand")], look=0), *rulers())), **ROOM)

pic("finger", [(1.4, 3.5, -5.2), (0.95, 3.45, -6.2)], [(0, 3.05, -9.2), (-0.05, 3.1, -9.2)], [34, 27], HALL,
    throne(ACT(who("doom", 0, -9.35, 0.1, [(0, "throne"), (0.3, dict(like="throne", R=(-0.20, 0.10, 0.42), Rc=0.6, Rw=(-20, 0, 0))), (0.8, dict(like="throne", R=(-0.20, 0.12, 0.42), Rc=0.6, Rw=(-20, 0, 0)))], on="seat", star=True, look="cam"), who("susan", 1.75, -8.7, -0.12, "clasped", on="seat"))), **ROOM)

pic("mercy", [(0.9, 3.6, -4.9), (0.7, 3.55, -5.7)], [(0.5, 2.92, -9), (0.52, 2.98, -9)], [31, 26], HALL,
    throne(ACT(who("doom", 0, -9.35, 0.05, [(0, "brood"), (0.3, dict(like="throne", R=(-0.22, 0.05, 0.40))), (0.6, "throne")], on="seat", look=1), who("susan", 1.10, -8.95, -0.95, [(0, "clasped"), (0.3, "talk"), (0.5, "comfort"), (1, "comfort")], on="seat", look=0, talk=[(0.45, 0.75)], star=True), who("james", -0.3, -3.0, N_, "kneel"), who("brian", 0.9, -2.6, N_, "kneel"))), **ROOM)

# ---------------------------------------------------------------- 3. The ship under the world

#: pictures the Shield's own film already has: story picture -> film, clip
SAME = {"dead": ("the_shield", "behind_dead"), "wave": ("the_shield", "behind_wave"), "machines": ("the_shield", "behind_machines"), "ben": ("the_shield", "ending_face"), "rise": ("the_shield", "ending_rise"), "fall": ("the_shield", "ending_fall")}
SHIELD, TOP = dict(like="shield"), 89.2  # the wall's walkway, metres
WALL = [["wall_of_the_shield", dict(far=30, one=True)]]
SUNSET = dict(sun=16, fill=0.7, whole=0.30, people=0.32, gel=[1.22, 0.92, 0.76], haze=1.8, ash=0.6, roof=0.10, water=0)
HAMMER = [("hammer", "handR")]

pic("shield", [(3.6, TOP + 1.6, 7.0), (2.6, TOP + 1.55, 8.2)], [(0.0, TOP + 1.35, 0), (0.4, TOP + 1.35, 3)], [42, 38], SHIELD,
    [*WALL, ACT(who("james", y=TOP, path=[(0, 0.4, 0.6, S_), (1, 0.4, 6.4, S_)], walk=True, p="behind", star=True), who("thor_old", y=TOP, path=[(0, -0.95, 0.0, S_), (1, -0.95, 5.6, S_)], walk=True, hold=HAMMER), who("thor_young", y=TOP, path=[(0, 1.75, 0.1, S_), (1, 1.75, 5.7, S_)], walk=True, hold=HAMMER))], air=True, **SUNSET)

pic("jump", [(-0.1, TOP + 2.0, 1.6), (-0.5, TOP + 2.15, 3.0)], [(-0.9, TOP + 1.5, 10), (-1.0, TOP + 1.25, 10)], [46, 42], SHIELD,
    [*WALL, ACT(who("james", y=TOP, path=[(0, -1.0, 5.4, 0.0), (0.40, -1.0, 5.4, 0.0), (0.60, -1.0, 8.0, 0.0, 0.1, 0.2), (0.70, -1.0, 9.8, 0.0, 1.35, 0.5), (0.82, -1.0, 12.3, 0.0, 0.9, 1.0), (1, -1.0, 15.0, 0.0, -13, 1.4)], p=[(0, "stand"), (0.18, "raise"), (0.40, "crouch"), (0.60, "fly"), (0.8, "fall")], hold=[("lightsword", "handR")], star=True), who("thor_old", -3.3, 5.6, 1.0, [(0, "stand"), (0.35, "flinch"), (0.7, "reach")], y=TOP, look=0, hold=HAMMER), who("thor_young", 1.7, 5.9, -0.9, [(0, "stand"), (0.35, "flinch"), (0.7, "ready")], y=TOP, look=0, hold=HAMMER))], air=True, **SUNSET)

WORKER = lambda *spots, seed=5: ["robed", dict(spots=[(x, z, a, k * 0.72) for x, z, a, k in spots], kinds=[2, 3, 5], hair="#8f7a3a", cloth="#8d7430", over="#5d4a22", seed=seed)]  # the small yellow workers
MANY = [(-9, 2, 2.4, 1), (-6, -5, 1.2, 1.05), (-11, -9, 0.6, 1), (5, -6, -1.0, 1), (8, 0, -2.0, 0.95), (11, -8, -0.8, 1.05), (3, -12, 0.2, 1), (-3, -13, 0.4, 1), (13, 3, -2.2, 1)]
DEEP = dict(sun=9, fill=0.30, whole=0.17, people=0.30, gel=[0.80, 0.95, 1.05], haze=5.0, glow=0.06)

pic("dig", [(-7.5, 4.6, 15), (-3.5, 3.4, 11)], [(0.5, 1.6, -5), (0, 1.5, -6)], [46, 42], dict(level=5, rough=0.6, hills=3, seed=12, flat=[(0, -3, 16, 14)]),
    [*DIG, WORKER(*MANY, (-1, 1, 1.0, 1), (1.6, 2.4, 2.8, 1), (0.4, -3, 0.1, 1)), ["towers", dict(seed=8, core=240, high=(60, 210), tint="#c9b27a", few=0.5, centre=(-60, -470))]], **(DUSK | dict(sun=18)))

pic("giants", [(-7, 2.0, 25), (3, 2.6, 17)], [(-10, 13, -30), (8, 12, -34)], [54, 50], PIT,
    [*UNDER, *DIG, WORKER((-2.4, 9, 3.0, 1), (0.2, 7.4, 2.8, 1.05), (2.2, 8.6, 3.3, 1)), ["lantern", dict(x=-10, y=9, z=-25, power=110000, colour="#cfe0ff", size=3)], ["lantern", dict(x=13, y=11, z=-22, power=110000, colour="#ffd9a6", size=3)]], **DEEP)

pic("ship", [(-12, 1.7, 15), (-8, 1.7, 11)], [(1, 3.4, -14), (2, 3.6, -15)], [46, 44], PIT,
    [*UNDER, *DIG, OLD_SHIP(k=1.2), WORKER((-3.4, 1.0, 2.9, 1), (-1.8, 0.2, 3.3, 1), (4.0, -1.0, 2.8, 1.05), (6.2, 1.2, 3.6, 1)), ["lantern", dict(x=-6, y=7, z=-4, power=5200, colour="#ffe0b4", size=1.2)]], **DEEP)

pic("drawing", [(-1.3, 1.6, 2.9), (-0.7, 1.58, 2.0)], [(0.15, 1.42, 0), (0.1, 1.5, 0)], [34, 28], HALL,
    [["paving", dict(w=20, d=20)], ["roots", dict(x=0, z=-2, r=13, high=12, n=26, thick=0.9)], ["lab", dict(screens=(), tables=((1.9, -1.6, -0.5), (-2.6, -2.8, 0.4)), colour="#e8b060")], ["braziers", dict(spots=[(-3.4, -3.2), (3.0, -4.0)], power=360)], ["lantern", dict(x=0.5, y=1.5, z=1.0, power=16, colour="#ffd090", size=0.15)],
     ACT(who("strange", 0, 0, -0.1, [(0, "hold"), (0.55, "hold"), (0.8, "think"), (1, "think")], look=(0.05, 1.15, 0.6), hold=[("card", "handL", dict(colour="#e8c890"))], star=True))], **ROOM)

pic("guard", [(3.6, 1.5, 5.6), (2.6, 1.5, 4.4)], [(-0.6, 1.7, -5), (-0.8, 1.7, -7)], [40, 36], PIT,
    [*UNDER, *DIG, OLD_SHIP(lit=1.2, z=-15), ["burst", dict(x=0.5, z=-11.2, y=2.2, size=4.5, keys=((0, 0), (0.62, 0), (1, 0.8)), power=2.6, lamp_=5000)], WORKER((-0.6, -7.2, 3.1, 1), (1.6, -6.0, 3.4, 1)),
     ACT(who("thor_old", 1.1, 0.4, 0.1, [(0, "crossed"), (0.62, "crossed"), (0.8, "guard")], look="cam", hold=HAMMER, star=True), who("thor_young", -1.3, -0.4, 0.4, [(0, "stand"), (0.7, "flinch")], look=(0, 2, -12), hold=HAMMER)), ["lantern", dict(x=4, y=5, z=5, power=700, colour="#ffe0b4", size=0.8)]], **DEEP)

pic("spears", [(-3.6, 1.45, 5.2), (-2.8, 1.5, 4.6)], [(0.1, 1.45, -2), (0.1, 1.4, -1.6)], [42, 40], PIT,
    [*UNDER, *DIG, OLD_SHIP(lit=1.6, z=-17), ["burst", dict(x=0.5, z=-13.5, y=2.4, size=6, keys=((0, 0.8), (1, 0.9)), power=2.4, lamp_=7000)],
     ["volley", dict(shots=[((0.4, 2.4, -12), (1.9, 0.4, 3.0), 0.08, 0.16), ((-0.4, 2.6, -12), (-2.0, 0.3, 1.5), 0.15, 0.23), ((0.9, 2.2, -12), (3.2, 0.3, 0.5), 0.20, 0.28), ((0.0, 2.6, -12), (0.7, 0.4, -0.6), 0.34, 0.41), ((0.6, 2.8, -12), (-0.7, 0.3, 4.0), 0.45, 0.53)])],
     ACT(who("thor_old", 0.2, -0.6, 2.7, [(0, "guard"), (0.12, "swing_down"), (0.3, "guard"), (0.5, "pointL"), (0.8, "pointL"), (1, "guard")], look=1, hold=HAMMER, talk=[(0.45, 0.8)], star=True), who("thor_young", path=[(0, 1.6, 0.6, 3.4), (0.62, 1.6, 0.6, 3.4), (0.72, 1.7, 1.2, 0.6), (1, 2.6, 5.0, 0.4)], p=[(0, "guard"), (0.3, "flinch"), (0.6, "stand"), (0.75, "ready")], look=0, hold=HAMMER))], **DEEP)

pic("stays", [(0.6, 1.3, 5.6), (0.3, 1.25, 4.4)], [(0, 1.7, -3), (0, 1.8, -4)], [40, 38], PIT,
    [*UNDER, *DIG, OLD_SHIP(lit=1.8, z=-17), ["burst", dict(x=0.3, z=-13.5, y=2.4, size=8, keys=((0, 0.8), (1, 1.0)), power=2.6, lamp_=9000)], ["volley", dict(shots=[((0.4, 2.4, -12), (-1.6, 0.3, 1.0), 0.30, 0.38), ((0.0, 2.6, -12), (1.4, 0.3, 0.4), 0.55, 0.62)])],
     ACT(who("thor_old", 0, 0.2, N_, [(0, "guard"), (0.3, "swing_up"), (0.42, "swing_down"), (0.6, "guard"), (0.8, "raise")], hold=HAMMER, star=True), who("thanos", path=[(0, 0.6, -11.5, 0), (1, 0.4, -7.0, 0)], walk=True, p="stand"), who("maker", path=[(0, -1.9, -12.5, 0), (1, -2.2, -9.0, 0)], walk=True, p="stand"), who("namor", path=[(0, 2.6, -12.5, 0), (1, 2.9, -8.6, 0)], walk=True, p="stand", hold=[("trident", "handR")]))], **DEEP)

pic("cabal", [(-2.6, 0.9, 6.6), (-1.6, 0.95, 5.4)], [(0.1, 1.9, -3), (0.1, 1.85, -2)], [40, 32], PIT,
    [*UNDER, *DIG, OLD_SHIP(lit=1.8, z=-19), ["burst", dict(x=0.3, z=-15.5, y=2.6, size=9, keys=((0, 0.9), (1, 0.8)), power=2.2, lamp_=9000)], ["lantern", dict(x=-4, y=4, z=6, power=700, colour="#ffd9b0", size=1.0)],
     ACT(who("thanos", path=[(0, 0.1, -6.2, 0), (1, 0.1, -1.6, 0)], walk=True, p="stand", look="cam", star=True), who("maker", path=[(0, -1.9, -7.0, 0.05), (1, -1.7, -2.6, 0.05)], walk=True, p="stand"), who("swan", path=[(0, 2.0, -7.2, -0.05), (1, 1.75, -2.9, -0.05)], walk=True, p="stand"), who("namor", path=[(0, 3.6, -8.6, -0.1), (1, 3.3, -4.2, -0.1)], walk=True, p="stand", hold=[("trident", "handR")]), who("prophet", path=[(0, -3.5, -8.8, 0.1), (1, -3.3, -4.4, 0.1)], walk=True, p="stand"))], **DEEP)

pic("thanos", [(-1.0, 1.35, 3.6), (-0.6, 1.4, 2.7)], [(0.2, 1.95, 0), (0.12, 2.05, 0)], [36, 30], PIT,
    [*UNDER, *DIG, WORKER((-0.75, 1.2, 2.6, 1.0)), ["lantern", dict(x=-3, y=3.4, z=3.4, power=420, colour="#ffd9b0", size=0.8)], ["lantern", dict(x=4, y=5, z=-4, power=1600, colour="#9fc4ff", size=1.0)],
     ACT(who("thanos", 0.1, 0, -0.3, [(0, "king"), (0.35, "talk"), (0.7, "king"), (1, "clasped")], look=(-0.75, 1.1, 1.2), talk=[(0.1, 0.5)], star=True), who("maker", 1.7, -1.4, -0.3, "behind", look=0), key=0.9)], **DEEP)

# ---------------------------------------------------------------- 4. The ones who remember

pic("bored", [(-2.0, 2.6, -3.4), (-1.3, 2.9, -4.6)], [(0.3, 2.9, -9), (0.2, 3.05, -9)], [40, 32], HALL,
    throne(ACT(who("doom", 0, -9.35, 0.05, [(0, "brood"), (0.6, "brood"), (0.85, "throne")], on="seat", star=True), who("strange", 1.3, -4.2, 2.9, "hold", look=0, hold=[("card", "handL", dict(colour="#e8c890"))]))), **ROOM)

pic("friends", [(-3.2, 1.6, 6.4), (-1.9, 1.62, 4.6)], [(0.2, 2.0, -1), (0.25, 1.62, 0)], [42, 32], GARDEN,
    [*GREENS, *STATUES(z=-17)[:0], ACT(who("reece", 5.0, -13, -0.2, "stand", k=4.0, stone="#a7a093"), wind=0),
     ACT(who("strange", 0.95, 0, -0.75, [(0, "behind"), (0.3, "talk"), (0.55, "talk2"), (0.8, "behind")], look=1, talk=[(0.05, 0.4), (0.6, 0.9)], star=True), who("doom", -0.65, -0.35, 0.85, [(0, "king"), (0.5, "weight"), (1, "king")], look=0))], sun=30, whole=0.36, people=0.36, haze=2.0)

pic("wreck", [(-2.2, 1.5, 5.2), (-1.2, 1.5, 3.8)], [(0.2, 1.5, -2), (0.1, 1.5, -1.5)], [42, 34], PIT,
    [*UNDER, *DIG, OLD_SHIP(z=-15, lit=0.8), ["lantern", dict(x=-3, y=3.5, z=3, power=300, colour="#cfe0ff", size=0.8)], ["lantern", dict(x=3, y=5, z=-6, power=1500, colour="#ffd9a6", size=1.0)],
     ACT(who("strange", 0.1, 0, 0.1, [(0, "behind"), (0.4, "reach"), (0.75, "reach"), (1, "think")], look=(1.6, 0.3, 1.2), amulet=1.6, star=True), who("thor_old", 1.7, 1.5, 1.35, "lie"))], **DEEP)

pic("miles", [(-2.0, 1.5, 4.4), (-1.3, 1.45, 3.5)], [(0.5, 1.3, -1.6), (0.4, 1.35, -1.4)], [40, 34], PIT,
    [*UNDER, *DIG, OLD_SHIP(z=-11, lit=1.5, y=2.0), ["lantern", dict(x=2, y=3.5, z=2, power=520, colour="#ffe0c0", size=0.8)],
     ACT(who("miles", path=[(0, 0.9, -3.2, 0.1), (0.35, 0.9, -3.2, 0.1), (0.8, 0.55, -1.3, -0.2), (1, 0.55, -1.3, -0.2)], p=[(0, "crouch"), (0.3, "crouch"), (0.6, "stand"), (0.85, "halt"), (1, "stand")], look=1, star=True), who("strange", -0.95, 0.5, 2.35, "behind", look=0))], **DEEP)

pic("sun", [(-2.0, 1.7, 26), (-1.0, 1.9, 22)], [(1, 7, -6), (3, 34, -40)], [46, 40], CAPITAL,
    [["houses", dict(spots=[(-11 - (i % 2) * 1.5, 20 - i * 11, E_, 1.25) for i in range(7)] + [(11 + (i % 2) * 1.5, 18 - i * 11, W_, 1.25) for i in range(7)], lit="#ffc27a")], ["robed", dict(n=44, x=0, z=10, r=20, least=2.6, gap=0.95, face=(30, -400))],
     ["castle", dict(x=-70, z=-190, k=1.5, light="#6f6a61", dark="#2c2926", roof="#26332c", tall=1.35, lit="#8dffb0")],
     ["burst", dict(x=60, z=-620, y=480, size=230, colour="#ffb45a", keys=((0, 0.7), (1, 1.0)), power=4.0)], ACT(who("johnny", 60, -600, 0, "smash", y=400, k=75, air=True, glow="#ffd08a", glow_power=9.0), wind=0)], **(DUSK | dict(sun=30, whole=0.33, gel=[1.2, 0.95, 0.75])))

BALCONY = [["balcony", dict(x=0, z=0, up=70)], ["braziers", dict(spots=[])]][:1]
HIGH = lambda y: 70 + y

pic("mask", [(-0.35, HIGH(1.74), 4.0), (-0.75, HIGH(1.68), 2.9)], [(-0.12, HIGH(1.60), 0), (-0.38, HIGH(1.60), 0)], [35, 30], CAPITAL,
    [*BALCONY, ["great_tree", dict(x=-120, z=-260, high=300, thick=26)], ["lantern", dict(x=-2.6, y=2.6, z=2.2, power=260, colour="#ffc890", size=0.4)], ["lantern", dict(x=3, y=4, z=-3.5, power=260, colour="#9fc4ff", size=1.0)],
     ACT(who("doom", 0.35, 0.45, N_ + 0.25, [(0, "stand"), (0.3, "face"), (0.62, "face"), (0.85, dict(like="stand", head=(16, 0, 0)))]), who("susan", -0.65, -0.55, 0.65, [(0, "clasped"), (0.45, "heart"), (0.75, "comfort"), (1, "comfort")], look=0, star=True), key=(0.6, -1))], **(NIGHT | dict(whole=0.15, people=0.30)))

pic("isle", [(-86, 46, 128), (-40, 25, 74)], [(0, 8, 0), (0, 7, 0)], [46, 42], ISLE,
    [["temple", dict(r=14, high=11)], ["trees", dict(n=130, r=82, least=24, view=0.3, k=(0.5, 0.95))], ["grass", dict(n=34000, far=250, back=70, k=(1.8, 3.4))], ACT(who("strange", 0, 26, N_, path=[(0, 0, 34, N_), (1, 0, 24, N_)], walk=True), who("thor_young", path=[(0, 1.4, 35, N_), (1, 1.4, 25, N_)], walk=True), who("miles", path=[(0, -1.3, 35.4, N_), (1, -1.3, 25.4, N_)], walk=True))], **(ISLE_SKY | dict(haze=1.4)))

pic("open", [(-3.7, 1.7, 5.6), (-2.6, 1.7, 4.2)], [(0.2, 1.8, -5), (0.2, 1.7, -4)], [36, 30], ISLE,
    [*TREES, ISLE_SHIP(), ["burst", dict(x=0.4, z=-11.4, y=2.3, size=5, keys=((0, 0), (0.25, 0.9), (1, 0.6)), power=2.0, lamp_=4000)],
     ACT(who("thor_young", -2.3, -3.6, 2.7, [(0, "swing_up"), (0.16, "swing_down"), (0.35, "stand")], look=1, hold=HAMMER), who("spider", path=[(0, 0.4, -10.8, 0), (0.3, 0.4, -10.8, 0), (0.75, 0.7, -3.4, 0), (1, 0.7, -3.0, 0)], p=[(0, "crouch"), (0.4, "crouch"), (0.7, "ready"), (1, "think")], show=[(0, 0), (0.24, 0), (0.36, 1)], star=True), who("carol", path=[(0, 1.6, -11, 0), (0.4, 1.6, -11, 0), (0.9, 2.3, -4.6, 0), (1, 2.3, -4.6, 0)], p=[(0, "stand"), (1, "proud")], show=[(0, 0), (0.3, 0), (0.45, 1)]),
         who("thor_jane", path=[(0, -0.6, -11, 0), (0.5, -0.6, -11, 0), (1, -0.9, -5.4, 0)], p="stand", hold=HAMMER, show=[(0, 0), (0.42, 0), (0.56, 1)]), who("strange", -3.4, -1.0, 2.6, "behind", look=1))], **ISLE_SKY)

pic("held", [(-1.5, 1.5, 3.5), (-0.9, 1.5, 2.5)], [(0.05, 1.4, 0), (0.02, 1.45, 0)], [36, 29], ISLE,
    [*TREES, ISLE_SHIP(z=-12), ACT(who("reed", 0, 0, -0.15, [(0, "held"), (0.55, "held"), (0.9, dict(like="heart", lean=12, head=(26, 4, 6)))], look=(0.2, 0.3, 2), star=True), who("panther", 0.52, -0.28, -0.55, "comfort", look=0), who("quill", 2.2, -2.6, -0.4, "stand", look=0))], **ISLE_SKY)

pic("eight", [(3.0, 1.6, 4.4), (2.2, 1.6, 3.6)], [(-0.3, 1.5, -0.8), (-0.35, 1.55, -0.6)], [42, 36], ISLE,
    [*TREES, ISLE_SHIP(z=-16), ACT(who("strange", -1.0, 0, 0.95, [(0, "talk"), (0.3, "talk2"), (0.6, "raise"), (0.85, "behind")], look=1, talk=[(0.05, 0.85)], star=True), who("reed", 0.95, -0.2, -1.1, [(0, "stand"), (0.6, "heart"), (1, "stand")], look=0), who("panther", 1.6, -1.3, -0.95, "crossed", look=0), who("carol", 0.2, -2.1, -0.4, "crossed", look=0), who("spider", -1.2, -2.6, 0.3, "stand", look=0), who("quill", 2.6, -2.4, -0.9, "weight", look=0))], **ISLE_SKY)

pic("who", [(-1.25, 1.72, 2.2), (-0.9, 1.72, 1.9)], [(0.25, 1.62, 0), (0.2, 1.68, 0)], [34, 24], ISLE,
    [*TREES, ISLE_SHIP(z=-16), ACT(who("reed", 0.35, 0, -0.5, [(0, "talk"), (0.3, "stand"), (0.6, "stand"), (0.8, "clasped")], look=1, talk=[(0.05, 0.3)], star=True), who("strange", -0.95, 0.75, 2.45, "behind", look=0, talk=[(0.62, 0.75)]), who("panther", 1.5, -1.3, -0.6, "crossed", look=1))], **ISLE_SKY)

FIRE = [["fires", dict(spots=[(0, 0.6, 0.05, 0.7)], power=700)], ["stones", dict(n=46, r=16, size=(0.3, 1.4), clear=[(0, 0, 3.2), (0, 6, 4)])]]

pic("fire", [(-1.9, 1.0, 5.2), (-1.2, 1.05, 3.9)], [(0.3, 1.5, -1.2), (0.25, 1.75, -1.2)], [42, 34], PIT,
    [*FIRE, *UNDER[1:], ACT(who("thanos", 0.3, -1.3, -0.1, [(0, "sitfire"), (0.55, "sitfire"), (0.8, dict(like="sitfire", head=(-22, 0, 0)))], star=True), who("swan", -2.1, -0.7, 0.9, "sitfire", look=0), who("namor", 2.5, -0.7, -1.0, "crossed", look=0), who("maker", -1.3, -3.0, 0.4, "behind"))], **NIGHT)

pic("thors", [(0.6, 1.4, 6), (0.4, 1.6, 5)], [(0, 7, -9), (0, 10, -13)], [52, 58], PIT,
    [*FIRE, ACT(who("thanos", 0.2, 0.8, N_, [(0, "stand"), (0.6, "proud")], look=(0, 30, -30)), wind=0), ["crowd", dict(models=THORS, n=60, x=0, z=-25, wide=26, deep=13, a=S_, p=("fly", "raise", "ready"), hold_=("hammer", "handR"), air=True, high=(9, 27), up=0.0, gap=2.6, kinds=8, seed=11)], ["lantern", dict(x=-10, y=9, z=-6, power=26000, colour="#bcd4ff", size=3)],
     ["bolts", dict(spots=[(-22, -50, 22, 90), (18, -60, 26, 100), (0, -80, 30, 110)], wide=0.12)]], **(NIGHT | dict(whole=0.16, people=0.24)))

# ---------------------------------------------------------------- 5. The survivors meet God

RING = [["stones", dict(n=80, r=30, size=(0.3, 1.8), clear=[(0, 0, 6), (0, 8, 5)])], ["fires", dict(spots=[(-9, -10, 0.1, 1.2), (10, -13, 0.1, 1.5)], power=1800)], ["column", dict(spots=[(-9, -11, 1, 6), (10, -14, 1, 8)])]]
SKYFUL = lambda n=26, **k: ["crowd", dict(dict(models=THORS, n=n, x=0, z=-22, wide=24, deep=12, a=S_, p=("dive", "fly", "raise"), hold_=("hammer", "handR"), air=True, high=(7, 24), gap=2.8, kinds=6, seed=12), **k)]
UTNIGHT = NIGHT | dict(whole=0.15, people=0.27, haze=3.0)

pic("storm", [(-4.6, 1.2, 7.6), (-3.2, 1.35, 6.0)], [(0.4, 2.6, -3), (0.4, 2.2, -2)], [46, 42], PIT,
    [*RING, SKYFUL(), ["bolts", dict(spots=[(-14, -24, 0, 60), (13, -30, 0, 70)], wide=0.10)],
     ACT(who("thanos", 0.6, -0.6, 0.1, [(0, "ready"), (0.3, "guard"), (0.5, "punch"), (0.8, "windup"), (0.95, "punch")], star=True), who("thor_man", path=[(0, -9, -16, 0.55, 14, 0.9), (0.42, -0.6, 0.2, 0.55, 1.0, 0.6), (0.6, -2.4, 1.2, 2.2, 0.6, -0.6), (1, -3.6, 1.8, 2.2, 0)], p=[(0, "dive"), (0.36, "swing_down"), (0.55, "fall"), (0.9, "lie")], air=True, hold=HAMMER), who("namor", 3.6, -2.2, -0.4, [(0, "guard"), (0.4, "swing_down"), (0.7, "guard")], hold=[("trident", "handR")]), who("thor_jane", path=[(0, 12, -18, -0.5, 15, 0.8), (0.7, 4.6, -1.0, -0.6, 1.5, 0.5), (1, 4.8, -0.4, -0.6, 0.3)], p=[(0, "dive"), (0.6, "swing_down")], air=True, hold=HAMMER))], **UTNIGHT)

pic("losing", [(3.6, 1.5, 6.2), (2.6, 1.5, 5.0)], [(-0.3, 1.5, -1), (-0.3, 1.5, -1)], [44, 40], PIT,
    [*RING, SKYFUL(12), ["ray", dict(a=(-3.2, 1.62, -3.3), b=(-8, 1.2, 4), colour="#8fe0ff", keys=((0.1, 0), (0.25, 1), (0.8, 1), (1, 0)))], ["burst", dict(x=0.1, z=-0.2, y=1.2, size=2.0, colour="#a9dcff", keys=((0, 0.35), (1, 0.4)), power=0.9, lamp_=300)],
     ACT(who("maker", 0.1, -0.2, 0.3, "behind", star=True), who("thor_young", -1.7, 0.7, 1.9, [(0, "swing_up"), (0.18, "swing_down"), (0.32, "flinch"), (0.55, "swing_up"), (0.72, "swing_down"), (0.88, "flinch")], look=0, hold=HAMMER), who("swan", -3.3, -3.4, 0.5, "proud"), who("thanos", 2.6, -3.4, -0.6, [(0, "windup"), (0.25, "punch"), (0.6, "windup"), (0.8, "punch")]), who("thor_old", 2.1, -1.6, 2.4, [(0, "guard"), (0.27, "fall"), (0.5, "lie")], hold=HAMMER), who("thor_man", 1.7, 1.2, 1.0, "lie"))], **UTNIGHT)

VOID = dict(sun=8, fill=0.15, whole=0.24, people=0.28, haze=0.0, ash=0.0)
BEYOND = [["noland", {}], ["heaven", dict(low="#0a1c5a", high="#3f8cff", mid=0.35, power=0.7)], ["crag", dict(x=0, z=0, y=6.0, r=9, deep=7, colour="#5a5f6a", top=0.0)]]
LIGHT = lambda k=((0, 0.7), (1, 1.0)), **m: ["burst", dict(dict(x=0, z=-150, y=40, size=130, colour="#e6f2ff", keys=k, power=3.4, lamp_=400000), **m)]

pic("isle2", [(2.2, 1.5, 8.5), (0.8, 1.8, 6.2)], [(0, 3.4, -6), (0, 4.4, -10)], [46, 42], FLAT(6),
    [*BEYOND, LIGHT(((0, 0.6), (0.6, 0.9), (1, 1.0)), lamp_=90000), ["bolts", dict(spots=[(-60, -150, 0, 120), (55, -160, 0, 130)], wide=0.7)],
     ACT(who("doom_green", 0, 0, N_, [(0, "proud"), (0.45, "halt"), (0.65, "smash"), (1, "smash")], star=True), who("strange", 1.7, 0.6, N_ - 0.15, path=[(0, 1.7, 0.6, N_ - 0.15), (0.6, 1.7, 0.6, N_ - 0.15), (0.85, 2.3, 2.0, 0.6), (1, 2.5, 3.0, 0.5)], p=[(0, "ready"), (0.5, "flinch"), (0.7, "face"), (1, "face")]), who("reece", -1.6, 0.5, N_ + 0.15, [(0, "stand"), (0.5, "raise")], glow="#ff7ad0", glow_power=1.6))], **VOID)

pic("prayer", [(-1.7, 1.1, 3.8), (-1.1, 1.1, 2.9)], [(0.1, 1.2, 0), (0.1, 1.35, 0)], [38, 33], PIT,
    [*RING, SKYFUL(8), ACT(who("thor_man", 0, 0, -0.1, [(0, "kneel"), (0.4, "kneel"), (0.75, dict(like="kneel", head=(-30, 0, 0)))], hold=HAMMER, star=True), who("thanos", 4.6, -6.0, 0.4, [(0, "windup"), (0.3, "punch"), (0.7, "windup"), (0.9, "punch")]), who("thor_young", 3.0, -4.4, 2.6, [(0, "guard"), (0.35, "fall"), (0.6, "lie")]))], **UTNIGHT)

pic("ghosts", [(2.4, 1.6, 6.8), (1.5, 1.6, 5.2)], [(0, 1.5, 0), (0, 1.55, 0)], [42, 36], PIT,
    [*RING, SKYFUL(10), ACT(who("doom", path=[(0, -0.6, -2.6, 0.2), (1, 0.1, 0.4, 0.2)], walk=True, p="stand", glow="#9dffc0", glow_power=0.7, star=True), who("susan", path=[(0, 0.7, -3.0, 0.2), (1, 1.4, -0.1, 0.2)], walk=True, p="clasped", glow="#9dffc0", glow_power=0.5, look=(4, 1.5, 0)), who("valeria", path=[(0, -1.6, -3.0, 0.2), (1, -1.0, -0.2, 0.2)], walk=True, p="stand", glow="#9dffc0", glow_power=0.5, look=(-4, 1.5, 0)),
                           who("thanos", -4.4, -2.4, 1.0, [(0, "windup"), (0.25, "punch"), (0.6, "guard"), (0.85, "punch")]), who("thor_man", -2.7, -3.4, -2.0, [(0, "swing_up"), (0.3, "flinch"), (0.7, "swing_up"), (0.9, "swing_down")], hold=HAMMER), who("namor", 4.6, -3.4, -1.2, [(0, "guard"), (0.5, "swing_down"), (0.8, "guard")], hold=[("trident", "handR")]))], **UTNIGHT)

pic("notice", [(-1.5, 1.6, 2.7), (-1.2, 1.6, 2.2)], [(0.4, 1.55, -1.2), (0.55, 1.58, -2)], [40, 34], PIT,
    [*RING, ["gate", dict(x=1.9, z=-8.2, r=2.0, keys=((0, 0.6), (1, 1.0)))], ACT(who("susan", -0.35, 0.3, 2.65, [(0, "clasped"), (0.5, "heart"), (1, "heart")], look=1, glow="#9dffc0", glow_power=0.4, star=True), who("reed", path=[(0, 1.5, -7.4, 0), (0.8, 1.25, -4.4, 0), (1, 1.25, -4.4, 0)], p=[(0, "stand"), (1, "ready")]), who("strange", path=[(0, 0.4, -7.2, 0), (0.8, 0.1, -4.8, 0), (1, 0.1, -4.8, 0)], p="stand"), who("panther", path=[(0, 2.6, -7.6, 0), (0.8, 2.5, -5.0, 0), (1, 2.5, -5.0, 0)], p="ready"), who("carol", 3.6, -6.4, 0, "ready"), who("spider", -0.9, -6.4, 0.1, "crouch"))], **UTNIGHT)

pic("looking", [(-1.2, 1.7, 2.7), (-0.75, 1.75, 1.95)], [(0.1, 1.72, 0), (0.05, 1.8, 0)], [34, 27], PIT,
    [*RING, ["lantern", dict(x=-2.4, y=2.6, z=2.4, power=90, colour="#cfe8ff", size=0.5)], ACT(who("doom", 0, 0, -0.15, [(0, "king"), (0.5, "clasped"), (1, "king")], look=(-0.6, 1.6, 4), glow="#9dffc0", glow_power=0.4, star=True), who("susan", 1.0, -0.65, -0.35, "clasped", look=0, glow="#9dffc0", glow_power=0.3))], **UTNIGHT)

pic("lands", [(-6.0, 1.1, 10), (-4.4, 1.2, 8)], [(0, 3.6, -1), (0, 1.7, -1)], [46, 42], PIT,
    [*RING, ["burst", dict(x=0, z=-2.4, y=2.5, size=9, colour="#b9ffd2", keys=((0, 0.2), (0.45, 0.9), (1, 0.35)), power=2.2, lamp_=9000)],
     ACT(who("doom", path=[(0, 0, -1, 0.1, 11), (0.5, 0, -1, 0.1, 0.0), (1, 0, -1, 0.1, 0)], p=[(0, "proud"), (0.45, "crouch"), (0.6, "crouch"), (0.8, "king")], star=True), who("thanos", 3.6, 0.6, -1.9, [(0, "punch"), (0.35, "guard"), (0.7, "stand")], look=0), who("thor_man", -3.4, -1.6, 1.5, [(0, "swing_up"), (0.4, "flinch"), (0.7, "kneel")], look=0, hold=HAMMER), who("reed", 1.9, 3.0, 2.7, [(0, "ready"), (0.5, "flinch"), (0.8, "stand")], look=0), who("strange", -2.2, 2.6, 2.2, "stand", look=0), who("panther", 3.3, 3.2, 2.7, "ready", look=0), who("namor", 5.0, -2.0, -1.6, "guard", look=0, hold=[("trident", "handR")]))], **UTNIGHT)

pic("face", [(0.3, 1.6, 5.0), (0.1, 1.62, 3.7)], [(0, 1.5, 0), (0, 1.55, 0)], [42, 34], PIT,
    [*RING, ["lantern", dict(x=0, y=5, z=-5, power=1400, colour="#b9ffd2", size=1.0)], ["lantern", dict(x=1, y=3, z=4.5, power=140, colour="#ffe6cc", size=0.8)],
     ACT(who("reed", 0.95, 0, -1.35, [(0, "stand"), (0.25, "talk"), (0.5, "stand")], look=1, talk=[(0.1, 0.4)], star=True), who("doom", -0.95, 0, 1.35, [(0, "king"), (0.55, "talk"), (0.8, "king")], look=0), who("strange", -0.4, -4.2, 0.1, "behind", look=1), who("panther", 2.6, -2.6, -0.6, "crossed", look=1), who("thanos", -4.0, -3.6, 0.7, "crossed", look=1))], **UTNIGHT)

pic("wave4", [(-1.4, 1.9, 10.0), (-1.0, 1.7, 8.4)], [(0, 1.6, -1), (0, 1.5, -1)], [40, 36], PIT,
    [*RING, ["burst", dict(x=0, z=-0.8, y=1.5, size=13, colour="#c9ffe0", keys=((0, 0), (0.42, 0.05), (0.62, 1.0), (1, 0.25)), power=2.6, lamp_=16000)], ["lantern", dict(x=-5, y=5, z=8, power=3600, colour="#cfd8ff", size=1.5)], ["lantern", dict(x=5, y=3, z=6, power=1700, colour="#ffb98a", size=1.0)],
     ACT(who("doom", 0, -1, 0.05, [(0, "king"), (0.4, "raise"), (0.58, "smash"), (0.85, "king")], star=True), who("thanos", 2.4, 1.6, -2.4, [(0, "point"), (0.35, "point"), (0.55, "flinch"), (0.72, "knees")], look=0), who("reed", -2.2, 2.0, 2.4, [(0, "stand"), (0.55, "flinch"), (0.75, "kneel")], look=0), who("panther", -3.6, 0.6, 1.9, [(0, "ready"), (0.55, "flinch"), (0.75, "crouch")], look=0), who("namor", 4.0, -0.4, -1.7, [(0, "crossed"), (0.55, "flinch"), (0.78, "kneel")], look=0), who("swan", 3.6, 3.4, -2.6, [(0, "stand"), (0.56, "flinch"), (0.75, "knees")], look=0), who("maker", -4.6, -1.8, 1.5, [(0, "behind"), (0.56, "flinch"), (0.75, "kneel2")], look=0))], **UTNIGHT | dict(whole=0.20))

pic("burn", [(4.2, 1.5, 6.9), (3.2, 1.6, 5.8)], [(-0.4, 2.1, -1), (-0.6, 1.95, -1)], [43, 38], PIT,
    [*RING, ["phoenix", dict(x=2.2, z=-3.6, y=4.6, size=7, keys=((0, 0.5), (0.4, 1)))], ["ray", dict(a=(1.97, 1.66, -0.48), b=(-2.6, 1.5, -0.2), colour="#ff8a2e", r=0.45, keys=((0.2, 0), (0.42, 1), (1, 1)), power=7.0, nose=0.6)], ["burst", dict(x=-2.8, z=-0.2, y=1.5, size=4, colour="#ff9a3a", keys=((0.2, 0), (0.5, 0.8), (1, 1)), power=2.2, lamp_=5000)],
     ACT(who("cyclops", 2.2, -0.5, W_, [(0, "proud"), (0.25, "blast"), (1, "blast")], look=1, glow="#ff8a2e", glow_power=3.4, star=True), who("doom", -2.8, -0.2, E_, [(0, "king"), (0.4, "guard"), (0.8, "halt")], look=0)), ["flames_on", dict(i=0, size=1.4, power=4.0)], ["flames_on", dict(i=1, size=1.7, power=4.5)]], **UTNIGHT)

pic("walks", [(0.7, 1.35, 7.0), (0.4, 1.4, 5.4)], [(0, 1.7, -2), (0, 1.7, -1)], [40, 34], PIT,
    [*RING, ["fires", dict(spots=[(-1.6, -4.4, 0.05, 2.4), (1.5, -4.8, 0.05, 2.6), (0, -6.4, 0.05, 3.2), (-3.6, -5.4, 0.05, 2.0), (3.6, -5.6, 0.05, 2.0)], power=1700)], ["burst", dict(x=0, z=-7, y=2.4, size=10, colour="#ff9a3a", keys=((0, 1), (0.6, 0.7), (1, 0.4)), power=1.0, lamp_=3500)],
     ACT(who("doom", path=[(0, 0, -5.2, 0), (0.72, 0, -1.2, 0), (1, 0, 0.1, 0)], walk=True, p=[(0, "stand"), (0.6, "reach"), (0.85, "reach")], look="cam", star=True), key=1.6), ["lantern", dict(x=-1.6, y=2.3, z=4.6, power=1500, colour="#ffd9b0", size=0.8)]], **UTNIGHT)

pic("scatter", [(-3.2, 1.6, 7.6), (-2.2, 1.6, 6.4)], [(0.5, 1.7, -1), (0.4, 1.7, -1)], [41, 36], PIT,
    [*RING, ["lantern", dict(x=-5, y=4.5, z=7, power=3200, colour="#ffd9a8", size=1.4)], ["beams", dict(spots=[(1.7, -0.8, 0.12), (3.0, 0.8, 0.22), (-2.0, -2.0, 0.3), (2.6, -3.4, 0.36), (4.6, -1.6, 0.42)], colour="#ffcf7a", keys=((0, 0), (0.10, 1), (0.36, 1), (0.48, 0)))],
     ACT(who("strange", -0.6, 0.6, 0.35, [(0, "stand"), (0.12, "raise"), (0.3, "smash"), (0.85, "smash"), (1, "stand")], glow="#ffc24a", glow_power=1.2, star=True), who("reed", 1.7, -0.8, -0.6, [(0, "stand"), (0.2, "flinch"), (0.4, "reach")], show=[(0, 1), (0.3, 1), (0.46, 0)], light="#ffd890"), who("panther", 3.0, 0.8, -1.0, [(0, "ready"), (0.3, "flinch")], show=[(0, 1), (0.42, 1), (0.56, 0)]), who("carol", -2.0, -2.0, 0.6, [(0, "ready"), (0.4, "flinch")], show=[(0, 1), (0.5, 1), (0.64, 0)]), who("thanos", 2.6, -3.4, -0.4, [(0, "stand"), (0.45, "guard")], show=[(0, 1), (0.56, 1), (0.70, 0)]), who("spider", 4.6, -1.6, -0.9, [(0, "crouch"), (0.5, "flinch")], show=[(0, 1), (0.62, 1), (0.76, 0)]))], **UTNIGHT | dict(whole=0.19))

pic("refuse", [(-0.4, 1.62, 4.0), (-0.2, 1.66, 3.0)], [(0, 1.55, 0), (0, 1.62, 0)], [40, 33], PIT,
    [*RING, ["lantern", dict(x=0, y=4, z=-4, power=700, colour="#b9ffd2", size=1.0)], ["lantern", dict(x=1.5, y=3, z=3.5, power=130, colour="#ffe6cc", size=0.7)],
     ACT(who("doom", -0.72, 0, 1.3, [(0, "point"), (0.35, "king"), (0.75, "clasped")], look=1), who("strange", 0.75, 0, -1.25, [(0, "behind"), (0.4, "talk"), (0.7, "behind")], look=0, talk=[(0.35, 0.9)], star=True))], **UTNIGHT)

pic("alone", [(-3.0, 1.7, 8), (-7.5, 5.0, 19)], [(0, 1.5, 0), (0, 1.6, 0)], [38, 40], PIT,
    [["stones", dict(n=80, r=36, size=(0.3, 1.6), clear=[(0, 0, 4), (-3, 9, 4)])], ["burst", dict(x=0.7, z=0, y=1.4, size=4.5, colour="#c9ffe0", keys=((0, 0), (0.16, 0.9), (0.42, 0.25), (0.6, 0)), power=2.4, lamp_=3500)],
     ["lantern", dict(x=-7, y=7, z=7, power=5200, colour="#cfd8ff", size=1.6)],
     ACT(who("doom", -0.7, 0, 1.3, [(0, "reach"), (0.3, "reach"), (0.55, "stand"), (1, dict(like="stand", head=(18, 0, 0)))], star=True), who("strange", 0.75, 0, -1.25, [(0, "stand"), (0.2, "heart")], look=0, show=[(0, 1), (0.14, 1), (0.40, 0)], light="#c9ffe0"))], **UTNIGHT | dict(whole=0.30))

# ---------------------------------------------------------------- 6. How the world was made

MOURN = dict(sun=26, whole=0.34, people=0.34, haze=3.0, gel=[0.94, 0.98, 1.08])
STONE_TWO = lambda z=-15, **k: ACT(who("reece", -4.6, z, 0.12, "stand", k=4.2, stone="#a7a093"), who("strange", 4.6, z, -0.12, "behind", k=4.2, stone="#aca598"), wind=0)
CASTLE_BEHIND = ["castle", dict(x=70, z=-170, k=1.4, light="#6f6a61", dark="#2c2926", roof="#26332c", tall=1.35, lit="#8dffb0")]

pic("funeral", [(-6.4, 3.6, 13.5), (-2.4, 2.9, 9.0)], [(0.3, 2.0, -6), (0.5, 2.2, -8)], [42, 36], GARDEN,
    [*GREENS, CASTLE_BEHIND, STONE_TWO(), ["coffin", dict(x=0, z=-7)], ["crowd", dict(models=["thor_man", "thor_young", "thor_old"], n=16, x=-4.6, z=1, wide=0.6, deep=10, a=E_, p=("proud", "stand"), hold_=("hammer", "handR"), kinds=3, seed=3, jitter=0.04, gap=1.15)], ["crowd", dict(models=["thor_young", "thor_man", "thor_old"], n=16, x=4.6, z=1, wide=0.6, deep=10, a=W_, p=("stand", "proud"), hold_=("hammer", "handR"), kinds=3, seed=4, jitter=0.04, gap=1.15)],
     ACT(who("doom", 0, -4.4, N_, "king", star=True), who("susan", 1.3, -4.2, N_, "clasped"), who("valeria", 2.1, -4.0, N_, "clasped"), who("franklin", -1.0, -4.0, N_, "stand"))], **MOURN)

pic("franklin", [(-1.2, 1.15, 3.6), (-0.8, 1.15, 2.7)], [(0.35, 1.35, 0), (0.35, 1.4, 0)], [38, 34], GARDEN,
    [*GREENS, STONE_TWO(-13), ACT(who("franklin", -0.1, 0.5, -0.3, [(0, "stand"), (0.25, "talk"), (0.5, "proud"), (1, "proud")], talk=[(0.2, 0.5)], look=(-1, 1.4, 4), star=True), who("doom", 1.0, -1.0, -0.25, [(0, "king"), (0.7, dict(like="king", head=(14, 0, 0)))]), who("susan", -1.35, -0.9, 0.35, "clasped", look=0))], **MOURN)

NIGHTGARDEN = NIGHT | dict(whole=0.15, people=0.26)
pic("order", [(-2.2, 1.5, 4.6), (-1.6, 1.5, 3.6)], [(0.2, 1.35, 0), (0.2, 1.35, 0)], [40, 35], GARDEN,
    [*GREENS, STONE_TWO(-11), ["lantern", dict(x=-3.0, y=3.0, z=2.6, power=260, colour="#ffc890", size=0.6)], ["lantern", dict(x=3, y=7, z=-6, power=1500, colour="#9fc4ff", size=1.5)],
     ACT(who("doom", 0.85, -0.2, -0.75, [(0, "talk"), (0.35, "king"), (1, "king")], look=1, talk=[(0.05, 0.4)]), who("valeria", -0.5, 0.15, 0.9, [(0, "clasped"), (0.6, "stand"), (0.8, "crossed")], look=0, talk=[(0.5, 0.7)], star=True))], **NIGHTGARDEN)

pic("below", [(3.4, 1.6, 6.6), (2.4, 1.6, 5.0)], [(0, 1.7, -3), (0, 1.6, -4)], [40, 36], GARDEN,
    [*GREENS, STONE_TWO(-11), ["gate", dict(x=0, z=-7.4, r=1.5, colour="#ffdcb0", keys=((0, 0), (0.45, 1), (1, 1)))], ["lantern", dict(x=-4, y=4, z=3, power=300, colour="#9fc4ff", size=1.0)],
     ACT(who("doom", path=[(0, 0.2, -1.6, N_), (0.35, 0.2, -1.6, N_), (1, 0.05, -6.6, N_)], walk=True, p=[(0, "king"), (0.4, "stand")], star=True))], **NIGHTGARDEN)

BRIGHT = dict(sun=20, fill=0.6, whole=0.45, people=0.42, haze=0.0, ash=0.0)
pic("reece", [(-1.4, 1.7, 5.4), (-0.7, 1.7, 4.2)], [(0.1, 1.85, 0), (0.05, 1.8, 0)], [42, 36], FLAT(6), [["bright", {}],
    ACT(who("reece", 0.75, -0.1, -0.75, "upside", up=3.25, roll=3.1416, air=True, hover=0.05, look=(-0.9, 1.75, 0.1), talk=[(0.4, 0.9)], star=True), who("doom", -0.9, 0.1, 0.9, [(0, "king"), (0.5, "weight")], look=(0.75, 1.6, -0.1)))], **BRIGHT)

pic("beyond", [(0, 30, 170), (0, 32, 120)], [(0, 34, 0), (0, 36, -20)], [46, 42], FLAT(6),
    [["noland", {}], ["heaven", dict(low="#0a1c5a", high="#3f8cff", mid=0.35, power=0.55, stars=60)], LIGHT(((0, 0.5), (0.5, 0.9), (1, 1.0)), z=-260, y=60, size=190), ["bolts", dict(spots=[(-90, -240, 10, 170), (85, -250, 0, 160)], wide=0.9)],
     *[["earth", dict(x=x, y=y, z=z, r=r, turn=i * 1.3, red=0.0 if i % 2 else 0.4, light=(-0.6, 0.35, 0.55), move=[(0, 0), (1, m)])] for i, (x, y, z, r, m) in enumerate([(-62, 44, -30, 17, 8), (48, 18, -60, 20, -9), (-18, 8, 30, 9, 6), (70, 62, -120, 22, -8), (-110, 80, -150, 24, 10)])]], air=True, **VOID)

pic("bombs", [(-3.0, 1.7, 7.0), (0.6, 1.7, 5.4)], [(0, 1.5, -2), (0, 1.45, -4)], [42, 38], FLAT(6),
    [["nowhere", {}], ["heaven", dict(low="#0a0612", high="#2a1038", mid=0.4, power=0.6)], ["crowd", dict(models=["reece"], n=64, x=0, z=-16, wide=12, deep=13, a=S_, p=("stand",), kinds=1, jitter=0.02, gap=1.7, seed=8, k=(0.99, 1.01))], ["lantern", dict(x=-5, y=6, z=4, power=1300, colour="#ff9ad8", size=1.5)], ["lantern", dict(x=6, y=7, z=-10, power=3000, colour="#ff6ac0", size=2.0)],
     ACT(who("reece", 0, 0, 0, [(0, "stand"), (0.6, "stand"), (0.9, dict(like="stand", head=(-8, 0, 0)))], look="cam", glow="#ff7ad0", glow_power=0.9, star=True))], **VOID)

pic("chose", [(0.4, 1.6, 4.6), (0.2, 1.62, 3.5)], [(0, 1.45, 0), (0, 1.5, 0)], [40, 34], FLAT(6),
    [["nowhere", {}], ["heaven", dict(low="#0a0612", high="#2a1038", mid=0.4, power=0.6)], ["lantern", dict(x=-2.5, y=3.4, z=3.0, power=240, colour="#ffd9e8", size=0.8)], ["lantern", dict(x=3, y=5, z=-4, power=1400, colour="#8dffb0", size=1.0)],
     ACT(who("reece", 0.95, 0, -1.3, [(0, "stand"), (0.4, "reach"), (0.75, "reach")], look=1, glow="#ff7ad0", glow_power=0.7, star=True), who("doom_green", -0.85, 0, 1.3, [(0, "reach"), (0.5, "reach"), (1, "king")], look=0))], **VOID)

pic("bomb", [(1.0, 1.7, 10.5), (0.4, 2.1, 8.5)], [(0, 3.6, -8), (0, 5.4, -12)], [46, 44], FLAT(6),
    [*BEYOND, LIGHT(((0, 0.5), (0.55, 0.6), (0.85, 1.0), (1, 0.4))), ["ray", dict(a=(0, 9.5, -8), b=(0, 40, -140), colour="#ff8ad8", r=0.9, keys=((0.45, 0), (0.62, 1), (1, 1)), power=8.0, lamp_=9000, floor=0.0)], ["burst", dict(x=0, z=-8, y=5.0, size=5.5, colour="#ff7ad0", keys=((0, 0.2), (0.5, 1.0), (1, 0.7)), power=2.6, lamp_=9000)],
     ACT(who("doom_green", -0.9, 0, N_, [(0, "point"), (0.45, "raise"), (0.6, "point")], star=True), who("strange", 0.9, 0.2, N_, [(0, "raise"), (0.5, "smash")]))], **VOID)

pic("power", [(-2.6, 1.6, 7.4), (-1.6, 1.8, 5.8)], [(0.2, 2.2, -1), (0, 2.6, -2)], [44, 40], FLAT(6),
    [["noland", {}], ["heaven", dict(low="#14060c", high="#3a1230", mid=0.35, power=0.8, stars=50)], ["crag", dict(x=0, z=0, y=6.0, r=9, deep=7, colour="#5a5048", top=0.0)], *[["crag", dict(x=x, z=z, y=y, r=r, deep=r * 1.2, seed=i + 7, colour=c)] for i, (x, y, z, r, c) in enumerate([(-26, 20, -46, 7, "#5c6b3a"), (24, 27, -60, 9, "#8a7a5a"), (-8, 36, -80, 8, "#5f6b74"), (40, 14, -50, 6, "#8c5a44"), (-48, 34, -90, 12, "#5c6b3a")])],
     ["burst", dict(x=0, z=-3.4, y=2.2, size=8, colour="#ff9ae0", keys=((0, 0.35), (0.5, 0.7), (1, 1.0)), power=2.0, lamp_=6000)],
     ACT(who("reece", 0, -2.8, 0, [(0, "stand"), (0.3, "smash")], up=0.5, air=True, hover=0.08, glow="#ff7ad0", glow_power=2.4), who("strange", 1.6, 0.4, 2.8, path=[(0, 1.5, -0.4, 2.8), (0.35, 1.5, -0.4, 2.8), (0.55, 2.3, 1.2, 2.8), (1, 2.5, 1.6, 2.8)], p=[(0, "reach"), (0.3, "flinch"), (0.6, "face"), (1, "face")]), who("doom_green", -1.0, 0.2, N_ + 0.2, path=[(0, -1.5, 0.8, N_ + 0.3), (0.55, -1.5, 0.8, N_ + 0.3), (0.85, -0.5, -1.0, N_ + 0.1), (1, -0.5, -1.0, N_ + 0.1)], p=[(0, "king"), (0.55, "stand"), (0.8, "smash")], star=True))], **VOID)

pic("guilt", [(1.6, 1.7, 4.4), (1.0, 1.65, 3.2)], [(-0.2, 1.5, 0), (-0.3, 1.55, 0)], [40, 32], FLAT(6), [["bright", {}],
    ACT(who("doom", -0.55, 0, 0.35, [(0, "king"), (0.2, dict(like="king", head=(20, 0, 0))), (0.5, dict(like="clasped", head=(16, 0, 0))), (1, "king")], talk=[(0.1, 0.4)], star=True), who("reece", 0.95, -0.7, -0.5, [(0, "clasped"), (0.5, "talk"), (0.75, "talk2")], look=0, talk=[(0.55, 0.9)]))], **BRIGHT)

pic("valeria", [(-2.0, 61.5, 4.4), (-1.2, 61.45, 3.4)], [(0.1, 61.15, 0), (0.05, 61.2, 0)], [42, 34], FLAT(6),
    [["skyroom", dict(up=60)], ACT(who("valeria", 0, 0.4, 0.05, [(0, "hold"), (0.4, "hold"), (0.7, "think")], look=(0.1, 1.0, 1.4), hold=[("card", "handL", dict(colour="#8fd0ff"))], star=True))], sun=28, whole=0.36, people=0.36, haze=2.0)

pic("trace", [(0.9, 61.3, 2.5), (0.55, 61.28, 1.75)], [(0, 61.1, 0), (0, 61.14, 0)], [36, 28], FLAT(6),
    [["skyroom", dict(up=60)], ACT(who("valeria", 0, 0, 0.25, [(0, "think"), (0.5, "think"), (0.8, "crossed")], look="cam", star=True))], sun=28, whole=0.36, people=0.36, haze=2.0)

# ---------------------------------------------------------------- 7. The rebellion

REBELS = dict(sun=9, fill=0.7, whole=0.25, people=0.29, gel=[1.16, 0.90, 0.74], haze=5.0)
pic("prophet", [(-2.6, 1.5, 6.4), (-1.3, 1.7, 4.4)], [(0.2, 2.9, -1.2), (0.2, 3.25, -1.2)], [42, 36], FIELD,
    [["blocks", dict(spots=[(0.2, -1.2, 0.3, 2.0)], light="#7a7166", dark="#3a342e")], *WAR[:2], ["horde", dict(body="ragged", n=170, x=0, z=-40, wide=44, deep=24, a=S_, tints=("#5d5345", "#6b6151", "#4c463c"), clear=6)], ["fires", dict(spots=[(-4.6, -3, 1.6, 0.6), (4.8, -4, 1.6, 0.6)], power=700)],
     ACT(who("prophet", 0.2, -1.2, 0.05, [(0, "proud"), (0.35, "raise"), (0.7, "smash"), (1, "smash")], up=1.75, hold=[("staff", "handR")], star=True), wind=1.6)], **REBELS)

pic("tanks", [(-2.4, 1.5, 5.0), (-1.5, 1.45, 3.8)], [(0.1, 1.35, -0.4), (0, 1.35, -0.2)], [42, 36], HALL,
    [["paving", dict(w=20, d=20)], ["roots", dict(x=0, z=-2, r=15, high=13, n=26, thick=1.0)], ["tanks", dict(spots=[(-2.6, -4.0), (2.3, -4.2)])], ACT(who("prophet", -2.6, -4.0, 0.1, "fly", up=0.9, air=True, hover=0.06, stone="#26383a"), who("swan", 2.3, -4.2, -0.1, "fly", up=0.9, air=True, hover=0.05, stone="#26383a"), wind=0),
     ["lantern", dict(x=-3, y=3.6, z=3, power=170, colour="#ffd9b0", size=0.8)], ACT(who("valeria", -0.35, 0.2, 0.7, [(0, "clasped"), (0.4, "pointL"), (0.7, "clasped")], look=1, talk=[(0.05, 0.6)], star=True), who("doom", 1.15, -0.2, -0.75, "king", look=0))], **ROOM)

LAB = [["cave", dict(r=60, high=46, n=1300, size=(14, 25))], ["colossus", dict(spots=[("face", -20, -30, 0.6, 14, 21.0, 0.25, 0.30), ("hand", 22, -28, -0.6, 13, 9.0, 0.1, -0.35)])], ["lab", {}], ["lantern", dict(x=-14, y=11, z=-14, power=9000, colour="#8fb8ff", size=2.5)], ["lantern", dict(x=16, y=13, z=-14, power=7000, colour="#ffc88a", size=2.5)]]
LABLIGHT = dict(sun=8, fill=0.28, whole=0.21, people=0.30, gel=[0.80, 0.92, 1.08], haze=3.0)

pic("lab", [(-7, 5.0, 15), (-3.2, 2.3, 7.6)], [(0, 4.2, -14), (0, 2.2, -8)], [50, 44], PIT, [*LAB, ACT(who("reed", 1.6, -1.4, 2.6, "work"), who("maker", -1.8, -1.2, 2.4, "behind"))], **LABLIGHT)

pic("two_reeds", [(0.2, 1.55, 4.8), (0.1, 1.6, 3.7)], [(0, 1.45, 0), (0, 1.5, 0)], [40, 33], PIT,
    [*LAB, ["lantern", dict(x=-1, y=3.2, z=3.4, power=150, colour="#ffe6cc", size=0.8)], ACT(who("reed", 0.85, 0, -0.85, [(0, "think"), (0.4, "stand"), (0.7, "crossed")], look=1, star=True), who("maker", -0.85, 0, 0.85, [(0, "behind"), (0.4, "talk"), (0.8, "behind")], look=0))], **LABLIGHT)

pic("picture", [(-1.0, 1.65, 2.5), (-0.55, 1.68, 1.7)], [(0.1, 1.55, 0), (0.05, 1.64, 0)], [36, 27], PIT,
    [*LAB, ["lantern", dict(x=0.1, y=1.35, z=0.9, power=9, colour="#8fd0ff", size=0.12)], ["lantern", dict(x=-1.6, y=2.6, z=2.4, power=60, colour="#ffe6cc", size=0.6)], ACT(who("reed", 0, 0, -0.1, [(0, "hold"), (0.6, "hold"), (0.85, dict(like="hold", head=(12, 0, 0)))], look=(0.05, 1.2, 0.7), hold=[("card", "handL")], star=True), who("maker", 1.25, -1.1, -0.5, "behind", look=0))], **LABLIGHT)

pic("spiders", [(-2.2, 1.35, 5.0), (-1.2, 1.35, 3.7)], [(0.1, 1.15, -0.6), (0.1, 1.2, -0.6)], [42, 38], GARDEN,
    [*GREENS, STONE_TWO(-10), ["gate", dict(x=0.6, z=-6.4, r=1.3, colour="#ffdcb0", keys=((0, 0), (0.6, 0), (0.85, 0.9)))], ["lantern", dict(x=-3.4, y=3.4, z=3, power=300, colour="#ffd0a0", size=0.7)], ["lantern", dict(x=4, y=8, z=-5, power=1800, colour="#9fc4ff", size=1.5)],
     ACT(who("spider", -0.9, 0.4, 1.0, [(0, "spider"), (0.45, "crouch"), (0.65, "stand"), (1, "think")], look=2, star=True), who("miles", -2.0, -0.7, 1.1, [(0, "crouch"), (0.5, "stand"), (1, "weight")], look=2), who("valeria", 1.35, -0.5, -1.1, [(0, "crossed"), (0.5, "crossed"), (0.65, "pointL"), (0.9, "crossed")], look=0))], **NIGHTGARDEN)

pic("burger", [(-1.4, 1.65, 3.9), (-0.8, 1.6, 2.9)], [(0.2, 1.4, 0), (0.15, 1.45, 0)], [40, 33], FLAT(6), [["bright", {}],
    ACT(who("miles", -0.62, 0.1, 1.1, [(0, "hold"), (0.35, "reach"), (0.75, "reach"), (1, "stand")], look=1, hold=[("burger", "handR")]), who("reece", 0.72, -0.1, -1.1, [(0, "clasped"), (0.35, "heart"), (0.6, "reach"), (1, "reach")], look=0, star=True), who("spider", -1.8, -1.6, 0.8, "crossed", look=1))], **BRIGHT)

pic("source", [(0.5, 1.7, 4.6), (0.25, 1.8, 3.4)], [(0, 1.6, -0.8), (0, 1.75, -0.8)], [42, 34], FLAT(6), [["bright", {}], ["burst", dict(x=0, z=-1.6, y=1.6, size=3.6, colour="#ff9ae0", keys=((0, 0), (0.5, 0.1), (1, 0.8)), power=1.2, lamp_=900)],
    ACT(who("reece", 0, -0.8, 0, [(0, "stand"), (0.45, "stand"), (0.75, "smash"), (1, "smash")], look="cam", glow="#ff7ad0", glow_power=1.0, star=True), who("spider", -1.1, 0.9, 2.5, [(0, "talk"), (0.4, "stand"), (0.8, "flinch")], look=0), who("miles", 1.1, 0.8, -2.5, [(0, "weight"), (0.8, "flinch")], look=0))], **BRIGHT)

BLUE = dict(glow="#4aa8ff", glow_power=2.2)
pic("barons", [(-1.6, 1.6, 6.4), (-1.3, 1.65, 4.6)], [(0.5, 1.7, -2), (-0.6, 1.6, -1)], [44, 36], HALL,
    throne(ACT(who("doom", 0, -9.35, 0, [(0, "throne"), (0.3, dict(like="throne", R=(-0.22, 0.05, 0.42), Rf_="point")), (0.6, "throne")], on="seat"), who("sinister", -1.2, -0.6, 0.5, [(0, "clasped"), (0.5, "clasped"), (0.75, "think"), (1, "proud")], look="cam", star=True, **BLUE), who("apocalypse", 1.0, -2.8, N_ + 0.3, "crossed", **BLUE), who("maestro", 3.6, -2.4, N_ + 0.5, "stand", **BLUE), who("pryor", -3.0, -2.6, N_ - 0.4, "proud", **BLUE))), **ROOM)

pic("gifts", [(-3.4, 1.6, 7.6), (-2.2, 1.6, 5.8)], [(0.2, 1.8, -2), (0.2, 1.9, -3)], [44, 40], ISLE,
    [["temple", dict(x=0, z=-19)], *TREES, ACT(who("panther", path=[(0, -1.5, 3.4, N_), (0.7, -1.5, -0.3, N_), (1, -1.5, -0.3, N_)], walk=True, p="stand", look=2, star=True), who("namor", path=[(0, 1.5, 3.8, N_), (0.7, 1.5, 0.2, N_), (1, 1.5, 0.2, N_)], walk=True, p="stand", hold=[("trident", "handR")]), who("strange", 1.0, -3.4, 0, [(0, "behind"), (0.5, "talk2"), (1, "behind")], up=0.25, look=0, show=[(0, 0), (0.35, 0), (0.6, 0.86), (1, 0.86)], light="#ffcf7a", glow="#ffc24a", glow_power=1.6)), ["burst", dict(x=1.0, z=-3.9, y=1.5, size=2.8, colour="#ffcf7a", keys=((0, 0), (0.35, 0), (0.7, 0.7), (1, 0.7)), power=0.9, lamp_=500)]], **ISLE_SKY)

pic("gauntlet", [(-2.8, 1.6, 6.0), (-0.3, 1.55, 2.6)], [(0.6, 1.7, -3), (0.35, 1.4, 0)], [44, 30], ISLE,
    [["temple", dict(x=0, z=-24)], *TREES, ["gate", dict(x=2.6, z=-5.2, r=2.2, a=-0.2, keys=((0, 0.8), (1, 1.0)))], ["treasure", dict(x=0.35, z=-0.1)], ACT(who("panther", -0.75, -0.9, 0.7, [(0, "pointL"), (0.35, "stand"), (0.65, "reach"), (1, "reach")], look=(0.35, 1.45, -0.1)), who("namor", -2.3, -2.0, 0.8, "crossed", look=0, hold=[]), focus=0)], **ISLE_SKY)

pic("bedtime", [(-2.5, 1.4, 2.2), (-1.9, 1.3, 1.5)], [(-0.1, 0.95, -0.7), (-0.1, 1.0, -0.75)], [44, 38], HALL,
    [["paving", dict(w=8, d=8, light="#6b5d4a", dark="#33291f")], ["bedroom", {}], ACT(who("susan", 0.18, -0.35, W_ + 0.5, [(0, "sit"), (0.4, dict(like="sit", R=(-0.12, -0.10, 0.38))), (0.8, "sit")], up=0.10, look=1, talk=[(0.05, 0.85)], star=True), who("franklin", -0.62, -0.95, S_, "sit", up=0.12, look=0), wind=0)], **(ROOM | dict(fill=0.18, whole=0.16, people=0.26, seen=0.05)))

CELL = dict(sun=6, fill=0.20, whole=0.15, people=0.24, gel=[0.62, 0.78, 1.08], haze=2.0)
pic("cell", [(-1.9, 1.3, 4.4), (-1.3, 1.3, 3.2)], [(0.4, 1.2, 0), (0.4, 1.3, 0)], [42, 34], PIT,
    [["cave", dict(r=9, high=7)], ["paving", dict(w=7, d=7, light="#6a665e", dark="#2c2a26")], ["blocks", dict(spots=[(0.45, -0.85, 0.05, 0.75)], light="#6a665e", dark="#2f2c28")], ["lantern", dict(x=-2.8, y=3.6, z=1.4, power=150, colour="#bcd4ff", size=0.5)], ["lantern", dict(x=2.6, y=3.0, z=-2.4, power=110, colour="#ff9a5a", size=0.4)], ["stones", dict(n=30, r=6, size=(0.05, 0.3))],
     ACT(who("thanos", 0.45, 0.15, -0.2, [(0, dict(like="sitfire", head=(14, 0, 0))), (0.5, dict(like="sitfire", head=(14, 0, 0))), (0.78, dict(like="sitfire", head=(-10, 0, 0)))], look="cam", star=True))], **CELL)

# ---------------------------------------------------------------- 8. The march on Castle Doom

BEFORE = [["great_tree", dict(x=-60, z=-330, high=230, thick=20)], ["castle", dict(x=10, z=-250, k=1.6, light="#6f6a61", dark="#2c2926", roof="#26332c", tall=1.35, lit="#8dffb0")]]
ARMY = lambda n=230, z=-30, **k: ["horde", dict(dict(body="ragged", n=n, x=0, z=z, wide=60, deep=34, a=N_, tints=("#5d5345", "#6b6151", "#4c463c"), speed=0.9, clear=4), **k)]

pic("army", [(-9, 5.0, 18), (-5, 7.5, 24)], [(2, 9, -60), (2, 12, -80)], [50, 48], FIELD, [*BEFORE, ARMY(260, -26), *WAR[1:2], ["fires", dict(spots=[(-24, -60, 0.1, 4), (28, -80, 0.1, 5)], power=9000)]], **REBELS)

TERRACE = dict(sun=11, fill=0.6, whole=0.26, people=0.30, gel=[1.10, 0.93, 0.82], haze=3.0)
SMOKES = ["column", dict(spots=[(-60, -170, 0, 26), (40, -210, 0, 30), (110, -260, 0, 34)])]

pic("terrace", [(-2.6, HIGH(1.7), 5.4), (-1.6, HIGH(1.7), 4.2)], [(0.4, HIGH(1.45), -1.5), (0.35, HIGH(1.45), -1.5)], [44, 40], CAPITAL,
    [*BALCONY, SMOKES, ACT(who("doom", 0.1, -3.0, N_, "king", star=True), who("susan", 1.35, -2.6, N_ + 0.5, [(0, "clasped"), (0.2, "talk2"), (0.5, "clasped")], look=0, talk=[(0.1, 0.45)]), who("valeria", -1.05, -2.3, N_ - 0.5, [(0, "stand"), (0.6, "crossed")], look=1, talk=[(0.6, 0.85)]), who("franklin", 2.2, -2.9, N_, "stand"), who("swan", -2.9, -3.0, N_ - 0.2, "proud"))], **TERRACE)

pic("maximus", [(-1.3, 1.5, 3.8), (-0.8, 1.5, 2.9)], [(0.1, 1.7, 0), (0.05, 1.75, 0)], [38, 34], FIELD, [*WAR, ARMY(120, -26, a=S_), ACT(who("prophet", 0, 0, -0.1, [(0, "smash"), (0.35, "laugh"), (0.7, "smash"), (1, "laugh")], hold=[("staff", "handR")], look="cam", star=True), wind=1.5)], **REBELS)

GOBLINS = lambda n=40, z=-7, **k: ["horde", dict(dict(body="ragged", n=n, x=0, z=z, wide=13, deep=6, a=S_, k=(0.48, 0.60), tints=("#5fae2f", "#76c23c", "#4c9426"), speed=1.2, clear=3), **k)]
pic("goblins", [(3.4, 1.4, 7.6), (2.4, 1.4, 6.2)], [(-0.2, 1.7, -1), (-0.3, 1.6, -1)], [44, 40], FIELD,
    [*WAR, GOBLINS(46), ["ray", dict(a=(-3.0, 1.7, 0.2), b=(0.85, 1.42, -2.3), colour="#ff4a5a", keys=((0.5, 0), (0.64, 1), (0.85, 1), (0.95, 0)))],
     ACT(who("prophet", -0.9, 0.6, 0.4, [(0, "guard"), (0.14, "flinch"), (0.28, "fall"), (0.42, "lie")], hold=[("staff", "handR")]), who("pryor", 0.9, -2.4, -0.2, [(0, "point"), (0.4, "proud"), (0.62, "flinch"), (0.78, "fall"), (0.95, "lie")], glow="#5aff6a", glow_power=0.9, star=True), who("sinister", -3.0, 0.2, 1.9, [(0, "clasped"), (0.5, "blast"), (0.85, "blast"), (1, "clasped")], look=1))], **REBELS)

pic("apocalypse", [(-2.6, 1.0, 6.6), (-1.7, 1.0, 5.2)], [(0.3, 1.8, -1.4), (0.25, 1.9, -1)], [42, 38], FIELD,
    [*WAR, ARMY(90, -30, a=S_), ACT(who("apocalypse", path=[(0, 0.5, -5.4, 0), (0.75, 0.3, -1.6, 0), (1, 0.3, -1.6, 0)], walk=True, p=[(0, "stand"), (0.75, "proud")], look=1, star=True), who("sinister", 1.9, 1.7, 3.6, [(0, "stand"), (0.5, "flinch"), (0.8, "halt")], look=0))], **REBELS)

pic("doomgard", [(-14, 2.0, 40), (-9, 2.4, 34)], [(8, 44, -90), (6, 52, -90)], [54, 50], FIELD,
    [["moving", dict(parts=[["crag", dict(x=0, z=0, y=0, r=44, deep=60, colour="#5c564c")], ["castle", dict(x=0, z=0, y=0.5, k=0.62, light="#8b9096", dark="#3a3d42", roof="#3f6b58", tall=1.4, lit="#58ff9c")]], path=[(0, 70, 96, -190, 0.2), (1, 18, 88, -150, 0.35)])], ARMY(150, -28), *WAR[:2]], **REBELS)

pic("jane", [(-2.4, 1.5, 6.4), (-1.5, 1.55, 4.8)], [(0.1, 1.6, -0.6), (0.05, 1.65, -0.4)], [42, 36], dict(level=6, rough=0.0),
    [*DOOMGARD, ["bolts", dict(spots=[(-6, -14, 0, 17), (6.5, -18, 0, 17)], wide=0.04, power=2.0e5)], ["crowd", dict(models=["thor_man", "thor_young", "thor_old"], n=22, x=0, z=-13, wide=8, deep=8, p=("swing_up", "guard", "swing_down", "flinch"), hold_=("hammer", "handR"), jitter=2.4, gap=1.6, seed=15)],
     ACT(who("thor_jane", 0, -0.4, 0.1, [(0, "guard"), (0.25, "talk"), (0.55, "raise"), (1, "raise")], look=1, talk=[(0.2, 0.7)], hold=HAMMER, star=True), who("thor_young", -1.9, 1.0, 2.0, [(0, "guard"), (0.5, "stand")], look=0, hold=HAMMER), who("thor_man", 2.1, 0.5, -1.9, [(0, "swing_up"), (0.4, "stand"), (0.8, "raise")], look=0, hold=HAMMER))], **ROOM)

pic("betrayed", [(3.2, 1.4, 8.6), (2.1, 1.5, 6.6)], [(-0.5, 4.2, -5), (-0.5, 2.5, -3)], [50, 45], FIELD,
    [*WAR, SKYFUL(24, high=(8, 26), kinds=4), ["bolts", dict(spots=[(-16, -28, 0, 60), (14, -34, 0, 70)], wide=0.10)], ACT(who("thor_jane", path=[(0, 7, -18, -0.4, 14, 0.9), (0.55, 0.8, -1.0, -0.4, 1.2, 0.6), (0.75, 0.4, 0.2, -0.4, 0), (1, 0.4, 0.2, -0.4, 0)], p=[(0, "dive"), (0.5, "swing_down"), (0.75, "crouch"), (1, "ready")], air=True, hold=HAMMER, star=True), who("apocalypse", -1.8, 1.4, 2.4, [(0, "ready"), (0.5, "guard"), (0.62, "flinch"), (0.85, "knees")], look=0), key=0.9), ARMY(60, -34)], **REBELS)

HULKS = lambda n=26, z=-16, **k: ["horde", dict(dict(body="hulk", n=n, x=0, z=z, wide=24, deep=9, a=S_, k=(0.95, 1.1), tints=("#4f7a34", "#5f8a3c", "#46702e"), gap=2.6, speed=1.3, clear=4), **k)]
pic("maestro", [(-5.5, 1.3, 13), (-2.7, 1.3, 6.8)], [(0.6, 5.0, -8), (0.4, 3.5, -6)], [50, 46], FIELD,
    [["warbarge", dict(path=[(0, 34, 40, -150, -0.25), (1, 16, 32, -96, -0.15)])], *WAR[1:], ["crowd", dict(models=["maestro"], n=12, x=0, z=-13, wide=15, deep=5, a=S_, p=("ready", "guard", "punch"), k=(0.8, 0.92), kinds=3, gap=3.2, seed=6, lane=2.0, move=1.0)], ACT(who("maestro", path=[(0, 0.4, -5.0, 0), (0.8, 0.2, -1.0, 0), (1, 0.2, -1.0, 0)], walk=True, p=[(0, "stand"), (0.7, "smash")], look="cam", star=True))], **REBELS)

pic("cover", [(-1.5, 1.6, 4.4), (-0.9, 1.6, 3.2)], [(0.1, 1.45, -0.2), (0.1, 1.5, -0.2)], [40, 34], PIT,
    [*LAB, ["lantern", dict(x=-1.8, y=2.8, z=2.8, power=110, colour="#ffe6cc", size=0.7)], ACT(who("reed", -0.62, 0.1, 0.95, [(0, "work"), (0.3, "stand"), (0.55, "talk"), (0.8, "heart")], look=1, talk=[(0.5, 0.8)], star=True), who("panther", 0.95, -0.35, -1.0, [(0, "stand"), (0.75, "heart")], look=0, show=[(0, 0), (0.05, 0.12), (0.16, 0.88), (1, 0.88)], light="#8fd0ff", **BLUE))], **LABLIGHT)

pic("gap", [(-7, 1.6, 66), (-5, 1.8, 60)], [(3, 7, 14), (3, 6, 12)], [50, 46], SHIELD,
    [*WALL, ["burst", dict(x=3, z=13, y=6, size=15, colour="#ffb870", keys=((0, 0), (0.35, 0), (0.52, 1.0), (0.85, 0.3), (1, 0.2)), power=2.6, lamp_=90000)], ["column", dict(spots=[(-4, 15, 0, 12), (8, 15, 0, 14), (2, 17, 0, 10)], colour=(0.32, 0.28, 0.24))], ["gate", dict(x=-8.5, z=46, r=2.4, a=0.7)], ACT(who("panther", -2.8, 50, N_ - 0.1, [(0, "windup"), (0.22, "punch"), (0.45, "guard"), (0.8, "stand")], star=True), who("namor", -0.6, 51.2, N_, [(0, "stand"), (0.5, "guard"), (0.9, "stand")], hold=[("trident", "handR")])), ["stones", dict(n=80, x=3, z=24, r=22, size=(0.4, 3.0), clear=[(-2, 50, 6)])]], haze=5, ash=0.8, roof=0.08, veil=0.6, whole=0.30, people=0.30)

DEADFOG = FOG = dict(haze=15, ash=0.85, roof=0.05, fog=46, whole=0.33, people=0.33, water=0)
GREY = ("#565b52", "#66645a", "#4a4d49")
pic("king", [(2.6, 1.6, 156), (1.7, 1.6, 153.6)], [(-0.3, 1.6, 146), (-0.3, 1.5, 144)], [42, 38], SHIELD,
    [["crowd", dict(models=["james", "thor_man", "brian"], n=0, x=0, z=0)]][:0] + [["horde", dict(body="ragged", n=150, x=0, z=126, wide=40, deep=18, a=S_, k=(0.70, 0.78), tints=GREY, speed=0.0, clear=5)], ["fires", dict(spots=[(-5, 146, 0.1, 0.8)], power=900)],
     ACT(who("panther", 0.3, 149.5, N_ + 0.1, [(0, "proud"), (0.3, "halt"), (0.6, "raise"), (1, "proud")], star=True), who("james", -2.2, 145.2, 0.35, [(0, "stand"), (0.5, "kneel2"), (0.8, "kneel2")], look=0), who("thor_man", 1.9, 144.6, -0.3, [(0, "stand"), (0.45, "kneel"), (0.8, "kneel")], look=0), who("namor", 2.6, 150.4, N_, "crossed"))], **DEADFOG)

pic("follow", [(-3.4, 1.4, 157), (-2.6, 1.5, 155.4)], [(0.4, 1.8, 146), (0.4, 1.8, 146)], [44, 42], SHIELD,
    [["gate", dict(x=2.9, z=152.4, r=2.5, a=-1.0, keys=((0, 0.8), (1, 1.0)))], ["horde", dict(body="ragged", n=170, x=-3, z=128, wide=30, deep=20, a=0.12, k=(0.70, 0.78), tints=GREY, speed=0.9, clear=3)], ACT(who("panther", path=[(0, -0.9, 145.5, 0.5), (1, 1.9, 151.0, 0.5)], walk=True, p="stand", star=True), who("namor", path=[(0, -2.0, 143.8, 0.5), (1, 0.8, 149.4, 0.5)], walk=True, p="stand", hold=[("trident", "handR")]), who("james", path=[(0, -0.2, 142.6, 0.4), (1, 2.0, 148.4, 0.4)], walk=True, p="stand"))], **DEADFOG)

# ---------------------------------------------------------------- 9. Under siege

pic("ship9", [(-30, 6, 120), (-24, 12, 108)], [(-8, 52, -40), (12, 58, -60)], [50, 46], FIELD,
    [["castle", dict(x=26, z=-120, k=1.6, light="#6f6a61", dark="#2c2926", roof="#26332c", tall=1.35, lit="#8dffb0")], ["great_tree", dict(x=-60, z=-190, high=230, thick=20)], ["skiff", dict(k=2.4, path=[(0, -110, 78, 40, 1.9, -0.05, 0.2), (0.55, -20, 66, -50, 1.95, 0.05, -0.3), (0.80, 20, 58, -92, 2.0, 0.12, 0.1), (1, 22, 57, -96, 2.0, 0.12, 0.1)])], ["burst", dict(x=22, z=-88, y=58, size=26, colour="#ffb060", keys=((0, 0), (0.74, 0), (0.86, 1.0), (1, 0.6)), power=3.0, lamp_=300000)], ["column", dict(spots=[(24, -92, 58, 14), (-50, -60, 0, 24), (70, -90, 0, 26)])], ARMY(150, 40, deep=40)], **REBELS)

pic("ben9", [(-9, 1.8, 46), (-7, 2.2, 42)], [(2, 13, -10), (2, 14, -6)], [54, 52], FIELD, [["giant_ben", dict(x=3, z=-34, a=0.0, k=26, walk=True, speed=0.35)], *WAR[1:2], ["column", dict(spots=[(-10, -40, 0, 14), (16, -44, 0, 16), (4, -56, 0, 20)], colour=(0.20, 0.18, 0.16))], ARMY(110, 6, a=S_, deep=16, wide=34), ["stones", dict(n=60, r=40, size=(0.4, 2.0), clear=[(-8, 44, 6)])]], **(REBELS | dict(haze=9.0)))

pic("rips", [(-20, 3, 62), (-16, 4, 56)], [(6, 24, -10), (6, 18, -10)], [56, 54], FIELD, [["giant_ben", dict(x=-4, z=-16, a=0.5, k=26, walk=False, take="guard")], ["warbarge", dict(k=0.62, path=[(0, 22, 40, -34, -0.6, 0, 0), (0.35, 14, 26, -18, -0.7, 0.15, 0.3), (0.7, 20, 10, -6, -0.9, 0.5, 0.7), (1, 26, 0, 0, -1.0, 0.6, 0.9)])], ["burst", dict(x=24, z=0, y=8, size=20, colour="#ffb060", keys=((0, 0), (0.62, 0), (0.80, 0.9), (1, 0.5)), power=2.4, lamp_=200000)], ["column", dict(spots=[(24, -8, 0, 18), (-40, -50, 0, 22)])], ARMY(90, 14, deep=14)], **REBELS)

pic("knows", [(-1.1, HIGH(1.62), 2.5), (-0.75, HIGH(1.62), 1.8)], [(0.05, HIGH(1.55), 0), (0.02, HIGH(1.6), 0)], [36, 28], CAPITAL, [["balcony", dict(x=0, z=-2, up=70, rail=False)], SMOKES, ACT(who("susan", 0, 0, -0.35, [(0, "clasped"), (0.4, "heart"), (1, "heart")], look=(-7, 6.0, 12), star=True), who("doom", 1.35, -1.5, -0.3, "king"))], **TERRACE)

pic("franklin9", [(-13, 2.2, 52), (-10, 3.0, 46)], [(6, 20, 0), (6, 26, 0)], [54, 50], FIELD, [ACT(who("galactus", 8, -8, -0.35, [(0, "stand"), (0.4, dict(like="stand", R=(-0.16, 0.12, 0.42), Rc=0.1, Rw=(-70, 0, 0)))], k=22.0), who("franklin", 3.2, 5.4, -0.35, "point", up=33.0, k=1.6, air=True), wind=0, focus=0), ["fires", dict(spots=[(8.3, -8.6, 45, 9)], power=16000)], ["lantern", dict(x=4, y=52, z=6, power=120000, colour="#ff8a3a", size=4)], *WAR[1:2], ARMY(110, 10, deep=16)], **REBELS)

pic("giants9", [(-2.0, HIGH(1.65), 4.4), (-1.3, HIGH(1.65), 3.4)], [(0.35, HIGH(1.55), -1), (0.3, HIGH(1.55), -1)], [44, 38], CAPITAL,
    [*BALCONY, SMOKES, ["giant_ben", dict(x=2, z=-235, a=1.2, k=96, walk=False, take="guard")], ACT(who("galactus", 58, -240, -1.2, "ready", k=56.0, land=True), wind=0), ["fires", dict(spots=[(58, -241, 118, 19)], power=60000)], ACT(who("doom", 0.9, -1.5, -0.55, "king", star=True), who("susan", -0.35, -0.8, 1.15, [(0, "reach"), (0.35, "comfort"), (0.7, "talk")], look=0, talk=[(0.05, 0.4)]))], **TERRACE)

pic("wave9", [(-1.6, 63.2, 9.5), (-1.0, 62.8, 7.6)], [(0.3, 61.6, -1), (0.2, 61.8, -1)], [46, 40], FLAT(4, hills=12, mounts=(160, 500, 400)),
    [["flock", dict(n=9000, x=0, z=-150, y=66, wide=130, long_=420, a=0.0, near=30)], ["beetle", dict(k=1.7, path=[(0, 0, 58.0, -2.4, 0.05, 0.0, 0.04), (0.5, 0.2, 58.3, -1.6, 0.05, 0.02, -0.05), (1, 0, 58.0, -1.0, 0.05, 0.0, 0.03)])], ACT(who("thanos", path=[(0, 0, -2.4, 0.05, 59.75), (0.5, 0.2, -1.6, 0.05, 60.05), (1, 0, -1.0, 0.05, 59.75)], p=[(0, "ready"), (0.5, "point"), (1, "ready")], air=True, y=0.0, look="cam", star=True))], air=True, **(WARSKY | dict(ash=0.6)))

pic("drop", [(-15, 3, 50), (-11, 5, 44)], [(0, 20, -8), (0, 20, -8)], [54, 50], FIELD, [["giant_ben", dict(x=-9, z=-14, a=1.0, k=26, walk=False)], ACT(who("galactus", 15, -12, -1.0, dict(like="stand", R=(-0.16, 0.12, 0.42), Rc=0.1, Rw=(-70, 0, 0)), k=22.0), who("franklin", 5.0, -2.6, -1.4, "stand", up=33.0, k=1.6, air=True), wind=0), ["fires", dict(spots=[(15, -12.4, 45, 9)], power=16000)], ["lantern", dict(x=6, y=46, z=8, power=90000, colour="#ffb07a", size=4)], *WAR[1:2]], **REBELS)

pic("burned", [(-15, 3, 54), (-13, 4, 50)], [(0, 18, -8), (-3, 16, -8)], [54, 52], FIELD, [["giant_ben", dict(x=-10, z=-14, a=1.2, k=26, walk=False, take="guard", fall_=(0.3, 0.95))], ACT(who("galactus", 16, -12, -1.3, "blast", k=22.0), wind=0), ["ray", dict(a=(9, 34, -11), b=(-8, 20, -13), colour="#ff8a2e", r=2.2, keys=((0.1, 0), (0.35, 1), (0.62, 1), (0.78, 0)), power=6.0, lamp_=90000)], ["burst", dict(x=-9, z=-12, y=19, size=24, colour="#ff9a3a", keys=((0.1, 0), (0.5, 0.8), (1, 1.0)), power=2.0, lamp_=300000)], ["fires", dict(spots=[(16, -12.4, 45, 9)], power=16000)], *WAR[1:2]], **REBELS)

pic("hand", [(-2.4, HIGH(1.55), 5.0), (-1.6, HIGH(1.5), 4.0)], [(0.2, HIGH(1.25), 0), (0.3, HIGH(1.2), 0.6)], [42, 38], CAPITAL, [*BALCONY, SMOKES, ACT(who("valeria", path=[(0, -0.2, -0.4, 0.35), (0.35, -0.2, -0.4, 0.35), (1, 1.0, 2.6, 0.35)], p=[(0, "reach"), (0.4, "stand")], walk=True, look=1), who("susan", path=[(0, 0.55, -0.9, -0.5), (0.4, 0.55, -0.9, -0.2), (1, 1.6, 1.8, 0.35)], p=[(0, "stand"), (0.2, "reach"), (0.6, "stand")], walk=True, look=0, star=True), who("doom", 0.2, -3.8, N_, "king"))], **TERRACE)

CELLAR = [["cave", dict(r=16, high=11)], ["paving", dict(w=12, d=12, light="#6a665e", dark="#2c2a26")], ["roots", dict(x=0, z=-3, r=10, high=9, n=22, thick=0.55, hollow=False)], ["lantern", dict(x=-3.4, y=4.6, z=3, power=300, colour="#ffd0a0", size=0.7)], ["lantern", dict(x=4, y=5, z=-5, power=900, colour="#9fc4ff", size=1.0)]]
pic("swan", [(2.05, 1.4, 4.9), (1.5, 1.35, 4.0)], [(-0.2, 1.4, -0.4), (-0.2, 1.3, -0.3)], [42, 38], PIT, [*CELLAR, ["ray", dict(a=(-0.9, 1.62, -1.6), b=(1.9, 0.6, 0.6), colour="#8fe0ff", keys=((0.05, 0), (0.15, 1), (0.35, 1), (0.45, 0)))], ACT(who("quill", 0.6, 0.7, 2.6, [(0, "guard"), (0.18, "flinch"), (0.35, "crouch"), (0.65, "crouch"), (0.8, "hold"), (1, "hold")], hold=[("twig", "handL")], star=True), who("swan", -1.0, -1.7, 0.6, [(0, "proud"), (0.55, "stand"), (1, "crossed")], look=0))], **(CELL | dict(whole=0.24, people=0.36)))

pic("groot", [(-1.2, 1.1, 2.7), (-0.8, 1.05, 2.0)], [(0.15, 0.9, 0), (0.2, 0.85, -0.1)], [38, 32], PIT, [*CELLAR, ["burst", dict(x=0.55, z=0.35, y=0.75, size=1.4, colour="#a8ff7a", keys=((0, 0), (0.45, 0.05), (0.75, 0.7), (1, 1.0)), power=1.5, lamp_=260)], ["moving", dict(parts=[["strand", dict(points=[((-3, 0.4, -0.2), (3, 0.9, 0.2))], r=0.16, colour="#5a4632")]], path=[(0, 0.4, 0, 0.3), (1, 0.4, 0.05, 0.3)])], ACT(who("quill", 0, 0, 0.6, [(0, "kneel2"), (0.3, dict(like="kneel2", L=(0.10, -0.25, 0.42))), (0.8, dict(like="kneel2", L=(0.10, -0.25, 0.42)))], hold=[("twig", "handL")], look=(0.55, 0.7, 0.4), star=True))], **CELL)

pic("breaks", [(-60, 8, 170), (-44, 12, 150)], [(0, 74, -20), (4, 96, -20)], [54, 56], CAPITAL,
    [["moving", dict(parts=[["great_tree", dict(x=0, z=0, high=210, thick=19, glow="#a8ff7a")]], path=[(0, -34, 0, -60, 0), (0.3, -34, 2, -60, 0.02), (1, -26, 44, -52, 0.18, 0, 0.05)], about=(0, 0, 0))], ["moving", dict(parts=[["castle", dict(x=0, z=0, k=1.35, light="#6f6a61", dark="#2c2926", roof="#26332c", tall=1.35, lit="#8dffb0")]], path=[(0, 20, 0, 10, 0), (0.25, 20, 0, 10, 0, 0.01, 0.01), (1, 26, -26, 14, 0.1, 0.22, 0.30)])],
     ["column", dict(spots=[(-14, 26, 0, 30), (24, 30, 0, 34), (54, 10, 0, 28), (-50, 0, 0, 30)], colour=(0.30, 0.27, 0.23))], ["stones", dict(n=120, x=10, z=44, r=60, size=(1, 7))]], **(DUSK | dict(sun=11, haze=6.0)))

GARDENWAR = dict(sun=14, fill=0.7, whole=0.30, people=0.32, gel=[1.10, 0.94, 0.84], haze=4.0)
GARDENSMOKE = ["column", dict(spots=[(-40, -80, 0, 18), (36, -95, 0, 22)])]
pic("garden", [(-0.5, 1.6, 5.4), (-0.3, 1.6, 4.2)], [(0, 1.45, 0), (0, 1.5, 0)], [42, 35], GARDEN, [*GREENS, STONE_TWO(-14), GARDENSMOKE, ACT(who("susan", -0.95, 0, 1.25, [(0, "clasped"), (0.5, "flinch"), (0.75, "stand")], look=1, star=True), who("reed", 1.05, 0, -1.25, path=[(0, 1.9, 0, -1.3), (0.45, 1.05, 0, -1.3), (1, 1.05, 0, -1.3)], p=[(0, "stand"), (0.5, "reach"), (0.7, "heart")], look=0, talk=[(0.45, 0.65)]), who("valeria", -1.7, -0.8, 1.1, "clasped", look=1), who("maker", 2.6, -1.4, -0.9, "behind", look=0))], **GARDENWAR)

pic("weak", [(0.9, 1.7, 6.2), (0.5, 1.7, 4.8)], [(0, 1.7, 0), (0, 1.75, 0)], [42, 37], FIELD, [*WAR, ["burst", dict(x=0.55, z=0, y=1.75, size=4, colour="#b9ffd2", keys=((0, 0), (0.62, 0), (0.80, 1.0), (1, 0.4)), power=2.4, lamp_=3000)],
    ACT(who("thanos", 1.15, 0, -1.4, [(0, "point"), (0.3, "talk"), (0.6, "proud"), (0.72, "flinch")], look=1, talk=[(0.05, 0.5)], show=[(0, 1), (0.72, 1), (0.93, 0)], light="#c9ffe0"), who("doom", -0.95, 0, 1.4, [(0, "king"), (0.55, "king"), (0.70, "reach"), (0.9, "reach")], look=0, star=True))], **REBELS)

pic("gate", [(-3.8, 1.5, 8.4), (-2.2, 1.55, 4.6)], [(0.2, 2.2, -3), (0.2, 1.9, -3)], [46, 42], FIELD, [*WAR[1:], ["gate", dict(x=0, z=-7.5, r=3.4, keys=((0, 0), (0.22, 1.0), (1, 1.0)), lamp_=14000)], ["horde", dict(body="ragged", n=26, x=0, z=-8.5, wide=2.2, deep=5.0, a=S_, k=(0.70, 0.78), tints=GREY, speed=1.0, clear=1)], ACT(who("james", path=[(0, 0.5, -8.6, 0), (0.3, 0.5, -8.6, 0), (1, 0.7, -2.4, 0)], walk=True, p="stand", show=[(0, 0), (0.28, 0), (0.42, 1)], star=True), who("thor_man", path=[(0, -0.8, -9.2, 0), (0.35, -0.8, -9.2, 0), (1, -1.1, -3.6, 0)], walk=True, p="stand", show=[(0, 0), (0.34, 0), (0.48, 1)]))], **REBELS)

pic("over", [(-1.7, 1.15, 5.2), (-1.1, 1.2, 4.0)], [(0.1, 1.7, 0), (0.08, 1.7, 0)], [40, 35], FIELD, [*WAR[1:], ["gate", dict(x=0.4, z=-8.5, r=3.4, keys=((0, 1.0), (1, 1.0)), lamp_=12000)], ["horde", dict(body="ragged", n=60, x=0, z=-7, wide=12, deep=4.0, a=S_, k=(0.70, 0.78), tints=GREY, speed=0.0, clear=2.6)], ["lantern", dict(x=-3, y=3.4, z=4, power=260, colour="#ffe6cc", size=0.8)], ACT(who("panther_gold", 0, 0, -0.1, [(0, "stand"), (0.4, "raise"), (1, "proud")], look="cam", star=True), who("namor", 1.35, -0.9, -0.25, "crossed", hold=[], look="cam"))], **REBELS)

# ---------------------------------------------------------------- 10. Beyond

pic("offer", [(0.4, 1.7, 6.0), (0.2, 1.7, 4.6)], [(0, 1.55, 0), (0, 1.6, 0)], [42, 36], FIELD, [*WAR, ["horde", dict(body="ragged", n=70, x=12, z=-12, wide=12, deep=9, a=-0.8, k=(0.70, 0.78), tints=GREY, speed=0.0, clear=5)], ACT(who("doom", -1.15, 0, 1.35, [(0, "talk2"), (0.35, dict(like="talk2", R=(-0.20, -0.05, 0.40), Rc=0.1)), (0.75, "king")], look=1, talk=[(0.05, 0.5)]), who("panther_gold", 1.0, 0, -1.35, [(0, "proud"), (0.65, "crossed")], look=0, star=True), who("namor", 2.1, -1.0, -1.1, "stand", look=0, hold=[("trident", "handR")]))], **REBELS)

pic("stone", [(3.2, 1.5, 6.0), (2.3, 1.5, 4.8)], [(-0.4, 1.5, 0), (-0.4, 1.4, 0)], [42, 38], FIELD, [*WAR, ["burst", dict(x=-0.9, z=0, y=1.4, size=4.5, colour="#b9ffd2", keys=((0, 0.8), (0.14, 0), (0.70, 0), (0.86, 0.9), (1, 0.5)), power=1.8, lamp_=2500)], ["stones", dict(n=60, x=-0.9, z=0, r=1.7, size=(0.05, 0.22), seed=3)],
    ACT(who("doom", -0.9, 0, 1.3, "guard", stone="#8f8b82", show=[(0, 1), (0.42, 1), (0.52, 0)], light="#d9d4c8"), who("doom", -0.9, 0, 1.3, [(0, "crouch"), (0.8, "crouch"), (1, "proud")], show=[(0, 0), (0.70, 0), (0.92, 1)], light="#b9ffd2"), who("namor", 0.35, 0.35, -1.7, [(0, "windup"), (0.34, "windup"), (0.46, "punch"), (0.7, "guard"), (0.9, "flinch")], look=0, star=True), who("panther_gold", 2.0, -1.1, -1.2, [(0, "blast"), (0.3, "halt"), (0.8, "guard")], look=0))], **REBELS)

pic("gods", [(-26, 4, 120), (-16, 8, 104)], [(4, 60, -60), (2, 72, -60)], [54, 52], FIELD, [["bolts", dict(spots=[(-60, -120, 0, 170), (56, -140, 0, 190), (4, -70, 40, 110)], wide=0.5)], ["burst", dict(x=2, z=-62, y=74, size=44, colour="#fff0c0", keys=((0, 0.4), (0.5, 1.0), (1, 0.7)), power=1.8, lamp_=900000)], ["column", dict(spots=[(-80, -100, 0, 34), (80, -120, 0, 38)])], ARMY(120, 60, deep=30),
    ACT(who("doom", path=[(0, -34, -62, E_, 24, 0.1), (0.45, -12, -60, E_, 34, 0.3), (0.6, -16, -60, E_, 30, 0), (1, -11, -58, E_, 40, 0.3)], p=[(0, "ready"), (0.4, "punch"), (0.62, "guard"), (0.95, "punch")], air=True, k=26.0, glow="#8dffb0", glow_power=1.6), who("panther_gold", path=[(0, 36, -62, W_, 28, 0.1), (0.45, 13, -60, W_, 34, 0.3), (0.6, 19, -60, W_, 38, 0), (1, 13, -58, W_, 36, 0.3)], p=[(0, "ready"), (0.42, "guard"), (0.65, "windup"), (0.85, "punch")], air=True, k=26.0, glow="#ffcf6a", glow_power=1.4), wind=0)], **(REBELS | dict(sun=12)))

pic("mother", [(1.6, 1.6, 4.0), (1.0, 1.6, 2.9)], [(-0.25, 1.5, 0), (-0.3, 1.55, 0)], [40, 32], GARDEN, [*GREENS, STONE_TWO(-14), GARDENSMOKE, ACT(who("susan", -0.75, 0, 1.0, [(0, "point"), (0.3, "crossed"), (0.65, "heart"), (1, dict(like="heart", lean=8, head=(30, 0, 0)))], look=1, star=True), who("reed", 0.85, 0.15, -1.2, [(0, "halt"), (0.4, "talk"), (0.8, "stand")], look=0, talk=[(0.45, 0.85)]), who("valeria", -1.8, -1.0, 0.9, "clasped", look=0))], **GARDENWAR)

pic("fixes", [(-1.1, 1.66, 2.7), (-0.7, 1.68, 1.9)], [(0.2, 1.58, 0), (0.12, 1.64, 0)], [36, 28], GARDEN, [*GREENS, STONE_TWO(-14), GARDENSMOKE, ACT(who("reed", 0.1, 0, -0.45, [(0, "talk"), (0.4, "heart"), (0.7, "stand"), (1, "proud")], look=1, talk=[(0.05, 0.6)], star=True), who("susan", -1.35, 1.1, 2.3, "clasped", look=0), who("maker", 1.6, -1.8, -0.5, "behind"))], **GARDENWAR)

pic("betrays", [(-1.8, 1.75, 5.6), (-1.0, 1.7, 4.4)], [(0.1, 1.5, 0), (0.2, 1.5, 0)], [44, 38], FLAT(6), [["bright", {}], ["ray", dict(a=(1.1, 1.45, 0.1), b=(-0.8, 1.05, 0.1), colour="#8fe0ff", keys=((0.12, 0), (0.24, 1), (0.42, 1), (0.52, 0)), lamp_=400)], ["burst", dict(x=1.5, z=0, y=1.5, size=3.4, colour="#ff9ae0", keys=((0, 0), (0.62, 0), (0.76, 1.0), (1, 0.2)), power=2.0, lamp_=900)],
    ACT(who("maker", 1.5, 0.1, -1.4, [(0, "behind"), (0.12, "blast"), (0.5, "blast"), (0.62, "flinch")], look=1, show=[(0, 1), (0.70, 1), (0.86, 0)], light="#ff9ae0"), who("reed", -0.9, 0.1, 1.3, [(0, "stand"), (0.16, "flinch"), (0.35, "knees"), (0.75, "knees"), (0.95, "kneel2")], look=0, star=True), who("reece", 0.3, -2.2, 0.1, [(0, "stand"), (0.5, "crossed"), (0.62, "point"), (0.85, "stand")], up=0.3, look=0, glow="#ff7ad0", glow_power=0.9))], **BRIGHT)

pic("crush", [(-1.5, 1.2, 4.8), (-1.0, 1.05, 3.6)], [(0.15, 1.25, 0), (0.2, 1.0, 0)], [40, 34], FIELD, [*WAR, ["burst", dict(x=0.1, z=0.1, y=1.35, size=2.2, colour="#ffcf6a", keys=((0, 0.2), (0.16, 1.0), (0.4, 0)), power=2.0, lamp_=700)], ACT(who("doom", 0.75, -0.35, -0.75, [(0, "reach"), (0.2, "reach"), (0.45, "king"), (0.7, "king"), (0.9, dict(like="king", head=(10, 0, 8)))], look=1), who("panther", -0.45, 0.35, 0.75, [(0, "guard"), (0.2, "knees"), (0.6, "knees"), (0.8, dict(like="knees", head=(-12, 0, 0)))], look=0, star=True))], **REBELS)

pic("sorry", [(-1.2, 1.6, 4.4), (-0.8, 1.62, 3.3)], [(0.1, 1.55, 0), (0.1, 1.6, 0)], [40, 34], GARDEN, [*GREENS, STONE_TWO(-14), GARDENSMOKE, ACT(who("doom", 0.8, -0.2, -0.95, [(0, "king"), (0.4, dict(like="king", head=(16, 0, 0))), (0.75, "heart"), (1, dict(like="stand", head=(18, 0, 0)))], look=1, talk=[(0.45, 0.8)], star=True), who("susan", -0.75, 0.1, 1.05, [(0, "talk"), (0.3, "clasped"), (0.8, "heart")], look=0, talk=[(0.05, 0.3)]), who("valeria", -1.7, -0.7, 0.95, "crossed", look=0))], **GARDENWAR)

pic("equal", [(0.6, 1.7, 6.4), (0.3, 1.65, 5.0)], [(0, 1.5, 0), (0, 1.5, 0)], [44, 37], FLAT(6), [["bright", {}], ["burst", dict(x=-1.2, z=0, y=1.4, size=3.2, colour="#b9ffd2", keys=((0, 0.35), (0.55, 0.5), (0.72, 0.9), (0.9, 0)), power=1.2, lamp_=500)],
    ACT(who("doom", -1.25, 0, 1.35, [(0, "smash"), (0.5, "king"), (0.72, "flinch"), (0.9, "hold")], look=1, star=True), who("reed", 1.25, 0, -1.35, [(0, "stand"), (0.6, "stand"), (0.85, "ready")], look=0), who("reece", 0, -2.8, 0, [(0, "crossed"), (0.55, "raise"), (0.7, "smash"), (0.9, "crossed")], up=0.4, look=0, glow="#ff7ad0", glow_power=0.9))], **BRIGHT)

pic("fight10", [(-0.8, 1.6, 5.8), (0.9, 1.6, 4.9)], [(0, 1.4, 0), (0, 1.4, 0)], [42, 40], FLAT(6), [["bright", {}],
    ACT(who("reed", path=[(0, 1.9, 0, -1.4), (0.2, 0.75, 0, -1.4), (0.45, 1.0, 0.1, -1.4), (0.62, 1.5, 0.1, -1.4), (0.8, 0.8, 0, -1.4), (1, 0.8, 0, -1.4)], p=[(0, "windup"), (0.18, "punch"), (0.36, "guard"), (0.5, "flinch"), (0.66, "windup"), (0.8, "punch"), (1, "guard")], look=1, stretch=[(0, 1), (0.10, 1.0), (0.18, 2.0), (0.3, 1.0), (0.70, 1.0), (0.8, 2.4), (0.95, 1.0)], star=True), who("doom", path=[(0, -1.0, 0, 1.4), (0.2, -1.0, 0, 1.4), (0.3, -1.4, 0, 1.4), (0.5, -0.7, 0, 1.4), (0.82, -0.9, 0, 1.4), (1, -1.5, 0, 1.4)], p=[(0, "guard"), (0.2, "flinch"), (0.38, "windup"), (0.48, "punch"), (0.65, "guard"), (0.82, "flinch"), (1, "guard")], look=0))], **(BRIGHT | dict()))

pic("tight", [(1.3, 1.75, 3.9), (0.9, 1.72, 2.9)], [(-0.2, 1.55, 0), (-0.25, 1.6, 0)], [40, 32], FLAT(6), [["bright", {}], ACT(who("reed", 0.75, 0.2, -1.1, [(0, "talk"), (0.4, "heart"), (0.7, "talk2")], look=1, talk=[(0.05, 0.85)]), who("doom", -0.7, 0, 0.95, [(0, "crossed"), (0.5, "stand"), (0.8, dict(like="stand", head=(15, 0, 0)))], look=0, star=True))], **BRIGHT)

pic("question", [(0.75, 1.7, 4.3), (0.5, 1.74, 2.9)], [(0, 1.55, 0), (-0.05, 1.62, 0)], [40, 31], FLAT(6), [["bright", {}], ["lantern", dict(x=0.35, y=1.95, z=2.0, power=70, colour="#ffe6cc", size=0.5)], ACT(who("doom", -0.72, 0, 0.72, [(0, "talk"), (0.3, "stand"), (0.7, dict(like="stand", head=(12, 0, 0)))], look=1, talk=[(0.05, 0.3)], star=True), who("reed", 0.78, 0, -1.25, [(0, "stand"), (0.7, "stand")], look=0), who("reece", 0.05, -2.6, 0, "crossed", up=0.2, look=0))], **BRIGHT)

pic("white", [(0, 40, 260), (0, 44, 220)], [(0, 50, 0), (0, 52, 0)], [50, 54], FLAT(6), [["noland", {}], ["heaven", dict(low="#d98a5a", high="#fff4e4", mid=0.35, power=6.0)], *[["moving", dict(parts=[["crag", dict(x=0, z=0, y=0, r=r, deep=r * 1.1, seed=i, colour=c)]], path=[(0, x * 0.7, y, z, 0), (1, x * 1.7, y + (y - 45) * 0.8, z, 0.5, 0.3 * (-1) ** i, 0.2)])] for i, (x, y, z, r, c) in enumerate([(-60, 70, -20, 22, "#5c6b3a"), (44, 78, -60, 26, "#8a7a5a"), (-14, 26, -10, 18, "#5f6b74"), (80, 34, -30, 20, "#8c5a44"), (-100, 26, -70, 24, "#b0a080"), (10, 100, -90, 24, "#5c6b3a"), (110, 90, -120, 28, "#5f6b74")])],
    ["burst", dict(x=0, z=-40, y=50, size=130, keys=((0, 0.25), (0.6, 0.8), (1, 1.0)), power=4.0, lamp_=2000000, floor=0.0)], ["whiteout", dict(keys=((0.40, 0), (0.82, 1), (1, 1)), power=6.0)]], air=True, **(SPACE | dict(whole=0.36)))

pic("wakanda", [(-1.6, 1.4, 4.0), (-1.0, 1.5, 3.0)], [(0.3, 1.7, -2), (0.25, 1.65, -1)], [42, 36], dict(level=30, rough=0.3, hills=8, seed=41, flat=[(0, 0, 10, 8)], mounts=(120, 700, 500), splat=(0.0, 0.95, 0.05)),
    [["trees", dict(n=420, r=360, least=26, view=0.4, k=(0.9, 1.6))], ["towers", dict(seed=14, core=230, high=(70, 230), tint="#c9b27a", centre=(20, -420), few=0.5)], ["grass", dict(n=7000, r=22)], ACT(who("panther", 0, 0, -0.2, [(0, "kneel2"), (0.25, "kneel2"), (0.6, "stand"), (1, "proud")], look=(-1.4, 1.5, 5), star=True))], sun=32, whole=0.38, people=0.36, gel=[1.10, 1.0, 0.88], haze=3.0)

SUNDOWN = dict(sun=9, whole=0.32, people=0.32, gel=[1.22, 0.94, 0.78], haze=3.0)
pic("newyork", [(6, 84, 40), (4, 80, 30)], [(-2, 80, 0), (-8, 74, -30)], [50, 50], dict(level=6, rough=0.05), [["towers", dict(seed=3, high=(60, 200), avenue=20)], ["street", dict(x0=-9, x1=9)],
    ACT(who("spider", path=[(0, 1.0, 33, N_ + 0.3, 75, 0.4), (0.5, 0, 15, N_ + 0.1, 69, 0.9), (1, 3, -16, N_ - 0.2, 74, 0.2)], p=[(0, "swingline"), (0.5, "swingline"), (0.8, "fly")], air=True, star=True), who("miles", path=[(0, 7, 27, N_ - 0.2, 72, 0.7), (0.5, 4, 8, N_ + 0.1, 74, 0.3), (1, -4, -22, N_ + 0.2, 66, 0.8)], p=[(0, "swingline"), (1, "swingline")], air=True)), ["web_from", dict(i=0, to=(-3, 150, -30))], ["web_from", dict(i=1, to=(6, 150, -40))]], air=True, **SUNDOWN)

STARS = [["noland", {}], ["heaven", dict(low="#0d1638", high="#2b1a4a", mid=0.4, power=0.8, stars=90)], ["crag", dict(x=0, z=0, y=6.0, r=11, deep=9, colour="#7a705f", top=0.0)]]
WORLDS = [["earth", dict(x=x, y=y, z=z, r=r, turn=i * 1.7, light=(-0.4, 0.4, 0.5))] for i, (x, y, z, r) in enumerate([(-60, 48, -160, 26), (52, 60, -190, 30), (6, 92, -260, 36), (-130, 100, -320, 44), (120, 30, -260, 26)])]
pic("family", [(-4.6, 1.7, 9.5), (-2.8, 1.8, 7.2)], [(0.2, 2.6, -4), (0.2, 3.0, -6)], [46, 42], FLAT(6), [*STARS, *WORLDS, ["lantern", dict(x=-3, y=4, z=5, power=700, colour="#ffe6cc", size=1.0)], ["burst", dict(x=1.4, z=-2.4, y=2.6, size=1.6, colour="#ffd98a", keys=((0, 0.2), (0.5, 0.8), (1, 1.0)), power=1.6, lamp_=300)],
    ACT(who("reed", 0.4, -0.2, N_ - 0.3, [(0, "raise"), (0.5, "blast"), (1, "raise")], star=True), who("susan_blue", -0.75, 0, N_ + 0.2, "comfort", look=0), who("franklin", 1.35, 0.2, N_ - 0.1, [(0, "point"), (1, "raise")], look=(1.4, 4, -8)), who("valeria", -1.6, 0.2, N_ + 0.3, "stand", look=(0, 5, -20)))], **SPACE)

pic("dad", [(-1.0, 1.5, 3.6), (-0.6, 1.5, 2.7)], [(0.1, 1.3, 0), (0.08, 1.35, 0)], [40, 33], FLAT(6), [*STARS, WORLDS[0], WORLDS[2], ["lantern", dict(x=-2, y=3, z=3.4, power=170, colour="#ffe6cc", size=0.8)], ["lantern", dict(x=3, y=4, z=-4, power=500, colour="#9fb4ff", size=1.0)],
    ACT(who("reed", 0, 0, -0.1, [(0, "stand"), (0.3, "comfort"), (1, "comfort")], look=1, star=True), who("franklin", -0.52, 0.42, 0.5, "stand", look=0), who("valeria", 0.62, 0.40, -0.5, "clasped", look=0), who("susan_blue", 0.75, -0.55, -0.35, "comfort", look=0))], **SPACE)

pic("whole", [(-86, 118, 250), (-56, 128, 182)], [(10, 160, -40), (6, 170, -30)], [44, 39], dict(level=20, rough=0.8, hills=14, seed=52, peak=[(0, -20, 120, 52, 260)], mounts=(420, 420, 380), splat=(0.3, 0.3, 0.7)), [["castle", dict(x=0, z=-20, k=1.0, light="#8d8577", dark="#3f3a34", roof="#26332c", tall=1.5, lit="#ffc27a")], ["trees", dict(n=300, r=420, least=80)]], air=True, **SUNDOWN)

pic("queen", [(0.6, 3.6, -5.9), (0.95, 3.55, -6.7)], [(1.9, 3.15, -8.7), (1.95, 3.2, -8.7)], [36, 30], HALL,
    throne(ACT(who("susan", 1.75, -8.7, -0.35, [(0, "clasped"), (0.5, "weight"), (1, "clasped")], on="seat", look=(0.4, 4.6, -5.0), star=True), who("valeria", 2.55, -8.25, -0.5, "clasped", on="seat", look=0), who("franklin", 3.2, -8.5, -0.55, "stand", on="seat", look=(0.4, 4.4, -5.0)), who("doom", 0, -9.35, 0, "throne", on="seat"))), **ROOM)

pic("johnny_sun", [(0, 60, 260), (0, 60, 200)], [(0, 64, 0), (0, 66, 0)], [44, 38], FLAT(6),
    [["noland", {}], ["heaven", dict(low="#3a1206", high="#ff9a3a", mid=0.30, power=0.9)], ["burst", dict(x=0, z=-30, y=66, size=120, colour="#ffb45a", keys=((0, 0.35), (0.6, 0.85), (1, 1.0)), power=3.0, lamp_=900000, floor=0.0)], ACT(who("johnny", 0, 0, 0, [(0, dict(like="stand", head=(20, 0, 0))), (0.5, "halt"), (1, "smash")], y=20, k=46, air=True, hover=0.8, glow="#ffcf80", glow_power=6.0), wind=0), ["flames_on", dict(i=0, size=62, power=3.0)]], air=True, **SPACE)

pic("answer", [(1.15, 1.72, 2.5), (0.8, 1.76, 1.9)], [(-0.35, 1.7, 0), (-0.4, 1.76, 0)], [36, 28], PIT,
    [*RING, ["lantern", dict(x=1.6, y=2.8, z=2.6, power=80, colour="#ffe6cc", size=0.6)], ["lantern", dict(x=-3, y=4, z=-3, power=700, colour="#b9ffd2", size=1.0)], ACT(who("doom", -0.5, 0, 0.75, [(0, "king"), (0.3, "talk"), (0.7, "clasped")], look=1, talk=[(0.1, 0.8)], star=True), who("reed", 0.95, 0.95, -2.3, "stand", look=0))], **UTNIGHT)

pic("laugh", [(-1.15, 1.72, 2.7), (-0.7, 1.74, 1.9)], [(0.1, 1.68, 0), (0.05, 1.74, 0)], [36, 28], dict(level=9, rough=0.0),
    [["paving", dict(w=12, d=12, light="#7a7166", dark="#352f29")], ["hall", dict(long_=26, wide=8, high=11, throne=False, columns=4, glow="#ffb070", power=5000)], ["lantern", dict(x=-2.2, y=2.8, z=2.4, power=120, colour="#ffd9a8", size=0.6)], ["lantern", dict(x=3, y=4, z=-3, power=520, colour="#ff9a5a", size=1.0)], ACT(who("doom_end", 0, 0, -0.1, [(0, dict(like="stand", head=(28, 0, 0))), (0.16, dict(like="stand", head=(28, 0, 0))), (0.42, "stand"), (0.62, dict(like="laugh", jaw=6)), (1, dict(like="laugh", jaw=6))], talk=[(0.60, 1.0)], look=(-1.0, 1.75, 4), star=True))], **ROOM)

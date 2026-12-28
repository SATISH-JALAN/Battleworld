"""The other domains, made only from parts that already exist (worlds/kit.py). Same rules as domains.py, which explains the words used here.

Two or three pictures tell what is recorded. Named people are seen from behind or far away, so nothing about their look is claimed.
"""
from domains import CITY, DUSK, FOG, GREEN, NIGHT, ROCK, SAND, SHIELD, shot

FILMS = {}
DAY = dict(sun=26, whole=0.36, ash=0.35, roof=0.10, haze=2.2)
GREY = dict(sun=12, haze=4.5, ash=0.9, roof=0.08, veil=0.7, whole=0.32, gel=[0.94, 1.0, 1.05])
INSIDE = dict(sun=0.0, fill=0.05, whole=0.17, people=0.17)
FLOOR, TOWN = dict(level=6, rough=0.1), dict(level=6, rough=0.4, hills=3, seed=5, flat=[(0, 0, 60, 60)])
ASPHALT, EARTH, DRY = ["#3a3a3a", 0.95, 0.5], ["#4a4033", 0.9, 0.7], ["#8a6a48", 0.95, 0.5]
HIGH, LOOK = [(-46, 92, 250), (-30, 84, 222)], [(8, 46, 0), (8, 48, 0)]          # over a city or a castle
STREET, AHEAD = [(2.2, 1.6, 52), (1.5, 1.7, 48)], [(0, 6, 0), (0, 7.5, 0)]       # standing in a street
ROOM, END = [(2.0, 1.6, 5), (1.2, 1.8, 0)], [(0, 4.6, -52), (0, 5.0, -52)]        # down a great hall
BACK, PAST = [(1.9, 1.75, 6.6), (1.4, 1.75, 5.8)], [(-0.3, 1.5, -4), (-0.3, 1.6, -4)]  # behind someone who stands at the middle


def film(id_, title, source, read, *chapters):
    FILMS[id_] = dict(title=title, source=source, read=read, chapters=list(chapters))


def city(seed=21, night=0.12, **more):
    return ["towers", dict(seed=seed, high=(40, 210), core=230, reach=600, night=night, **more)]


def rows(kind, n=6, near=9.0, step=10, start=34, **more):
    """Two rows of small houses with a street between them."""
    return ["houses", dict(kind=kind, spots=[(s * (near + (i % 2)), start - i * step, -s * 1.57, 1.0) for i in range(n) for s in (-1, 1)], **more)]


def folk(*spots, **more):
    return ["robed", dict(spots=[s[:4] for s in spots], kinds=[s[4] for s in spots], **more)]


def one(kind, **more):
    """One person at the middle, seen from behind."""
    return folk((0, 0, 3.10, 1.0, kind), **more)


# who is who among the ordinary people: 0 1 2 3 .. see watchers.KINDS
HOOD, BEARD, WOMAN, LADY, MAN, LAD, SCARF, CLOAK = 1, 3, 13, 4, 12, 10, 7, 9

film("domain_of_apocalypse", "Domain of Apocalypse", "Age of Apocalypse #1-5", "Age of Apocalypse #1-5 (2015)",
     ("Survival of the fittest", False, [
         shot("land", "This is the Domain of Apocalypse. The only law is survival of the fittest.", [["A land run on survival of the fittest."]],
              HIGH, LOOK, [44, 42], dict(like="dystopia"), [["ruin", {}], ["fires", dict(spots=[(-40, 60, 8, 8), (50, 30, 20, 10), (0, -40, 30, 12)], power=2400)], ["column", dict(spots=[(-40, 40, 0, 40), (60, -20, 0, 52)])]], air=True, step=3, water=0, **{**DUSK, "haze": 4.5, "ash": 0.8}),
         shot("kneel", "The Horsemen once had kingdoms of their own here. Then they knelt to Apocalypse.", [["The Horsemen once had kingdoms of their own here before they bent the knee to Apocalypse."]],
              ROOM, END, [42, 40], FLOOR, [["hall", dict(glow="#7fb0ff", light_="#4d5560", dark="#1a1d22")], folk((-2.4, -13, 3.1, 1.0, HOOD), (-0.8, -14, 3.1, 1.03, CLOAK), (0.9, -14, 3.2, 1.0, HOOD), (2.5, -13, 3.1, 0.98, CLOAK), cloth="#1c1a1c", over="#2a2020")], **INSIDE),
     ]),
     ("The ending", True, [
         shot("last", ["In the final battle, he stands with the barons who are loyal to Doom.", "He dies of the Legacy Virus."], [["He stands with Doom's loyal barons in the final battle."], ["None after he dies of the Legacy Virus"]],
              [(-3, 1.6, 58), (-2, 2.0, 54)], [(0, 4, 0), (0, 5, 0)], [48, 46], dict(level=9, hills=3, seed=9, flat=[(0, 0, 90, 90)]), [["horde", dict(body="fighter", n=170, x=0, z=22, wide=38, deep=26, a=3.14, k=(0.72, 0.8))], ["castle", dict(x=20, z=-90, k=1.3, light="#6f6a61", dark="#2c2926", lit="#8dffb0", tall=1.3)], ["lampgreen", dict(x=0, z=-80, y=60)]], **{**FOG, "haze": 6}),
     ]))

film("technopolis", "Technopolis", "Armor Wars #1-5", "Armor Wars #1-5 (2015)",
     ("A city in armour", False, [
         shot("land", "This is Technopolis. A virus in the air forces everybody to live inside powered armour.", [["A high-tech city where an airborne virus forces everybody to live inside powered armour."]],
              HIGH, LOOK, [44, 42], CITY, [city(31, 0.30, tint="#9fb8c8")], air=True, step=3, soil=ASPHALT, **{**NIGHT, "haze": 3}),
         shot("street", "Its armoured Spyder-Man is murdered in the street. He had learned too much about Arno Stark.", [["The city's armoured Spyder-Man is murdered in the street after learning too much about Arno Stark."]],
              STREET, AHEAD, [50, 48], CITY, [city(31, 0.06, tint="#9fb8c8"), ["street", {}], ["horde", dict(body="steel", n=26, x=0, z=12, wide=8, deep=22, a=0.0, k=(1.0, 1.06), speed=0.6, gap=2.6)]], soil=ASPHALT, **{**NIGHT, "haze": 5, "whole": 0.2}),
     ]),
     ("The ending", True, [
         shot("killer", "The killer is Tony Stark, who rules the city. He is deposed, and Kiri Oshiro rules after him.", [["Tony Stark turns out to be the killer and is deposed.", "Tony Stark", "Kiri Oshiro"]],
              [(1.9, 1.25, 8.4), (1.5, 1.35, 6.6)], [(-0.1, 2.1, -8), (-0.1, 2.3, -8)], [40, 38], CITY, [city(31, 0.10, tint="#9fb8c8"), ["street", {}], ["horde", dict(body="steel", n=1, x=0, z=1.5, wide=0.05, deep=0.05, a=3.14, k=(1.03, 1.04), speed=0.42)], ["lamp", dict(x=3.4, z=4.5, y=9.2, power=420, colour="#bcd8ff", size=0.8)], ["lamp", dict(x=-4.5, z=-3.0, y=10.5, power=700, colour="#ffc890", size=0.8)]], soil=ASPHALT, **{**NIGHT, "haze": 6, "whole": 0.24}),
     ]))

film("valley_of_doom", "Valley of Doom", "1872 #1-4", "1872 #1-4 (2015)",
     ("The Wild West", False, [
         shot("land", "This is the Valley of Doom, a Wild West domain ruled by Governor Roxxon.", [["A Wild West domain where Marvel characters are sheriffs, gunslingers and outlaws.", "Governor Roxxon"]],
              [(-34, 13, 78), (-26, 11, 68)], [(0, 3, 0), (0, 4, 0)], [42, 40], dict(level=8, dunes=4, seed=3, flat=[(0, 0, 60, 80)], mounts=(170, 420, 300)), [rows("west", 7, 10, 12, 36, wall="#8a6f52", lit="#ffb060")], air=True, step=3, soil=DRY, cliff=["#8a5236", 0.9, 0.8], **DUSK),
         shot("sheriff", "Sheriff Steve Rogers stands up to the hired killers of Wilson Fisk.", [["Sheriff Rogers stands up to Fisk's hired killers and is murdered.", "Sheriff Steve Rogers", "Wilson Fisk"]],
              [(1.9, 0.9, 19), (1.5, 1.0, 18)], [(0, 1.5, 0), (0, 1.6, 0)], [36, 34], dict(level=8, rough=0.3, mounts=(170, 420, 300)), [rows("west", 7, 10, 12, 36, wall="#8a6f52"), ["cast", dict(who=[("human", "guard", 0.1, 13, 3.1, 0.84, "#c79a7c"), ("human", "stand", -2.6, -12, 0.1, 0.84, "#b98d70"), ("human", "guard", -0.4, -13, 0.0, 0.80, "#a87a5e"), ("human", "stand", 1.8, -12, -0.1, 0.82, "#c09678")])]], soil=DRY, cliff=["#8a5236", 0.9, 0.8], **DUSK),
     ]),
     ("The ending", True, [
         shot("wolf", "He is murdered. And Red Wolf takes up the fight in his place.", [["Sheriff Rogers stands up to Fisk's hired killers and is murdered.", "Red Wolf takes up the fight in his place."]],
              BACK, PAST, [38, 36], dict(level=8, dunes=5, seed=3, mounts=(170, 300, 300)), [one(LAD, hair="#0d0a08", cloth="#5a3a24", over="#3a2a1e"), rows("west", 5, 10, 12, -34, wall="#8a6f52", lit="#ffb060")], soil=DRY, cliff=["#8a5236", 0.9, 0.8], **{**DUSK, "sun": 8}),
     ]))

film("spider_island", "Spider-Island", "Spider-Island #1-5", "Spider-Island #1-5 (2015)",
     ("The Spider Queen", False, [
         shot("land", "This is Spider-Island, a Manhattan under the Spider Queen. People have spider powers, or have become monsters.", [["A Manhattan where people have gained spider powers or been turned into spider monsters under the Spider Queen."]],
              HIGH, LOOK, [44, 42], CITY, [city(41, 0.06)], air=True, step=3, soil=ASPHALT, **{**GREY, "haze": 5}),
         shot("venom", "Flash Thompson, called Agent Venom, leads a resistance against her.", [["Agent Venom leads a resistance against the Queen.", "Flash Thompson, Agent Venom"]],
              [(1.5, 62.1, 7.6), (1.0, 62.2, 6.8)], [(-0.4, 61.6, -6), (-0.4, 61.9, -6)], [38, 36], CITY, [city(41, 0.08, clear=[(0, 0, 30)]), ["rooftop", dict(y=60)], ["cast2", dict(y=60, who=[("human", "guard", 0, 0, 3.14, 0.84, "#0c0c0f")])]], air=True, soil=ASPHALT, **{**NIGHT, "haze": 4}),
     ]),
     ("The ending", True, [
         shot("end", "Flash gives his life, and the Queen dies. Peter Parker becomes the new baron.", [["Flash gives his life, the Queen dies, and Peter becomes baron of what is now called Thompsonville.", "Peter Parker"]],
              STREET, AHEAD, [50, 48], CITY, [city(41, 0.05), ["street", {}], folk((0.2, 38, 3.1, 1.0, 110), cloth="#3a4048", over="#23262c", up=0.05)], soil=ASPHALT, **{**DUSK, "haze": 4}),
     ]))

film("the_regency", "The Regency", "Amazing Spider-Man: Renew Your Vows #1-5", "Amazing Spider-Man: Renew Your Vows #1-5 (2015)",
     ("The Regent", False, [
         shot("land", "This is the Regency. Its ruler hunts people with powers, and takes their abilities.", [["A Manhattan whose ruler hunts people with powers and takes their abilities."]],
              HIGH, LOOK, [44, 42], CITY, [city(51, 0.12)], air=True, step=3, soil=ASPHALT, **GREY),
         shot("family", "Peter Parker gives up being Spider-Man, and hides the powers of his daughter.", [["Peter kills Venom to save his family, gives up being Spider-Man and hides his daughter's powers."]],
              [(2.4, 1.5, 47), (1.9, 1.55, 46)], [(-0.2, 1.3, 36), (-0.2, 1.4, 36)], [36, 34], CITY, [city(51, 0.06), ["street", {}], folk((-0.8, 39, 3.1, 1.02, 110), (0.75, 39.2, 3.2, 0.98, 111), (0.0, 38.8, 3.1, 0.66, 101), hair="#5a2414", cloth="#4a4f55", over="#2a2d33", up=0.05)], soil=ASPHALT, **{**DUSK, "haze": 4}),
     ]),
     ("The ending", True, [
         shot("end", "The family joins the resistance. And Peter beats the Regent, without killing him.", [["The family joins the resistance, and Peter beats the Regent without killing him."]],
              [(3, 1.4, 60), (2, 2.4, 54)], [(0, 14, 0), (0, 22, 0)], [54, 54], CITY, [city(51, 0.06), ["street", {}], ["fires", dict(spots=[(-9, 20, 0, 3), (9, 4, 0, 4)], power=1500)], ["column", dict(spots=[(-8, 4, 2, 16)])]], soil=ASPHALT, **{**DUSK, "haze": 5}),
     ]))

film("king_james_england", "King James' England", "1602: Witch Hunter Angela #1-4", "1602: Witch Hunter Angela #1-4 (2015)",
     ("Magic and witch hunts", False, [
         shot("land", "This is the England of King James, early in the 17th century: a land of magic and witch hunts.", [["An early 17th-century England of magic and witch hunts."]],
              [(-44, 24, 120), (-34, 21, 104)], [(4, 9, -10), (4, 10, -10)], [42, 40], dict(level=8, hills=9, seed=5, flat=[(0, 0, 70, 70)]), [rows("village", 7, 10, 13, 40, lit="#ffb060"), ["castle", dict(x=10, z=-110, k=1.0, lit="#ffb060")], ["trees", dict(n=900, x=0, z=-20, r=260, least=66, view=0.42)]], air=True, step=3, soil=GREEN, cliff=ROCK, **{**DUSK, "haze": 3}),
         shot("angela", "Angela is a witch hunter.", [["Angela, a witch hunter"]],
              BACK, PAST, [36, 34], dict(level=8, hills=4, seed=5, flat=[(0, 0, 12, 40)]), [one(WOMAN, hair="#7a2a12", cloth="#2b2a2e", over="#4a4d52"), ["trees", dict(n=420, x=0, z=-20, r=90, least=9, clear=[(0, 0, 9)], dead=True)], ["fires", dict(spots=[(-3.4, -8, 1.2, 0.35), (4.2, -13, 1.2, 0.35)], power=600)]], soil=GREEN, **{**NIGHT, "haze": 14, "ash": 0.8, "whole": 0.2}),
     ]),
     ("The ending", True, [
         shot("king", "The king hunts the Witchbreed. Then he is exposed as one of them.", [["King James, a version of Wolverine, is exposed as one of the Witchbreed he hunts."]],
              ROOM, END, [42, 40], FLOOR, [["hall", dict(glow="#ffb060", light_="#8a7a62", dark="#33291f", fire=True)], folk((-4.2, -20, 2.8, 1.0, SCARF), (-5.0, -25, 2.8, 1.02, BEARD), (4.3, -21, -2.8, 1.0, CLOAK), (5.0, -26, -2.8, 1.0, LADY))], **INSIDE),
     ]))

film("weirdworld", "Weirdworld", "Weirdworld #1-5", "Weirdworld #1-5 (2015)",
     ("Swords and sorcery", False, [
         shot("land", "This is Weirdworld, a floating island of swords and sorcery. Morgan le Fay rules it.", [["A floating island of swords and sorcery, built from forgotten fantasy realms.", "Morgan le Fay"]],
              [(-190, 96, 250), (-160, 90, 220)], [(6, 74, 0), (6, 76, 0)], [44, 42], dict(level=64, hills=16, seed=8, island=(110, 34), flat=[(20, -10, 40, 40)]), [["castle", dict(x=20, z=-10, k=1.1, light="#6a5f6e", dark="#2a2430", tall=1.7, lit="#d79bff")], ["trees", dict(n=700, x=0, z=0, r=112, least=46)], ["crystals", dict(spots=[(-52, 46, 22, 9), (-66, 30, 15, 7)])], ["smoke", dict(spots=[(-120, 90, -44, 90), (0, 130, -50, 110), (130, 80, -46, 100), (60, 160, -60, 110)], colour=(0.75, 0.72, 0.80), rise=0.6, most=0.95)]], air=True, step=3, water=0, soil=GREEN, cliff=ROCK, **{**DUSK, "haze": 3}),
         shot("arkon", "Arkon searches for Polemachus, his lost home.", [["Arkon searches for his lost home, Polemachus, and is caught up in the Swamp Queen's rebellion against Morgan le Fay."]],
              BACK, PAST, [40, 38], dict(level=8, hills=8, seed=8, flat=[(0, 0, 8, 30)], mounts=(190, 200, 260)), [["cast", dict(who=[("fighter", "proud", 0, 0, 3.14, 0.92, "#b07a58")])], ["crystals", dict(spots=[(-9, -16, 6, 8), (10, -24, 9, 9), (-16, -40, 14, 9), (20, -56, 18, 9)], colour="#6d5a92", glow=0.22, rough=0.22)]], soil=GREEN, cliff=ROCK, **{**DUSK, "haze": 5}),
         shot("swamp", "He is caught up in a rebellion: the Swamp Queen against Morgan le Fay.", [["Arkon searches for his lost home, Polemachus, and is caught up in the Swamp Queen's rebellion against Morgan le Fay."]],
              [(-2.4, 1.5, 24), (-1.8, 1.6, 21)], [(2, 4, -20), (2, 5, -20)], [46, 44], dict(level=0.55, rough=1.2, hills=1.0, seed=8), [["trees", dict(n=130, x=0, z=-24, r=70, least=8, dead=True, clear=[(-2, 22, 7)])], ["trees", dict(n=160, x=0, z=-70, r=60, seed=3)], ["fires", dict(spots=[(-6, -10, 1.3, 0.35), (3, -16, 1.3, 0.35), (8, -8, 1.3, 0.35)], power=500, colour=(0.5, 1.0, 0.35))]], soil=GREEN, **{**NIGHT, "haze": 14, "ash": 0.8, "whole": 0.2}),
     ]))

film("kun_lun", "K'un Lun", "Master of Kung Fu #1-4", "Master of Kung Fu #1-4 (2015)",
     ("The tournament", False, [
         shot("land", "This is K'un Lun, a realm of martial arts, ruled by Emperor Zheng Zu.", [["A martial-arts realm.", "Emperor Zheng Zu"]],
              [(-50, 21, 126), (-38, 19, 106)], [(6, 34, -40), (6, 38, -40)], [46, 44], dict(level=12, hills=8, seed=12, flat=[(0, 0, 46, 60)], mounts=(330, 230, 260)), [rows("village", 5, 12, 13, 26, roof="#3a4a44", wall="#c9bda6", lit="#ffb060"), ["trees", dict(n=800, x=0, z=0, r=230, least=46, view=0.40)]], air=True, step=3, soil=GREEN, cliff=["#7c7f80", 0.95, 0.4], **{**DAY, "sun": 17, "haze": 1.5}),
         shot("arena", "Every 13 years, rival schools fight a tournament here, to decide who is emperor.", [["Every 13 years, rival schools fight a tournament to decide who is emperor."]],
              [(-12, 2.1, 8), (-9.4, 2.7, 7.2)], [(12, 5, -10), (13, 6, -10)], [56, 54], dict(level=6, rough=0.4), [["arena", dict(x=0, z=0)]], **{**DAY, "haze": 1.6}),
         shot("trains", "Shang-Chi, the son of the emperor, trains the Morlocks.", [["Shang-Chi, the emperor's son, trains the Morlocks."]],
              [(2.8, 1.5, 12), (2.0, 1.6, 10.6)], [(0, 1.5, 0), (0, 1.6, 0)], [40, 38], dict(level=12, hills=5, seed=12, flat=[(0, 0, 40, 50)], mounts=(330, 230, 260)), [folk((0.4, 4.4, 3.1, 1.02, LAD), cloth="#7a2a1e", hair="#0c0a09"), folk((-2.6, -1.6, 0.1, 1.0, HOOD), (-1.0, -2.2, 0, 1.03, MAN), (0.7, -2.0, 0.1, 0.96, WOMAN), (2.3, -1.6, -0.1, 1.05, BEARD), (3.8, -2.2, -0.2, 0.98, SCARF), seed=7), rows("village", 4, 13, 13, 4, roof="#3a4a44", wall="#c9bda6")], soil=EARTH, cliff=["#7c7f80", 0.95, 0.4], **{**DUSK, "haze": 4}),
     ]),
     ("The ending", True, [
         shot("emperor", "He defeats his father, and becomes emperor.", [["He goes on to defeat his father and become emperor."]],
              ROOM, END, [42, 40], FLOOR, [["hall", dict(glow="#ffb060", light_="#8a5a40", dark="#33160f", fire=True)], folk((0, -16, 3.14, 1.02, LAD), cloth="#7a2a1e", hair="#0c0a09")], **INSIDE),
     ]))

film("utopolis", "Utopolis", "Squadron Sinister #1-4, Secret Wars #2-3", "Squadron Sinister #1-4 and Secret Wars #2-3 (2015)",
     ("A state that takes the others", False, [
         shot("land", "Utopolis takes over its neighbours, and leaves puppet rulers. They pay it heavy tribute every month.", [["A powerful state that takes over its neighbours and leaves puppet rulers.", "Annexed domains pay heavy tribute every month."]],
              HIGH, LOOK, [44, 42], CITY, [city(61, 0.0, tint="#b8ccd6")], air=True, step=3, soil=["#6a6c66", 0.9, 0.4], **DAY),
         shot("raft", "At a dig site here, the Foundation finds something older than the world. It is a life raft.", [["The Foundation finds an object older than the world.", "It is a life raft, and the Cabal comes out of it, with Miles Morales hidden aboard.", "A dig site where gravity turns upside down"]],
              [(3.2, 1.6, 15), (2.4, 1.7, 13)], [(0, 1.6, -4), (0, 1.8, -4)], [44, 42], dict(level=9, rough=1.5, hills=3, seed=6, cones=[(0, -12, -6, 26, 0)]), [["blocks", dict(spots=[(-5, -6, 0.4, 1.7), (6, -9, 0.9, 2.0), (-8, -15, 0.2, 1.5), (3, -18, 0.7, 1.3)], light="#6d6963", dark="#3a3733")], folk((-2.4, 2, 3.0, 1.0, HOOD), (-0.8, 1.2, 3.1, 1.03, MAN), (1.2, 1.6, 3.2, 0.97, SCARF), cloth="#8a8578"), ["lampgreen", dict(x=0, z=-16, y=3, power=2600)]], soil=EARTH, **{**DUSK, "haze": 6}),
         shot("cabal", "The Cabal comes out of it. And Miles Morales is hidden aboard.", [["It is a life raft, and the Cabal comes out of it, with Miles Morales hidden aboard."]],
              [(1.6, 1.1, 12), (1.2, 1.2, 10.8)], [(0, 1.8, 0), (0, 1.9, 0)], [40, 38], dict(level=9, rough=1.5, hills=3, seed=6), [["cast", dict(who=[("hulk", "stand", 0, -2, 0.0, 1.0, "#5b4a63"), ("human", "stand", -2.8, -4, 0.2, 0.84, "#121216"), ("human", "guard", 2.7, -3.6, -0.2, 0.80, "#121216")])], ["lamp", dict(x=0, z=-10, y=14, power=9000, colour="#cfe6ff", size=2.0)]], soil=EARTH, **{**FOG, "haze": 26}),
     ]),
     ("The ending", True, [
         shot("end", "In its own series, the Squadron turns on itself. Only Nighthawk survives.", [["In the domain's own series the Squadron turns on itself and only Nighthawk survives."]],
              [(1.5, 62.1, 7.6), (1.0, 62.2, 6.8)], [(-0.4, 61.6, -6), (-0.4, 61.9, -6)], [38, 36], CITY, [city(61, 0.10, clear=[(0, 0, 30)]), ["rooftop", dict(y=60)], ["cast2", dict(y=60, who=[("human", "stand", 0, 0, 3.14, 0.82, "#10131c")])]], air=True, soil=ASPHALT, **{**NIGHT, "haze": 4}),
     ]))

film("new_mars", "New Mars", "Secret Wars (2015)", "No series of its own",
     ("Hardly shown", False, [
         shot("land", "Very little is shown of New Mars. It is linked to stories in which Martians invade Earth.", [["Very little is shown.", "It is linked to stories in which Martians invade Earth."]],
              [(-80, 26, 200), (-60, 22, 176)], [(20, 26, -100), (20, 28, -100)], [44, 42], dict(level=6, dunes=14, seed=13, mounts=(190, 420, 340)), [["stones", dict(n=500, r=240, size=(0.5, 5.0))]], air=True, step=3, soil=["#8a4a30", 1.0, 0.6], cliff=["#7a3a26", 1.0, 0.8], **{**DUSK, "haze": 4, "gel": [1.16, 0.90, 0.78]}),
         shot("voice", "A resistance group, the Voice Unheard, uses it to move supplies to the Warzone.", [["A resistance group called the Voice Unheard uses it to move supplies to the Warzone."]],
              [(3.2, 1.4, 20), (2.4, 1.5, 17)], [(0, 1.4, 0), (0, 1.6, 0)], [42, 40], dict(level=6, dunes=8, seed=13, mounts=(190, 320, 340)), [folk((-2.4, 6, 2.9, 1.0, HOOD), (-0.6, 3, 3.1, 1.0, CLOAK), (1.4, 5, 3.2, 1.0, SCARF), (0.4, -4, 3.1, 1.0, HOOD), (-3.4, -6, 3.0, 1.0, CLOAK), cloth="#4a3a30"), ["blocks", dict(spots=[(2.9, 1, 0.3, 0.8), (3.9, -1, 0.7, 0.8), (-4.4, 2, 0.1, 0.8)], light="#6a5844", dark="#3a2e22")]], soil=["#8a4a30", 1.0, 0.6], cliff=["#7a3a26", 1.0, 0.8], **{**DUSK, "haze": 12, "gel": [1.16, 0.90, 0.78]}),
     ]))

film("doomgard", "Doomgard", "Thors #1-4, Secret Wars #2", "Thors #1-4 and Secret Wars #2 (2015)",
     ("The home of the Thors", False, [
         shot("land", "This is Doomgard, the home of the Thors, west of Doomstadt.", [["The Thors' home and headquarters, west of Doomstadt."]],
              [(-196, 74, 330), (-160, 66, 286)], [(6, 96, 0), (6, 104, 0)], [50, 48], dict(level=30, hills=10, seed=14, flat=[(0, 0, 60, 50)], mounts=(420, 250, 300)), [["castle", dict(x=0, z=0, k=1.6, light="#a89468", dark="#5a4a2e", roof="#6a5a34", tall=2.1, lit="#ffdf9a", seed=7)], ["bolts", dict(spots=[(-100, -150, 0, 430), (170, -190, 0, 460)], wide=0.24)], ["trees", dict(n=800, x=0, z=30, r=300, least=86, view=0.34, seed=3)]], air=True, soil=GREEN, cliff=ROCK, **{**GREY, "haze": 2.3, "whole": 0.33}),
         shot("hammer", "To be a Thor, one must be able to lift a hammer.", [["A Thor must be able to lift a hammer."]],
              [(1.7, 1.15, 0.6), (1.15, 1.05, -0.5)], [(-0.25, 1.35, -5.0), (-0.12, 1.25, -5.0)], [40, 38], FLOOR, [["hall", dict(glow="#ffdf9a", light_="#a08a5e", dark="#4a3c24")], ["hammer", dict(z=-3.4)], ["lamp", dict(x=2.6, z=-1.2, y=9.4, power=330, colour="#ffd9a0", size=0.5)]], step=3, **INSIDE),
         shot("murders", "Someone is murdering people. The victims are always versions of Jane Foster and Donald Blake.", [["A series of murders with the same victims, versions of Jane Foster and Donald Blake, is traced to a Thor."]],
              [(1.9, 1.5, 34), (1.4, 1.6, 31)], [(0, 1.5, 10), (0, 1.8, 10)], [40, 38], TOWN, [rows("village", 6, 7, 10, 34, wall="#8a7f6a", lit="#ffb060"), folk((0, 18, 3.14, 1.0, HOOD), cloth="#1c1c20", over="#1c1c20"), ["bolts", dict(spots=[(-40, -90, 0, 120)])]], soil=EARTH, **{**NIGHT, "haze": 10}),
     ]),
     ("The ending", True, [
         shot("jane", "The trail leads to a Thor. Later, Jane Foster leads the Thors against Doom.", [["A series of murders with the same victims, versions of Jane Foster and Donald Blake, is traced to a Thor.", "Jane Foster later leads the Thors against Doom."]],
              [(-10, 3, 120), (-6, 5, 112)], [(10, 40, 0), (10, 46, 0)], [54, 52], dict(level=9, hills=3, seed=9, flat=[(0, 60, 150, 120)], mounts=(260, 620, 420)), [["castle", dict(x=20, z=10, k=1.35, light="#6f6a61", dark="#2c2926", tall=1.35, lit="#8dffb0")], ["bolts", dict(spots=[(-60, 20, 0, 130), (-20, -30, 0, 150), (70, -10, 0, 140), (110, 30, 0, 120)])], ["lampgreen", dict(x=20, z=-40, y=70)]], **{**GREY, "haze": 4, "whole": 0.24}),
     ]))

film("higher_avalon", "Higher Avalon", "Secret Wars #2-3", "Secret Wars #2-3 (2015)",
     ("The House of Braddock", False, [
         shot("land", "This is Higher Avalon, a peaceful kingdom held by the House of Braddock.", [["A peaceful kingdom below Manhattan, held by the House of Braddock."]],
              [(-90, 40, 210), (-70, 36, 184)], [(10, 28, 0), (10, 30, 0)], [42, 40], dict(level=9, hills=16, seed=15, flat=[(10, 0, 50, 60)], mounts=(150, 500, 420)), [["castle", dict(x=10, z=0, k=1.15, light="#b8ae98", dark="#6a6252", roof="#3f5a6e", tall=1.4)], ["trees", dict(n=500, x=0, z=40, r=280, least=90)]], air=True, step=3, soil=GREEN, cliff=ROCK, **DAY),
         shot("trial", "Brian Braddock loses a trial by combat against Mister Sinister.", [["Brian loses a trial by combat against Mister Sinister.", "Brian Braddock"]],
              ROOM, END, [42, 40], FLOOR, [["hall", dict(light_="#6a5b48", dark="#2a221b")], ["cast", dict(who=[("human", "guard", -1.5, -13, 2.6, 0.84, "#c49a80"), ("human", "stand", 1.7, -14.5, -0.7, 0.80, "#c8c4c0")])], ["robed", dict(spots=[(s * (5.0 + (i % 2)), -12 - 2.6 * i, -s * 1.4, 1.0) for i in range(7) for s in (-1, 1)])]], **INSIDE),
     ]),
     ("The ending", True, [
         shot("james", "James confesses, to protect Brian. He is sent over the Shield, and dies in the Deadlands.", [["James confesses to protect Brian, is sent over the Shield and dies in the Deadlands."]],
              [(1.6, 1.5, 143), (1.2, 1.6, 141)], [(-0.4, 1.5, 120), (-0.4, 1.6, 120)], [36, 34], SHIELD, [folk((0.1, 136, 3.14, 1.04, BEARD), cloth="#3a4a6a", over="#2a3242"), ["horde", dict(n=110, x=0, z=104, wide=30, deep=16, a=0.0)]], **{**FOG, "haze": 16}),
     ]))

film("arachnia", "Arachnia", "Spider-Verse #1-5", "Spider-Verse #1-5 (2015)",
     ("A city without Spider-Man", False, [
         shot("land", "This is Arachnia, a New York run by Mayor Osborn. Here Gwen Stacy died, and Spider-Man vanished.", [["A New York run by Mayor Osborn, where Gwen Stacy died and Spider-Man vanished."]],
              HIGH, LOOK, [44, 42], CITY, [city(71, 0.16)], air=True, step=3, soil=ASPHALT, **{**DUSK, "haze": 3}),
         shot("heroes", "Spider heroes find one another. They don't remember where they come from.", [["Spider heroes who do not remember where they come from find one another."]],
              [(2.4, 62.0, 9.4), (1.6, 62.2, 8.4)], [(-0.2, 61.4, -6), (-0.2, 61.8, -6)], [42, 40], CITY, [city(71, 0.22, clear=[(0, 0, 30)]), ["rooftop", dict(y=60)], ["cast2", dict(y=60, who=[("human", "stand", -2.6, -0.4, 3.0, 0.76, "#16161c"), ("human", "guard", -0.8, 0.4, 3.2, 0.72, "#16161c"), ("human", "talk", 0.9, -0.2, 3.1, 0.78, "#16161c"), ("human", "look", 2.6, 0.2, 3.2, 0.74, "#16161c")])]], air=True, soil=ASPHALT, **{**NIGHT, "haze": 4}),
     ]),
     ("The ending", True, [
         shot("end", "Osborn tries to use the Web of Life to replace Doom. The heroes stop him.", [["Osborn tries to use the Web of Life to replace Doom, and they stop him."]],
              [(3, 1.4, 60), (2, 2.4, 54)], [(0, 14, 0), (0, 22, 0)], [54, 54], CITY, [city(71, 0.06), ["street", {}], ["lampgreen", dict(x=0, z=-60, y=70)]], soil=ASPHALT, **{**NIGHT, "haze": 6}),
     ]))


KIDS = dict(cloth=["#b8322a", "#2f5fa8", "#e0b23a", "#3f8f5a", "#e8e4da", "#c8642c"], over=["#2c3a55", "#4a4338", "#33363b", "#6a5a44"])


def suburb(lit=None, trees=130):
    """A road with modern family houses on both sides."""
    return [["houses", dict(kind="home", spots=[(s * (13.5 + (i % 2)), 30 - i * 15, -s * 1.57, 1.0) for i in range(6) for s in (-1, 1) if (i + (s > 0)) % 2 == odd], wall=wall, beam="#e9e6de", roof=roof, seed=3 + odd, lit=lit)] for odd, wall, roof in ((0, "#cfd6d8", "#4a4a4d"), (1, "#d9c391", "#5a3f36"))] + [["street", dict(x0=-3.4, x1=3.4)], ["trees", dict(n=trees, x=0, z=0, r=120, least=27, clear=[(0, z, 13) for z in range(-130, 80, 10)])]]


film("marville", "Marville", "Giant-Size Little Marvel: AvX #1-4", "Giant-Size Little Marvel: AvX #1-4 (2015)",
     ("A town of children", False, [
         shot("land", "This is Marville, where the Avengers and the X-Men are small children.", [["A town where the Avengers and X-Men are small children."]],
              [(-2.6, 6.6, 39), (-1.6, 4.4, 31)], [(0, 2.6, 8), (0, 2.3, 9)], [44, 42], TOWN, [*suburb(), folk((-2, 22, 0.8, 0.62, 100), (-0.6, 21, -1.0, 0.58, 101), (2.0, 18, 2.4, 0.64, 102), (3.0, 19.4, -2.2, 0.60, 103), (0.6, 14, 0.2, 0.60, 105), (-1.8, 12, 0.6, 0.62, 104), up=0.05, **KIDS)], soil=GREEN, **DAY),
         shot("twins", "New twins come to town, Zoe and Zachary. Both groups try to win them for their side.", [["Zoe and Zachary, new twins in town", "The two groups compete to win the twins for their side."]],
              [(1.6, 1.15, 13), (1.2, 1.15, 12)], [(0, 0.9, 0), (0, 0.95, 0)], [38, 36], TOWN, [*suburb(), folk((-0.35, 7.4, 3.1, 0.62, 100), (0.35, 7.5, 3.15, 0.62, 101), cloth="#7a8f9c", over="#3a3f4a", seed=9, up=0.05), folk((-3.2, 0, 0.3, 0.62, 102), (-2.2, -0.8, 0.2, 0.6, 105), (-1.3, 0.2, 0.2, 0.64, 104), (1.5, 0.1, -0.2, 0.6, 103), (2.5, -0.7, -0.2, 0.63, 100), (3.4, 0.2, -0.3, 0.6, 101), up=0.05, **KIDS)], soil=GREEN, **DAY),
     ]))

film("eye_of_agamotto", "The Eye of Agamotto", "Secret Wars #3-4, #6", "Secret Wars #3, #4 and #6 (2015)",
     ("The hidden island", False, [
         shot("land", "The Eye of Agamotto is the hidden island of Stephen Strange. It lies across the World Sea.", [["The hidden island of Sheriff Strange, across the World Sea.", "Stephen Strange"]],
              [(-170, 26, 220), (-140, 24, 194)], [(6, 22, 0), (6, 24, 0)], [40, 38], dict(level=14, hills=12, seed=16, island=(74, 30), flat=[(6, 0, 16, 30)]), [["castle", dict(x=6, z=0, k=0.5, light="#8a8272", dark="#3f3a34", roof="#3a4a44", tall=1.5, lit="#9affc0")], ["trees", dict(n=420, x=0, z=0, r=80, least=24)]], air=True, step=3, soil=GREEN, cliff=ROCK, **{**DUSK, "haze": 3}),
         shot("raft", ["Here he hid a second life raft for years. It comes from Earth-616.", "At last he opens it. He tells the survivors that Battleworld is eight years old."], [["Strange hid the second raft for years.", "A second life raft, from Earth-616"], ["He opens it at last and tells the survivors that Battleworld is eight years old."]],
              [(2.4, 1.6, 17), (1.6, 1.7, 14)], [(0, 2.2, -4), (0, 2.6, -4)], [44, 42], dict(level=6, rough=0.8), [["cave", {}], folk((0.2, 7, 3.14, 1.04, CLOAK), cloth="#2a3a5a", over="#6a1e1a", seed=3), folk((-3.2, -3, 0.2, 1.0, 112), (-1.6, -4, 0.1, 1.03, 110), (0.2, -4.4, 0, 0.97, 111), (1.9, -3.8, -0.1, 1.0, 110), (3.4, -3, -0.2, 0.96, 113), cloth="#3a3d44", over="#26282d"), ["lamp", dict(x=0, z=-12, y=11, power=5200, colour="#cfe6ff", size=2.0)], ["lamp", dict(x=6.5, z=1, y=10.5, power=700, colour="#ffc890", size=0.8)], ["lamp", dict(x=-9, z=-9, y=9.5, power=700, colour="#ffb870", size=0.6)]], **{**INSIDE, "haze": 7, "whole": 0.25, "people": 0.25}),
     ]),
     ("The ending", True, [
         shot("end", ["Doom kills him soon after.", "Later, Black Panther and Namor find what he left behind: an Infinity Gauntlet."], [["Doom kills him soon after."], ["Black Panther and Namor later find what he left for them.", "An Infinity Gauntlet left for whoever comes after him"]],
              [(1.0, 1.5, 6), (0.7, 1.45, 4.6)], [(0, 1.1, 0), (0, 1.15, 0)], [36, 32], dict(level=6, rough=0.6), [["cave", {}], ["blocks", dict(spots=[(0, 0, 0.2, 0.9)], light="#6d6963", dark="#3a3733")], ["gem", dict(x=-0.22, z=0.2, y=1.05, colour="#4060ff", size=0.05)], ["gem", dict(x=-0.08, z=0.2, y=1.07, colour="#ff3a30", size=0.05)], ["gem", dict(x=0.06, z=0.2, y=1.07, colour="#ffc030", size=0.05)], ["gem", dict(x=0.20, z=0.2, y=1.05, colour="#40e070", size=0.05)], ["lamp", dict(x=2.2, z=2.6, y=9.4, power=170, colour="#cfe0ff", size=0.6)], ["lamp", dict(x=-7, z=-12, y=10.5, power=900, colour="#ffb870", size=0.8)]], **{**INSIDE, "haze": 5, "whole": 0.22}),
     ]))

film("the_city", "The City", "Korvac Saga #1-4, Captain Britain and the Mighty Defenders #1-2", "Korvac Saga #1-4 and Captain Britain and the Mighty Defenders #1-2 (2015)",
     ("Four city-states", False, [
         shot("land", "The City is a group of four city-states: Holy Wood, Forest Hills, Yinsen City and Mondo City.", [["A group of four city-states.", "Holy Wood", "Forest Hills", "Yinsen City", "Mondo City"]],
              [(-60, 120, 380), (-40, 108, 340)], [(0, 40, 0), (0, 42, 0)], [44, 42], dict(level=6, rough=0.3, hills=10, seed=17, flat=[(0, 0, 160, 120)]), [["towers", dict(seed=81, high=(24, 150), core=90, reach=150, centre=(-90, 0), night=0.04, clear=[(110, 0, 100)])], ["towers", dict(seed=82, high=(24, 120), core=90, reach=190, centre=(120, -10), night=0.04, clear=[(-90, 0, 180)], tint="#b8a890")], ["trees", dict(n=1500, x=0, z=0, r=420, least=205)]], air=True, step=3, soil=GREEN, **DAY),
         shot("madness", "In Forest Hills, a madness spreads. People begin to sense the truth about the world.", [["A madness spreads in Korvac's Forest Hills as people sense the truth about the world."]],
              [(2.4, 1.6, 30), (1.8, 1.7, 27)], [(0, 1.8, 6), (0, 2.2, 6)], [44, 42], TOWN, [*suburb("#ffb060"), folk((-3, 14, 1.2, 1.0, 116), (-1.2, 10, 0.1, 1.0, 117), (1.4, 13, -1.4, 1.0, 116), (2.9, 9, 0.4, 1.0, 119), (0.2, 6, 2.6, 1.0, 118), (-2.4, 4, -0.6, 1.0, 117), up=0.05, cloth=["#8a4a3a", "#4a5f7a", "#b8b0a0", "#5a6a4a"], over=["#2c3340", "#4a4338", "#33363b"])], soil=GREEN, **{**DUSK, "haze": 7}),
     ]),
     ("The ending", True, [
         shot("end", ["Doom has Forest Hills and Holy Wood destroyed.", "Mondo City invades peaceful Yinsen City. It ends in an uneasy alliance."], [["Doom has it and Holy Wood destroyed."], ["Militarised Mondo City invades peaceful Yinsen City, and the two end in an uneasy alliance."]],
              HIGH, LOOK, [44, 42], CITY, [city(83, 0.03), ["fires", dict(spots=[(-40, 60, 20, 8), (50, 20, 40, 11), (0, -40, 60, 12)], power=2400)], ["column", dict(spots=[(-40, 40, 0, 40), (60, -20, 0, 52)])], ["lampgreen", dict(x=0, z=-100, y=130, power=160000)]], air=True, soil=ASPHALT, **{**DUSK, "haze": 5}),
     ]))

CHASM = dict(level=20, rough=1.4, hills=6, seed=18, cones=[(x + 14 * (i % 2), 0, -78, 62, 0) for i, x in enumerate(range(-600, 640, 38))])
SIDES = ["towers", dict(seed=91, high=(16, 110), core=230, reach=520, night=0.06, clear=[(x, 0, 88) for x in range(-600, 640, 50)] + [(0, 100, 60)])]  # a town on both sides of the chasm
film("the_warzone", "The Warzone", "Civil War #1-5", "Civil War #1-5 (2015)",
     ("A country split in two", False, [
         shot("land", "This is the Warzone, a United States still split by civil war. A chasm lies between the two sides.", [["A United States still split by the superhero civil war, with a chasm between the two sides."]],
              [(-230, 118, 60), (-200, 108, 50)], [(40, -4, -6), (50, -4, -6)], [48, 46], CHASM, [SIDES, ["stones", dict(n=300, r=240, size=(0.6, 4.0))]], air=True, step=3, water=0, soil=EARTH, cliff=["#6a5442", 0.95, 0.8], **{**DUSK, "haze": 2}),
         shot("leaders", "The Iron is in the east, and the Blue in the west. Their leaders are President Stark and General America.", [["The Iron, in the east", "The Blue, in the west", "President Stark and General America"]],
              ROOM, END, [42, 40], FLOOR, [["hall", dict(glow="#cfe0ff", light_="#7a7f88", dark="#2e3238", throne=False)], ["cast", dict(who=[("human", "stand", -2.6, -14, 1.5, 0.80, "#c49a80"), ("human", "guard", 2.6, -14, -1.5, 0.84, "#c49a80")])]], **INSIDE),
     ]),
     ("The ending", True, [
         shot("end", ["It turns out that Skrulls have fed the war.", "Tony and Steve die together, and the country makes peace."], [["Skrulls are found to have fed the war."], ["Tony and Steve die together, and the country makes peace."]],
              [(-9, 21, 104), (-6, 19, 95)], [(6, 4, 0), (8, 6, 0)], [36, 34], CHASM, [SIDES, ["stones", dict(n=300, r=240, size=(0.4, 2.0), clear=[(0, 66, 26)])], ["robed", dict(n=34, x=2, z=66, r=17, face=[0, -60], kinds=[110, 111, 112, 113])], ["robed", dict(n=70, x=4, z=-70, r=34, face=[0, 60], seed=8, kinds=[110, 111, 112, 113])]], air=True, step=3, water=0, soil=EARTH, cliff=["#6a5442", 0.95, 0.8], **{**DAY, "sun": 14, "haze": 1.8}),
     ]))

film("new_quack_city", "New Quack City", "Howard the Human #1", "Howard the Human #1 (2015)",
     ("The only human", False, [
         shot("land", "This is New Quack City, a city of talking animals.", [["A city of talking animals."]],
              HIGH, LOOK, [44, 42], CITY, [city(91, 0.22, tint="#8a8070")], air=True, step=3, soil=ASPHALT, **{**NIGHT, "haze": 4}),
         shot("howard", "Howard, a private detective, is its only human. The story follows him for one day of cases.", [["Howard, a private detective, is its only human.", "Howard works a day of cases among animal versions of Marvel characters."]],
              [(1.9, 1.6, 45), (1.4, 1.65, 43.6)], [(-0.2, 2.0, 20), (-0.2, 2.4, 20)], [40, 38], CITY, [city(91, 0.06, tint="#8a8070"), ["street", dict(wet=0.9)], folk((0, 37, 3.14, 1.0, 114), cloth="#7a6a4c", over="#2c2a28", hair="#2a1c12", up=0.05)], soil=ASPHALT, **{**NIGHT, "haze": 8}),
     ]))

film("the_far_east", "The Far East", "Where Monsters Dwell #1-5", "Where Monsters Dwell #1-5 (2015)",
     ("Aircraft and dinosaurs", False, [
         shot("land", "The Far East is a land of adventure, with aircraft, dinosaurs and lost tribes.", [["An old-style adventure region of aircraft, dinosaurs and lost tribes."]],
              [(-9, 1.4, 27), (-7.6, 1.6, 24)], [(1, 4.6, 4), (1.5, 5.0, 2)], [48, 46], dict(level=7, hills=6, seed=19, mounts=(170, 300, 260)), [["beast", dict(spots=[("dinosaur", "arrival_arena", 1, 3, 4, -0.9, 1.0, 0.5)])], ["trees", dict(n=420, x=0, z=-20, r=110, least=15, clear=[(3, 4, 9), (-4, 18, 8)], k=(0.8, 1.5))], ["grass", dict(n=5000)]], soil=GREEN, cliff=ROCK, **{**DAY, "haze": 5}),
         shot("island", "The pilot Karl Kaufmann crashes on an island where women rule.", [["Kaufmann, a pilot running from his responsibilities, crashes on an island where women rule.", "Karl Kaufmann, the Phantom Eagle"]],
              [(-170, 40, 220), (-140, 36, 190)], [(6, 26, 0), (6, 30, 0)], [40, 38], dict(level=14, hills=16, seed=20, island=(84, 30)), [["trees", dict(n=700, x=0, z=0, r=92)], ["column", dict(spots=[(-20, 30, 2, 17)])]], air=True, step=3, soil=GREEN, cliff=ROCK, **{**DAY, "haze": 3}),
     ]),
     ("The ending", True, [
         shot("end", "He has been running from his responsibilities. In the end, he is forced to face the women.", [["Kaufmann, a pilot running from his responsibilities, crashes on an island where women rule.", "He ends up forced to face them."]],
              [(1.9, 1.6, 15), (1.4, 1.65, 13.8)], [(-0.2, 1.5, 0), (-0.2, 1.6, 0)], [40, 38], dict(level=7, hills=5, seed=20, flat=[(0, 0, 14, 40)]), [folk((0.1, 8, 3.14, 1.02, 110), cloth="#5a4630", over="#3a3428", seed=4), folk((-3.0, -2, 0.2, 1.0, WOMAN), (-1.5, -2.8, 0.1, 1.02, LADY), (0.2, -3, 0, 1.0, WOMAN), (1.8, -2.6, -0.1, 0.98, LADY), (3.2, -2, -0.2, 1.0, WOMAN), cloth="#7a5a38"), ["trees", dict(n=420, x=0, z=-20, r=90, least=12, clear=[(0, 4, 13)])]], soil=GREEN, **{**DUSK, "haze": 7}),
     ]))

film("hydra_empire", "The Hydra Empire", "Hail Hydra #1-4", "Hail Hydra #1-4 (2015)",
     ("Hydra won", False, [
         shot("land", "This is the Hydra Empire, a New York where Hydra took power long ago.", [["A New York in a world where Hydra took power long ago."]],
              HIGH, LOOK, [44, 42], CITY, [city(101, 0.10, tint="#5a6a5e", warm=("#ffd9a0", "#d0ffb0", "#a0ffb8"))], air=True, step=3, soil=ASPHALT, **{**GREY, "haze": 6}),
         shot("ian", "Ian and Ellie Rogers fight Arnim Zola, and Hydra's own Avengers.", [["Ian and Ellie Rogers fight Arnim Zola and Hydra's own Avengers."]],
              [(2.4, 1.5, 47), (1.9, 1.55, 45.6)], [(-0.2, 1.6, 30), (-0.2, 1.8, 30)], [38, 36], CITY, [city(101, 0.06, tint="#5a6a5e"), ["street", dict(wet=0.8)], folk((-0.8, 39, 3.1, 1.02, 110), (0.7, 39.3, 3.2, 0.97, 111), cloth="#2e3a4a", over="#1e222a", seed=6, up=0.05), ["cast", dict(who=[("human", "stand", -3.0, 18, 0.1, 0.84, "#101812"), ("human", "guard", 0.2, 16, 0, 0.88, "#101812"), ("human", "stand", 3.2, 18, -0.1, 0.82, "#101812")])]], soil=ASPHALT, **{**NIGHT, "haze": 14}),
     ]))

film("2099", "2099", "Secret Wars 2099 #1-5", "Secret Wars 2099 #1-5 (2015)",
     ("Corporations rule", False, [
         shot("land", "This is 2099, a future run by corporations. One of them, Alchemax, sponsors its own Avengers.", [["A future run by corporations.", "The Alchemax company sponsors its own Avengers, and heroes outside it are illegal."]],
              HIGH, LOOK, [44, 42], CITY, [["towers", dict(seed=111, high=(70, 330), core=260, reach=600, night=0.36, tint="#7a90b0", warm=("#ff7ad0", "#8fd0ff", "#c0a0ff"))]], air=True, step=3, soil=ASPHALT, **{**NIGHT, "haze": 5}),
         shot("illegal", "Heroes outside Alchemax are illegal. Its Avengers clash with the independent Defenders.", [["The Alchemax company sponsors its own Avengers, and heroes outside it are illegal.", "The Alchemax Avengers clash with the independent Defenders."]],
              STREET, AHEAD, [48, 46], CITY, [["towers", dict(seed=111, high=(70, 330), core=260, reach=560, night=0.14, tint="#7a90b0", warm=("#ff7ad0", "#8fd0ff", "#c0a0ff"))], ["street", dict(wet=1.0)], ["cast", dict(who=[("human", "guard", -2.0, 38, 3.0, 0.80, "#14141a"), ("human", "stand", 0.2, 39, 3.14, 0.76, "#14141a"), ("human", "stand", -2.4, 24, 0.1, 0.80, "#2a3a5a"), ("human", "guard", 0.4, 22, 0, 0.84, "#2a3a5a"), ("human", "stand", 3.0, 24, -0.1, 0.78, "#2a3a5a")])]], soil=ASPHALT, **{**NIGHT, "haze": 10}),
     ]))

AIRBASE = dict(level=6, rough=0.15, mounts=(90, 900, 420))
film("hala_field", "Hala Field", "Captain Marvel and the Carol Corps #1-4", "Captain Marvel and the Carol Corps #1-4 (2015)",
     ("Banshee Squadron", False, [
         shot("land", "Hala Field is an air base, the home of Banshee Squadron. Its pilots are women.", [["An air base, home to the women pilots of Banshee Squadron."]],
              [(2.6, 1.25, 15.6), (2.0, 1.25, 13.8)], [(-1.6, 3.0, -10), (-2.0, 3.3, -10)], [48, 46], AIRBASE, [["street", dict(x0=-13, x1=13, z0=-420, wet=0.12)], ["airfield", dict(hangars=[(-33, 2, 1.2, 1.0), (-36, -34, 1.2, 1.0), (-38, -70, 1.2, 1.0)], tower=(33, -52), lamps=(13.6, -260, 40, 15), sock=(21, -8))], folk((-2.3, 8.6, 2.9, 1.0, 111), (-0.8, 7.9, 3.0, 1.02, 113), (0.7, 7.6, 3.1, 0.98, 111), (2.3, 8.0, 3.2, 1.0, 113), cloth="#4a4030", over="#33404e", up=0.05)], soil=GREEN, **{**DUSK, "haze": 1.6}),
         shot("stars", "Carol Danvers is loyal to Doom. Then she sees signs of stars, and begins to doubt what she was taught.", [["Carol is loyal to Doom until signs of stars make her question what she was taught.", "Carol Danvers"]],
              [(1.9, 1.5, 6.4), (1.4, 1.45, 5.6)], [(-0.3, 2.9, -4), (-0.3, 3.7, -4)], [46, 44], AIRBASE, [one(111, hair="#b8925a", cloth="#4a4034", over="#33404e", up=0.05), ["street", dict(x0=-13, x1=13, z0=-420, wet=0.3)], ["airfield", dict(hangars=[(-31, -26, 1.2, 1.0), (-34, -64, 1.2, 1.0)], tower=(19, -46), lamps=(13.6, -300, 30, 15))]], soil=GREEN, **{**NIGHT, "haze": 1.2}),
     ]),
     ("The ending", True, [
         shot("up", "She and her squadron break their orders, to find out what lies above.", [["She and her squadron break orders to find out what lies above."]],
              [(0.9, 1.3, 15.5), (0.6, 1.2, 14.2)], [(-0.4, 3.4, -10), (-0.4, 13.0, -10)], [50, 52], AIRBASE, [["street", dict(x0=-13, x1=13, z0=-420, wet=0.12)], ["airfield", dict(hangars=[(-33, -14, 1.2, 1.0), (-36, -50, 1.2, 1.0)], tower=(30, -48), lamps=(13.6, -260, 40, 15))], folk((-3.0, 7.6, 3.0, 1.0, 113), (-1.5, 6.8, 3.1, 0.98, 111), (0.2, 6.2, 3.14, 1.02, 111), (1.7, 6.9, 3.2, 1.0, 113), cloth="#4a4030", over="#33404e", up=0.05)], soil=GREEN, **{**DAY, "sun": 16, "haze": 1.4}),
     ]))

film("monarchy_of_m", "The Monarchy of M", "House of M #1-4", "House of M #1-4 (2015)",
     ("King Magnus", False, [
         shot("land", "This is the Monarchy of M. Mutants rule here, and humans are oppressed.", [["A kingdom where mutants rule and humans are oppressed."]],
              [(-120, 60, 230), (-96, 54, 200)], [(8, 42, 0), (8, 44, 0)], [42, 40], dict(level=10, hills=8, seed=21, flat=[(0, 0, 90, 70)], sea=[(180, 190, 40)]), [["castle", dict(x=0, z=0, k=1.5, light="#8a8494", dark="#3a3444", roof="#4a2a44", tall=1.6, lit="#ffd0a0")], ["towers", dict(seed=121, step=36, reach=230, high=(16, 60), core=140, night=0.10, clear=[(0, 0, 90)])]], air=True, step=3, soil=GREEN, cliff=ROCK, **{**DUSK, "haze": 3}),
         shot("bored", "King Magnus is bored. Quicksilver and Namor overthrow him.", [["Quicksilver and Namor overthrow a bored King Magnus."]],
              ROOM, END, [42, 40], FLOOR, [["hall", dict(glow="#ff7a6a", light_="#6a5a6e", dark="#241a26")], ["cast", dict(who=[("human", "guard", -1.3, -15, 3.0, 0.80, "#c49a80"), ("human", "stand", 1.3, -14.4, 3.2, 0.84, "#c49a80")])]], **INSIDE),
     ]),
     ("The ending", True, [
         shot("end", "He takes back his castle, with help from the human resistance. He spares his son, and kills Namor.", [["He takes back his castle with help from the human resistance, spares his son and kills Namor."]],
              [(-6, 2.4, 104), (-4, 3.4, 98)], [(6, 20, 0), (6, 26, 0)], [50, 48], dict(level=10, hills=3, seed=21, flat=[(0, 0, 130, 70)]), [["castle", dict(x=0, z=0, k=1.5, light="#8a8494", dark="#3a3444", roof="#4a2a44", tall=1.6, lit="#ffd0a0")], ["horde", dict(body="human", n=90, x=0, z=74, wide=26, deep=12, a=3.14, k=(0.72, 0.8), tints=("#c49a80", "#8a5a44", "#b58c74"))], ["fires", dict(spots=[(-26, 46, 0, 3), (30, 42, 0, 4)], power=1500)]], soil=EARTH, **{**DUSK, "haze": 5}),
     ]))

film("sentinel_territories", "Sentinel Territories", "Years of Future Past #1-5", "Years of Future Past #1-5 (2015)",
     ("The hunt", False, [
         shot("land", "In the Sentinel Territories, Sentinels hunt mutants. The survivors are kept in camps.", [["A future United States where Sentinels hunt mutants and survivors are kept in camps."]],
              [(-7, 1.6, 66), (-5.6, 1.7, 62)], [(4, 9, 0), (4, 10, 0)], [50, 48], dict(like="dystopia"), [["ruin", {}], ["cast", dict(who=[("steel", "stand", 6, 20, -0.4, 8.0, "metal"), ("steel", "guard", -34, -34, 0.3, 8.0, "metal")])], folk((-3.4, 50, 2.9, 1.0, 110), (-2.0, 49, 3.1, 1.0, 113), (-0.8, 50.4, 3.2, 0.66, 100))], water=0, **{**FOG, "haze": 11}),
         shot("trick", "The last mutants are tricked into fighting on camera, so President Kelly can justify new Sentinels.", [["The last mutants are tricked into fighting on camera, so that Kelly can justify new Sentinels.", "President Robert Kelly"]],
              [(2.2, 1.5, 98), (1.6, 1.6, 95.4)], [(-0.4, 1.8, 80), (-0.4, 2.2, 80)], [42, 40], dict(like="dystopia"), [["ruin", {}], ["cast", dict(who=[("human", "guard", -1.8, 88, 3.0, 0.78, "#c49a80"), ("human", "stand", 1.7, 87, 3.2, 0.76, "#8a5a44")])], folk((0, 89, 3.1, 0.98, 111), hair="#2a1a10"), ["lamp", dict(x=8, z=70, y=9, power=6000, colour="#ffffff", size=1.5)]], water=0, **{**FOG, "haze": 12}),
     ]),
     ("The ending", True, [
         shot("end", "They make a last stand.", [["They make a last stand."]],
              [(1.6, 1.1, 98), (1.2, 1.2, 96.8)], [(-0.4, 3.0, 70), (-0.4, 3.6, 70)], [46, 44], dict(like="dystopia"), [["ruin", {}], folk((-1.6, 89, 3.0, 1.0, 112), (0, 90, 3.1, 0.98, 111), (1.6, 88.6, 3.2, 1.04, 110)), ["cast", dict(who=[("steel", "stand", -7, 62, 0.1, 7.5, "metal"), ("steel", "stand", 6, 56, -0.1, 7.5, "metal"), ("steel", "guard", 0, 38, 0, 7.5, "metal")])]], water=0, **{**FOG, "haze": 17}),
     ]))

film("the_wastelands", "The Wastelands", "Old Man Logan #1-5", "Old Man Logan #1-5 (2015)",
     ("Old Man Logan", False, [
         shot("land", "The Wastelands are a desert America. Villains and gangs divided it after its heroes were killed.", [["A desert America carved up by villains and gangs after its heroes were killed."]],
              [(-40, 25, 112), (-35, 24, 104)], [(8, 8, -40), (8, 9, -40)], [42, 40], dict(level=8, dunes=10, seed=22, mounts=(240, 420, 300)), [["houses", dict(kind="west", wall="#6a5a48", spots=[(-6, 20, 0.4, 1.0), (10, 6, -0.3, 1.0), (22, 26, -0.8, 1.0)])], ["trees", dict(n=40, x=0, z=0, r=110, least=20, dead=True)], ["stones", dict(n=300, r=160, size=(0.5, 4.0))]], air=True, step=2, soil=DRY, cliff=["#8a5236", 0.9, 0.8], **{**DUSK, "haze": 3.4}),
         shot("logan", "Logan has never heard of Doom, or of Battleworld. He goes looking for answers.", [["Logan has never heard of Doom or Battleworld.", "Looking for answers, he crosses into other domains, fights Thors and is sent over the Shield among the zombies."]],
              BACK, PAST, [38, 36], dict(level=8, dunes=7, seed=22, mounts=(240, 260, 300)), [folk((0, 0, 3.12, 0.95, BEARD), hair="#9a948a", cloth="#4a3a2a", over="#33281e"), ["trees", dict(n=20, x=0, z=-30, r=60, least=14, dead=True)]], soil=DRY, cliff=["#8a5236", 0.9, 0.8], **{**DUSK, "haze": 5}),
         shot("shield", "He crosses into other domains, fights Thors, and is sent over the Shield, among the zombies.", [["Looking for answers, he crosses into other domains, fights Thors and is sent over the Shield among the zombies."]],
              [(3.0, 1.5, 143), (2.4, 1.6, 140.4)], [(-0.4, 1.7, 118), (-0.4, 1.9, 118)], [38, 36], SHIELD, [folk((0.1, 133, 3.12, 0.95, BEARD), hair="#9a948a", cloth="#4a3a2a", over="#33281e"), ["horde", dict(n=140, x=0, z=104, wide=32, deep=18, a=0.0)]], **{**FOG, "haze": 15}),
     ]))

film("mutopia", "Mutopia", "E Is for Extinction #1-4", "E Is for Extinction #1-4 (2015)",
     ("Magneto's school", False, [
         shot("land", "In Mutopia, humans and mutants live together. Magneto runs a school for mutants here.", [["A place where humans and mutants live together and Magneto runs a mutant school."]],
              [(-70, 34, 170), (-54, 30, 148)], [(6, 14, 0), (6, 15, 0)], [42, 40], dict(level=8, hills=8, seed=23, flat=[(0, 0, 50, 50)]), [["castle", dict(x=6, z=0, k=0.8, light="#b0a48c", dark="#5a5244", roof="#4a4d52", tall=1.0, lit="#ffd9a0")], ["trees", dict(n=700, x=0, z=0, r=240, least=52)], ["towers", dict(seed=131, reach=520, high=(30, 150), core=200, centre=(60, -420), night=0.05, clear=[(0, 0, 330)])]], air=True, step=3, soil=GREEN, **DAY),
         shot("egg", "The older X-Men are past their prime. Old and new X-Men clash over a Phoenix Egg.", [["The older X-Men are past their prime.", "The old and the new X-Men clash over the Phoenix Egg, and Nova turns out to be hidden inside it with Jean Grey."]],
              ROOM, END, [40, 36], FLOOR, [["hall", dict(glow="#ff9a30", light_="#7a6a58", dark="#2c221a", throne=False, steps=False)], ["fires", dict(spots=[(0, -30, 0.6, 1.5)], power=2600)], folk((-2.0, -12, 2.9, 1.03, 110), (-3.4, -14, 2.8, 1.0, 112), (2.0, -12.4, -2.9, 0.97, 110), (3.4, -14, -2.8, 0.96, 111))], **INSIDE),
     ]),
     ("The ending", True, [
         shot("nova", "Cassandra Nova is hidden inside it, with Jean Grey.", [["The old and the new X-Men clash over the Phoenix Egg, and Nova turns out to be hidden inside it with Jean Grey.", "Cassandra Nova"]],
              [(0.8, 1.6, -16), (0.5, 1.7, -19)], [(0, 2.0, -30), (0, 2.1, -30)], [40, 34], FLOOR, [["hall", dict(glow="#ff9a30", light_="#7a6a58", dark="#2c221a", throne=False, steps=False)], ["fires", dict(spots=[(0, -33, 0.9, 2.4)], power=2600)], folk((-0.55, -27.0, 0.15, 1.0, WOMAN), (0.65, -27.6, -0.15, 1.0, 8), cloth="#1a1210")], **INSIDE),
     ]))

film("westchester", "Westchester", "X-Men '92 #1-4", "X-Men '92 #1-4 (2015)",
     ("The X-Men of the 1990s", False, [
         shot("land", "Westchester has the X-Men of the 1990s, after the Sentinels, and after the death of Magneto.", [["The X-Men in the style of their 1990s cartoon, after the Sentinels and after Magneto's death.", "The X-Men of the 1990s"]],
              [(-40, 19, 104), (-30, 17, 88)], [(4, 11, 0), (4, 12, 0)], [42, 40], dict(level=8, hills=5, seed=24, flat=[(0, 0, 50, 50)]), [["houses", dict(kind="home", wall="#b39a82", beam="#e9e6de", roof="#3a3c42", lit="#ffd9a0", seed=6, spots=[(-13, 1, 0, 1.8), (4, -4, 0, 2.3), (21, 1, 0, 1.8)])], ["trees", dict(n=900, x=0, z=0, r=240, least=34, view=0.40)]], air=True, step=3, soil=GREEN, **DAY),
         shot("nova", "Cassandra Nova tries to reshape their minds. She is connected to the Shadow King.", [["Cassandra Nova tries to reshape the X-Men's minds.", "She is connected to the Shadow King."]],
              [(1.6, 1.6, 9), (1.1, 1.65, 7.6)], [(0, 1.7, -8), (0, 1.8, -8)], [40, 38], FLOOR, [["hall", dict(glow="#9a7aff", light_="#4a4460", dark="#17141f", throne=False)], folk((0, -9, 0.0, 1.0, 8), cloth="#141218")], **INSIDE),
     ]))

film("killville", "Killville", "MODOK Assassin #1-5", "MODOK Assassin #1-5 (2015)",
     ("A city of killers", False, [
         shot("land", "Killville is a city of assassins and thieves, where life is cheap.", [["A city of assassins and thieves, where life is cheap."]],
              STREET, AHEAD, [50, 48], CITY, [city(141, 0.06, tint="#6a5a58", warm=("#ff5a40", "#ffd9a0", "#ff8060")), ["street", dict(wet=1.0)], folk((-5.2, 30, 1.4, 1.0, HOOD), (5.4, 24, -1.5, 1.0, CLOAK), (-4.8, 14, 1.2, 1.0, HOOD), cloth="#17161a", over="#17161a")], soil=ASPHALT, **{**NIGHT, "haze": 9}),
         shot("love", "Its top killer is MODOK. He falls in love with Angela, who is a Thor.", [["MODOK, the city's top killer, falls in love with Angela.", "Angela, a Thor"]],
              [(3, 1.4, 60), (2, 2.4, 54)], [(0, 26, 0), (0, 34, 0)], [54, 54], CITY, [city(141, 0.06, tint="#6a5a58"), ["street", dict(wet=1.0)], ["bolts", dict(spots=[(0, -30, 60, 120)])]], soil=ASPHALT, **{**NIGHT, "haze": 6}),
     ]),
     ("The ending", True, [
         shot("end", ["Karl Mordo has been using him, in a plot to take Doctor Strange's place.", "MODOK reports him, and becomes baron."], [["He learns that Mordo has been using him in a plot to take Doctor Strange's place, reports him and becomes baron.", "Karl Mordo"], ["He learns that Mordo has been using him in a plot to take Doctor Strange's place, reports him and becomes baron."]],
              ROOM, END, [42, 40], FLOOR, [["hall", dict(glow="#ff5a40", light_="#5a4a48", dark="#1f1716")], folk((-0.2, -20, 3.14, 1.0, CLOAK), cloth="#1f3a2a", over="#17261c")], **INSIDE),
     ]))

film("arcadia", "Arcadia", "A-Force #1-5", "A-Force #1-5 (2015)",
     ("The island of A-Force", False, [
         shot("land", "Arcadia is an island nation, protected by A-Force, a team of women heroes. She-Hulk rules it.", [["An island nation protected by A-Force, a team of women heroes.", "Jennifer Walters, She-Hulk"]],
              [(-230, 50, 260), (-196, 46, 228)], [(6, 26, 0), (6, 28, 0)], [40, 38], dict(level=12, hills=12, seed=25, island=(150, 34), flat=[(0, 0, 70, 40)]), [["towers", dict(seed=151, step=30, reach=76, high=(16, 70), core=50, tint="#b8d4dc")], ["trees", dict(n=700, x=0, z=0, r=160, least=84)]], air=True, step=3, soil=GREEN, cliff=ROCK, **DAY),
         shot("megalodon", "America Chavez fights a megalodon here. Later she is seen among the defenders of the Shield.", [["America Chavez fights a megalodon, and later appears among the Shield's defenders."]],
              [(-3, 2.9, 60), (-2, 2.5, 56)], [(3, 1.6, 0), (3, 1.9, 0)], [42, 38], dict(level=-12, rough=0.1), [["shark", dict(x=17, z=22, tox=-7, toz=36, high=2.6)]], air=True, soil=GREEN, **{**GREY, "haze": 6}),
     ]),
     ("The ending", True, [
         shot("end", ["Loki is one of the team. She betrays them, to try to rule Arcadia.", "Singularity seems to give her life to save the island. But she survives."], [["Loki, one of the team, betrays them in a bid to rule Arcadia."], ["Singularity seems to give her life to save the island, but survives."]],
              [(-190, 40, 210), (-160, 44, 184)], [(6, 40, 0), (6, 54, 0)], [44, 42], dict(level=12, hills=12, seed=25, island=(150, 34), flat=[(0, 0, 70, 40)]), [["towers", dict(seed=151, step=30, reach=76, high=(16, 70), core=50, tint="#b8d4dc", night=0.3)], ["trees", dict(n=700, x=0, z=0, r=160, least=84)], ["lamp", dict(x=0, z=0, y=120, power=900000, colour="#9ab0ff", size=16)]], air=True, step=3, soil=GREEN, cliff=ROCK, **{**NIGHT, "haze": 4, "whole": 0.24}),
     ]))

film("bar_sinister", "Bar Sinister", "Secret Wars #2, #7, Secret Wars Journal #2", "Secret Wars #2 and #7, and Secret Wars Journal #2 (2015)",
     ("A kingdom of clones", False, [
         shot("land", "This is Bar Sinister, the kingdom of Mister Sinister. It is filled with clones of himself.", [["The kingdom of Mister Sinister, filled with clones of himself."]],
              ROOM, END, [44, 42], FLOOR, [["hall", dict(glow="#ff4a4a", light_="#6a6270", dark="#1c1820")], ["robed", dict(spots=[(s * (2.6 + 1.3 * j), -11 - 3.0 * i, 0.0, 1.0) for i in range(8) for j in range(2) for s in (-1, 1)], kinds=[MAN], hair="#0a090a", cloth="#17161f", over="#5a1418")]], **INSIDE),
         shot("ocean", "An ocean separates it from Utopolis.", [["An ocean separates it from Utopolis."]],
              [(-170, 30, 230), (-150, 28, 200)], [(20, 26, 0), (20, 28, 0)], [42, 40], dict(level=16, hills=14, seed=26, island=(90, 26), flat=[(10, 0, 40, 30)]), [["castle", dict(x=10, z=0, k=1.0, light="#5a5560", dark="#221e28", roof="#3a1a22", tall=1.8, lit="#ff7a6a")]], air=True, step=3, soil=ROCK, cliff=ROCK, **{**GREY, "haze": 1.7, "veil": 0.45}),
     ]),
     ("Doom's court", False, [
         shot("trial", "Doom summons him. In secret, he had sided with Utopolis against Higher Avalon.", [["Sinister is summoned to Castle Doom for secretly siding with Utopolis against Higher Avalon."]],
              ROOM, END, [42, 40], FLOOR, [["hall", dict(light_="#6a5b48", dark="#2a221b")], folk((0, -15, 3.14, 1.04, MAN), hair="#0a090a", cloth="#17161f", over="#5a1418"), ["robed", dict(seed=8, spots=[(s * (5.0 + (i % 2)), -12 - 2.6 * i, -s * 1.4, 1.0) for i in range(7) for s in (-1, 1)])]], **INSIDE),
         shot("whip", "He chooses trial by combat, and wins. But Doom has him whipped.", [["He chooses trial by combat and wins, but Doom has him whipped."]],
              [(0.9, 1.3, -24), (0.6, 1.4, -27)], [(0, 5.5, -58), (0, 6.0, -58)], [46, 44], FLOOR, [["hall", dict(light_="#6a5b48", dark="#2a221b")]], step=3, **INSIDE),
     ]))

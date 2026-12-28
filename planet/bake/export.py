"""data/domains.json -> domains.txt for the baker."""
import json
from pathlib import Path
here=Path(__file__).resolve().parent
B="desert jungle ocean temperate city volcanic ice crystal dead metal".split()
data=json.loads((here/"../../data/domains.json").read_text(encoding="utf-8"));rows=[]
def row(id,n,seed,a,b,cloud,lights,lift,colour,light):
    lat,lon,size=seed
    rows.append(" ".join(map(str,[id,n,lat,lon,size*.45,1,0,B.index(a),B.index(b),cloud,lights,lift,colour[1:],light[1:]])))
for d in data["domains"]:
    g=d["illustration"]["globe"];s=d["illustration"]["surface"]
    if g["type"]!="cells": continue
    for seed in g["seeds"]: row(d["id"],d["number"],seed,s["biome_a"],s["biome_b"],s["cloud"],s["lights"],s["lift"],d["illustration"]["colour"],s["light_colour"])
for seed in data["sea"]: row("sea",100,seed,"ocean","ocean",.34,0,0,"#123A46","#000000")
(here/"domains.txt").write_text("\n".join(rows)+"\n")
print(len(rows),"seeds exported")

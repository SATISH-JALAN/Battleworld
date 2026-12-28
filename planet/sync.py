"""Copies the few fields the globe needs from data/domains.json, one domain per line."""
import json
from pathlib import Path
here=Path(__file__).resolve().parent
D=json.loads((here/"../data/domains.json").read_text(encoding="utf-8"))["domains"]
K=("number","id","name","ruler","ruler_later","echoes","series","what_it_is","places","people","story","sources_disagree")
def row(d):
    o={k:d[k] for k in K};o["colour"]=d["illustration"]["colour"];return json.dumps(o,ensure_ascii=False)
(here/"domains.json").write_text('{"domains":[\n'+",\n".join(map(row,D))+"\n]}\n",encoding="utf-8")
print(len(D),"domains synced")

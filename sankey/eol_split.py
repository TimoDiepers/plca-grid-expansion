"""End-of-life split of the 2023 grid for the Fig. 3 Sankey: impact of each waste treatment per component group.
usage: .venv/bin/python sankey/eol_split.py   (writes data/results/sankey_eol_split.csv, Mt CO2e)"""
import csv
from collections import defaultdict

import bw2calc as bc
import bw2data as bd

bd.projects.set_current("paper_plca_grid_expansion_rev")
METHOD = ("IPCC 2021", "climate change", "GWP 100a, incl. H and bio CO2")
GROUPS = {"cable": "cables", "overhead": "overhead lines", "transformer": "transformers",
          "substation": "substations", "switchgear": "switchgears"}

db = bd.Database("grid_status_quo")
root = next(a for a in db if a["name"] == "grid_status_quo")
quantity = {e.input.key: e.amount for e in root.technosphere()}
score_per_unit, split = {}, defaultdict(float)
for comp in db:
    if comp.key not in quantity:
        continue
    group = next(g for k, g in GROUPS.items() if k in comp["name"].lower())
    for exc in comp.technosphere():
        if "waste" not in exc.input["name"]:
            continue
        if exc.input.key not in score_per_unit:
            lca = bc.LCA({exc.input: 1}, method=METHOD)
            lca.lci(); lca.lcia()
            score_per_unit[exc.input.key] = lca.score
        waste = exc.input["name"].replace("market for waste ", "")
        split[(group, waste)] += quantity[comp.key] * exc.amount * score_per_unit[exc.input.key] / 1e9

with open("data/results/sankey_eol_split.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["component", "waste", "value"])
    for (group, waste), value in sorted(split.items()):
        w.writerow([group, waste, value])
print({k: round(v, 3) for k, v in split.items()}, "total", round(sum(split.values()), 3))

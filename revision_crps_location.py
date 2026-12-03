"""CRPS revision (R1.1/R2.1): share of the grid-related climate change impact that occurs in processes located in Germany.
Result: current grid 0.7 % in DE (3.8 % elsewhere in Europe), expansion 0.6 % (NPi) and 0.2 % (PkBudg650)."""
import bw2calc as bc
import bw2data as bd
from bw2data.backends import ActivityDataset as AD
bd.projects.set_current("paper_plca_grid_expansion_rev")
M = ("IPCC 2021", "climate change", "GWP 100a, incl. H and bio CO2")
loc = {a.id: a.location for a in AD.select(AD.id, AD.location)}
cases = {"status quo": [a for a in bd.Database("grid_status_quo") if a["name"] == "grid_status_quo"]}
exp = [a for a in bd.Database("grid_expansion_prospective") if a["name"].startswith("grid_")]
for sc in ["NPi", "PkBudg650"]:
    cases[f"expansion {sc}"] = [a for a in exp if a["name"].startswith(f"grid_{sc}_")]
for name, roots in cases.items():
    lca = bc.LCA({r: 1 for r in roots}, method=M); lca.lci(); lca.lcia()
    per_act = lca.characterized_inventory.sum(axis=0).A1
    de = sum(v for col, v in enumerate(per_act) if loc[lca.dicts.activity.reversed[col]] == "DE")
    print(name, f"{lca.score/1e9:.1f} Mt", f"in DE: {de/lca.score:.1%}", flush=True)

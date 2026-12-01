"""CRPS revision: (R1.8) aluminium recycled share frozen at 2023 level,
(R2.13) drivers of the land use increase (1.5 °C vs BAU expansion)."""

import bw2calc as bc
import bw2data as bd
import numpy as np
import pandas as pd

bd.projects.set_current("paper_plca_grid_expansion_rev")
GWP = ("IPCC 2021", "climate change", "GWP 100a, incl. H and bio CO2")
LAND = [m for m in bd.methods if m[1] == "EF v3.1 no LT" and m[2].startswith("land use")][0]
SCEN = ["NPi", "PkBudg1000", "PkBudg650"]


def periods(sc):
    return [n for n in bd.Database("grid_expansion_prospective") if n["name"].startswith(f"grid_{sc}_")]


def background_db(node):
    component = next(iter(node.technosphere())).input
    return next(iter(component.technosphere())).input["database"]


# ---------- R1.8: aluminium recycled share constant at 2023 level ----------
def al_split(db):
    al = bd.get_node(database=db, name="market for aluminium, wrought alloy", location="GLO")
    scrap = [e for e in al.technosphere() if "treatment of aluminium scrap" in e.input["name"].lower()]
    prim = [e for e in al.technosphere() if "aluminium ingot, primary" in e.input["name"].lower()]
    return al, scrap, prim


s_2023 = sum(e.amount for e in al_split("ei310_SSP2_NPi_2023")[1])
rows = []
for sc in SCEN:
    base = delta = 0.0
    for node in periods(sc):
        db = background_db(node)
        al, scrap, prim = al_split(db)
        lca = bc.LCA({node: 1}, method=GWP)
        lca.lci(factorize=True)
        lca.lcia()
        base += lca.score
        x_al = lca.supply_array[lca.dicts.activity[al.id]]
        s_t, p_t = sum(e.amount for e in scrap), sum(e.amount for e in prim)
        lca.redo_lcia({e.input.id: e.amount / s_t for e in scrap}); i_scrap = lca.score
        lca.redo_lcia({e.input.id: e.amount / p_t for e in prim}); i_prim = lca.score
        delta += x_al * (s_t - s_2023) * (i_prim - i_scrap)
        print(sc, node["name"], db, f"scrap share {s_t:.3f}, x_Al {x_al/1e6:.1f} kt", flush=True)
    rows.append(dict(scenario=sc, base_Mt=base / 1e9, delta_Mt=delta / 1e9, delta_pct=delta / base * 100))
print(f"2023 scrap share {s_2023:.3f}")
pd.DataFrame(rows).round(3).to_csv("data/results/crps_al_recycled_constant.csv", index=False)
print(pd.DataFrame(rows).round(3))

# ---------- R2.13: land use contribution, BAU (static) vs 1.5 °C ----------
def land_by_product(nodes):
    lca = bc.LCA({n: 1 for n in nodes}, method=LAND)
    lca.lci()
    lca.lcia()
    per_act = np.asarray(lca.characterized_inventory.sum(axis=0)).ravel()
    rev = {v: k for k, v in lca.dicts.activity.items()}
    s = pd.Series(per_act, index=[rev[i] for i in range(len(per_act))])
    s = s[s.abs() > 1e-6 * abs(lca.score)]
    names = {i: bd.get_node(id=i) for i in s.index}
    s.index = [f'{names[i]["reference product"]} | {names[i]["name"][:50]}' for i in s.index]
    return s.groupby(level=0).sum(), lca.score


static, s_static = land_by_product(list(bd.Database("grid_expansion_static")))
p650, s_650 = land_by_product(periods("PkBudg650"))
df = pd.DataFrame({"BAU": static, "1.5C": p650}).fillna(0)
df["diff"] = df["1.5C"] - df["BAU"]
df = df.sort_values("diff", ascending=False)
print(f"land use BAU {s_static:.4g}, 1.5C {s_650:.4g}, change {(s_650/s_static-1)*100:.1f} %")
print((df.head(15) / (s_650 - s_static)).round(3)["diff"])
df.to_csv("data/results/crps_landuse_contributions.csv")

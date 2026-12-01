"""CRPS revision (R2.4): size of the end-of-life treatment that is not in the component LCIs.
Non-metal wastes of the expansion (concrete, plastics, oil) x German/European waste
treatment (2023 database, conservative). Metals: cut-off, leave the system burden-free."""

import bw2calc as bc
import bw2data as bd

bd.projects.set_current("paper_plca_grid_expansion_rev")
GWP = ("IPCC 2021", "climate change", "GWP 100a, incl. H and bio CO2")
BG = "ei310_SSP2_NPi_2023"
WASTE = {  # material name keyword -> (waste treatment market, location, kg per unit of material)
    "concrete": ("market for waste concrete", "Europe without Switzerland", 2200),
    "polyethylene": ("market for waste polyethylene", "DE", 1),
    "polypropylene": ("market for waste polyethylene", "DE", 1),
    "rubber": ("market for waste polyethylene", "DE", 1),
    "lubricating oil": ("market for waste mineral oil", "Europe without Switzerland", 1),
}


def score_per_kg(name, loc):
    act = bd.get_node(database=BG, name=name, location=loc)
    sign = next(iter(act.production())).amount  # waste treatment: production amount is negative
    lca = bc.LCA({act: sign}, method=GWP)
    lca.lci()
    lca.lcia()
    return lca.score


cf = {k: score_per_kg(n, l) * f for k, (n, l, f) in WASTE.items()}
print({k: round(v, 3) for k, v in cf.items()}, "kg CO2e per unit of material")

for sc in ["NPi", "PkBudg1000", "PkBudg650"]:
    eol, split = 0.0, {}
    for node in bd.Database("grid_expansion_prospective"):
        if not node["name"].startswith(f"grid_{sc}_"):
            continue
        for comp in node.technosphere():
            for mat in comp.input.technosphere():
                for key, c in cf.items():
                    if key in mat.input["name"].lower():
                        eol += comp.amount * mat.amount * c
                        split[key] = split.get(key, 0) + comp.amount * mat.amount * c / 1e9
    print(f"{sc}: end-of-life of non-metal wastes {eol/1e9:.3f} Mt CO2e", {k: round(v, 3) for k, v in split.items()})

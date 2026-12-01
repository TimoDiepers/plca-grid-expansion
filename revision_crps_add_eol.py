"""CRPS revision (R2.4): add end-of-life treatment of non-metal wastes to all grid components.

Metals: cut-off (leave the system burden-free). Non-metals:
  concrete [m3] x 2200 kg/m3          -> market for waste concrete
  plastics (PE, PP, rubber, epoxy,
  polycarbonate, polyester resin)     -> market for waste polyethylene (DE)
  transformer oil                     -> market for waste mineral oil
Waste treatment uses the background database of the installation period (stepwise assumption).

1) appends the waste rows to data/lci/*.csv (read by create_component_nodes in 0_setup.ipynb)
2) adds the same edges to the existing component databases (full and aggregated), tagged "eol".
Idempotent. Remove with: python revision_crps_add_eol.py --remove
"""

import glob
import os
import sys

import bw2data as bd
import pandas as pd

bd.projects.set_current("paper_plca_grid_expansion_rev")
CONCRETE_DENSITY = 2200
PLASTICS = ["polyethylene", "polypropylene", "rubber", "epoxy", "polycarbonate", "polyester_resin"]
WASTE_NODES = {
    "waste_concrete": ("market for waste concrete", "Europe without Switzerland"),
    "waste_polyethylene": ("market for waste polyethylene", "DE"),
    "waste_oil": ("market for waste mineral oil", "Europe without Switzerland"),
}


def waste_amounts(df):
    """kg of each waste per unit of component (negative = waste output, ecoinvent convention)."""
    a = df.groupby("input")["amount"].sum()
    return {
        "waste_concrete": -a.get("concrete", 0) * CONCRETE_DENSITY,
        "waste_polyethylene": -sum(a.get(p, 0) for p in PLASTICS),
        "waste_oil": -a.get("transformer_oil", 0),
    }


# ---- 1) LCI csv files ----
EOL = {}
for path in sorted(glob.glob("data/lci/*.csv")):
    code = os.path.basename(path)[:-4]
    df = pd.read_csv(path, sep=";")
    df = df[~df["input"].str.startswith("waste_")]
    EOL[code] = {k: v for k, v in waste_amounts(df).items() if v != 0}
    if "--remove" not in sys.argv and EOL[code]:
        rows = pd.DataFrame([{"input": k, "amount": round(v, 4), "unit": "kilogram"} for k, v in EOL[code].items()])
        df = pd.concat([df, rows])
    df.to_csv(path, sep=";", index=False)

# ---- 2) existing databases ----
component_dbs = ["grid_status_quo"] + [d for d in bd.databases if d.startswith("grid_components_")]
for db_name in component_dbs + ["agg_" + d for d in component_dbs if d != "grid_status_quo"]:
    for comp in bd.Database(db_name):
        code = comp["code"] if not db_name.startswith("agg_") else None
        if db_name.startswith("agg_"):  # agg nodes are named "agg" + component name
            code = next((c["code"] for c in bd.Database(db_name[4:]) if "agg" + c["name"] == comp["name"]), None)
        for exc in list(comp.technosphere()):
            if exc.get("eol"):
                exc.delete()
        if "--remove" in sys.argv or code not in EOL or not EOL[code]:
            continue
        materials = [e.input for e in comp.technosphere()]
        background = materials[0]["database"]
        for key, amount in EOL[code].items():
            name, loc = WASTE_NODES[key]
            if db_name.startswith("agg_"):
                node = bd.get_node(database=background, name="agg" + name)
            else:
                node = bd.get_node(database=background, name=name, location=loc)
            comp.new_edge(input=node, amount=amount, type="technosphere", eol=True).save()
    print("done", db_name, flush=True)

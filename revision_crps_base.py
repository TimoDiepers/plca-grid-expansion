import bw2data as bd, bw2calc as bc, json
bd.projects.set_current("paper_plca_grid_expansion_rev")
M=('IPCC 2021', 'climate change', 'GWP 100a, incl. H and bio CO2')
def score(d):
    l=bc.LCA(d,method=M); l.lci(); l.lcia(); return l.score
sq=bd.get_node(database="grid_status_quo", name="grid_status_quo")
print("status quo full", score({sq:1})/1e9)
exp={}
for sc in ["NPi","PkBudg1000","PkBudg650"]:
    nodes=[n for n in bd.Database("grid_expansion_prospective") if f"grid_{sc}_" in n["name"]]
    exp[sc]=score({n:1 for n in nodes})/1e9
nodes=list(bd.Database("grid_expansion_static")); exp["static"]=score({n:1 for n in nodes})/1e9
print("expansion", exp)
gen={}
for a in bd.Database("new_mixes"):
    if a["name"].startswith("market group for electricity, low voltage"): gen[a["name"]]=score({a:1})*1000
print(gen)
# land use / all categories needed for Fig. 5 are recomputed in 2_grid_expansion.ipynb

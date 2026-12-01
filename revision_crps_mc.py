"""CRPS revision (R1.5, R1.6): Monte Carlo on the aggregated model, incl. SF6 leakage and EoL,
with independent and fully correlated sampling.

Total = sum_periods sum_components n_pc * (sum_materials q_cm * e_m + SF6_c)
Uncertainty as in 0_setup.ipynb (symmetric triangular, widening 2023 -> 2045):
  expansion numbers +-5..20 %, shares of overhead lines / Al cables +-5..20 %,
  material demands +-1..5 %, material emission factors +-5..20 %.
independent: one draw per exchange/parameter; correlated: one uniform draw per
parameter type, applied to all voltage levels and periods.
"""

import re

import bw2data as bd
import numpy as np
import pandas as pd
from scipy.stats import triang

bd.projects.set_current("paper_plca_grid_expansion_rev")
N = 5000
SF6_PER_GIS = 28.6 * 25200  # kg CO2e per switchgear (leakage x GWP100, IPCC 2021)
rng = np.random.default_rng(42)
from bw2data.parameters import ProjectParameter

params = {p.name: dict(amount=p.amount, **p.data) for p in ProjectParameter.select()}


def unc(year, lo, hi):
    return lo + (hi - lo) * (year - 2023) / 22


def tri(u, mode, lo, hi):
    """Triangular ppf for uniform draws u (any shape)."""
    if hi - lo < 1e-12:
        return np.full_like(u, mode)
    return triang.ppf(u, (mode - lo) / (hi - lo), loc=lo, scale=hi - lo)


def sym(u, x, f):
    lo, hi = sorted([x * (1 - f), x * (1 + f)])  # also for negative (waste) amounts
    return tri(u, x, lo, hi)


def run(scenario, correlated):
    U = {t: rng.random(N) for t in ["n", "oh", "al", "q", "e"]}  # shared draws (correlated case)
    draw = (lambda t: U[t]) if correlated else (lambda t: rng.random(N))
    share_cache, ef_cache = {}, {}

    def share(name):
        if name not in share_cache:
            p = params[name]
            t = "oh" if name.startswith("share_oh") else "al"
            share_cache[name] = tri(draw(t), p["amount"], p["minimum"], p["maximum"])
        return share_cache[name]

    total = np.zeros(N)
    det = 0.0
    for node in bd.Database("agg_grid_expansion_prospective"):
        if not node["name"].startswith(f"agggrid_{scenario}_"):
            continue
        year = int(node["name"].split("_")[-1])
        for exc in node.technosphere():
            comp = exc.input
            # component amount: formula (shares x total) or fixed, times expansion-number factor
            if exc.get("formula"):
                env = {k: share(k) for k in re.findall(r"share_\w+", exc["formula"])}
                amount = eval(exc["formula"], {}, env) * np.ones(N)
                det_amount = eval(exc["formula"], {}, {k: params[k]["amount"] for k in env})
            else:
                amount, det_amount = exc.amount * np.ones(N), exc.amount
            n_factor = sym(draw("n"), 1.0, unc(year, 0.05, 0.20))
            per_unit = np.zeros(N)
            det_unit = 0.0
            for m in comp.technosphere():
                e = sum(b.amount for b in m.input.biosphere())
                q = sym(draw("q"), m.amount, unc(year, 0.01, 0.05))
                if m.input.id not in ef_cache:  # emission factor: one draw per material node
                    ef_cache[m.input.id] = sym(draw("e"), e, unc(year, 0.05, 0.20))
                ef = ef_cache[m.input.id]
                per_unit += q * ef
                det_unit += m.amount * e
            if "switchgear" in comp["name"]:
                per_unit += SF6_PER_GIS
                det_unit += SF6_PER_GIS
            total += amount * n_factor * per_unit
            det += det_amount * det_unit
    return det, total


rows, samples = [], {False: {}, True: {}}
for sc in ["NPi", "PkBudg1000", "PkBudg650"]:
    for corr in [False, True]:
        det, t = run(sc, corr)
        samples[corr][f"expansion_{sc}"] = t
        rows.append(dict(scenario=sc, sampling="correlated" if corr else "independent",
                         deterministic_Mt=det / 1e9, mean_Mt=t.mean() / 1e9, sd_Mt=t.std() / 1e9,
                         cv_pct=t.std() / t.mean() * 100,
                         p2_5_Mt=np.percentile(t, 2.5) / 1e9, p97_5_Mt=np.percentile(t, 97.5) / 1e9))
        print(rows[-1], flush=True)
pd.DataFrame(rows).round(3).to_csv("data/results/crps_mc_correlated.csv", index=False)
pd.DataFrame(samples[False]).to_csv("data/results/crps_mc_samples_independent.csv", index=False)
pd.DataFrame(samples[True]).to_csv("data/results/crps_mc_samples_correlated.csv", index=False)

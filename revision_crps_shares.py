"""CRPS revision (R1.1, R1.3, R2.1, R2.18, R3.4): grid share per kWh.
Inputs from the full model (project paper_plca_grid_expansion_rev, IPCC 2021 GWP100):
  2023 grid incl. SF6 leakage and EoL 73.20 Mt (manuscript: 61.70 Mt, both missing),
  expansion incl. EoL 27.55 / 25.73 / 24.54 Mt (manuscript: 24.96 / 23.15 / 21.97 Mt), generation 368.87 / 67.17 / 26.41 / 13.11 g/kWh.
REMIND-EU final electricity demand DEU 2045 (premise IAM file): 786 / 733 / 811 TWh."""

import pandas as pd

GRID_2023 = 73.20  # Mt CO2e, full model
EXP = {"3 °C": 27.55, "2 °C": 25.73, "1.5 °C": 24.54}
GEN = {"2023": 368.87, "3 °C": 67.17, "2 °C": 26.41, "1.5 °C": 13.11}
D23, D45 = 456.8, 801.4  # TWh (manuscript values)
D_REMIND = {"3 °C": 786, "2 °C": 733, "1.5 °C": 811}
L = 30


def grid_g(total_mt, demand, lifetime=L):
    return total_mt / lifetime / demand * 1000  # Mt / TWh = kg/kWh -> g/kWh


def share(g, gen):
    return g / (g + gen) * 100


g23 = grid_g(GRID_2023, D23)
print(f"2023: grid {g23:.2f} g/kWh, share {share(g23, GEN['2023']):.2f} %")

rows = []
for sc, e in EXP.items():
    g = grid_g(GRID_2023 + e, D45)
    row = {"scenario": sc, "grid_total_Mt": GRID_2023 + e, "grid_g": g, "change_vs_2023_pct": (g / g23 - 1) * 100,
           "share": share(g, GEN[sc])}
    for f in [0, 0.5, 1.5, 2]:  # S16: scaled expansion
        row[f"share_{f}x"] = share(grid_g(GRID_2023 + f * e, D45), GEN[sc])
    g_r = grid_g(GRID_2023 + e, D_REMIND[sc])  # S17: REMIND-EU demand
    row.update(grid_g_remind=g_r, share_remind=share(g_r, GEN[sc]))
    for lt in [40, 50]:  # lifetime
        row[f"share_{lt}a"] = share(grid_g(GRID_2023 + e, D45, lt), GEN[sc])
    rows.append(row)
df = pd.DataFrame(rows).round(2)
print(df.T)
df.to_csv("data/results/crps_grid_shares.csv", index=False)

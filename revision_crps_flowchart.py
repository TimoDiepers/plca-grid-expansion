"""Supplementary Figure 3 (R2.17): foreground vs background processes."""
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

plt.rcParams["font.family"] = "Arial"
FG, BG, RES = "#C7DDF2", "#E8E8E8", "#FFFFFF"
fig, ax = plt.subplots(figsize=(7.2, 5.2))
ax.set_xlim(0, 100)
ax.set_ylim(0, 75)
ax.axis("off")


def box(x, y, w, h, title, body, fc, fs=7.5):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.4,rounding_size=1", fc=fc, ec="black", lw=0.6))
    ax.text(x + w / 2, y + h - 1.6, title, ha="center", va="top", fontsize=fs + 0.5, weight="bold")
    ax.text(x + w / 2, y + h - 5.2, body, ha="center", va="top", fontsize=fs, linespacing=1.3)
    return (x, y, w, h)


def arrow(p, q):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=9, lw=0.8, color="black"))


def frame(x, y, w, h, label):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.6,rounding_size=1.5", fc="none", ec="black", lw=0.8, ls="--"))
    ax.text(x + 1, y + h - 0.8, label, ha="left", va="top", fontsize=8.5, weight="bold", style="italic")


# foreground
frame(1, 12, 45, 62, "Foreground (modelled in this study)")
f1 = box(4, 59, 39, 10, "Grid stock and expansion",
         "status quo 2023 (monitoring reports)\nexpansion in six periods to 2045 (GDP)", FG)
f2 = box(4, 46, 39, 9, "Voltage levels", "LV, MV, HV, EHV (AC, HVDC, offshore)", FG)
f3 = box(4, 31, 39, 11, "Grid components",
         "overhead lines, cables, transformers,\nswitchgears, substations, converter stations", FG)
f4 = box(4, 15, 39, 12, "Component inventories (Supp. Table 9)",
         "material and energy demands per component\nSF$_6$ leakage (direct emission)\nend-of-life waste amounts", FG)
for a, b in [(f1, f2), (f2, f3), (f3, f4)]:
    arrow((a[0] + a[2] / 2, a[1] - 0.5), (b[0] + b[2] / 2, b[1] + b[3] + 0.5))

# background
frame(53, 12, 46, 62, "Background (prospective databases)")
ax.text(76, 68.5, "ecoinvent 3.10.1 cut-off + premise (REMIND-EU SSP2:\nNPi, PkBudg1000, PkBudg650); one database per\nperiod start year (2023–2040), 2045 for generation",
        ha="center", va="top", fontsize=7, style="italic")
b1 = box(56, 47, 40, 13, "Material production",
         "steel, aluminium (scenario recycling share),\ncopper, concrete, plastics, porcelain,\ntransformer oil, SF$_6$", BG)
b2 = box(56, 34, 40, 9, "Energy and transport", "electricity, heat, fuels, freight transport", BG)
b3 = box(56, 21, 40, 9, "Waste treatment (Supp. Table 10)", "concrete, plastics, oil; metals: cut-off", BG)
b4 = box(56, 13.5, 40, 4.5, "Electricity generation, Germany", "", BG)
for b in (b1, b2, b3):
    arrow((f4[0] + f4[2] + 0.5, f4[1] + f4[3] / 2), (b[0] - 0.5, b[1] + b[3] / 2))

# result
r = box(22, 1, 56, 7.5, "Impact per kWh supplied",
        "grid (total impact / 30 years / demand) + generation", RES)
arrow((f4[0] + f4[2] / 2, 12), (r[0] + 12, r[1] + r[3] + 0.5))
arrow((b4[0] + b4[2] / 2, b4[1] - 0.5), (r[0] + r[2] - 12, r[1] + r[3] + 0.5))

for ext in ("svg", "png"):
    plt.savefig(f"figs/SI_Fig3_flowchart.{ext}", bbox_inches="tight", dpi=300)

# Median gains by type of change, from lesson 13.10 (Radwan, Vasilakos and Raza, preprint, Dec 2026).
# Median within each study, then median across studies; unweighted, over different benchmarks.
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

labels = [
    "Stronger model,\nsame harness",
    "Different harness,\nsame model",
    "Of those: existing\nharnesses compared",
    "Of those: authors' own\nharness vs baselines",
]
gains = [12.2, 3.5, 0.2, 8.5]
colors = ["#2a6fdb", "#d9731a", "#f0b27a", "#f0b27a"]

plt.rcParams.update({"font.size": 15, "font.family": "DejaVu Sans"})
fig, ax = plt.subplots(figsize=(7, 5.6), dpi=100)
fig.patch.set_facecolor("white")
ax.set_facecolor("white")
y = list(range(len(labels)))[::-1]
ax.barh(y, gains, color=colors, height=0.6)
for yi, g in zip(y, gains):
    ax.text(g + 0.25, yi, f"+{g}", va="center", fontsize=15, color="#222")
ax.set_yticks(y)
ax.set_yticklabels(labels, fontsize=14)
ax.set_xlabel("Median gain (points)")
ax.set_xlim(0, 14.5)
ax.grid(axis="x", alpha=0.3)
for s in ("top", "right"):
    ax.spines[s].set_visible(False)
fig.tight_layout()
out = Path(__file__).resolve().parents[1] / "harness-gain-medians.svg"
fig.savefig(out, format="svg", facecolor="white", metadata={"Date": None})
print("ok  ", out)

# Batch time vs workers, from the exercise and worked answer of lesson 13.4.
# Observed: 400, 220, 130, 85, 75 min. Fit: T = 40 + 360 / N, from the 1- and 2-worker points.
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

workers = [1, 2, 4, 8, 16]
observed = [400, 220, 130, 85, 75]
curve = [1 + i * 0.1 for i in range(151)]

plt.rcParams.update({"font.size": 15, "font.family": "DejaVu Sans"})
fig, ax = plt.subplots(figsize=(7, 6.2), dpi=100)
fig.patch.set_facecolor("white")
ax.set_facecolor("white")
blue, orange = "#2a6fdb", "#d9731a"
ax.plot(curve, [40 + 360 / n for n in curve], color=blue, lw=2.6, label="Fit: 40 + 360/N")
ax.plot(workers, observed, color=orange, ls="none", marker="o", ms=10, label="Observed")
ax.axhline(120, color="#666", ls="--", lw=1.6, label="Deadline, 120 min")
ax.annotate("16 workers:\n75 observed,\n62.5 predicted", xy=(16, 78), xytext=(10.6, 185),
            fontsize=14, color="#222", arrowprops=dict(arrowstyle="->", color="#444"))
ax.set_xlabel("Workers (N)")
ax.set_ylabel("Batch time (minutes)")
ax.set_xticks(workers)
ax.set_ylim(0, 430)
ax.grid(alpha=0.3)
for s in ("top", "right"):
    ax.spines[s].set_visible(False)
ax.legend(loc="upper right", frameon=False, fontsize=14)
fig.tight_layout()
out = Path(__file__).resolve().parents[1] / "team-speed-fit.svg"
fig.savefig(out, format="svg", facecolor="white", metadata={"Date": None})
print("ok  ", out)

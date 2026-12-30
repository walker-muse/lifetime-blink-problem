#!/usr/bin/env python3
"""Figures generated from results files only."""
import csv, json, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG = os.path.join(ROOT, "figures"); RES = os.path.join(ROOT, "results")
os.makedirs(FIG, exist_ok=True)
S = json.load(open(os.path.join(RES, "summary.json")))
mc = np.load(os.path.join(RES, "monte_carlo.npz"))
plt.rcParams.update({"font.size": 9, "axes.spines.top": False,
                     "axes.spines.right": False})

# 1: task rates across studies
fig, ax = plt.subplots(figsize=(3.4, 2.6))
tasks = ["Focused\nreading", "Rest or\nrelaxed", "Conversation"]
model = [4.5, 17.0, 26.0]; held = [10.7, 22.0, 32.4]
x = np.arange(3)
ax.bar(x - 0.19, model, 0.38, label="Model inputs [1]")
ax.bar(x + 0.19, held, 0.38, label="Held out [3], [4]")
ax.axhline(S["rate"], color="k", ls="--", lw=1,
           label=f"Activity weighted {S['rate']:.1f}")
ax.set_xticks(x, tasks); ax.set_ylabel("Blinks per minute")
ax.legend(fontsize=7, frameon=False); fig.tight_layout()
fig.savefig(os.path.join(FIG, "fig_rates.pdf")); plt.close(fig)

# 2: cumulative blinks by age band
bands = S["bands"]
ages = [0]; cum = [0]
for b in bands:
    ages.append(ages[-1] + b["years"]); cum.append(cum[-1] + b["blinks_m"])
fig, ax = plt.subplots(figsize=(3.4, 2.6))
ax.plot(ages, cum, marker="o")
for a, c in zip(ages[1:], cum[1:]):
    ax.annotate(f"{c:.0f}M", (a, c), textcoords="offset points",
                xytext=(0, 6), ha="center", fontsize=7)
ax.set_xlabel("Age (years)"); ax.set_ylabel("Cumulative blinks (millions)")
fig.tight_layout(); fig.savefig(os.path.join(FIG, "fig_cumulative.pdf"))
plt.close(fig)

# 3: Monte Carlo lifetime distribution
fig, ax = plt.subplots(figsize=(3.4, 2.6))
ax.hist(mc["lifetime_m"], bins=60, color="#4C72B0")
for p, ls in ((5, ":"), (50, "-"), (95, ":")):
    v = np.percentile(mc["lifetime_m"], p)
    ax.axvline(v, color="k", ls=ls, lw=1)
    ax.text(v, ax.get_ylim()[1] * 0.92, f" p{p} {v:.0f}M", fontsize=7,
            rotation=90, va="top")
ax.set_xlabel("Lifetime blinks (millions)"); ax.set_ylabel("Draws")
fig.tight_layout(); fig.savefig(os.path.join(FIG, "fig_mc.pdf")); plt.close(fig)

# 4: focused share preference axis
rows = list(csv.DictReader(open(os.path.join(RES, "focused_curve.csv"))))
fig, ax = plt.subplots(figsize=(3.4, 2.6))
ax.plot([100 * float(r["focused_share"]) for r in rows],
        [float(r["lifetime_m"]) for r in rows])
ax.axvline(35, color="k", ls="--", lw=1)
ax.plot([35], [S["lifetime_m"]], "ko")
ax.annotate(f"central {S['lifetime_m']:.0f}M", (35, S["lifetime_m"]),
            textcoords="offset points", xytext=(6, 6), fontsize=8)
ax.set_xlabel("Share of waking time in focused reading or screen use (%)")
ax.set_ylabel("Lifetime blinks (millions)")
fig.tight_layout(); fig.savefig(os.path.join(FIG, "fig_focused.pdf"))
plt.close(fig)
print("figures done")

#!/usr/bin/env python3
"""Lifetime blink model. Activity-weighted blink rate, age bands,
Monte Carlo joint uncertainty, held-out reality checks, stress cases.
Writes results/summary.json, results/placeholders.json and CSV tables."""
import csv, json, os
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, "results"); os.makedirs(RES, exist_ok=True)
rng = np.random.default_rng(20261230)

# ---- central inputs (see data/inputs.csv) ----
R_READ, R_CONV, R_OTHER = 4.5, 26.0, 17.0      # blinks/min, sourced [1]
S_READ, S_CONV = 0.35, 0.15                    # waking time shares, assumed
S_OTHER = 1.0 - S_READ - S_CONV
SLEEP_WORK, SLEEP_FREE = 7.59, 8.24            # h, sourced [6]
SLEEP = (5 * SLEEP_WORK + 2 * SLEEP_FREE) / 7.0
WAKE_H = 24.0 - SLEEP
LIFE_Y = 73.3                                  # years, sourced [7]
DUR_S = 0.2567                                 # full spontaneous cycle, sourced [5]
PAUSE_S = 0.0137                               # closed pause, sourced [5]
COMPLETE = 0.60                                # complete-blink fraction, assumed
# age bands: (label, years, waking h/day, rate multiplier vs adult pattern)
BANDS = [("0 to 2", 3.0, 11.0, 0.30), ("3 to 12", 10.0, 13.0, 0.60),
         ("13 to 17", 5.0, 14.5, 0.90), ("18 to 73.3", LIFE_Y - 18.0, WAKE_H, 1.00)]

def weighted(r_read=R_READ, r_conv=R_CONV, r_other=R_OTHER,
             s_read=S_READ, s_conv=S_CONV):
    return s_read * r_read + s_conv * r_conv + (1 - s_read - s_conv) * r_other

def lifetime(rate, wake_h=WAKE_H, life_y=LIFE_Y, bands=BANDS):
    """Blinks over a life, scaling adult band to life_y."""
    total = 0.0; rows = []
    for label, years, wh, mult in bands:
        if label.startswith("18"):
            years = max(life_y - 18.0, 0.0); wh = wake_h
        n = rate * mult * wh * 60.0 * 365.25 * years
        total += n; rows.append((label, years, wh, mult, n))
    return total, rows

RATE = weighted()
DAILY = RATE * WAKE_H * 60.0
ANNUAL = DAILY * 365.25
LIFE, band_rows = lifetime(RATE)
CYCLE_SHARE = RATE * DUR_S / 60.0              # share of waking time mid-blink
CLOSED_SHARE = RATE * PAUSE_S * COMPLETE / 60.0
CYCLE_YEARS = LIFE * DUR_S / (365.25 * 86400.0)
CLOSED_DAYS = LIFE * PAUSE_S * COMPLETE / 86400.0
ADULT_EQUIV_Y = LIFE / ANNUAL

# ---- held-out reality checks (not used in the fit) ----
# Chidi-Egboka et al. in situ: reading 10.7, conversation 32.4, walking 31.3 [3]
# Tsubota and Nakamori: relaxed 22, book 10, screen 7 [4]
checks = {
    "pred_conv_read_ratio": R_CONV / R_READ,
    "heldout_conv_read_ratio": 32.4 / 10.7,
    "ratio_overstatement": (R_CONV / R_READ) / (32.4 / 10.7),
    "read_underpredict_factor": 10.7 / R_READ,
    "conv_underpredict_factor": 32.4 / R_CONV,
    "pred_read_rest_ratio": R_READ / R_OTHER,
    "heldout_screen_relaxed_ratio": 7.0 / 22.0,
    "heldout_book_relaxed_ratio": 10.0 / 22.0,
    "mean_interval_s": 60.0 / RATE,
    "popular_low": 15 * 16 * 60, "popular_high": 20 * 16 * 60,
    "wrong_24h": 20 * 24 * 60,
}

# ---- stress cases ----
def scenario(name, **kw):
    rate = weighted(**{k: v for k, v in kw.items()
                       if k in ("r_read", "r_conv", "r_other", "s_read", "s_conv")})
    life, _ = lifetime(rate, wake_h=kw.get("wake_h", WAKE_H),
                       life_y=kw.get("life_y", LIFE_Y))
    dur = kw.get("dur_s", DUR_S)
    return {"name": name, "rate": rate, "daily": rate * kw.get("wake_h", WAKE_H) * 60,
            "lifetime_m": life / 1e6, "cycle_share_pct": rate * dur / 60 * 100,
            "cycle_years": life * dur / (365.25 * 86400)}

scenarios = [
    scenario("Central"),
    scenario("Focused share 15 pct (preference low)", s_read=0.15),
    scenario("Focused share 60 pct (preference high)", s_read=0.60),
    scenario("Conversation share 5 pct", s_conv=0.05),
    scenario("Conversation share 30 pct", s_conv=0.30),
    # percent changes printed beside the means in [1] imply other rates:
    scenario("Percent-implied rates from ref 1", r_read=17 * (1 - 0.5508),
             r_conv=17 * (1 + 0.9970)),
    scenario("Held-out in situ rates, other held at rest", r_read=10.7, r_conv=32.4),
    scenario("Screen and relaxed rates from ref 4", r_read=7.0, r_other=22.0),
    scenario("Interval midpoints from ref 2", r_read=7.9, r_conv=21.5, r_other=14.5),
    scenario("Lifespan 80 years", life_y=80.0),
    scenario("Voluntary blink duration", dur_s=0.2835),
    scenario("All focused, all day (bound)", s_read=1.0, s_conv=0.0),
    scenario("All conversation, all day (bound)", s_read=0.0, s_conv=1.0),
]
# adult pattern for a whole 73.3 y life: the rejected shortcut
adult_all_life = ANNUAL * LIFE_Y

# ---- Monte Carlo joint uncertainty ----
N = 200_000
r_read = np.clip(rng.normal(4.5, 2.0, N), 1.0, 14.0)
r_conv = np.clip(rng.normal(26.0, 5.0, N), 10.0, 40.0)
r_other = np.clip(rng.normal(17.0, 3.5, N), 8.0, 28.0)
shares = rng.dirichlet([35, 15, 50], N) * 0.5 + np.array([S_READ, S_CONV, S_OTHER]) * 0.5
# dirichlet scaled toward centre keeps shares plausible; renormalise exactly
shares = shares / shares.sum(axis=1, keepdims=True)
wake = np.clip(rng.normal(WAKE_H, 0.5, N), 14.0, 18.5)
life_y = np.clip(rng.normal(LIFE_Y, 3.0, N), 60.0, 90.0)
dur = np.clip(rng.normal(DUR_S, 0.04, N), 0.15, 0.42)
pause = np.clip(rng.normal(PAUSE_S, 0.008, N), 0.0, 0.05)
complete = rng.uniform(0.50, 0.68, N)
child_mult = rng.uniform(0.75, 1.25, N)   # scales the three pre-adult bands jointly
rate_mc = shares[:, 0] * r_read + shares[:, 1] * r_conv + shares[:, 2] * r_other
daily_mc = rate_mc * wake * 60.0
# adult-equivalent years per draw, same band structure as lifetime()
equiv = np.zeros(N)
for label, years, wh, mult in BANDS:
    if label.startswith("18"):
        equiv += np.maximum(life_y - 18.0, 0.0)
    else:
        equiv += years * (wh / WAKE_H) * mult * child_mult
# note: wake variation enters daily_mc; equiv uses central wake for band scaling
life_mc = daily_mc * 365.25 * equiv
cycle_share_mc = rate_mc * dur / 60.0 * 100.0
cycle_years_mc = life_mc * dur / (365.25 * 86400.0)
closed_days_mc = life_mc * pause * complete / 86400.0

def q(x, ps=(5, 25, 50, 75, 95)):
    return {f"p{p}": float(np.percentile(x, p)) for p in ps}

mc = {"rate": q(rate_mc), "daily": q(daily_mc), "lifetime_m": q(life_mc / 1e6),
      "cycle_share_pct": q(cycle_share_mc), "cycle_years": q(cycle_years_mc),
      "closed_days": q(closed_days_mc)}
# variance attribution: squared Pearson correlation with log lifetime
inputs_mc = {"reading rate": r_read, "conversation rate": r_conv,
             "other rate": r_other, "focused share": shares[:, 0],
             "conversation share": shares[:, 1], "waking hours": wake,
             "lifespan": life_y, "childhood scaling": child_mult}
var_share = {}
for k, v in inputs_mc.items():
    c = np.corrcoef(v, np.log(life_mc))[0, 1]
    var_share[k] = float(c * c)
tot = sum(var_share.values())
var_share = {k: v / tot for k, v in sorted(var_share.items(),
                                           key=lambda kv: -kv[1])}

summary = {
    "rate": RATE, "daily": DAILY, "annual": ANNUAL, "lifetime": LIFE,
    "lifetime_m": LIFE / 1e6, "sleep_h": SLEEP, "wake_h": WAKE_H,
    "cycle_share_pct": CYCLE_SHARE * 100, "closed_share_pct": CLOSED_SHARE * 100,
    "cycle_years": CYCLE_YEARS, "closed_days": CLOSED_DAYS,
    "adult_equiv_years": ADULT_EQUIV_Y, "adult_all_life_m": adult_all_life / 1e6,
    "contrib_read": S_READ * R_READ, "contrib_conv": S_CONV * R_CONV,
    "contrib_other": S_OTHER * R_OTHER,
    "checks": checks, "scenarios": scenarios, "mc": mc, "var_share": var_share,
    "bands": [{"label": l, "years": y, "wake_h": w, "mult": m, "blinks_m": n / 1e6}
              for l, y, w, m, n in band_rows],
}
json.dump(summary, open(os.path.join(RES, "summary.json"), "w"), indent=1)
np.savez(os.path.join(RES, "monte_carlo.npz"), rate=rate_mc, daily=daily_mc,
         lifetime_m=life_mc / 1e6, cycle_share_pct=cycle_share_mc,
         cycle_years=cycle_years_mc, closed_days=closed_days_mc,
         focused_share=shares[:, 0])

with open(os.path.join(RES, "scenarios.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(scenarios[0].keys())); w.writeheader()
    w.writerows(scenarios)
with open(os.path.join(RES, "bands.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(summary["bands"][0].keys()))
    w.writeheader(); w.writerows(summary["bands"])

# focused-share curve for a figure
curve = []
for s in np.linspace(0.0, 0.85, 86):
    r = weighted(s_read=float(s))
    life, _ = lifetime(r)
    curve.append({"focused_share": float(s), "rate": r, "lifetime_m": life / 1e6})
with open(os.path.join(RES, "focused_curve.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(curve[0].keys())); w.writeheader()
    w.writerows(curve)

def fmt(x, d=1): return f"{x:,.{d}f}"
P = {
    "rate": fmt(RATE, 1), "daily": fmt(DAILY, 0), "annual_m": fmt(ANNUAL / 1e6, 2),
    "lifetime_m": fmt(LIFE / 1e6, 0), "sleep_h": fmt(SLEEP, 2),
    "wake_h": fmt(WAKE_H, 1), "cycle_share": fmt(CYCLE_SHARE * 100, 1),
    "closed_share": fmt(CLOSED_SHARE * 100, 2), "cycle_years": fmt(CYCLE_YEARS, 1),
    "closed_days": fmt(CLOSED_DAYS, 0), "equiv_years": fmt(ADULT_EQUIV_Y, 0),
    "adult_all_life_m": fmt(adult_all_life / 1e6, 0),
    "contrib_read": fmt(S_READ * R_READ, 2), "contrib_conv": fmt(S_CONV * R_CONV, 1),
    "contrib_other": fmt(S_OTHER * R_OTHER, 1),
    "share_blinks_read": fmt(100 * S_READ * R_READ / RATE, 0),
    "share_blinks_conv": fmt(100 * S_CONV * R_CONV / RATE, 0),
    "share_blinks_other": fmt(100 * S_OTHER * R_OTHER / RATE, 0),
    "pred_ratio": fmt(checks["pred_conv_read_ratio"], 1),
    "heldout_ratio": fmt(checks["heldout_conv_read_ratio"], 1),
    "ratio_over": fmt(checks["ratio_overstatement"], 1),
    "read_under": fmt(checks["read_underpredict_factor"], 1),
    "conv_under": fmt(checks["conv_underpredict_factor"], 2),
    "pred_read_rest": fmt(checks["pred_read_rest_ratio"], 2),
    "heldout_screen": fmt(checks["heldout_screen_relaxed_ratio"], 2),
    "heldout_book": fmt(checks["heldout_book_relaxed_ratio"], 2),
    "mean_interval": fmt(checks["mean_interval_s"], 1),
    "popular_low": fmt(checks["popular_low"], 0),
    "popular_high": fmt(checks["popular_high"], 0),
    "wrong_24h": fmt(checks["wrong_24h"], 0),
    "mc_life_p5": fmt(mc["lifetime_m"]["p5"], 0),
    "mc_life_p50": fmt(mc["lifetime_m"]["p50"], 0),
    "mc_life_p95": fmt(mc["lifetime_m"]["p95"], 0),
    "mc_daily_p5": fmt(mc["daily"]["p5"], 0),
    "mc_daily_p95": fmt(mc["daily"]["p95"], 0),
    "mc_share_p5": fmt(mc["cycle_share_pct"]["p5"], 1),
    "mc_share_p95": fmt(mc["cycle_share_pct"]["p95"], 1),
    "mc_years_p5": fmt(mc["cycle_years"]["p5"], 1),
    "mc_years_p95": fmt(mc["cycle_years"]["p95"], 1),
    "mc_closed_p5": fmt(mc["closed_days"]["p5"], 0),
    "mc_closed_p95": fmt(mc["closed_days"]["p95"], 0),
}
for i, s in enumerate(scenarios):
    P[f"sc{i}_rate"] = fmt(s["rate"], 1)
    P[f"sc{i}_life"] = fmt(s["lifetime_m"], 0)
    P[f"sc{i}_share"] = fmt(s["cycle_share_pct"], 1)
for i, b in enumerate(summary["bands"]):
    P[f"band{i}_m"] = fmt(b["blinks_m"], 1)
    P[f"band{i}_pct"] = fmt(100 * b["blinks_m"] / (LIFE / 1e6), 1)
top_var = list(var_share.items())[:3]
P["var_top_name"] = top_var[0][0]
P["var_top_pct"] = fmt(100 * top_var[0][1], 0)
P["var_second_name"] = top_var[1][0]
P["var_second_pct"] = fmt(100 * top_var[1][1], 0)
json.dump(P, open(os.path.join(RES, "placeholders.json"), "w"), indent=1)
print(json.dumps({k: summary[k] for k in
                  ("rate", "daily", "lifetime_m", "cycle_share_pct",
                   "cycle_years", "closed_days")}, indent=1))
print("MC lifetime M:", mc["lifetime_m"])
print("var share:", var_share)
for s in scenarios: print(s)

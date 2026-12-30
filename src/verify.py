#!/usr/bin/env python3
"""Checker pass. Recomputes headline numbers a second way and fails loudly."""
import json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = json.load(open(os.path.join(ROOT, "results", "summary.json")))
fails = []
def check(name, cond, detail=""):
    print(("PASS " if cond else "FAIL ") + name, detail)
    if not cond: fails.append(name)

# independent recomputation from raw inputs
rate = 0.35 * 4.5 + 0.15 * 26 + 0.50 * 17
sleep = (5 * 7.59 + 2 * 8.24) / 7; wake = 24 - sleep
daily = rate * wake * 60
bands = [(3, 11, 0.30), (10, 13, 0.60), (5, 14.5, 0.90), (73.3 - 18, wake, 1.0)]
life = sum(rate * m * w * 60 * 365.25 * y for y, w, m in bands)
check("rate", abs(rate - S["rate"]) < 1e-9, f"{rate}")
check("daily", abs(daily - S["daily"]) < 1e-6, f"{daily:.1f}")
check("lifetime", abs(life - S["lifetime"]) < 1.0, f"{life/1e6:.2f}M")
check("shares sum", abs(0.35 + 0.15 + 0.50 - 1) < 1e-12)
check("cycle share", abs(rate * 0.2567 / 60 * 100 - S["cycle_share_pct"]) < 1e-9)
check("closed share below cycle share",
      S["closed_share_pct"] < S["cycle_share_pct"] / 10)
check("duration phases sum", abs(71.5 + 13.7 + 171.5 - 256.7) < 0.05)
# reality check arithmetic
check("heldout ratio", abs(32.4 / 10.7 - S["checks"]["heldout_conv_read_ratio"]) < 1e-9)
check("ratio overstatement > 1.5", S["checks"]["ratio_overstatement"] > 1.5,
      f"{S['checks']['ratio_overstatement']:.2f}")
check("popular range is derived arithmetic",
      S["checks"]["popular_low"] == 14400 and S["checks"]["popular_high"] == 19200)
# Monte Carlo sanity: median near central, interval ordered and wide enough to matter
mc = S["mc"]["lifetime_m"]
check("mc ordered", mc["p5"] < mc["p50"] < mc["p95"])
check("mc median within 20 pct of central",
      abs(mc["p50"] / S["lifetime_m"] - 1) < 0.20, f"{mc['p50']:.0f}M")
check("mc interval spans at least 1.4x", mc["p95"] / mc["p5"] > 1.4,
      f"{mc['p95']/mc['p5']:.2f}x")
# scenarios monotone in focused share
sc = {s["name"]: s for s in S["scenarios"]}
check("focused share monotone",
      sc["Focused share 60 pct (preference high)"]["lifetime_m"]
      < S["lifetime_m"] < sc["Focused share 15 pct (preference low)"]["lifetime_m"])
check("percent-implied stress above central",
      sc["Percent-implied rates from ref 1"]["lifetime_m"] > S["lifetime_m"])
# privacy scan of public text sources
bad = re.compile(r"[\w.]+@[\w.]+\.\w+", re.I)  # email addresses
for rel in ("report.template.tex", "README.md"):
    p = os.path.join(ROOT, rel)
    if os.path.exists(p):
        hits = bad.findall(open(p).read())
        check(f"privacy scan {rel}", not hits, str(hits))
if fails:
    print("CHECKER FAILED:", fails); sys.exit(1)
print("checker clean")

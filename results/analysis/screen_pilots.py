"""Screening of the pilot rework (2026-11-28): paired differences per seed (common random numbers), mean and 95 % t
interval, for the pairs of results/replications/chk_* sets that are finished.

py results/analysis/screen_pilots.py  ->  results/analysis/screen_pilots.csv (every number in summary.json), and the
                                          headline measures printed
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

R = Path(__file__).resolve().parents[1] / "replications"
OUT = Path(__file__).resolve().parent

# (what is checked, load, reference set, compared set)
PAIRS = [
    ("standard vs fixed pilots, baseline", "x1.0", "chk_x1.0_baseline_fixed", "chk_x1.0_baseline_std"),
    ("standard vs fixed pilots, baseline", "x1.5", "chk_x1.5_baseline_fixed", "chk_x1.5_baseline_std"),
    ("S1 vs baseline (standard)", "x1.0", "chk_x1.0_baseline_std", "chk_x1.0_s1_std"),
    ("S1 look-ahead on vs off", "x1.0", "chk_x1.0_s1_std", "chk_x1.0_s1look_std"),
    ("S1 vs baseline (standard)", "x1.5", "chk_x1.5_baseline_std", "chk_x1.5_s1_std"),
    ("S3 vs baseline (standard)", "x1.5", "chk_x1.5_baseline_std", "chk_x1.5_s3_std"),
]

KEY = {
    "containers.berth_delay_h_mean": "container berth delay, h",
    "containers.late_over_12h_share": "containers late >12 h, share",
    "per_class.container.wait_clearance_h_mean": "container wait for clearance, h",
    "per_class.bulk_general.wait_clearance_h_mean": "bulk wait for clearance, h",
    "per_class.tanker.wait_clearance_h_mean": "tanker wait for clearance, h",
    "per_class.container.hours_in_area_mean": "container hours in area",
    "per_class.tanker.hours_in_area_mean": "tanker hours in area",
    "per_class.inland_cargo.hours_in_area_mean": "inland cargo hours in area",
    "per_class.inland_cargo.in_lock_h_mean": "inland cargo in the lock, h",
    "per_class.tanker.in_lock_h_mean": "tanker in the lock, h",
    "per_class.tanker.lock_queue_h_mean": "tanker lock queue, h",
    "per_class.inland_cargo.lock_queue_h_mean": "inland cargo lock queue, h",
    "anchored_mean": "ships at anchor (mean)",
    "still_in_area": "ships still in area at end",
    "emissions.after_warmup_per_day.fuel_t": "fuel, t/day",
    "pilots.river.busy_p95": "river pilots busy (p95)",
    "pilots.sea.busy_p95": "sea pilots busy (p95)",
    "pilots.river.calls": "river pilots called in",
    "pilots.sea.calls": "sea pilots called in",
    "pilots.dock.calls": "dock pilots called in",
    "pilots.river.on_call_paid_h": "river on-call pilot-hours",
    "pilots.sea.on_call_paid_h": "sea on-call pilot-hours",
    "pilots.dock.on_call_paid_h": "dock on-call pilot-hours",
    "pilots.ship_hours_waiting_for_pilot": "ship-hours waiting for a pilot",
    "pilots.boats.time_all_busy_share": "pilot boats all busy, share",
}


def flat(d, p=""):
    o = {}
    for k, v in d.items():
        if isinstance(v, dict):
            o.update(flat(v, p + k + "."))
        elif isinstance(v, (int, float)) and not isinstance(v, bool):
            o[p + k] = v
    return o


def seeds(folder):
    return {int(d.name[4:]): flat(json.loads((d / "summary.json").read_text()))
            for d in sorted((R / folder).glob("rep_*")) if (d / "summary.json").is_file()}


rows = []
for what, load, ref, cmp_ in PAIRS:
    if not ((R / ref / "replications.csv").is_file() and (R / cmp_ / "replications.csv").is_file()):
        continue
    a, b = seeds(ref), seeds(cmp_)
    common = sorted(set(a) & set(b))
    for k in a[common[0]]:
        if not all(k in a[i] and k in b[i] for i in common):
            continue
        x = np.array([a[i][k] for i in common], float)
        y = np.array([b[i][k] for i in common], float)
        d = y - x
        n = len(d)
        sd = d.std(ddof=1) if n > 1 else np.nan
        hw = stats.t.ppf(0.975, n - 1) * sd / np.sqrt(n) if n > 1 and sd > 0 else 0.0
        rows.append({"check": what, "load": load, "metric": k, "n": n, "reference": x.mean(), "compared": y.mean(),
                     "diff": d.mean(), "ci95": hw, "pct": 100 * d.mean() / x.mean() if x.mean() else np.nan,
                     "significant": bool(hw > 0 and abs(d.mean()) > hw),
                     "diff_per_seed": " ".join(f"{v:.3g}" for v in d)})

full = pd.DataFrame(rows)
if full.empty:
    raise SystemExit("no finished pair yet")
full.to_csv(OUT / "screen_pilots.csv", index=False)
for (what, load), g in full.groupby(["check", "load"], sort=False):
    print(f"\n===== {what}, {load} (n = {g.n.iloc[0]})")
    for m, label in KEY.items():
        r = g[g.metric == m]
        if r.empty:
            continue
        r = r.iloc[0]
        star = "*" if r.significant else " "
        pct = f"({r.pct:+6.1f}%)" if r.pct == r.pct else "        "
        print(f"  {label:34s} ref {r.reference:9.3f}  diff {r['diff']:+9.3f} ± {r.ci95:7.3f} {pct}{star}  [{r.diff_per_seed}]")

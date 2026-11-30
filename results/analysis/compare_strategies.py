"""Every strategy against its own baseline: paired differences per seed (common random numbers), mean and 95 % t interval.

py results/analysis/compare_strategies.py  ->  results/analysis/strategy_vs_baseline_full.csv (every number in summary.json)
                                               results/analysis/strategy_vs_baseline_key.csv  (the headline measures)
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

R = Path(__file__).resolve().parents[1] / "replications"
OUT = Path(__file__).resolve().parent

# (strategy, load, baseline folder, strategy folder, note)
PAIRS = [
    ("S1 local_lookahead", "x1.0", "201", "base-x1.0-baseline-S1-seeds2-5-local_lookahead", ""),
    ("S1 local_lookahead", "x1.5", "203", "x1.5-baseline-S1-seeds2-5-local_lookahead", ""),
    ("S2 chain_planning (old)", "x1.0", "201", "202", ""),
    ("S2 chain_planning (old)", "x1.5", "203", "204", ""),
    ("S2 chain_planning (new)", "x1.5", "203", "208", "baseline without the engine fix: not a clean pair"),
    ("S3 equilibrium_guidance", "x1.0", "S3-Eval-baseline", "S3-Eval-equilibrium_guidance", ""),
    ("S3 equilibrium_guidance", "x1.5", "S3-Eval-x1.5-baseline", "S3-Eval-x1.5-equilibrium_guidance", ""),
    ("S4 evolutionary_guidance", "x1.0", "S4-Eval-1.0-Retry-baseline", "S4-Eval-1.0-Retry-evolutionary_guidance", "warm-up 11 d"),
    ("S4 evolutionary_guidance", "x1.5", "S4-Eval-1.5-baseline", "S4-Eval-1.5-evolutionary_guidance", "3 seeds"),
]

KEY = {
    "containers.berth_delay_h_mean": "container berth delay, h",
    "containers.late_over_2h_share": "containers late >2 h, share",
    "containers.late_over_12h_share": "containers late >12 h, share",
    "per_class.container.wait_clearance_h_mean": "container wait for clearance, h",
    "per_class.container.hours_in_area_mean": "container hours in area",
    "per_class.bulk_general.hours_in_area_mean": "bulk hours in area",
    "per_class.tanker.hours_in_area_mean": "tanker hours in area",
    "per_class.inland_cargo.hours_in_area_mean": "inland cargo hours in area",
    "per_class.inland_tanker.hours_in_area_mean": "inland tanker hours in area",
    "per_class.passenger.hours_in_area_mean": "passenger hours in area",
    "per_class.tanker.lock_queue_h_mean": "tanker lock queue, h",
    "per_class.inland_cargo.lock_queue_h_mean": "inland cargo lock queue, h",
    "anchored_mean": "ships at anchor (mean)",
    "still_in_area": "ships still in area at end",
    "utilisation_mean.pilots_busy_river": "river pilots busy (mean)",
    "pilots.river.busy_p95": "river pilots busy (p95)",                  # runs with the pilot presets only
    "pilots.river.on_call_paid_h": "river pilots called in (pilot-hours)",
    "pilots.sea.on_call_paid_h": "sea pilots called in (pilot-hours)",
    "pilots.dock.on_call_paid_h": "dock pilots called in (pilot-hours)",
    "pilots.ship_hours_waiting_for_pilot": "ship-hours waiting for a pilot",
    "emissions.after_warmup_per_day.fuel_t": "fuel, t/day",
    "silent.no_anchorage": "no anchorage found (count)",
    "release_valves.total": "release valves (count)",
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
for name, load, bf, sf, note in PAIRS:
    b, s = seeds(bf), seeds(sf)
    common = sorted(set(b) & set(s))
    for k in b[common[0]]:
        if not all(k in b[i] and k in s[i] for i in common):
            continue
        x = np.array([b[i][k] for i in common], float)
        y = np.array([s[i][k] for i in common], float)
        d = y - x
        n = len(d)
        sd = d.std(ddof=1) if n > 1 else np.nan
        hw = stats.t.ppf(0.975, n - 1) * sd / np.sqrt(n) if n > 1 and sd > 0 else 0.0
        rows.append({"strategy": name, "load": load, "metric": k, "n": n, "baseline": x.mean(), "strategy_mean": y.mean(),
                     "diff": d.mean(), "ci95": hw, "pct": 100 * d.mean() / x.mean() if x.mean() else np.nan,
                     "significant": bool(hw > 0 and abs(d.mean()) > hw), "note": note,
                     "seeds": ",".join(map(str, common)), "diff_per_seed": " ".join(f"{v:.3g}" for v in d)})

full = pd.DataFrame(rows)
full.to_csv(OUT / "strategy_vs_baseline_full.csv", index=False)
key = full[full.metric.isin(KEY)].copy()
key["measure"] = key.metric.map(KEY)
key["order"] = key.metric.map({k: i for i, k in enumerate(KEY)})
key = key.sort_values(["order", "strategy", "load"]).drop(columns="order")
key.to_csv(OUT / "strategy_vs_baseline_key.csv", index=False)

pd.set_option("display.width", 250)
pd.set_option("display.max_rows", 500)
for m in KEY:
    t = key[key.metric == m]
    print(f"\n== {KEY[m]}")
    for _, r in t.iterrows():
        star = "*" if r.significant else " "
        print(f"  {r.strategy:26s} {r.load}  base {r.baseline:9.3f}  diff {r['diff']:+9.3f} ± {r.ci95:7.3f} ({r.pct:+6.1f}%){star}  {r.note}")

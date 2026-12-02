"""Iteration 2 (docs/strategies/run_plan_iteration2.md): every strategy against S0 inside its group, paired by seed.

    py results/analysis/it2_analysis.py   ->  results/analysis/it2_strategies.csv   (B: G1 x1.0, G2 x1.5)
                                              results/analysis/it2_events.csv       (C: G3-G6, against the twins)

A difference is the strategy's value less S0's on the same seed; mean and 95 % t interval over the seeds both sets
have; * when the interval excludes 0.
"""
import math
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

R = Path(__file__).resolve().parents[1] / "replications"
OUT = Path(__file__).resolve().parent
S = ["S1", "S2", "S3", "S4"]
NAMES = {"S0": "baseline", "S1": "local_lookahead", "S2": "chain_planning", "S3": "equilibrium_guidance",
         "S4": "evolutionary_guidance"}
B_METRICS = [
    ("waiting.total_less_stays_per_day", "All ships waiting, ship-h/day"),
    ("waiting.pilot_ships_less_stays_per_day", "Pilot ships waiting, ship-h/day"),
    ("pilots.ship_hours_waiting_for_pilot", "Waiting for a pilot, ship-h"),
    ("waiting.clearance_by_reason_ship_hours.strategy", "Held by the strategy, ship-h"),
    ("emissions.after_warmup_per_day.fuel_t", "Fuel, t/day"),
    ("emissions.after_warmup_per_day.co2_t", "CO2, t/day"),
    ("containers.berth_delay_h_mean", "Container berth delay, h"),
    ("containers.late_over_2h_share", "Containers > 2 h late, share"),
    ("containers.late_over_12h_share", "Containers > 12 h late, share"),
    ("pilots.river.on_call_paid_h", "River on-call pilot-h"),
    ("pilots.sea.on_call_paid_h", "Sea on-call pilot-h"),
    ("pilots.dock.on_call_paid_h", "Dock on-call pilot-h"),
    ("container.lock_queue_h_mean", "Container ships in lock queues, h"),
    ("bulk_general.lock_queue_h_mean", "Bulk ships in lock queues, h"),
    ("inland_cargo.lock_queue_h_mean", "Inland cargo in lock queues, h"),
    ("silent.anchorage_full", "Anchorage full, events"),
    ("release_valves.squeeze_past", "Squeeze-pasts"),
    ("release_valves.depth_hold_overridden", "Depth holds overridden"),
]
C_METRICS = [
    ("excess_ship_h.all", "Excess ship-h waiting (all)"),
    ("excess_ship_h.sea_going", "Excess ship-h waiting (sea-going)"),
    ("peak_excess", "Peak excess, ships"),
    ("recovery_h", "Recovery, h after the end"),
    ("recovered", "Recovered (share of seeds)"),
    ("extra_fuel_t", "Extra fuel, t"),
    ("on_call_paid_h", "Extra on-call pilot-h"),
    ("containers.extra_delay_h_mean", "Extra container delay, h"),
    ("silent.next_call_dropped", "Extra calls dropped"),
]


def interval(d):
    d = np.asarray([x for x in d if x == x], dtype=float)
    n = len(d)
    if n < 2:
        return (float(d.mean()) if n else math.nan), math.nan, n
    return float(d.mean()), float(stats.t.ppf(0.975, n - 1) * d.std(ddof=1) / math.sqrt(n)), n


def paired(a, b, col):
    """a, b: frames by seed; the difference a - b on the seeds both have."""
    if col not in a or col not in b:
        return math.nan, math.nan, 0
    seeds = a.index.intersection(b.index)
    return interval((a.loc[seeds, col] - b.loc[seeds, col]).tolist())


def strategies():
    rows = []
    for load in ("1.0", "1.5"):
        base = pd.read_csv(R / f"it2-x{load}-S0" / "replications.csv").set_index("seed")
        for k in S:
            s = pd.read_csv(R / f"it2-x{load}-{k}" / "replications.csv").set_index("seed")
            for col, lab in B_METRICS:
                m, h, n = paired(s, base, col)
                rows.append({"load": f"x{load}", "strategy": f"{k} {NAMES[k]}", "metric": lab, "baseline": base[col].mean() if col in base else math.nan,
                             "diff": m, "half_width": h, "seeds": n, "sig": bool(h == h and abs(m) > h)})
    return pd.DataFrame(rows)


def events():
    rows = []
    for ev in ("surge", "pilots", "storm", "lock"):
        base = pd.read_csv(R / f"it2-ev-{ev}-S0" / "resilience.csv").set_index("seed")
        for col, lab in C_METRICS:
            m, h, n = interval(base[col].tolist()) if col in base else (math.nan, math.nan, 0)
            rows.append({"event": ev, "strategy": "S0 baseline (against its twin)", "metric": lab, "value": m, "half_width": h,
                         "seeds": n, "sig": bool(h == h and abs(m) > h)})
        for k in S:
            s = pd.read_csv(R / f"it2-ev-{ev}-{k}" / "resilience.csv").set_index("seed")
            for col, lab in C_METRICS:
                m, h, n = paired(s, base, col)
                rows.append({"event": ev, "strategy": f"{k} {NAMES[k]} - S0", "metric": lab, "value": m, "half_width": h,
                             "seeds": n, "sig": bool(h == h and abs(m) > h)})
    return pd.DataFrame(rows)


if __name__ == "__main__":
    b, c = strategies(), events()
    b.to_csv(OUT / "it2_strategies.csv", index=False)
    c.to_csv(OUT / "it2_events.csv", index=False)
    fmt = lambda r, v="diff": f"{r[v]:+.2f} ± {r['half_width']:.2f}{' *' if r['sig'] else ''}"
    for load in ("x1.0", "x1.5"):
        t = b[b.load == load].copy()
        t["cell"] = t.apply(fmt, axis=1)
        print(f"\n=== B {load} (seeds: {int(t.seeds.max())})")
        base = t.drop_duplicates("metric").set_index("metric")["baseline"].round(2)
        print(t.pivot(index="metric", columns="strategy", values="cell").reindex([l for _, l in B_METRICS]).assign(S0=base).to_string())
    for ev in ("surge", "pilots", "storm", "lock"):
        t = c[c.event == ev].copy()
        t["cell"] = t.apply(lambda r: fmt(r, "value"), axis=1)
        print(f"\n=== C {ev} (seeds: {int(t.seeds.max())})")
        print(t.pivot(index="metric", columns="strategy", values="cell").reindex([l for _, l in C_METRICS]).to_string())

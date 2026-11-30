"""Screening of the fixes of 2026-11-29 (the Terneuzen canal jam, holds counted, S1's reserve by need, S3's lock sides
and binding starts): paired differences per seed (common random numbers), mean and 95 % t interval, for the pairs of
results/replications/chk2_* sets that are finished. x1.5, standard pilots, seeds 2-5, 22.5 days (12.5 warm-up).

py results/analysis/screen_fixes.py  ->  results/analysis/screen_fixes.csv (every number in summary.json), the headline
                                         measures printed, and per set the jam flags and the code it was made with
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

R = Path(__file__).resolve().parents[1] / "replications"
OUT = Path(__file__).resolve().parent
B = "chk2_x1.5_baseline_std"

# (what is checked, reference set, compared set)
PAIRS = [
    ("S1 vs baseline", B, "chk2_x1.5_s1_std"),
    ("S3 vs baseline", B, "chk2_x1.5_s3_std"),
    ("S1 reserve by need vs the old river reserve", "chk2_x1.5_s1river_std", "chk2_x1.5_s1_std"),
    ("S3 binding starts vs every round anew", "chk2_x1.5_s3nocommit_std", "chk2_x1.5_s3_std"),
    ("S1 with the old river reserve vs baseline", B, "chk2_x1.5_s1river_std"),
    ("S3 starts every round anew vs baseline", B, "chk2_x1.5_s3nocommit_std"),
]

KEY = {
    "waiting.total_less_stays_per_day": "ALL ships waiting, ship-h/day",
    "waiting.pilot_ships_less_stays_per_day": "pilot ships waiting, ship-h/day",
    "waiting.ship_hours.wait_clearance": "  waiting for clearance, ship-h",
    "waiting.ship_hours.anchored": "  at anchor, ship-h",
    "waiting.ship_hours.to_anchorage": "  sailing to anchor, ship-h",
    "waiting.ship_hours.wait_pilot": "  waiting for a pilot under way, ship-h",
    "waiting.ship_hours.lock_queue": "  in lock queues, ship-h",
    "waiting.clearance_by_reason_ship_hours.strategy": "  clearance: held by the strategy",
    "waiting.clearance_by_reason_ship_hours.pilot": "  clearance: for a pilot",
    "waiting.clearance_by_reason_ship_hours.tide": "  clearance: for the tide",
    "waiting.clearance_by_reason_ship_hours.destination": "  clearance: for the berth",
    "pilots.ship_hours_waiting_for_pilot": "ship-hours waiting for a pilot",
    "containers.berth_delay_h_mean": "container berth delay, h",
    "containers.late_over_12h_share": "containers late >12 h, share",
    "per_class.container.hours_in_area_mean": "container hours in area",
    "per_class.bulk_general.hours_in_area_mean": "bulk hours in area",
    "per_class.tanker.hours_in_area_mean": "tanker hours in area",
    "per_class.inland_cargo.hours_in_area_mean": "inland cargo hours in area",
    "per_class.inland_cargo.lock_queue_h_mean": "inland cargo lock queue, h",
    "per_class.inland_cargo.in_lock_h_mean": "inland cargo in the lock, h",
    "anchored_mean": "ships at anchor (mean)",
    "still_in_area": "ships still in area at end",
    "emissions.after_warmup_per_day.fuel_t": "fuel, t/day",
    "pilots.river.on_call_paid_h": "river on-call pilot-hours",
    "pilots.sea.on_call_paid_h": "sea on-call pilot-hours",
    "pilots.dock.on_call_paid_h": "dock on-call pilot-hours",
    "jam.longest_stuck_h": "longest stuck under way, h",
    "release_valves.squeeze_past": "squeeze-past releases",
}


def flat(d, p=""):
    o = {}
    for k, v in d.items():
        if isinstance(v, dict):
            o.update(flat(v, p + k + "."))
        elif isinstance(v, (int, float)) and not isinstance(v, bool):
            o[p + k] = v
    return o


def summaries(folder):
    return {int(d.name[4:]): json.loads((d / "summary.json").read_text())
            for d in sorted((R / folder).glob("rep_*")) if (d / "summary.json").is_file()}


def finished(folder):
    return (R / folder / "replications.csv").is_file()


sets = sorted({x for _, a, b in PAIRS for x in (a, b)})
print("== sets: jam flag per seed, code")
for name in sets:
    if not finished(name):
        continue
    sm = summaries(name)
    jams = " ".join(f"s{i}:{'JAM ' + str(s['jam']['longest_stuck_h']) + 'h ' + str(s['jam']['longest_stuck_ship']) if s.get('jam', {}).get('flag') else 'ok'}"
                    for i, s in sorted(sm.items()))
    codes = sorted({(s.get("code") or {}).get("commit", "?") + ("+dirty:" + str((s.get("code") or {}).get("diff_sha1"))
                    if (s.get("code") or {}).get("dirty") else "") for s in sm.values()})
    alerts = sum(s.get("pilots", {}).get("alerts", {}).get("on_board_over_24h", 0) for s in sm.values())
    print(f"  {name:28s} {jams}   pilot alerts {alerts}   code {', '.join(codes)}")

rows = []
for what, ref, cmp_ in PAIRS:
    if not (finished(ref) and finished(cmp_)):
        continue
    a = {i: flat(s) for i, s in summaries(ref).items()}
    b = {i: flat(s) for i, s in summaries(cmp_).items()}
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
        rows.append({"check": what, "reference_set": ref, "compared_set": cmp_, "metric": k, "n": n,
                     "reference": x.mean(), "compared": y.mean(), "diff": d.mean(), "ci95": hw,
                     "pct": 100 * d.mean() / x.mean() if x.mean() else np.nan,
                     "significant": bool(hw > 0 and abs(d.mean()) > hw),
                     "diff_per_seed": " ".join(f"{v:.3g}" for v in d)})

full = pd.DataFrame(rows)
if full.empty:
    raise SystemExit("no finished pair yet")
full.to_csv(OUT / "screen_fixes.csv", index=False)
for what, g in full.groupby("check", sort=False):
    print(f"\n===== {what} (n = {g.n.iloc[0]}): {g.compared_set.iloc[0]} - {g.reference_set.iloc[0]}")
    for m, label in KEY.items():
        r = g[g.metric == m]
        if r.empty:
            continue
        r = r.iloc[0]
        star = "*" if r.significant else " "
        pct = f"({r.pct:+6.1f}%)" if r.pct == r.pct else "        "
        print(f"  {label:40s} ref {r.reference:9.3f}  diff {r['diff']:+9.3f} ± {r.ci95:7.3f} {pct}{star}  [{r.diff_per_seed}]")

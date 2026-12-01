"""Resilience: what an event did to a run, read against its twin, the same seed and settings without the event
(docs/strategies/surge_and_disruption_scenarios.md §1). replicate.py --event runs the twins and writes these.

    measures(event_rep, twin_rep)          one seed: a dict of numbers (folders with timeseries.csv, summary.json,
                                           ships.csv)
    py src/sim/resilience.py <set>         again for a set of replicate.py --event: resilience.csv, resilience_results.csv
    py src/sim/resilience.py compare <set> <reference set>
                                           a strategy against the baseline, seed by seed: the difference of their
                                           excesses (resilience_vs_<reference>.csv)

Up to the event the two runs are the same run (common random numbers: identical_before checks it on the columns
IDENTITY_COLUMNS). From the event's start on, per 5-minute step:

    excess       ships waiting in the event run less in the twin (timeseries waiting_ships: every ship kept from
                 going on, planned anchor stays left out; also for the sea-going ships and the container ships),
                 from the event's start or from where the two runs part, if that is earlier (from_day: a storm is
                 forecast, and ships act on it before it comes)
    excess_ship_h    the excess summed to the end of the run, ship-hours (the area of the resilience triangle)
    peak_excess      the largest excess (ships) and how many hours after the start it came
    recovery_h   hours from the end of the (last) event until the excess, averaged over RECOVERY_MEAN_H, stays within
                 the band (RECOVERY_SHARE of the twin's waiting so averaged, at least RECOVERY_MIN_SHIPS) for
                 RECOVERY_HOLD_H; NaN and recovered = 0 when the run ends first (censored)
    extra_fuel_t     fuel in the event run less the twin's, from the start
    on_call_paid_h   the on-call pilots' paid hours after the warm-up, less the twin's (all zones)
    containers   the container ships of both runs due to berth from the start on (the same ships: their ids): their
                 mean extra delay against the berth time (h), and the share more than 12 h late in each run
    silent / squeeze  calls dropped (next_call_dropped), anchorages full, no anchorage, squeeze-pasts: less the twin's
    surge_ships  the extra ships of a surge; jam: the event run's jam flag
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

STEP_MIN = 5.0
RECOVERY_SHARE = 0.10
RECOVERY_MIN_SHIPS = 2.0
RECOVERY_MEAN_H = 6.0
RECOVERY_HOLD_H = 24.0
IDENTITY_COLUMNS = ("ships", "vts_requests", "lock_queue", "waiting_ships", "fuel_kg")
GROUPS = {"all": "waiting_ships", "sea_going": "waiting_sea_going", "container": "waiting_container"}
SILENT = ("next_call_dropped", "anchorage_full", "no_anchorage")
WAITING_STATES = ("wait_clearance", "to_anchorage", "anchored", "wait_pilot", "lock_queue")


def _waiting(ts):
    """Every ship waiting per step: the column of the runs that have it, else from the states (older runs)."""
    if "waiting_ships" in ts:
        return ts["waiting_ships"].fillna(0)
    cols = [f"n_{s}" for s in WAITING_STATES if f"n_{s}" in ts]
    return ts[cols].fillna(0).sum(axis=1) - ts.get("n_planned_stay", 0)


def load(rep):
    rep = Path(rep)
    ts = pd.read_csv(rep / "timeseries.csv", low_memory=False)
    summary = json.loads((rep / "summary.json").read_text())
    ships = pd.read_csv(rep / "ships.csv", low_memory=False) if (rep / "ships.csv").is_file() else None
    return ts, summary, ships


def recovery(excess, base, t, end_min, step_min=STEP_MIN):
    """Hours from end_min until the excess (averaged over RECOVERY_MEAN_H) stays within the band for RECOVERY_HOLD_H;
    None when the run ends first. excess, base: per step from the event's start; t: their minutes."""
    w = max(1, int(round(RECOVERY_MEAN_H * 60 / step_min)))
    hold = max(1, int(round(RECOVERY_HOLD_H * 60 / step_min)))
    ex = pd.Series(np.asarray(excess, dtype=float)).rolling(w, min_periods=1).mean().to_numpy()
    lvl = pd.Series(np.asarray(base, dtype=float)).rolling(w, min_periods=1).mean().to_numpy()
    band = np.maximum(RECOVERY_SHARE * lvl, RECOVERY_MIN_SHIPS)
    inside = ex <= band
    t = np.asarray(t, dtype=float)
    # runs of steps inside the band, from the end of the event on: the first that lasts RECOVERY_HOLD_H
    k = int(np.searchsorted(t, end_min))
    run = 0
    for i in range(k, len(inside)):
        run = run + 1 if inside[i] else 0
        if run >= hold:
            first = i - hold + 1
            return max(t[first] - end_min, 0.0) / 60.0
    return None


def measures(event_rep, twin_rep):
    ev_ts, ev_sum, ev_ships = load(event_rep)
    tw_ts, tw_sum, tw_ships = load(twin_rep)
    events = ev_sum.get("events") or []
    if not events:
        raise ValueError(f"{event_rep}: no events in its summary.json")
    start = min(e["start_min"] for e in events)
    end = max(e["end_min"] for e in events)
    a = ev_ts.assign(_w=_waiting(ev_ts)).set_index("t")
    b = tw_ts.assign(_w=_waiting(tw_ts)).set_index("t")
    common = a.index.intersection(b.index)
    a, b = a.loc[common], b.loc[common]
    out = {"seed": ev_sum.get("seed"), "start_day": round(start / 1440, 3), "end_day": round(end / 1440, 3),
           "run_end_day": round(float(common.max()) / 1440, 3) if len(common) else None}
    # identical before the event (common random numbers)
    pre = common[common < start]
    diff_at = None
    for c in IDENTITY_COLUMNS:
        if c in a and c in b and len(pre):
            d = a.loc[pre, c].to_numpy() != b.loc[pre, c].to_numpy()
            if d.any():
                at = float(pre[np.argmax(d)])
                diff_at = at if diff_at is None else min(diff_at, at)
    out["identical_before"] = int(diff_at is None)
    out["first_difference_day"] = None if diff_at is None else round(diff_at / 1440, 3)
    # measured from the event's start, or from where the runs part if that is earlier (a storm is forecast: ships
    # act on it before it comes)
    t0 = start if diff_at is None else min(start, diff_at)
    out["from_day"] = round(t0 / 1440, 3)
    after = common[common >= t0]
    if not len(after):
        return out
    dt_h = STEP_MIN / 60.0
    for group, col in GROUPS.items():
        if group == "all":
            x = a.loc[after, "_w"] - b.loc[after, "_w"]
        elif col in a and col in b:
            x = a.loc[after, col].fillna(0) - b.loc[after, col].fillna(0)
        else:
            continue
        out[f"excess_ship_h.{group}"] = round(float(x.sum()) * dt_h, 1)
        if group == "all":
            i = int(np.argmax(x.to_numpy()))
            out["peak_excess"] = round(float(x.iloc[i]), 1)
            out["peak_after_h"] = round((float(after[i]) - start) / 60.0, 1)
            r = recovery(x.to_numpy(), b.loc[after, "_w"].to_numpy(), after.to_numpy(), end)
            out["recovered"] = int(r is not None)
            out["recovery_h"] = None if r is None else round(r, 1)
            out["twin_waiting_mean"] = round(float(b.loc[after, "_w"].mean()), 1)
    if "fuel_kg" in a and "fuel_kg" in b:
        out["extra_fuel_t"] = round(float((a.loc[after, "fuel_kg"] - b.loc[after, "fuel_kg"]).sum()) / 1000.0, 1)
    paid = lambda s: sum((v or {}).get("on_call_paid_h") or 0.0 for z, v in (s.get("pilots") or {}).items()
                         if isinstance(v, dict) and "on_call_paid_h" in v)
    out["on_call_paid_h"] = round(paid(ev_sum) - paid(tw_sum), 1)
    for k in SILENT:
        out[f"silent.{k}"] = int((ev_sum.get("silent") or {}).get(k, 0)) - int((tw_sum.get("silent") or {}).get(k, 0))
    out["squeeze_past"] = int((ev_sum.get("release_valves") or {}).get("squeeze_past", 0)) - \
        int((tw_sum.get("release_valves") or {}).get("squeeze_past", 0))
    out["jam"] = int(bool((ev_sum.get("jam") or {}).get("flag")))
    out["surge_ships"] = int(ev_sum.get("surge_ships") or 0)
    if ev_ships is not None and tw_ships is not None:
        out.update(_containers(ev_ships, tw_ships, start))
    return out


def _containers(ev, tw, start):
    """The container ships of both runs due to berth from `start` on, moored in both: mean extra delay, share late."""
    cols = ["id", "class", "moored_min", "planned_berth_min"]
    if any(c not in ev or c not in tw for c in cols):
        return {}
    pick = lambda s: s[(s["class"] == "container") & (s.planned_berth_min >= start) & s.moored_min.notna()][cols[:1] + cols[2:]]
    m = pick(ev).merge(pick(tw), on="id", suffixes=("", "_twin"))
    if not len(m):
        return {"containers.n": 0}
    late = (m.moored_min - m.planned_berth_min) / 60.0
    late_tw = (m.moored_min_twin - m.planned_berth_min_twin) / 60.0
    return {"containers.n": int(len(m)), "containers.extra_delay_h_mean": round(float((late - late_tw).mean()), 2),
            "containers.late_over_12h_share": round(float((late > 12).mean()), 3),
            "containers.late_over_12h_share_twin": round(float((late_tw > 12).mean()), 3)}


def interval(values, level=0.95):
    """Mean, standard deviation and half-width of the t interval (as replicate.interval)."""
    from scipy import stats

    x = np.asarray([v for v in values if v is not None and not (isinstance(v, float) and math.isnan(v))], dtype=float)
    n = len(x)
    if n == 0:
        return {"mean": None, "sd": None, "half_width": None, "low": None, "high": None, "n": 0}
    mean = float(x.mean())
    if n == 1:
        return {"mean": mean, "sd": None, "half_width": None, "low": None, "high": None, "n": 1}
    sd = float(x.std(ddof=1))
    h = float(stats.t.ppf(0.5 + level / 2, n - 1) * sd / math.sqrt(n))
    return {"mean": mean, "sd": sd, "half_width": h, "low": mean - h, "high": mean + h, "n": n}


def summarise(rows):
    """Per measure over the seeds: mean and 95 % interval (recovery: the seeds that recovered, and how many did)."""
    df = pd.DataFrame(rows)
    res = pd.DataFrame({k: interval(df[k]) for k in df.columns
                        if k != "seed" and pd.api.types.is_numeric_dtype(df[k])}).T
    res.index.name = "measure"
    return df, res


def for_set(folder):
    """resilience.csv and resilience_results.csv of a replicate.py --event set (rep_<seed>/ and twin/rep_<seed>/)."""
    folder = Path(folder)
    rows = []
    for rep in sorted(folder.glob("rep_*")):
        twin = folder / "twin" / rep.name
        if (rep / "summary.json").is_file() and (twin / "summary.json").is_file():
            row = measures(rep, twin)
            row["seed"] = int(rep.name.split("_")[1])
            rows.append(row)
    if not rows:
        raise SystemExit(f"{folder}: no seed with both its event run and its twin")
    df, res = summarise(rows)
    df.to_csv(folder / "resilience.csv", index=False)
    res.to_csv(folder / "resilience_results.csv")
    return df, res


def compare(folder, reference):
    """A set against a reference set (a strategy against the baseline, the same event and seeds): per seed the
    difference of every measure, and its mean and interval (resilience_vs_<reference>.csv)."""
    a = pd.read_csv(Path(folder) / "resilience.csv").set_index("seed")
    b = pd.read_csv(Path(reference) / "resilience.csv").set_index("seed")
    seeds = a.index.intersection(b.index)
    cols = [c for c in a.columns if c in b.columns and pd.api.types.is_numeric_dtype(a[c])
            and pd.api.types.is_numeric_dtype(b[c])]
    d = a.loc[seeds, cols] - b.loc[seeds, cols]
    res = pd.DataFrame({k: interval(d[k].tolist()) for k in cols}).T
    res.index.name = "measure"
    res.to_csv(Path(folder) / f"resilience_vs_{Path(reference).name}.csv")
    return res


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    pd.set_option("display.width", 200, "display.max_rows", 200)
    if len(argv) == 3 and argv[0] == "compare":
        res = compare(argv[1], argv[2])
        print(res[["mean", "half_width", "n"]].round(2).to_string())
    elif len(argv) == 1:
        _, res = for_set(argv[0])
        print(res[["mean", "half_width", "n"]].round(2).to_string())
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()

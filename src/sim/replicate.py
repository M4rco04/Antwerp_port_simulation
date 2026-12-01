"""Replications: the same configuration run with several seeds, with confidence intervals and a warm-up check.

    py src/sim/replicate.py --days 14 --reps 5 --label baseline
    py src/sim/replicate.py --days 14 --reps 5 --seed 100 --workers 3 --containers nhpp

One run is one draw: a result is the mean over independent replications with its confidence interval. Each
replication i runs with seed + i and is saved in results/replications/<label>/rep_<seed>/ (ships.csv,
timeseries.csv, summary.json; no positions or viewer). The folder also gets:

    config.json        the settings, and the code the set was set up with (git commit, changes not committed:
                       provenance.py); each replication's summary.json has the code it ran with, and so does the
                       column "code" of replications.csv (a warning when they differ)
    replications.csv   one row per replication, one column per result (v.*: the numbers validate.py sets
                       against the AIS record: py src/sim/validate.py compare <this folder>; left out with
                       --no-validation, for comparisons of strategies, which read the summary only)
    results.csv        per result: mean, standard deviation, half-width and bounds of the 95 % confidence
                       interval (Student's t, n - 1 degrees of freedom), n
    warmup.csv         ships in the area per step: every replication, their mean and its moving average
    warmup.png         the same as a plot (Welch's procedure), with the warm-up used and the one suggested

Warm-up. The run starts empty. Welch's procedure: average the ships in the area over the replications at each
step, smooth with a moving average of one day (one tide and day cycle each side would hide less; a day removes
the daily pattern), and read off where the curve stops rising. The suggestion here is the first time the smoothed
curve reaches the band it keeps over the last half of the run (a later excursion, a storm or a busy week, is not
warm-up; asking that it stay inside for good made one late dip read as never settling) (its mean there +- twice its
standard deviation there, at least 5 %: the weekly pattern alone moves it by 3 %). Ships that entered before --warmup are left out of the statistics; if
the suggestion is later than --warmup, run again with a longer one.

Two configurations are compared on the same seeds: the arrivals, the ships' attributes and the weather come from
their own random streams (engine.STREAMS), so replication i has the same ships arriving in the same weather in
both, and the difference per seed (a paired t interval) is far tighter than the difference of two means.

--resume reuses the folder of --label and keeps every replication that already has its summary.json (a set stopped
part-way: only the missing seeds run; or seeds run one by one as separate processes into one folder, then gathered by
a last --resume over all of them).

Events (--event, repeatable; sim/scenario_events.py): a traffic surge, pilotage stopped, a storm, a lock out of
service. Each seed is then also run without them, its twin, at the same time as the run with them (the two are next to
each other in the queue, so with --workers 2 they run side by side): twin/rep_<seed>/, twin/replications.csv. Up to
the event the two are the same run; what the event did is read from the pair (resilience.py) into

    resilience.csv          per seed: excess ship-hours waiting, peak excess, recovery time, extra fuel, calls lost ...
    resilience_results.csv  per measure: mean and 95 % interval over the seeds

    py src/sim/replicate.py --label surge-baseline --days 30 --warmup 12.5 --reps 4 --seed 2 --containers nhpp
        --no-validation --event traffic_surge:day=14,days=3,factor=3,classes=sea_going
"""

from __future__ import annotations

import argparse
import json
import logging
import math
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "results" / "replications"
sys.path.insert(0, str(ROOT / "src" / "sim"))
from provenance import code_label, code_version          # noqa: E402  (the code each run is made with)
STEP_MIN = 5.0
PER_CLASS = ("n", "hours_in_area_mean", "anchored_h_mean", "wait_clearance_h_mean", "lock_queue_h_mean",
             "in_lock_h_mean", "at_berth_h_mean", "sailing_h_mean")


def flatten(summary):
    """The numbers of a run's summary as one flat row."""
    row = {k: summary[k] for k in ("ships_generated", "ships_finished_after_warmup", "still_in_area",
                                   "removed_infeasible", "anchored_mean") if k in summary}
    for cls, d in summary.get("per_class", {}).items():
        for k in PER_CLASS:
            if k in d:
                row[f"{cls}.{k}"] = d[k]
    for group in ("utilisation_mean", "release_valves", "silent", "containers", "locks"):
        for k, v in (summary.get(group) or {}).items():
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                row[f"{group}.{k}"] = v
    for k, v in (summary.get("waiting") or {}).items():  # the whole wait, by state and by reason (engine.waiting_summary)
        for kk, vv in (v.items() if isinstance(v, dict) else [(None, v)]):
            if isinstance(vv, (int, float)) and not isinstance(vv, bool):
                row[f"waiting.{k}" + (f".{kk}" if kk is not None else "")] = vv
    jam = summary.get("jam") or {}                     # ships stuck under way (engine.jam_summary): flag 1 = look first
    for k, v in jam.items():
        if isinstance(v, (int, float)):
            row[f"jam.{k}"] = int(v) if isinstance(v, bool) else v
    for k, v in (summary.get("pilots") or {}).items():  # the pilots on duty and called in (MODEL.md §13.1)
        for kk, vv in (v.items() if isinstance(v, dict) else [(None, v)]):
            if isinstance(vv, (int, float)) and not isinstance(vv, bool) and vv == vv:
                row[f"pilots.{k}" + (f".{kk}" if kk is not None else "")] = vv
    em = summary.get("emissions") or {}                # fuel and exhaust after the warm-up (MODEL.md §17.1), tonnes
    for group in ("after_warmup_per_day", "after_warmup_fuel_by_activity_t"):
        for k, v in (em.get(group) or {}).items():
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                row[f"emissions.{group}.{k}"] = v
    v = summary.get("vts") or {}                       # the VTS strategy: what it did, changed and had refused
    for k in ("cleared", "cleared_without_pilot", "restrictions_made"):
        if k in v:
            row[f"vts.{k}"] = v[k]
    for group in ("rejected", "overrides"):
        for k, n in (v.get(group) or {}).items():
            row[f"vts.{group}.{k}"] = n
    return row


def parse_options(items):
    """["key=value", ...] -> {key: value}, each value read as JSON where it can be (as pipeline.parse_options)."""
    out = {}
    for item in items or ():
        key, sep, value = str(item).partition("=")
        if not sep or not key.strip():
            raise SystemExit(f"--vts-option is KEY=VALUE, not {item!r}")
        try:
            out[key.strip()] = json.loads(value)
        except json.JSONDecodeError:
            out[key.strip()] = value
    return out


def apply_overrides(items):
    """Constants of the model set for this run: "module.NAME=json" replaces one, "module.NAME+=json" updates a
    dict (locks.OPERATING_MIN+={"Hansweert west": 15}). For runs that take one calibrated value out at a time and
    are compared with the baseline on the same seeds; the overrides are kept in config.json."""
    import importlib

    for item in items or []:
        target, value = item.split("=", 1)
        module, name = target.rstrip("+").rsplit(".", 1)
        m, v = importlib.import_module(module), json.loads(value)
        if not hasattr(m, name):
            raise SystemExit(f"--set: {module} has no {name}")
        if target.endswith("+"):
            getattr(m, name).update(v)
        else:
            setattr(m, name, v)


def full_speed():
    """Ask Windows not to run this worker as background work (EcoQoS). With the system's default, on a hybrid CPU,
    replications started in the background ran on the efficiency cores at about a quarter of the speed (sets 201-204,
    2026-11-26). Nothing elsewhere."""
    if sys.platform != "win32":
        return
    try:
        import ctypes
        import ctypes.wintypes as wt

        class State(ctypes.Structure):
            _fields_ = [("Version", wt.ULONG), ("ControlMask", wt.ULONG), ("StateMask", wt.ULONG)]

        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        k32.GetCurrentProcess.restype = wt.HANDLE
        k32.SetProcessInformation.argtypes = [wt.HANDLE, ctypes.c_int, ctypes.c_void_p, wt.DWORD]
        s = State(1, 0x1, 0)                   # PROCESS_POWER_THROTTLING_EXECUTION_SPEED: controlled, off
        k32.SetProcessInformation(k32.GetCurrentProcess(), 4, ctypes.byref(s), ctypes.sizeof(s))
    except Exception:                          # noqa: BLE001  (an older Windows: run as it is)
        pass


def done_row(seed, out):
    """The row and series of a replication saved before (--resume), or None when it did not finish its run."""
    out = Path(out)
    if not (out / "summary.json").is_file() or not (out / "timeseries.csv").is_file():
        return None
    summary = json.loads((out / "summary.json").read_text())
    measured = json.loads((out / "validation.json").read_text()) if (out / "validation.json").is_file() else {}
    held = json.loads((out / "validation_holdout.json").read_text()) if (out / "validation_holdout.json").is_file() else {}
    series = pd.read_csv(out / "timeseries.csv")["ships"].to_numpy()
    return ({"seed": seed, "wall_s": None, "code": code_label(summary.get("code")), **flatten(summary),
             **{f"v.{k}": v for k, v in measured.items()},
             **{f"h.{k}": v for k, v in held.items()}}, series)


def one(job):
    """One replication (a worker process): run, save the small outputs, return its row and its series."""
    cfg, seed, out = job
    full_speed()
    sys.path.insert(0, str(ROOT / "src" / "sim"))
    import engine

    apply_overrides(cfg.get("set"))
    logging.basicConfig(level=logging.WARNING, format="%(message)s")
    t0 = time.time()
    sim = engine.Simulation(start=cfg["start"], days=cfg["days"], seed=seed, delays=cfg["delays"],
                            warmup_days=cfg["warmup"], background=cfg["background"], weather_mode=cfg["weather"],
                            container_mode=cfg["containers"], container_rate=cfg["container_rate"],
                            bunching=cfg["bunching"], routing=cfg["routing"], checks=cfg["checks"],
                            vts=cfg.get("vts", "baseline"), vts_options=cfg.get("vts_options"),
                            background_rate=cfg.get("background_rate"), pilots=cfg.get("pilots") or "fixed",
                            events=cfg.get("events") or None)
    sim.run(progress_hours=1e9)
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    ships = sim.ship_table()
    ships.to_csv(out / "ships.csv", index=False)
    series = pd.DataFrame(sim.series)
    series.to_csv(out / "timeseries.csv", index=False)
    summary = sim.summary(ships)
    (out / "summary.json").write_text(json.dumps(summary, indent=2, default=str))
    code = code_label(summary.get("code"))
    if cfg.get("no_validation"):                 # a comparison of strategies reads the summary only
        sim.positions.close()
        return {"seed": seed, "wall_s": round(time.time() - t0), "code": code, **flatten(summary)}, series["ships"].to_numpy()
    # the numbers that are set against the AIS record (validate.py), measured the way the record is
    import validate
    until = cfg.get("measure_until")
    # the fixes are built once, from a day before the warm-up ends, for both windows (the largest thing a
    # replication holds: built over the whole run, twice, it took two workers to the edge of a 16 GB machine)
    tr = validate.model_tracks(sim, min([sim.warmup_min] + [cfg["holdout"][0] * 1440.0] if cfg.get("holdout") else [sim.warmup_min]))
    sim.positions.close()                        # the positions file is not needed any more
    measured = validate.simulated(sim, ships, t1=None if until is None else until * 1440.0, tr=tr)
    (out / "validation.json").write_text(json.dumps(measured, indent=1))
    held = {}
    if cfg.get("holdout"):                       # a second window of the run: the days held out of the fit
        held = validate.simulated(sim, ships, *(d * 1440.0 for d in cfg["holdout"]), tr=tr)
        (out / "validation_holdout.json").write_text(json.dumps(held, indent=1))
    return ({"seed": seed, "wall_s": round(time.time() - t0), "code": code, **flatten(summary),
             **{f"v.{k}": v for k, v in measured.items()},
             **{f"h.{k}": v for k, v in held.items()}}, series["ships"].to_numpy())


def interval(values, level=0.95):
    """Mean, standard deviation and the half-width of the confidence interval of the mean (Student's t)."""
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


def welch(series, window_steps):
    """Welch's procedure on the ships in the area. series: (replications, steps). Returns the mean per step,
    its moving average (window_steps each side, shorter at the ends) and the suggested warm-up in steps (None
    when the curve never settles)."""
    mean = np.asarray(series, dtype=float).mean(axis=0)
    n = len(mean)
    c = np.r_[0.0, np.cumsum(mean)]
    lo = np.maximum(np.arange(n) - window_steps, 0)
    hi = np.minimum(np.arange(n) + window_steps + 1, n)
    smooth = (c[hi] - c[lo]) / (hi - lo)
    tail = smooth[n // 2:]
    level, band = float(tail.mean()), max(2.0 * float(tail.std()), 0.05 * float(tail.mean()))
    inside = np.flatnonzero(np.abs(smooth - level) <= band)
    first = int(inside[0]) if len(inside) else None
    return mean, smooth, (first if first is not None and first < n // 2 else None)


def new_folder(label, vts="baseline"):
    """results/replications/<label>/, as pipeline.new_folder names runs: the label is the id (refused when it is
    already used), or rep-<strategy>-<date>-<time> without one. Not a numbered sequence, so replications made on
    different branches merge without conflicts (those from before this keep their 0001_... names)."""
    from pipeline import new_folder as make
    try:
        return make(OUT, label, f"rep-{vts}")
    except ValueError as e:
        raise SystemExit(str(e))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--label", default="")
    p.add_argument("--reps", type=int, default=5, help="replications")
    p.add_argument("--seed", type=int, default=1, help="seed of the first replication; the others follow it")
    p.add_argument("--workers", type=int, default=2, help="replications run at once (each holds its own graph)")
    p.add_argument("--start", default="2026-10-21 00:00")
    p.add_argument("--days", type=float, default=14.0, help="simulated days, warm-up included")
    p.add_argument("--warmup", type=float, default=2.0, help="days whose ships are left out of the statistics")
    p.add_argument("--no-delays", action="store_true")
    p.add_argument("--no-background", action="store_true")
    p.add_argument("--weather", choices=("bootstrap", "replay"), default="bootstrap")
    p.add_argument("--containers", choices=("replay", "weeks", "nhpp"), default="weeks")
    p.add_argument("--container-rate", type=float, default=1.0)
    p.add_argument("--no-bunching", action="store_true")
    p.add_argument("--pilots", choices=("fixed", "standard", "elastic", "scarce"), default="standard",
                   help="the pilots on duty (docs/MODEL.md, 13.1): fixed (every pilot of the AIS-sized pool on duty), standard "
                        "(a roster and on-call pilots up to that pool), elastic (no cap on the on-call pilots), scarce "
                        "(the roster alone)")
    p.add_argument("--background-rate", type=float, default=None,
                   help="multiply the arrival rate of the other traffic (default: generator.BACKGROUND_RATE_FACTOR, 1)")
    p.add_argument("--routing", choices=("lanes", "shortest"), default="lanes")
    p.add_argument("--checks", action="store_true", help="check the model's invariants every step (slower)")
    p.add_argument("--no-validation", action="store_true",
                   help="leave out the validation numbers (v.*, validation.json): the tracks they are measured on are "
                        "the largest thing a replication holds, and a comparison of strategies does not read them")
    p.add_argument("--measure-until", type=float, help="day of the run at which the validation numbers (v.*) end; default: its end")
    p.add_argument("--holdout", type=float, nargs=2, metavar=("FROM", "TO"),
                   help="days of the run measured as a second window (h.*: validate.py compare --prefix h.)")
    p.add_argument("--resume", action="store_true", help="reuse the folder of --label; seeds already done are kept")
    p.add_argument("--vts", default="baseline",
                   help="the VTS strategy: a name from src/strategies, module:Class or file.py:Class (docs/VTS_API.md)")
    p.add_argument("--vts-option", action="append", default=[], metavar="KEY=VALUE",
                   help="an option for the strategy (VALUE read as JSON where it can be); may be given several times")
    p.add_argument("--set", action="append", default=[], metavar="module.NAME=json",
                   help="set a constant of the model for this run (apply_overrides); may be given several times")
    p.add_argument("--event", action="append", default=[], metavar="KIND:KEY=VALUE,...",
                   help="an event of the run (sim/scenario_events.py): traffic_surge, pilots_off, storm, lock_out, e.g. "
                        "pilots_off:day=14,hours=36; may be given several times. Each seed's twin (the run without the "
                        "events) runs beside it, and resilience.csv is written")
    p.add_argument("--no-twin", action="store_true", help="with --event: no twins (and no resilience.csv)")
    a = p.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    log = logging.getLogger("replicate")
    from scenario_events import label as event_label, parse_all as parse_events
    try:
        events = parse_events(a.event)
    except ValueError as e:
        raise SystemExit(f"--event: {e}")
    cfg = {"label": a.label, "reps": a.reps, "seed": a.seed, "start": a.start, "days": a.days, "warmup": a.warmup,
           "delays": not a.no_delays, "background": not a.no_background, "weather": a.weather,
           "containers": a.containers, "container_rate": a.container_rate, "bunching": not a.no_bunching,
           "routing": a.routing, "checks": a.checks, "measure_until": a.measure_until, "holdout": a.holdout, "set": a.set,
           "vts": a.vts, "vts_options": parse_options(a.vts_option), "background_rate": a.background_rate,
           "pilots": a.pilots, "events": events,
           "no_validation": a.no_validation, "code": code_version()}
    if a.resume and a.label and (OUT / a.label / "config.json").is_file():
        out = OUT / a.label
        old = json.loads((out / "config.json").read_text())
        # (a folder made before the pilot presets ran with every pilot on duty)
        differ = [k for k in cfg if k not in ("reps", "seed", "no_validation", "code")
                  and old.get(k, "fixed" if k == "pilots" else cfg[k]) != cfg[k]]
        if differ:
            raise SystemExit(f"--resume: {out.name} was made with other settings ({', '.join(differ)})")
        if code_label(old.get("code")) != code_label(cfg["code"]):
            log.warning("--resume: %s was set up with code %s, this is %s: the seeds kept and those run now may not be "
                        "comparable (replications.csv, column code)", out.name, code_label(old.get("code")),
                        code_label(cfg["code"]))
    else:
        out = new_folder(a.label, a.vts)
    (out / "config.json").write_text(json.dumps(cfg, indent=2))
    seeds = [a.seed + i for i in range(a.reps)]
    log.info("%d replications of %.1f days (seeds %d-%d), %d at once -> %s", a.reps, a.days, seeds[0], seeds[-1], a.workers, out)
    twins = bool(events) and not a.no_twin
    twin_cfg = {**cfg, "events": []}
    for e in events:
        log.info("event: %s", event_label(e))
    if twins:
        (out / "twin").mkdir(exist_ok=True)
        (out / "twin" / "config.json").write_text(json.dumps(twin_cfg, indent=2))
        log.info("each seed's twin (no events) runs beside it -> %s", out / "twin")
        if a.workers < 2:
            log.warning("--workers %d: the twins run after their event runs, not beside them", a.workers)
    t0 = time.time()
    rows, series, twin_rows = [], [], []
    jobs = []                                    # (kind, seed, job): each seed's twin right after it, so they run together
    for seed in seeds:
        old = done_row(seed, out / f"rep_{seed}") if a.resume else None
        if old is None:
            jobs.append(("event" if events else "run", seed, (cfg, seed, str(out / f"rep_{seed}"))))
        else:
            rows.append(old[0])
            series.append(old[1])
            log.info("  seed %d kept from before", seed)
        if twins:
            old = done_row(seed, out / "twin" / f"rep_{seed}") if a.resume else None
            if old is None:
                jobs.append(("twin", seed, (twin_cfg, seed, str(out / "twin" / f"rep_{seed}"))))
            else:
                twin_rows.append(old[0])
                log.info("  seed %d (twin) kept from before", seed)
    with ProcessPoolExecutor(max_workers=max(1, min(a.workers, len(jobs) or 1))) as pool:
        for (kind, seed, _), (row, s) in zip(jobs, pool.map(one, [j for _, _, j in jobs])):
            if kind == "twin":
                twin_rows.append(row)
            else:
                rows.append(row)
                series.append(s)
            log.info("  seed %d%s done in %d s", seed, " (twin)" if kind == "twin" else "", row["wall_s"])
    order = sorted(range(len(rows)), key=lambda i: rows[i]["seed"])
    rows, series = [rows[i] for i in order], [series[i] for i in order]
    reps = pd.DataFrame(rows)
    reps.to_csv(out / "replications.csv", index=False)
    codes = sorted({str(c) for c in reps.get("code", pd.Series(dtype=object))})
    if len(codes) > 1:
        log.warning("the replications were made with different code (%s): the set mixes them, see replications.csv",
                    ", ".join(codes))
    results = pd.DataFrame({k: interval(reps[k].dropna()) for k in reps.columns
                            if k not in ("seed", "wall_s", "code")}).T
    results.index.name = "result"
    results.to_csv(out / "results.csv")

    n = min(len(s) for s in series)
    series = np.vstack([s[:n] for s in series])
    mean, smooth, warm = welch(series, int(12 * 60 / STEP_MIN))
    days = np.arange(n) * STEP_MIN / 1440
    w = pd.DataFrame({"day": days.round(4), **{f"seed_{s}": series[i] for i, s in enumerate(seeds)},
                      "mean": mean.round(2), "moving_average": smooth.round(2)})
    w.to_csv(out / "warmup.csv", index=False)
    suggested = None if warm is None else math.ceil(warm * STEP_MIN / 1440 * 2) / 2
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        fig, ax = plt.subplots(figsize=(9, 4.5))
        for i in range(len(seeds)):
            ax.plot(days, series[i], color="0.8", lw=0.6)
        ax.plot(days, mean, color="0.45", lw=0.8, label="mean of the replications")
        ax.plot(days, smooth, color="C0", lw=2, label="moving average (1 day)")
        ax.axvline(a.warmup, color="C3", ls="--", label=f"warm-up used ({a.warmup:g} d)")
        if suggested is not None:
            ax.axvline(suggested, color="C2", ls=":", label=f"suggested ({suggested:g} d)")
        ax.set_xlabel("day")
        ax.set_ylabel("ships in the area")
        ax.legend(frameon=False)
        fig.tight_layout()
        fig.savefig(out / "warmup.png", dpi=130)
    except ImportError:
        log.info("matplotlib not installed: no warmup.png (warmup.csv has the numbers)")

    log.info("\n%d replications in %.0f min. 95 %% confidence intervals:", len(reps), (time.time() - t0) / 60)
    show = ["anchored_mean", "removed_infeasible"] + [k for k in results.index if k.endswith("hours_in_area_mean")
                                                      or k.startswith("release_valves") or k.startswith("containers.")]
    for k in show:
        if k in results.index and results.loc[k, "mean"] is not None:
            r = results.loc[k]
            hw = "" if r["half_width"] is None or pd.isna(r["half_width"]) else f" +- {r['half_width']:.2f}"
            log.info("  %-42s %9.2f%s", k, r["mean"], hw)
    if suggested is None:
        log.warning("warm-up: the ships in the area never settle in the first half of the run: run longer")
    elif suggested > a.warmup:
        log.warning("warm-up: the port fills until about day %g, but --warmup is %g: run again with --warmup %g",
                    suggested, a.warmup, suggested)
    else:
        log.info("warm-up: the ships in the area settle by day %g (--warmup %g is enough)", suggested, a.warmup)
    if twins and twin_rows:
        tw = pd.DataFrame(sorted(twin_rows, key=lambda r: r["seed"]))
        tw.to_csv(out / "twin" / "replications.csv", index=False)
        tres = pd.DataFrame({k: interval(tw[k].dropna()) for k in tw.columns if k not in ("seed", "wall_s", "code")}).T
        tres.index.name = "result"
        tres.to_csv(out / "twin" / "results.csv")
        import resilience
        try:
            _, res = resilience.for_set(out)
        except SystemExit as e:
            log.warning("resilience: %s", e)
        else:
            log.info("\nwhat the events did, against the twins (resilience_results.csv; mean +- 95 %% half-width):")
            for k in ("identical_before", "excess_ship_h.all", "excess_ship_h.sea_going", "peak_excess", "recovered",
                      "recovery_h", "extra_fuel_t", "on_call_paid_h", "silent.next_call_dropped", "jam", "surge_ships"):
                if k in res.index and res.loc[k, "mean"] is not None and not pd.isna(res.loc[k, "mean"]):
                    r = res.loc[k]
                    hw = "" if r["half_width"] is None or pd.isna(r["half_width"]) else f" +- {r['half_width']:.1f}"
                    log.info("  %-34s %9.1f%s", k, r["mean"], hw)
    log.info("results in %s", out)


if __name__ == "__main__":
    main()

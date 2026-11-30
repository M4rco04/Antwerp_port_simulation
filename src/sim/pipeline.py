"""The simulation pipeline: configuration -> run folder -> simulation -> (viewer, when asked for).

A run's id is its label: its folder is results/runs/<label>/ (the label cleaned to letters, digits, ".", "_" and "-").
A run without a label is named <strategy>-<date>-<time>. A label already used is refused, never numbered: run ids are
not a sequence, so runs made on different branches with different labels merge without conflicts. (Runs from before
this, 0001 to 0051, keep their numbers.)

    config.json      the settings it was run with, and the code it was set up with (git commit, branch, changes
                     not committed: provenance.py; summary.json has the code it ran with)
    status.json      queued / running / building viewer / done / stopped / failed, with progress and timings
                     (stopped: stopped from the setup page; saved and given a viewer like a finished run)
    run.log          the simulation's log (status lines, warnings)
    ...              the simulation output (ships.csv, events.csv, positions.csv.gz, routes.json, ...)
    viewer.html      the interactive viewer (src/viz/build_viewer.py), only when the run asks for one (--viewer, or
                     the box on the setup page); a finished run's viewer can be built later:
                     py src/viz/build_viewer.py results/runs/<id>

results/runs/index.html lists all runs (generated, not kept in git). Runs are started from the setup
page (py src/ui/app.py) or from the command line:

    py src/sim/pipeline.py --days 7 --label baseline-7d --viewer
    py src/sim/engine.py --days 7                       # the same: the engine runs through the pipeline
"""

from __future__ import annotations

import argparse
from datetime import datetime
import html
import json
import logging
import re
import sys
import time
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RUNS = ROOT / "results" / "runs"
sys.path.insert(0, str(ROOT / "src" / "sim"))
sys.path.insert(0, str(ROOT / "src" / "viz"))

DEFAULTS = {
    "label": "",
    "start": "2026-10-21 00:00",       # simulated start (UTC)
    "days": 7.0,                       # simulated days, warm-up included
    "warmup": 2.0,                     # days whose ships are left out of the statistics
    "seed": 1,
    "weather": "bootstrap",            # bootstrap: real days of the same season; replay: the observed dates
    "containers": "replay",            # replay the schedule; weeks: a schedule of whole real weeks drawn at
                                       # random; nhpp: a Poisson process fitted to it
    "container_rate": 1.0,             # nhpp: multiplies the container arrival rate
    "background_rate": 1.0,            # multiplies the arrival rate of the other traffic (bulk, tankers, inland craft,
                                       # passenger ships), in every container mode
    "bunching": True,                  # nhpp: daily gamma factor (liner calls bunch)
    "delays": True,                    # replay: draw the AIS delay against the schedule
    "background": True,                # non-container traffic
    "routing": "lanes",                # lanes: hold the starboard side of the buoyed fairway; shortest: shortest path
    "vts": "baseline",                 # the VTS strategy (src/strategies, docs/VTS_API.md): a name, "module:Class"
                                       # or "path/file.py:Class"
    "vts_options": {},                 # options passed to the strategy (its constructor)
    "pilots": "standard",              # the pilots on duty (services.PILOT_PRESETS, MODEL.md §13.1): fixed (every pilot
                                       # on duty), standard (a roster and on-call pilots up to the fixed pool),
                                       # elastic (no cap on the on-call pilots), scarce (the roster alone)
    "events": [],                      # the run's events (scenario_events.py): a traffic surge, pilotage stopped, a storm,
                                       # a lock out of service, as "kind:key=value,..." or dicts
    "max_minutes": 60.0,               # stop (and save) after this much wall-clock time
    "progress_hours": 2.0,             # simulated hours between status lines
    "viewer": False,                   # build the interactive viewer at the end (large: 6 to 115 MB)
}
STOP_FILE = "stop.request"           # written by the setup page: finish the step and save (and build the viewer if asked)
NAME_CHARS = re.compile(r"[^A-Za-z0-9._-]+")
DAY_LINE = re.compile(r"day\s+([\d.]+)\s*\|")


def clean_config(cfg: dict) -> dict:
    """Defaults filled in, values of the right type, nonsense refused (ValueError)."""
    out = dict(DEFAULTS)
    out.update({k: v for k, v in (cfg or {}).items() if k in DEFAULTS and v is not None and v != ""})
    for k in ("days", "warmup", "container_rate", "background_rate", "max_minutes", "progress_hours"):
        out[k] = float(out[k])
    out["seed"] = int(out["seed"])
    for k in ("bunching", "delays", "background", "viewer"):
        out[k] = out[k] if isinstance(out[k], bool) else str(out[k]).lower() in ("1", "true", "yes", "on")
    out["label"] = str(out["label"])[:80]
    out["vts"] = str(out["vts"]).strip() or "baseline"
    if isinstance(out["vts_options"], str):
        out["vts_options"] = json.loads(out["vts_options"]) if out["vts_options"].strip() else {}
    if not isinstance(out["vts_options"], dict):
        raise ValueError("vts_options must be a dict of the strategy's options")
    import pandas as pd
    out["start"] = str(pd.Timestamp(out["start"]).strftime("%Y-%m-%d %H:%M"))
    if out["weather"] not in ("bootstrap", "replay"):
        raise ValueError("weather must be bootstrap or replay")
    if out["routing"] not in ("lanes", "shortest"):
        raise ValueError("routing must be lanes or shortest")
    sys.path.insert(0, str(ROOT / "src" / "agents"))
    from services import PILOT_PRESETS
    out["pilots"] = str(out["pilots"]).strip().lower()
    if out["pilots"] not in PILOT_PRESETS:
        raise ValueError(f"pilots must be one of {', '.join(PILOT_PRESETS)}")
    if out["containers"] not in ("replay", "weeks", "nhpp"):
        raise ValueError("containers must be replay, weeks or nhpp")
    if not out["days"] > 0:
        raise ValueError("days must be above 0")
    if not 0 <= out["warmup"] < out["days"]:
        raise ValueError("the warm-up must be shorter than the run")
    if not 0 < out["container_rate"] <= 5:
        raise ValueError("container rate must be between 0 and 5")
    if not 0 < out["background_rate"] <= 5:
        raise ValueError("other traffic rate must be between 0 and 5")
    if out["max_minutes"] <= 0:
        raise ValueError("max minutes must be positive")
    from scenario_events import parse_all as parse_events
    events = out["events"]
    if isinstance(events, str):
        events = [s for s in events.splitlines() if s.strip()]
    out["events"] = parse_events(events)       # ValueError for an event that makes no sense
    for e in out["events"]:
        if e["day"] >= out["days"]:
            raise ValueError(f"event {e['kind']} starts on day {e['day']:g}, after the run's {out['days']:g} days")
    return out


# ---------------------------------------------------------------------------------------------
# run folders

def run_name(label, fallback="run"):
    """A folder name from a label: letters, digits, ".", "_" and "-" kept, anything else one "-"; at most 80
    characters. An empty label gives <fallback>-<date>-<time>."""
    name = NAME_CHARS.sub("-", str(label or "").strip()).strip("-.")[:80]
    return name or f"{NAME_CHARS.sub('-', fallback).strip('-.') or 'run'}-{datetime.now():%Y%m%d-%H%M%S}"


def new_folder(parent: Path, label, fallback="run") -> Path:
    """Create parent/<run_name(label)>. A label already used is refused (ValueError); an automatic name that is taken
    (two runs in the same second) gets -2, -3, ..."""
    parent.mkdir(parents=True, exist_ok=True)
    name = run_name(label, fallback)
    path, k = parent / name, 2
    while True:
        try:
            path.mkdir()
            return path
        except FileExistsError:
            if str(label or "").strip():
                raise ValueError(f"the label {name!r} is already used in {parent.name}: choose another one")
            path, k = parent / f"{name}-{k}", k + 1


def run_ids():
    """The ids of every run folder (a folder with a config.json), oldest first by creation."""
    if not RUNS.is_dir():
        return []
    found = [p for p in RUNS.iterdir() if p.is_dir() and (p / "config.json").is_file()]
    return [p.name for p in sorted(found, key=lambda p: (read_status(p).get("created") or "", p.name))]


def new_run(cfg: dict) -> Path:
    """Create the run's folder (named by its label) with its config and a queued status; returns its path."""
    path = new_folder(RUNS, cfg.get("label"), cfg.get("vts") or "run")
    from provenance import code_version
    cfg = {**cfg, "code": code_version()}      # the code when it was set up (summary.json: when it ran)
    (path / "config.json").write_text(json.dumps(cfg, indent=2))
    write_status(path, state="queued", created=now_iso(), progress=0.0)
    write_index()
    return path


def now_iso():
    return time.strftime("%Y-%m-%d %H:%M:%S")


def read_status(path: Path) -> dict:
    try:
        return json.loads((path / "status.json").read_text())
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def write_status(path: Path, **fields):
    st = read_status(path)
    st.update(fields, id=path.name)
    tmp = path / "status.json.tmp"
    tmp.write_text(json.dumps(st, indent=2, default=str))
    # on Windows the replace fails while another program (the setup page, an editor, a virus scanner) has
    # status.json open: try again briefly, then skip this update rather than kill the run (the next
    # progress line writes it again)
    for attempt in range(5):
        try:
            tmp.replace(path / "status.json")
            return
        except PermissionError:
            time.sleep(0.2 * (attempt + 1))


class ProgressHandler(logging.Handler):
    """Turns the engine's status lines ("day 3.00 | ...") into status.json progress."""

    def __init__(self, path, days):
        super().__init__(logging.INFO)
        self.path, self.days, self.last = path, days, 0.0

    def emit(self, record):
        msg = record.getMessage()
        m = DAY_LINE.search(msg)
        if m:
            day = float(m.group(1))
            if time.time() - self.last > 2 or day >= self.days:
                self.last = time.time()
                write_status(self.path, progress=round(min(day / self.days, 1.0), 4), last_line=msg.strip())


# ---------------------------------------------------------------------------------------------
# running

def execute(path: Path) -> dict:
    """Run the simulation of a run folder, save its output and build its viewer."""
    cfg = clean_config(json.loads((path / "config.json").read_text()))
    root = logging.getLogger()
    fh = logging.FileHandler(path / "run.log", encoding="utf-8")
    fh.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    ph = ProgressHandler(path, cfg["days"])
    root.addHandler(fh)
    root.addHandler(ph)
    if root.level > logging.INFO or root.level == logging.NOTSET:
        root.setLevel(logging.INFO)
    t0 = time.time()
    try:
        write_status(path, state="loading", started=now_iso(), progress=0.0, error=None)
        import engine
        sim = engine.Simulation(cfg["start"], cfg["days"], cfg["seed"], cfg["delays"], cfg["warmup"], cfg["background"],
                                weather_mode=cfg["weather"], container_mode=cfg["containers"],
                                container_rate=cfg["container_rate"], bunching=cfg["bunching"], routing=cfg["routing"],
                                vts=cfg["vts"], vts_options=cfg["vts_options"], background_rate=cfg["background_rate"],
                                pilots=cfg.get("pilots") or "fixed",     # a run queued before the presets: fixed
                                events=cfg.get("events") or None)
        write_status(path, state="running")
        stop = path / STOP_FILE
        sim.run(cfg["progress_hours"], cfg["max_minutes"], should_stop=stop.exists)
        manual = sim.stop_reason == "stopped manually"
        write_status(path, state="saving", progress=round(min(sim.t / 1440 / cfg["days"], 1.0), 4) if manual else 1.0)
        summary = sim.save(path)
        viewer = size = None
        if cfg.get("viewer"):
            write_status(path, state="building viewer")
            import build_viewer
            viewer, size = build_viewer.build(path)
        keep = ("days", "stopped_early", "stop_reason", "ships_generated", "ships_finished_after_warmup", "still_in_area",
                "removed_infeasible", "anchored_mean")
        stop.unlink(missing_ok=True)
        write_status(path, state="stopped" if manual else "done", finished=now_iso(), wall_s=round(time.time() - t0),
                     note=f"stopped manually at day {sim.t / 1440:.2f} of {cfg['days']:g}; everything up to then is saved" if manual else None,
                     viewer=viewer.name if viewer else None, viewer_mb=round(size / 1e6, 1) if size else None,
                     summary={k: summary.get(k) for k in keep})
        logging.getLogger("pipeline").info("run %s done in %.0f s: %s", path.name, time.time() - t0,
                                           path / viewer.name if viewer else path)
        return summary
    except Exception as e:                                   # the run fails, the folder says why
        logging.getLogger("pipeline").error("run %s failed: %s", path.name, e)
        (path / "error.txt").write_text(traceback.format_exc())
        write_status(path, state="failed", finished=now_iso(), wall_s=round(time.time() - t0), error=str(e))
        raise
    finally:
        root.removeHandler(fh)
        root.removeHandler(ph)
        fh.close()
        write_index()


def run(cfg: dict) -> Path:
    """New run folder for these settings, run it, return the folder."""
    path = new_run(clean_config(cfg))
    execute(path)
    return path


# ---------------------------------------------------------------------------------------------
# the list of runs

def list_runs():
    out = []
    for name in reversed(run_ids()):
        p = RUNS / name
        try:
            cfg = json.loads((p / "config.json").read_text())
        except (FileNotFoundError, json.JSONDecodeError):
            cfg = {}
        out.append({"id": p.name, "config": cfg, "status": read_status(p),
                    "viewer": (p / "viewer.html").is_file()})
    return out


def write_index():
    """results/runs/index.html: every run with its settings, state and a link to its viewer."""
    RUNS.mkdir(parents=True, exist_ok=True)
    rows = []
    for r in list_runs():
        c, s = r["config"], r["status"]
        sm = s.get("summary") or {}
        link = f'<a href="{html.escape(r["id"])}/viewer.html">open viewer</a>' if r["viewer"] else ""
        rows.append(f"<tr><td>{html.escape(r['id'])}</td><td>{html.escape(s.get('state', ''))}</td>"
                    f"<td>{html.escape(str(c.get('start', '')))}</td><td>{c.get('days', '')}</td><td>{c.get('seed', '')}</td>"
                    f"<td>{html.escape(str(c.get('containers', '')))}</td><td>{html.escape(str(c.get('vts', 'baseline')))}</td>"
                    f"<td>{sm.get('ships_generated', '')}</td>"
                    f"<td>{s.get('created', '')}</td><td>{link}</td></tr>")
    page = ("<!doctype html><meta charset='utf-8'><title>Simulation runs</title>"
            "<style>body{font:14px system-ui,sans-serif;margin:24px}table{border-collapse:collapse}"
            "td,th{padding:4px 10px;border-bottom:1px solid #ddd;text-align:left}</style>"
            "<h1>Simulation runs</h1><p>Start new runs from the setup page: <code>py src/ui/app.py</code></p>"
            "<table><tr><th>Run</th><th>State</th><th>Start</th><th>Days</th><th>Seed</th>"
            "<th>Containers</th><th>VTS</th><th>Ships</th><th>Created</th><th></th></tr>" + "".join(rows) + "</table>")
    (RUNS / "index.html").write_text(page, encoding="utf-8")


# ---------------------------------------------------------------------------------------------

def parse_options(items):
    """["key=value", ...] -> {key: value}, each value read as JSON where it can be (numbers, lists, true/false)."""
    out = {}
    for item in items or ():
        key, sep, value = str(item).partition("=")
        if not sep or not key.strip():
            raise ValueError(f"a strategy option is KEY=VALUE, not {item!r}")
        try:
            out[key.strip()] = json.loads(value)
        except json.JSONDecodeError:
            out[key.strip()] = value
    return out


def parser():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--label", default=DEFAULTS["label"],
                   help="the run's id and folder name (results/runs/<label>); must be new. Default: <strategy>-<date>-<time>")
    p.add_argument("--start", default=DEFAULTS["start"])
    p.add_argument("--days", type=float, default=DEFAULTS["days"])
    p.add_argument("--warmup", type=float, default=DEFAULTS["warmup"])
    p.add_argument("--seed", type=int, default=DEFAULTS["seed"])
    p.add_argument("--no-delays", action="store_true", help="containers berth at their scheduled time")
    p.add_argument("--no-background", action="store_true")
    p.add_argument("--weather", choices=("bootstrap", "replay"), default=DEFAULTS["weather"],
                   help="weather: real days of the same season drawn at random, or the observed dates")
    p.add_argument("--containers", choices=("replay", "weeks", "nhpp"), default=DEFAULTS["containers"],
                   help="container ships: replay the schedule, a schedule of whole real weeks drawn at random "
                        "(any run length), or a Poisson process fitted to it")
    p.add_argument("--container-rate", type=float, default=DEFAULTS["container_rate"],
                   help="nhpp: multiply the fitted container arrival rate (scenarios)")
    p.add_argument("--no-bunching", action="store_true", help="nhpp: plain Poisson, without the daily gamma factor")
    p.add_argument("--background-rate", type=float, default=DEFAULTS["background_rate"],
                   help="multiply the arrival rate of the other traffic (bulk, tankers, inland craft, passenger ships)")
    p.add_argument("--routing", choices=("lanes", "shortest"), default=DEFAULTS["routing"],
                   help="lanes: ships hold the starboard side of the buoyed fairway; shortest: the shortest allowed path")
    p.add_argument("--vts", default=DEFAULTS["vts"],
                   help="the VTS strategy: a name from src/strategies, module:Class or file.py:Class (docs/VTS_API.md)")
    p.add_argument("--vts-option", action="append", default=[], metavar="KEY=VALUE",
                   help="an option for the strategy (VALUE read as JSON where it can be); may be given several times")
    p.add_argument("--pilots", choices=("fixed", "standard", "elastic", "scarce"), default=DEFAULTS["pilots"],
                   help="the pilots on duty: fixed (every pilot of the AIS-sized pool on duty), standard (a roster and "
                        "on-call pilots up to that pool), elastic (on-call pilots without a cap), scarce (the roster alone)")
    p.add_argument("--event", action="append", default=[], metavar="KIND:KEY=VALUE,...",
                   help="an event of the run (sim/scenario_events.py): traffic_surge, pilots_off, storm, lock_out, e.g. "
                        "storm:day=14,hours=24,bft=9; may be given several times")
    p.add_argument("--progress-hours", type=float, default=DEFAULTS["progress_hours"], help="simulated hours between status lines")
    p.add_argument("--max-minutes", type=float, default=DEFAULTS["max_minutes"], help="stop (and save) after this much wall-clock time")
    p.add_argument("--run-dir", type=Path, help="run an existing, queued run folder (used by the setup page)")
    p.add_argument("--viewer", action="store_true", help="build the interactive viewer at the end (large files)")
    p.add_argument("--open", action="store_true", help="build the viewer and open it when the run is done")
    return p


def main():
    a = parser().parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    if a.run_dir:
        path = a.run_dir
        execute(path)
    else:
        cfg = {"label": a.label, "start": a.start, "days": a.days, "warmup": a.warmup, "seed": a.seed,
               "weather": a.weather, "containers": a.containers, "container_rate": a.container_rate,
               "bunching": not a.no_bunching, "delays": not a.no_delays, "background": not a.no_background,
               "background_rate": a.background_rate,
               "routing": a.routing, "vts": a.vts, "vts_options": parse_options(a.vts_option), "pilots": a.pilots,
               "events": a.event,
               "max_minutes": a.max_minutes, "progress_hours": a.progress_hours, "viewer": a.viewer or a.open}
        try:
            path = new_run(clean_config(cfg))
        except ValueError as e:
            raise SystemExit(str(e))
        logging.getLogger("pipeline").info("run %s: %s", path.name, path)
        execute(path)
    viewer = path / "viewer.html"
    print(f"run {path.name}: {viewer if viewer.is_file() else path}")
    if a.open and viewer.is_file():
        import webbrowser
        webbrowser.open((path / "viewer.html").resolve().as_uri())


if __name__ == "__main__":
    main()

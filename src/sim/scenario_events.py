"""Events of a run: a surge of traffic, or a disruption the port did not choose (docs/strategies/surge_and_disruption_scenarios.md).

An event is an input of the run, like the traffic factors: the engine applies it alike for every VTS strategy, and no
strategy can lift it. It is given as text, on the command line (pipeline.py / replicate.py --event, repeatable):

    traffic_surge:day=14,days=3,factor=3,classes=sea_going      arrivals x factor for the days given
    pilots_off:day=14,hours=36,zones=sea+river+dock               no pilot takes a new job (pilots on board finish)
    storm:day=14,hours=24,bft=9                                   the weather of those hours replaced by a storm
    lock_out:day=14,hours=48,lock=Berendrecht                     a lock out of service (no ship goes in)

`day` is the day of the run it starts on (from the run's start, warm-up included); `hours` or `days` its length.
Lists are joined by "+". What each event does:

traffic_surge  In its window the generator draws, besides the usual arrivals, extra ones at (factor - 1) x the same
               rate (hour of day, weekday, daily factor), from two random streams of their own (when, what) and with
               ids from generator.SURGE_ID_FROM. Every ship of the run without the event is then also in the run with it, the
               same ship at the same minute (common random numbers). classes: class names or "sea_going" (container
               ships, bulk and general cargo ships, tankers: the cargo ships under pilotage), "inland", "all".
               Container ships only in --containers nhpp (the replay and weeks modes cannot be scaled). ramp_h:
               hours over which the factor rises from 1 and falls back (0: a step).
pilots_off     From its start, no pilot of the zones takes a new job, is booked for one inside the window or is
               called in (services.PilotPool.suspend); pilots on board finish their voyage. Known when it starts,
               not before: a strike called at short notice, or boarding stopped.
storm          The hours of the window get a storm of `bft` (the middle of that Beaufort force), gusts of gust_ms
               (default 1.35 x the wind), wind from `direction` and a low of pressure_hpa, ramped in and out over
               ramp_h on either side (the weather is never made calmer than it was). Every weather rule then applies
               as it is (agents/weather_gates.py: no boarding at sea from 8 Bft, no sea-going start from 9, the ULCV
               limits, cranes stopped in gusts) and the storm surge of the water follows from wind and pressure (the
               weather is set before the water levels are). A storm is forecast: view.weather(minute) shows it ahead.
lock_out       From its start the lock takes no ship in; a lockage under way is finished and its ships let out. A
               ship that comes to its waiting place, or waits there, goes on by another lock where one leads where it
               is going (the other of a pair, or of the complex), else it waits. New routes keep off it.

Every event is in summary.json (events), events.csv (event_start, event_end), timeseries.csv (column event: the
kinds in force) and, once it has started, in View.events() with its end.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

SEA_GOING = ("container", "bulk_general", "tanker")
INLAND = ("inland_cargo", "inland_tanker")
CLASSES = SEA_GOING + INLAND + ("passenger",)
GROUPS = {"sea_going": SEA_GOING, "inland": INLAND, "all": CLASSES}
ZONES = ("sea", "river", "dock")
STORM_GUST_FACTOR = 1.35           # gust over the 10-minute wind in a storm (assumed)
BFT_LOWER_MS = (0.0, 0.3, 1.6, 3.4, 5.5, 8.0, 10.8, 13.9, 17.2, 20.8, 24.5, 28.5, 32.7, 36.0)

# kind -> (default length, {key: default}); a key with default None must be given
KINDS = {
    "traffic_surge": ({"days": 3.0}, {"factor": 3.0, "classes": "sea_going", "ramp_h": 0.0}),
    "pilots_off": ({"hours": 36.0}, {"zones": "sea+river+dock"}),
    "storm": ({"hours": 24.0}, {"bft": 9, "gust_ms": None, "direction": 270.0, "pressure_hpa": 980.0, "ramp_h": 3.0}),
    "lock_out": ({"hours": 48.0}, {"lock": None}),
}
OPTIONAL = {"gust_ms"}             # keys whose None is a value (worked out), not a missing one


def _value(text):
    text = text.strip()
    try:
        return int(text)
    except ValueError:
        try:
            return float(text)
        except ValueError:
            return text


def parse(spec):
    """'kind:key=value,...' (or a dict of the same) -> the event as a dict with every key filled in. ValueError for
    an unknown kind or key, a missing value or one out of range."""
    if isinstance(spec, dict):
        d = dict(spec)
        kind = str(d.pop("kind", "")).strip()
        raw = d
    else:
        kind, _, rest = str(spec).partition(":")
        kind = kind.strip()
        raw = {}
        for item in filter(None, (s.strip() for s in rest.split(","))):
            key, sep, value = item.partition("=")
            if not sep or not key.strip():
                raise ValueError(f"event {spec!r}: {item!r} is not key=value")
            raw[key.strip()] = _value(value)
    if kind not in KINDS:
        raise ValueError(f"event kind {kind!r}: one of {', '.join(KINDS)}")
    length, keys = KINDS[kind]
    allowed = {"day", "hours", "days"} | set(keys)
    bad = sorted(set(raw) - allowed)
    if bad:
        raise ValueError(f"event {kind}: unknown {', '.join(bad)} (it takes {', '.join(sorted(allowed))})")
    if "day" not in raw:
        raise ValueError(f"event {kind}: day= (the day of the run it starts on) is missing")
    ev = {"kind": kind, "day": float(raw["day"])}
    if "hours" in raw and "days" in raw:
        raise ValueError(f"event {kind}: hours= or days=, not both")
    if "hours" in raw:
        ev["hours"] = float(raw["hours"])
    elif "days" in raw:
        ev["hours"] = 24.0 * float(raw["days"])
    else:
        ev["hours"] = length.get("hours", 24.0 * length.get("days", 1.0))
    for key, default in keys.items():
        v = raw.get(key, default)
        if v is None and key not in OPTIONAL:
            raise ValueError(f"event {kind}: {key}= is missing")
        ev[key] = v
    if ev["day"] < 0 or not ev["hours"] > 0:
        raise ValueError(f"event {kind}: day must be 0 or more and the length above 0")
    if kind == "traffic_surge":
        ev["factor"] = float(ev["factor"])
        if not 1.0 < ev["factor"] <= 10.0:
            raise ValueError("traffic_surge: factor must be above 1 and at most 10")
        ev["classes"] = "+".join(surge_classes(ev["classes"]))
        ev["ramp_h"] = float(ev["ramp_h"])
        if ev["ramp_h"] < 0 or 2 * ev["ramp_h"] > ev["hours"]:
            raise ValueError("traffic_surge: ramp_h must be between 0 and half the surge")
    elif kind == "pilots_off":
        zones = [z for z in str(ev["zones"]).split("+") if z]
        bad = [z for z in zones if z not in ZONES]
        if bad or not zones:
            raise ValueError(f"pilots_off: zones from {'+'.join(ZONES)}, not {ev['zones']!r}")
        ev["zones"] = "+".join(z for z in ZONES if z in zones)
    elif kind == "storm":
        ev["bft"] = int(ev["bft"])
        if not 8 <= ev["bft"] <= 12:
            raise ValueError("storm: bft must be 8 to 12")
        for key in ("direction", "pressure_hpa", "ramp_h"):
            ev[key] = float(ev[key])
        if ev["gust_ms"] is not None:
            ev["gust_ms"] = float(ev["gust_ms"])
        if not 0 <= ev["direction"] <= 360 or not 900 <= ev["pressure_hpa"] <= 1050 or ev["ramp_h"] < 0:
            raise ValueError("storm: direction 0-360, pressure_hpa 900-1050, ramp_h 0 or more")
    elif kind == "lock_out":
        ev["lock"] = str(ev["lock"]).strip()
    return ev


def parse_all(specs):
    return [parse(s) for s in specs or ()]


def surge_classes(text):
    out = []
    for part in str(text).split("+"):
        part = part.strip()
        if not part:
            continue
        names = GROUPS.get(part, (part,))
        for c in names:
            if c not in CLASSES:
                raise ValueError(f"traffic_surge: class {c!r}: from {', '.join(CLASSES)} or {', '.join(GROUPS)}")
            if c not in out:
                out.append(c)
    if not out:
        raise ValueError("traffic_surge: classes= names none")
    return out


def text(ev):
    """An event as the text it is given in (parse(text(ev)) == ev), for a command line."""
    return ev["kind"] + ":" + ",".join(f"{k}={v:g}" if isinstance(v, float) else f"{k}={v}"
                                       for k, v in ev.items() if k != "kind" and v is not None)


def label(ev):
    """A short name of an event, for logs and tables."""
    where = {"traffic_surge": lambda e: f"x{e['factor']:g} {e['classes']}", "pilots_off": lambda e: e["zones"],
             "storm": lambda e: f"{e['bft']} Bft", "lock_out": lambda e: e["lock"]}[ev["kind"]](ev)
    return f"{ev['kind']} {where} day {ev['day']:g} for {ev['hours']:g} h"


def storm_wind_ms(bft):
    """The middle of a Beaufort force, m/s."""
    return 0.5 * (BFT_LOWER_MS[bft] + BFT_LOWER_MS[bft + 1])


def apply_storm(hourly, start_ts, end_ts, bft=9, gust_ms=None, direction=270.0, pressure_hpa=980.0, ramp_h=3.0):
    """Put a storm into an hourly weather frame (weather.Weather.hourly), in place: full from start_ts to end_ts,
    ramped linearly over the ramp_h hours on either side (the hour d hours out at 1 - d / (ramp_h + 1) of it); never
    calmer than the weather was. Returns the hours changed."""
    wind = storm_wind_ms(bft)
    gust = STORM_GUST_FACTOR * wind if gust_ms is None else float(gust_ms)
    t = hourly.index
    ramp = pd.Timedelta(hours=ramp_h)
    hour = pd.Timedelta(hours=1)
    w = np.zeros(len(t))
    full = (t >= start_ts) & (t < end_ts)
    w[full] = 1.0
    if ramp_h > 0:
        up = (t >= start_ts - ramp) & (t < start_ts)
        w[up] = 1.0 - ((start_ts - t[up]) / hour).to_numpy(dtype=float) / (ramp_h + 1.0)
        down = (t >= end_ts) & (t < end_ts + ramp)
        w[down] = 1.0 - ((t[down] - end_ts) / hour + 1.0).to_numpy(dtype=float) / (ramp_h + 1.0)
    hit = w > 0
    if not hit.any():
        return 0
    mix = lambda col, value: np.maximum(hourly.loc[hit, col].to_numpy(dtype=float),
                                        (1 - w[hit]) * hourly.loc[hit, col].to_numpy(dtype=float) + w[hit] * value)
    hourly.loc[hit, "wind_ms"] = mix("wind_ms", wind)
    if "hourly_ms" in hourly:
        hourly.loc[hit, "hourly_ms"] = mix("hourly_ms", wind)
    hourly.loc[hit, "gust_ms"] = mix("gust_ms", gust)
    p = hourly.loc[hit, "pressure"].to_numpy(dtype=float)
    hourly.loc[hit, "pressure"] = np.minimum(p, (1 - w[hit]) * p + w[hit] * pressure_hpa)
    turn = hit & (w >= 0.5)
    hourly.loc[turn, "direction"] = float(direction)
    if "bft" in hourly:
        from weather import beaufort
        hourly["bft"] = beaufort(hourly.wind_ms)
    return int(hit.sum())


@dataclass
class Event:
    spec: dict
    start_min: float
    end_min: float
    started: bool = False
    ended: bool = False
    extra: dict = field(default_factory=dict)

    @property
    def kind(self):
        return self.spec["kind"]

    def active(self, t):
        return self.start_min <= t < self.end_min


class Scenario:
    """The events of one run, applied to its Simulation (engine.py calls it: setup, then step every step)."""

    def __init__(self, specs=None):
        self.events = [Event(ev, 1440.0 * ev["day"], 1440.0 * ev["day"] + 60.0 * ev["hours"])
                       for ev in parse_all(specs)]
        self.events.sort(key=lambda e: e.start_min)

    def __bool__(self):
        return bool(self.events)

    def of(self, kind):
        return [e for e in self.events if e.kind == kind]

    # ---------------------------------------------------------------- set-up
    def check(self, sim, container_mode):
        """Refuse what the run cannot do (ValueError): a lock it does not have, a container surge out of nhpp mode,
        an event starting after the run's end."""
        end = sim.n_steps * sim.dt_min
        for e in self.events:
            if e.start_min >= end:
                raise ValueError(f"event {label(e.spec)} starts after the run's end (day {end / 1440:g})")
            if e.kind == "lock_out" and e.spec["lock"] not in sim.locks:
                raise ValueError(f"lock_out: no lock {e.spec['lock']!r} (one of {', '.join(sorted(sim.locks))})")
            if e.kind == "traffic_surge" and "container" in e.spec["classes"].split("+") and container_mode != "nhpp":
                raise ValueError("traffic_surge of container ships needs --containers nhpp (the replay and weeks "
                                 "modes cannot be scaled)")

    def apply_weather(self, weather, start):
        """Put the storms into the run's weather (before the water levels are worked out from it)."""
        for e in self.of("storm"):
            s = e.spec
            e.extra["hours_changed"] = apply_storm(weather.hourly, start + pd.Timedelta(minutes=e.start_min),
                                                   start + pd.Timedelta(minutes=e.end_min), s["bft"], s["gust_ms"],
                                                   s["direction"], s["pressure_hpa"], s["ramp_h"])

    def surges(self):
        """(from minute, to minute, factor, classes, ramp minutes) of each traffic surge, for the generator."""
        return [(e.start_min, e.end_min, e.spec["factor"], tuple(e.spec["classes"].split("+")), 60.0 * e.spec["ramp_h"])
                for e in self.of("traffic_surge")]

    # ---------------------------------------------------------------- the run
    def step(self, sim, now):
        """Start and end the events whose minute has come (at the start of each step)."""
        for e in self.events:
            if not e.started and now >= e.start_min:
                e.started = True
                self._start(sim, e, now)
            if e.started and not e.ended and now >= e.end_min:
                e.ended = True
                self._end(sim, e, now)

    def _start(self, sim, e, now):
        s = e.spec
        sim.events.append({"t": now, "event": "event_start", "kind": e.kind, "what": label(s),
                           "until": e.end_min})
        if e.kind == "pilots_off":
            sim.pilots.suspend(s["zones"].split("+"), e.end_min)
        elif e.kind == "lock_out":
            sim.lock_out(s["lock"], e.end_min, now)

    def _end(self, sim, e, now):
        sim.events.append({"t": now, "event": "event_end", "kind": e.kind, "what": label(e.spec)})
        if e.kind == "lock_out":
            sim.lock_back(e.spec["lock"], now)

    def in_force(self, now):
        """The kinds of the events in force now, joined by "+" ("" for none)."""
        return "+".join(e.kind for e in self.events if e.active(now))

    def known(self, now):
        """The events that have started, with their end (View.events)."""
        return [{**e.spec, "start_min": e.start_min, "end_min": e.end_min, "in_force": e.active(now)}
                for e in self.events if e.start_min <= now]

    def summary(self):
        return [{**e.spec, "what": label(e.spec), "start_min": e.start_min, "end_min": e.end_min, **e.extra}
                for e in self.events]


def surge_factor(surges, t, cls):
    """The factor on the arrival rate of a class at minute t (1 outside every surge): the largest of the surges in
    force, ramped in and out over their ramp."""
    f = 1.0
    for a, b, factor, classes, ramp in surges:
        if cls not in classes or not a <= t < b:
            continue
        w = 1.0 if ramp <= 0 else min(1.0, (t - a) / ramp, (b - t) / ramp)
        f = max(f, 1.0 + (factor - 1.0) * max(w, 0.0))
    return f

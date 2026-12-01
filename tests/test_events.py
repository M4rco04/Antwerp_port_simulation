"""Events of a run (sim/scenario_events.py) and what they did against the twin (sim/resilience.py):

    py -m pytest tests/test_events.py -m "not slow"     # the parts, seconds
    py -m pytest tests/test_events.py                   # also a short run of the model with every event, minutes

- an event is read from its text, the same again from what it was read into, and nonsense is refused;
- a traffic surge adds ships in its window and its classes only, from streams of its own: every ship of the run
  without it is in the run with it, unchanged (common random numbers), at about (factor - 1) x the rate;
- pilotage stopped: no pilot of the zone is taken, booked for a job inside the stop or called in, and the expected wait
  runs to its end; the other zones and the time after it are as before;
- a storm blows where it is put and is ramped in and out, and never makes the weather calmer;
- a lock out of service locks through the ships in it and lets no other ship in until it is back;
- the strategies see an event once it has started, with its end;
- the measures of resilience on a pair of runs made by hand.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
for d in ("sim", "agents", "environment", "data"):
    sys.path.insert(0, str(ROOT / "src" / d))

import resilience  # noqa: E402
import scenario_events as SE  # noqa: E402
from locks import Chamber, Lock, LockTimes, ShipRequest  # noqa: E402
from services import PILOT_CALL_DELAY_MIN, PilotPool  # noqa: E402

START = "2026-10-21 00:00"
SEA = ("container", "bulk_general", "tanker")


# ---------------------------------------------------------------------------------------------- reading events
def test_events_are_read_with_their_defaults_and_nonsense_is_refused():
    e = SE.parse("traffic_surge:day=14,days=3,factor=3,classes=sea_going")
    assert e == {"kind": "traffic_surge", "day": 14.0, "hours": 72.0, "factor": 3.0,
                 "classes": "container+bulk_general+tanker", "ramp_h": 0.0}
    assert SE.parse("pilots_off:day=14")["hours"] == 36.0 and SE.parse("pilots_off:day=14")["zones"] == "sea+river+dock"
    assert SE.parse("storm:day=2,hours=12")["bft"] == 9
    assert SE.parse("lock_out:day=1,lock=Berendrecht")["hours"] == 48.0
    for text in ("traffic_surge:day=14,days=3", "pilots_off:day=1,zones=sea", "storm:day=3,bft=10,ramp_h=0",
                 "lock_out:day=1,hours=5,lock=Kieldrecht"):
        e = SE.parse(text)
        assert SE.parse(e) == e                     # what config.json keeps reads back the same
    for bad in ("storm:hours=3", "flood:day=1", "lock_out:day=1", "traffic_surge:day=1,factor=1",
                "pilots_off:day=1,zones=moon", "storm:day=1,bft=5", "traffic_surge:day=1,classes=ufo",
                "pilots_off:day=1,hours=2,days=1", "pilots_off:day=1,foo=2", "pilots_off:day=-1",
                "traffic_surge:day=1,hours=4,ramp_h=3"):
        with pytest.raises(ValueError):
            SE.parse(bad)


def test_an_event_is_written_back_as_the_text_it_is_read_from():
    for text in ("traffic_surge:day=14,days=3,factor=3,classes=container", "storm:day=0.55,hours=4,bft=10,gust_ms=31",
                 "lock_out:day=2,hours=12,lock=Van Cauwelaert", "pilots_off:day=1,zones=river+sea"):
        e = SE.parse(text)
        assert SE.parse(SE.text(e)) == e


def test_the_evaluation_page_passes_its_events_to_every_set():
    sys.path.insert(0, str(ROOT / "src" / "ui"))
    import evaluations

    body = {"strategies": ["baseline", "local_lookahead"], "scenario": "custom", "containers": "nhpp",
            "container_rate": 1.0, "background_rate": 1.0, "days": 30, "warmup": 12.5, "reps": 4, "seed": 2, "workers": 2,
            "events": "pilots_off:day=14,hours=36\n\nstorm:day=20,hours=24"}
    s = evaluations.clean(body, ["baseline", "local_lookahead"])
    assert [e["kind"] for e in s["events"]] == ["pilots_off", "storm"]
    cmd = evaluations.command(s, {"strategy": "local_lookahead"}, "ev1")
    texts = [cmd[i + 1] for i, c in enumerate(cmd) if c == "--event"]
    assert [SE.parse(t) for t in texts] == s["events"]
    assert "--event" not in evaluations.command({**s, "events": []}, {"strategy": "baseline"}, "ev1")
    for bad in ("storm:day=40,hours=3", "flood:day=1"):
        with pytest.raises(ValueError):
            evaluations.clean({**body, "events": bad}, ["baseline", "local_lookahead"])


def test_the_surge_factor_is_ramped_in_and_out():
    s = [(0.0, 600.0, 3.0, SEA, 120.0)]
    assert SE.surge_factor(s, -1.0, "container") == 1.0 and SE.surge_factor(s, 600.0, "container") == 1.0
    assert SE.surge_factor(s, 60.0, "container") == pytest.approx(2.0)          # half-way up the ramp
    assert SE.surge_factor(s, 300.0, "tanker") == pytest.approx(3.0)
    assert SE.surge_factor(s, 300.0, "inland_cargo") == 1.0                     # not a surged class


# ---------------------------------------------------------------------------------------------- the surge
def _arrivals(seed, hours, surges=None):
    import engine
    from generator import Generator

    q = dict(zip(engine.STREAMS, (np.random.default_rng(s) for s in np.random.SeedSequence(seed).spawn(len(engine.STREAMS)))))
    g = Generator(pd.Timestamp(START, tz="UTC"), q["arrivals"], rng_attributes=q["attributes"], rng_stays=q["stays"],
                  container_mode="nhpp", surges=surges, rng_surge=q["surge_arrivals"],
                  rng_surge_attributes=q["surge_attributes"])
    out = []
    for k in range(int(hours * 12)):
        out += [(s.id, s.cls, round(s.spawn_t, 3), s.loa, s.beam, s.draught, s.source, s.destination,
                 getattr(s, "surge", False)) for s in g.arrivals(k * 5.0, 5.0)]
    return out


def test_a_surge_adds_ships_and_leaves_every_other_ship_as_it_was():
    from generator import SURGE_ID_FROM

    window = (12 * 60.0, 36 * 60.0)
    twin = _arrivals(3, 48)
    run = _arrivals(3, 48, [(window[0], window[1], 3.0, SEA, 0.0)])
    assert [x for x in run if not x[8]] == twin                 # the twin's ships, the same, at the same minutes
    extra = [x for x in run if x[8]]
    assert extra and all(window[0] <= x[2] < window[1] for x in extra)
    assert {x[1] for x in extra} <= set(SEA)
    assert min(int(x[0][1:]) for x in extra) >= SURGE_ID_FROM
    assert len({x[0] for x in run}) == len(run)                 # no id twice


def test_a_surge_of_three_adds_about_twice_the_usual_arrivals():
    usual = extra = 0
    for seed in (1, 2, 3, 4):
        for x in _arrivals(seed, 48, [(0.0, 48 * 60.0, 3.0, SEA, 0.0)]):
            if x[1] in SEA:
                extra += x[8]
                usual += not x[8]
    assert 1.7 < extra / usual < 2.3, (usual, extra)


# ---------------------------------------------------------------------------------------------- pilotage stopped
def _pool():
    return PilotPool({"sea": 6, "river": 6, "dock": 3}, preset="standard", base={"sea": 3, "river": 3, "dock": 2})


def test_pilotage_stopped_takes_books_and_calls_nobody_until_its_end():
    pool = _pool()
    pool.suspend(["sea"], 600.0)
    assert pool.off("sea", 100.0) and not pool.off("sea", 600.0) and not pool.off("river", 100.0)
    assert pool.free("sea", 100.0) == [] and pool.take("sea", 1, "A", 100.0) is None
    assert not pool.book("sea", 1, "B", 300.0, 100.0)            # a job inside the stop
    assert pool.call("sea", 2, 100.0) == 0 and pool.plan_call("sea", 1, 200.0, 100.0) == 0
    assert pool.dispatch(100.0, {"sea": [100.0, 120.0, 130.0, 140.0]}) == 0
    assert pool.wait_min("sea", 1, 100.0) >= 500.0               # not before the stop ends
    assert pool.take("river", 1, "C", 100.0) is not None         # the other zones go on
    assert pool.book("sea", 1, "D", 700.0, 100.0)                # a job after it can be booked
    assert pool.take("sea", 1, "E", 600.0) is not None           # and from its end pilots are taken again
    assert pool.call("sea", 1, 600.0) == 1


def test_pilots_on_board_when_pilotage_stops_finish_their_voyage():
    pool = _pool()
    got = pool.take("sea", 2, "A", 0.0)
    pool.suspend(["sea", "river", "dock"], 600.0)
    assert all(p.ship == "A" for p in got) and pool.busy("sea", 100.0) == 2
    pool.release(got, 150.0)                                     # landed: back, but no new job until the end
    assert pool.free("sea", 400.0) == []
    assert len(pool.free("sea", 600.0)) == 3


def test_reserved_on_call_pilots_are_not_called_while_pilotage_is_stopped():
    pool = _pool()
    assert pool.book("sea", 4, "A", 300.0, 0.0)                  # one of them an on-call pilot, to be called at 240
    pool.suspend(["sea"], 500.0)
    pool.maintain(250.0)
    assert not any(p.on_call and p.on_duty for p in pool.pilots if p.zone == "sea")
    pool.maintain(500.0)
    assert any(p.on_call and p.on_duty for p in pool.pilots if p.zone == "sea")
    assert pool.calls[-1][1] == 500.0 and PILOT_CALL_DELAY_MIN > 0


# ---------------------------------------------------------------------------------------------- the storm
def _hourly(hours=48):
    t = pd.date_range(pd.Timestamp(START, tz="UTC"), periods=hours, freq="1h")
    h = pd.DataFrame({"wind_ms": 6.0, "hourly_ms": 6.0, "gust_ms": 9.0, "direction": 90.0, "pressure": 1015.0,
                      "visibility_m": 20000.0}, index=t)
    h.loc[t[30], "wind_ms"] = 26.0                               # a gale already there, after the storm
    from weather import beaufort
    h["bft"] = beaufort(h.wind_ms)
    return h


def test_a_storm_blows_where_it_is_put_and_is_ramped_in_and_out():
    h = _hourly()
    t0 = pd.Timestamp(START, tz="UTC")
    changed = SE.apply_storm(h, t0 + pd.Timedelta(hours=10), t0 + pd.Timedelta(hours=20), bft=9, ramp_h=2)
    assert changed == 14                                         # 10 h of storm, 2 h of ramp either side
    storm = h.iloc[10:20]
    assert (storm.bft == 9).all() and (storm.gust_ms > 20.0).all() and (storm.pressure == 980.0).all()
    assert (storm.direction == 270.0).all()
    assert h.wind_ms.iloc[8] < h.wind_ms.iloc[9] < h.wind_ms.iloc[10]        # ramped in
    assert h.wind_ms.iloc[20] > h.wind_ms.iloc[21] > h.wind_ms.iloc[22]      # and out
    assert (h.iloc[:8].wind_ms == 6.0).all() and (h.iloc[22:30].wind_ms == 6.0).all()
    assert h.wind_ms.iloc[30] == 26.0                            # never calmer than it was


# ---------------------------------------------------------------------------------------------- the lock
def test_a_lock_out_of_service_locks_through_the_ships_in_it_and_lets_no_other_in():
    lock = Lock("Sea lock", [Chamber("sea chamber", 400.0, 60.0, 15.0)], sides={"a": {"nodes": []}, "b": {"nodes": []}},
                times=LockTimes())
    lock.request(ShipRequest("first", 200.0, 30.0, 9.0, "a"), 0.0)
    events, t = [], 0.0
    while t < 120 and not any(e["event"] == "enter" for e in events):
        events += lock.step(t, 0.5, {"a": 0.0, "b": 0.0})
        t += 0.5
    lock.out_until = 400.0                                       # it fails with the first ship in it
    lock.request(ShipRequest("second", 200.0, 30.0, 9.0, "a"), t)
    lock.request(ShipRequest("third", 200.0, 30.0, 9.0, "b"), t)
    while t < 700:
        events += lock.step(t, 0.5, {"a": 0.0, "b": 0.0})
        t += 0.5
        if t >= 400.0:
            lock.out_until = None                                # back in service (engine.lock_back)
    at = {(e["event"], e["ship"]): e["t"] for e in events if e["ship"]}
    assert at[("exit", "first")] < 400.0                         # locked through and let out
    assert at[("enter", "second")] >= 400.0 and at[("enter", "third")] >= 400.0


# ---------------------------------------------------------------------------------------------- what strategies see
def test_the_strategies_see_an_event_once_it_has_started_with_its_end():
    from vts_api import View

    scenario = SE.Scenario(["pilots_off:day=1,hours=12", "storm:day=3,hours=6"])
    sim = SimpleNamespace(scenario=scenario, t=1000.0)
    view = View(sim, None)
    assert view.events() == []
    sim.t = 1500.0
    (e,) = view.events()
    assert e["kind"] == "pilots_off" and e["end_min"] == 1440.0 + 720.0 and e["in_force"]
    sim.t = 3000.0
    assert not view.events()[0]["in_force"] and len(view.events()) == 1
    assert View(SimpleNamespace(scenario=SE.Scenario(), t=0.0), None).events() == []


# ---------------------------------------------------------------------------------------------- resilience
def test_recovery_is_when_the_excess_stays_in_its_band():
    t = np.arange(0, 4 * 1440, 5.0)
    excess = np.where(t < 1440, 20.0, np.where(t < 2000, 20.0 * (2000 - t) / 560, 0.0))
    base = np.full(len(t), 50.0)                                 # band: max(10 % of 50, 2) = 5 ships
    r = resilience.recovery(excess, base, t, 1440.0)
    # the 6-hour mean is within 5 ships from about 2000 - 140 + 180 min on (the ramp, then the mean's lag)
    assert 6.0 < r < 12.0
    assert resilience.recovery(np.full(len(t), 20.0), base, t, 1440.0) is None


def _rep(folder, waiting, fuel, events=None, delays=None, **summary):
    folder.mkdir(parents=True)
    n = len(waiting)
    t = np.arange(n) * 5.0
    pd.DataFrame({"t": t, "ships": 100, "vts_requests": 3, "lock_queue": 1, "waiting_ships": waiting,
                  "waiting_sea_going": waiting, "waiting_container": 0, "fuel_kg": fuel}).to_csv(folder / "timeseries.csv", index=False)
    s = {"silent": {"next_call_dropped": 0}, "release_valves": {"squeeze_past": 0}, "jam": {"flag": False},
         "pilots": {"sea": {"on_call_paid_h": 0.0}}, **summary}
    if events:
        s["events"] = events
    (folder / "summary.json").write_text(json.dumps(s))
    rows = [{"id": f"C{i}", "class": "container", "moored_min": 1500.0 + d * 60, "planned_berth_min": 1500.0}
            for i, d in enumerate(delays or [])]
    pd.DataFrame(rows or [{"id": "x", "class": "bulk_general", "moored_min": None, "planned_berth_min": None}]).to_csv(
        folder / "ships.csv", index=False)


def test_the_measures_of_an_event_against_its_twin(tmp_path):
    n = 3 * 288                                                  # three days of 5-minute steps
    twin = np.full(n, 10.0)
    ev = twin.copy()
    ev[288:288 + 72] += 30.0                                     # 30 more ships waiting for 6 h from day 1
    event = [{"kind": "pilots_off", "start_min": 1440.0, "end_min": 1440.0 + 360.0}]
    fuel = np.where(np.arange(n) < 288, 90.0, 100.0)            # the same as the twin's until the event
    _rep(tmp_path / "ev", ev, fuel, event, delays=[2.0, 14.0],
         silent={"next_call_dropped": 3}, pilots={"sea": {"on_call_paid_h": 12.0}})
    _rep(tmp_path / "tw", twin, np.full(n, 90.0), delays=[1.0, 1.0])
    m = resilience.measures(tmp_path / "ev", tmp_path / "tw")
    assert m["identical_before"] == 1 and m["from_day"] == 1.0
    assert m["excess_ship_h.all"] == pytest.approx(30.0 * 6)
    assert m["peak_excess"] == 30.0 and m["peak_after_h"] == 0.0
    # the 6-hour mean falls within its band (2 ships: 10 % of 10, at least 2) once 4 of its 72 steps hold the bump:
    # at minute 2135, 335 min after the end
    assert m["recovered"] == 1 and m["recovery_h"] == pytest.approx(5.6, abs=0.15)
    assert m["extra_fuel_t"] == pytest.approx(10.0 * (n - 288) / 1000.0, abs=0.05)       # (rounded to 0.1 t)
    assert m["silent.next_call_dropped"] == 3 and m["on_call_paid_h"] == 12.0
    assert m["containers.n"] == 2 and m["containers.extra_delay_h_mean"] == pytest.approx(7.0)
    assert m["containers.late_over_12h_share"] == 0.5 and m["containers.late_over_12h_share_twin"] == 0.0


def test_runs_that_part_before_the_event_are_measured_from_where_they_part(tmp_path):
    n = 2 * 288
    twin = np.full(n, 10.0)
    ev = twin.copy()
    ev[250:] += 1.0                                              # ships acted on a storm seen coming
    _rep(tmp_path / "ev", ev, np.zeros(n), [{"kind": "storm", "start_min": 1440.0, "end_min": 1800.0}])
    _rep(tmp_path / "tw", twin, np.zeros(n))
    m = resilience.measures(tmp_path / "ev", tmp_path / "tw")
    assert m["identical_before"] == 0 and m["from_day"] == pytest.approx(250 * 5 / 1440, abs=1e-3)
    assert m["excess_ship_h.all"] == pytest.approx((n - 250) * 5 / 60, abs=0.1)


# ---------------------------------------------------------------------------------------------- the model
@pytest.mark.slow
def test_events_run_in_the_model_and_the_twin_is_the_same_run_before_them():
    """Every event in one short run (invariants checked every step), and its twin: the same run until the first event
    (the storm, seen coming, starts after the others)."""
    import engine

    events = ["traffic_surge:day=0.3,hours=5,factor=3", "pilots_off:day=0.35,hours=3",
              "lock_out:day=0.3,hours=6,lock=Berendrecht", "storm:day=0.55,hours=3,bft=9,ramp_h=1"]
    runs = {}
    for name, ev in (("event", events), ("twin", None)):
        sim = engine.Simulation(start=START, days=0.75, seed=7, warmup_days=0.1, container_mode="nhpp", checks=True,
                                events=ev)
        sim.run(progress_hours=1e9)
        runs[name] = (sim, pd.DataFrame(sim.series), sim.summary(sim.ship_table()))
    sim, ts, s = runs["event"]
    _, tw, s_tw = runs["twin"]
    kinds = [e["kind"] for e in sim.events if e.get("event") == "event_start"]
    assert sorted(kinds) == sorted(e.split(":")[0] for e in events)
    assert sum(e.get("event") == "event_end" for e in sim.events) == 4
    assert s["surge_ships"] > 0 and "events" in s and "events" not in s_tw
    assert ts.wind_bft.max() >= 9 and tw.wind_bft.max() < 9
    assert set(ts.event.dropna()) >= {"traffic_surge+lock_out", "traffic_surge+lock_out+pilots_off"}
    pre = ts.t < 0.3 * 1440 - 60
    for c in ("ships", "vts_requests", "lock_queue", "waiting_ships", "fuel_kg"):
        assert (ts.loc[pre, c].to_numpy() == tw.loc[pre, c].to_numpy()).all(), c

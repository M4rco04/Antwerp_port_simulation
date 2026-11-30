"""What the strategies are judged on and how their holds are counted, without running the model:

    py -m pytest tests/test_measures.py

- the wait of every ship (summary.json "waiting") and the jam flag ("jam") from a series made by hand;
- the reason a pilot ship waits: a failed check, or "strategy" when the strategy holds it (Control.hold, or its checks
  passed and it was not cleared), noted once per change;
- the lock side a route comes to a lock from (View.lock_side), as the engine queues it;
- strategy 1's pilot reserve keeps what the tide-dependent ship needs where it needs it, and holds only the ships that
  would take that; strategy 3's starts, once announced, are not put off again;
- the code a run is made with (provenance.py) and the new figures in replications.csv (replicate.flatten).
"""

from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
for d in ("sim", "agents", "environment", "data"):
    sys.path.insert(0, str(ROOT / "src" / d))
sys.path.append(str(ROOT / "src"))

import strategies  # noqa: E402
from vts_api import Result, View  # noqa: E402

DT = 5.0


# ---------------------------------------------------------------------------------------------- summary.json
def test_the_whole_wait_counts_every_waiting_state_and_the_reasons_after_the_warm_up():
    import engine
    ts = pd.DataFrame({"t": [0.0, 5.0, 10.0, 15.0],
                       "n_wait_clearance": [9, 2, 2, None], "n_anchored": [9, 1, None, 3], "n_lock_queue": [9, 0, 4, 0],
                       "n_sailing": [50, 50, 50, 50],                  # under way: not a wait
                       "n_planned_stay": [9, 1, 0, 1],                 # anchor stays of their own: input
                       "waiting_pilot_ships": [9, 3, 2, 3],
                       "n_clearance_strategy": [9, 1, 1, 0], "n_clearance_pilot": [9, 1, 1, 2]})
    sim = SimpleNamespace(warmup_min=5.0)                     # the first row is in the warm-up
    w = engine.Simulation.waiting_summary(sim, ts)
    h = DT / 60.0
    assert w["ship_hours"]["wait_clearance"] == pytest.approx(round(4 * h, 1))
    assert w["ship_hours"]["anchored"] == pytest.approx(round(4 * h, 1))
    assert w["ship_hours"]["lock_queue"] == pytest.approx(round(4 * h, 1))
    assert w["ship_hours"]["wait_pilot"] == 0.0               # never in the series
    assert w["ship_hours"]["total"] == pytest.approx(sum(w["ship_hours"][s.value] for s in engine.WAITING_STATES))
    assert w["planned_stays_ship_hours"] == pytest.approx(round(2 * h, 1))
    assert w["total_less_stays_ship_hours"] == pytest.approx(round(w["ship_hours"]["total"] - 2 * h, 1))
    assert w["pilot_ships_less_stays_ship_hours"] == pytest.approx(round(8 * h, 1))
    assert w["clearance_by_reason_ship_hours"]["strategy"] == pytest.approx(round(2 * h, 1))
    assert set(w["clearance_by_reason_ship_hours"]) == set(engine.CLEARANCE_REASONS)
    assert w["total_less_stays_per_day"] == pytest.approx(round(w["total_less_stays_ship_hours"] / (3 * DT / 1440.0), 1),
                                                          abs=0.11)


def test_an_anchor_stay_of_its_own_is_not_a_wait_the_port_causes():
    import engine
    from ship import State
    stay = SimpleNamespace(state=State.ANCHORED, anchor_until=200.0)
    assert engine.planned_stay(stay, 100.0) and not engine.planned_stay(stay, 200.0)   # its stay is over: it waits
    assert not engine.planned_stay(SimpleNamespace(state=State.ANCHORED), 100.0)       # sent to anchor by the VTS
    assert engine.planned_stay(SimpleNamespace(state=State.TO_ANCHORAGE, inland_anchor_h=8.0), 100.0)
    assert not engine.planned_stay(SimpleNamespace(state=State.TO_ANCHORAGE, inland_anchor_h=None), 100.0)


def test_a_ship_stuck_for_hours_flags_the_run():
    import engine
    ts = pd.DataFrame({"t": [0.0, 5.0, 10.0], "stuck_1h": [5, 2, 3], "stuck_max_min": [500.0, 60.0, 70.0]})
    calm = SimpleNamespace(warmup_min=5.0, stuck_worst=(70.0, "B1", 10.0))
    j = engine.Simulation.jam_summary(calm, ts)
    assert not j["flag"] and j["stuck_over_1h_max_at_once"] == 3
    assert j["stuck_over_1h_ship_hours"] == pytest.approx(round(5 * DT / 60.0, 1))
    jam = SimpleNamespace(warmup_min=5.0, stuck_worst=(engine.STUCK_FLAG_H * 60.0, "B08877", 1440.0 * 22))
    j = engine.Simulation.jam_summary(jam, ts)
    assert j["flag"] and j["longest_stuck_ship"] == "B08877" and j["longest_stuck_until_day"] == 22.0


# ---------------------------------------------------------------------------------------------- wait reasons
class Waiting:
    """A pilot ship in the VTS queue: what VTS._wait_reason and c_hold read and write."""

    def __init__(self, sid="S1", needs_pilot=True):
        self.id, self.needs_pilot, self.vts_req = sid, needs_pilot, True
        self.times, self.log, self.at, self.target = {}, [], 5, 9
        self.state = SimpleNamespace(value="wait_clearance")

    def note(self, t, event, **kw):
        self.log.append({"t": t, "event": event, **kw})


def bare_vts(ships):
    from vts import VTS
    v = VTS.__new__(VTS)                                       # no model: only what the bookkeeping reads
    v.sim = SimpleNamespace(t=100.0, ships=list(ships), events=[], by_id={s.id: s for s in ships})
    v.rejected = {}
    return v


def test_a_hold_is_the_strategys_and_is_noted_once_per_change():
    ship = Waiting()
    vts = bare_vts([ship])
    vts._wait_reason(ship, 100.0, "pilot")                     # a check failed for want of a pilot
    assert ship.times["vts_wait_reason"] == "pilot" and len(ship.log) == 1
    vts._wait_reason(ship, 105.0, "pilot")                     # the same again: no new note
    assert len(ship.log) == 1
    assert vts.c_hold(ship, "pilot_reserve").ok
    assert ship.times["vts_wait_reason"] == "strategy" and ship.log[-1]["why"] == "pilot_reserve"
    assert vts.c_hold(ship, "pilot_reserve").ok and len(ship.log) == 2
    vts._wait_reason(ship, 110.0, "strategy", quiet=True)      # its checks passed again: still held, not noted
    assert len(ship.log) == 2 and ship.times["vts_hold_why"] == "pilot_reserve"
    assert vts.c_hold(ship, "deferred").ok and len(ship.log) == 3
    gone = Waiting("S2")
    gone.vts_req = False
    assert not vts.c_hold(gone, "x").ok                        # not waiting: refused
    assert vts.rejected == {"clearance": 1}


def test_a_ship_whose_checks_passed_and_that_is_not_cleared_is_held():
    ship = Waiting()
    vts = bare_vts([ship])
    vts._wait_reason(ship, 100.0, "tide")
    vts._wait_reason(ship, 115.0, "strategy", quiet=True)
    assert ship.times["vts_wait_reason"] == "strategy" and len(ship.log) == 1   # counted, not noted


# ---------------------------------------------------------------------------------------------- lock sides
def test_the_lock_side_is_the_side_the_route_comes_from():
    lock = SimpleNamespace(side_of=lambda node: {8: "b", 12: "a"}.get(node))
    view = View(SimpleNamespace(lock_of_node={10: lock}), None)
    assert view.lock_side([6, 7, 8, 10, 12], 3) == "b"
    assert view.lock_side([14, 12, 10, 8], 2) == "a"
    assert view.lock_side([10, 8], 0) == "a"                  # no node before it: the engine's default side
    assert view.lock_side([6, 7, 8, 10], 1) is None           # not a lock


# ---------------------------------------------------------------------------------------------- strategy 1's reserve
ROUTES = {"arrival": ("sea", "river"), "departure": ("dock", "river", "sea"), "shift": ("dock",)}


class ZoneView:
    """What strategy 1's reserve reads: pilots per zone, boats, and the zones of a route (route[0] names them)."""
    now = 0.0
    pilot_call_delay_min = 60.0

    def __init__(self, free, boats=8):
        self.free, self.boats = dict(free), boats

    def pilots_free(self, zone):
        return self.free.get(zone, 0)

    def pilots_arriving(self, zone):
        return []

    def pilots_callable(self, zone):
        return 0

    def pilot_boats_free(self):
        return self.boats

    def pilot_zones(self, route):
        return [(z, i) for i, z in enumerate(ROUTES[route[0]])]


class ReserveShip:
    def __init__(self, sid, kind, departing=False, state="wait_clearance", river=1):
        self.id, self.kind, self.departing, self.state, self.river = sid, kind, departing, state, river

    def pilots_needed(self, zone):
        return self.river if zone == "river" else 1


class CheckControl:
    def __init__(self):
        self.checked = []

    def check(self, ship):
        self.checked.append(ship.id)
        return Result(True, route=(ship.kind,))


def reserve(free, boats=8):
    s = strategies.load("local_lookahead", {"reserve_mode": "need"})
    s.start()
    s.view, s.control = ZoneView(free, boats), CheckControl()
    return s


def test_the_pilot_reserve_keeps_what_the_tide_dependent_ship_needs_where_it_needs_it():
    s = reserve({"sea": 9, "river": 9, "dock": 9})
    big = ReserveShip("T", "arrival", river=2)                 # a tide-dependent arrival: a sea pilot, two river pilots
    kept = s.kept_for([(big, Result(False, "tide", route=("arrival",)))])
    assert kept == {"pilots": {"sea": 1, "river": 2}, "boats": 1}
    assert s.kept_for([(big, Result(False, "destination", route=("arrival",)))]) == {"pilots": {}, "boats": 0}
    shift, dep = ReserveShip("X", "shift"), ReserveShip("Y", "departure", departing=True)
    s.view.free["river"] = 3                                   # 3 river pilots, 2 kept: a ship needing one may go
    assert not s.takes_kept(dep, kept) and not s.takes_kept(shift, kept)
    s.view.free["river"] = 2                                   # ... now it would take one of the two kept
    assert s.takes_kept(dep, kept)
    assert not s.takes_kept(shift, kept)                       # a dock shift takes no river pilot
    assert s.control.checked == ["Y", "X", "Y", "X"]


def test_the_pilot_reserve_holds_only_ships_that_board_by_boat_for_the_boats():
    s = reserve({"sea": 9, "river": 9, "dock": 9}, boats=1)
    kept = {"pilots": {"sea": 1, "river": 1}, "boats": 1}
    assert s.takes_kept(ReserveShip("Z", "arrival"), kept)                 # boards at sea: takes the boat kept
    assert not s.takes_kept(ReserveShip("Y", "departure", departing=True), kept)
    s.view.boats = 2
    s.control.checked.clear()
    assert not s.takes_kept(ReserveShip("Z", "arrival"), kept)
    assert s.control.checked == []                             # nothing tight: no check needed


def test_the_river_reserve_is_the_default_and_the_reserve_by_need_an_option():
    # the reserve by need held less but left the pilot ships waiting longer (screening runs, 2026-11-30)
    s = strategies.load("local_lookahead")
    s.start()
    assert s.reserve_mode == "river"
    s = strategies.load("local_lookahead", {"reserve_mode": "need"})
    s.start()
    assert s.reserve_mode == "need"
    with pytest.raises(ValueError):
        strategies.load("local_lookahead", {"reserve_mode": "nonsense"}).start()


# ---------------------------------------------------------------------------------------------- strategy 3's starts
def test_a_binding_start_is_not_put_off_again():
    s = strategies.load("equilibrium_guidance", {"commit": True})
    s.start()
    ship = SimpleNamespace(id="C1", request_t=50.0)
    s.view = SimpleNamespace(now=100.0)
    assert s.starts_for(ship) == [0.0, 15.0, 45.0]            # not told yet: every start
    s.planned[("C1", 50.0)] = 145.0                            # told to start in 45 min
    assert s.starts_for(ship) == [0.0, 15.0, 45.0]
    s.view.now = 115.0
    assert s.starts_for(ship) == [0.0, 15.0, 30.0]            # sooner, or as told; not later
    s.view.now = 145.0
    assert s.starts_for(ship) == [0.0]                         # its time has come
    assert s.starts_for(SimpleNamespace(id="C1", request_t=900.0)) == [0.0, 15.0, 45.0]   # its next voyage: anew
    free = strategies.load("equilibrium_guidance")             # the default: every round anew (screening, 2026-11-30)
    free.start()
    assert free.commit is False
    free.view, free.planned = s.view, dict(s.planned)
    assert free.starts_for(ship) == [0.0, 15.0, 45.0]


# ---------------------------------------------------------------------------------------------- provenance
def test_the_code_of_a_run_is_recorded_and_labelled():
    from provenance import code_label, code_version
    code = code_version()
    if code is None:
        pytest.skip("no git here")
    assert len(code["commit"]) == 12 and isinstance(code["dirty"], bool)
    assert code_label(code).startswith(code["commit"]) and ("+dirty:" in code_label(code)) == code["dirty"]
    assert code_label(None) is None and code_label({"commit": "abc", "dirty": False}) == "abc"


def test_replications_carry_the_whole_wait_and_the_jam_flag():
    import replicate
    row = replicate.flatten({"waiting": {"ship_hours": {"anchored": 3.0, "total": 5.0}, "total_less_stays_per_day": 2.5},
                             "jam": {"flag": True, "longest_stuck_h": 7.5, "longest_stuck_ship": "B1"},
                             "code": {"commit": "abc"}})
    assert row["waiting.ship_hours.total"] == 5.0 and row["waiting.total_less_stays_per_day"] == 2.5
    assert row["jam.flag"] == 1 and row["jam.longest_stuck_h"] == 7.5
    assert "jam.longest_stuck_ship" not in row and not any(k.startswith("code") for k in row)

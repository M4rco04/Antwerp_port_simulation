"""The pilots on duty (MODEL.md §13.1, services.PILOT_PRESETS): the rostered base pool and the on-call pilots.

    py -m pytest tests/test_pilots.py -m "not slow"     # the pool on its own, in a second

The fast tests check the pool against hand calculations: the presets' sizes, the call's delay, the cap, bookings on
on-call pilots, jobs going to the rostered pilots first, and on-call pilots going off duty only when free, idle and
on duty long enough. The slow one runs the model short of rostered pilots with check_invariants on every step.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for d in ("sim", "agents", "environment", "data"):
    sys.path.insert(0, str(ROOT / "src" / d))

import services  # noqa: E402
from services import PilotPool  # noqa: E402

FULL = {"sea": 6, "river": 5, "dock": 3}
D = services.PILOT_CALL_DELAY_MIN


def pool(preset="standard", base=None, on_call=None):
    return PilotPool(FULL, preset=preset, base=base or {"sea": 4, "river": 2, "dock": 2}, on_call=on_call)


def test_the_presets_size_the_pool():
    fixed = PilotPool(FULL, preset="fixed")
    assert fixed.base == FULL and all(v == 0 for v in fixed.cap.values()) and not fixed.calling
    assert len(fixed.pilots) == sum(FULL.values())
    std = PilotPool(FULL, preset="standard", base={"sea": 4, "river": 2, "dock": 2})
    assert std.cap == {"sea": 2, "river": 3, "dock": 1}         # the fixed pool less the roster
    assert PilotPool(FULL, preset="elastic").cap["river"] == math.inf
    assert not PilotPool(FULL, preset="scarce").calling
    with pytest.raises(ValueError):
        PilotPool(FULL, preset="plenty")


def test_the_default_roster_is_below_the_fixed_pool():
    p = PilotPool(preset="standard")
    for z in p.base:
        assert 0 < p.base[z] < p.full[z] and p.base[z] + p.cap[z] == p.full[z]


def test_a_called_pilot_is_ready_only_after_the_delay_and_within_the_cap():
    p = pool()
    assert p.take("river", 2, "A", 0.0) is not None          # the roster is out
    assert not p.available("river", 1, 0.0)
    assert p.call("river", 5, 0.0) == 3                      # the cap is 3
    assert p.callable("river") == 0 and p.call("river", 1, 0.0) == 0
    assert not p.available("river", 1, D - 1.0)              # on its way
    assert p.busy("river", D - 1.0) == 2 and p.arriving("river", D - 1.0) == [1.0, 1.0, 1.0]
    assert p.available("river", 3, D)
    assert p.on_duty("river", D) == 5


def test_a_booking_a_call_away_goes_to_an_on_call_pilot_called_in_time():
    p = pool()
    p.take("river", 2, "A", 0.0)
    assert not p.can_book("river", 1, D - 5.0, 0.0)          # sooner than a call can be met
    assert p.can_book("river", 1, 120.0, 0.0)
    assert p.book("river", 1, "B", 120.0, 0.0)
    reserved = [x for x in p.pilots if x.on_call]
    assert len(reserved) == 1 and not reserved[0].on_duty and reserved[0].call_at == 120.0 - D
    p.maintain(120.0 - D - 5.0)
    assert not reserved[0].on_duty                           # not yet
    p.maintain(120.0 - D)
    assert reserved[0].on_duty and reserved[0].arrives_at == 120.0
    got = p.take("river", 1, "B", 120.0)
    assert got == reserved                                   # its own booked pilot


def test_a_reserved_pilot_whose_booking_ends_is_let_go():
    p = pool()
    p.take("river", 2, "A", 0.0)
    assert p.book("river", 1, "B", 200.0, 0.0)
    p.cancel("B")
    p.maintain(10.0)
    assert p.on_call_count("river") == 0


def test_jobs_go_to_the_rostered_pilots_first():
    p = pool()
    p.call("river", 1, 0.0)
    got = p.take("river", 1, "A", D)                          # the rostered two and the on-call one are free
    assert not got[0].on_call


def test_an_on_call_pilot_goes_off_duty_only_when_free_idle_and_on_duty_long_enough():
    p = pool()
    p.take("river", 2, "A", 0.0)
    p.call("river", 1, 0.0)
    oc = next(x for x in p.pilots if x.on_call)
    p.take("river", 1, "B", D)                                # the on-call pilot is the only one free
    p.dispatch(D + 100.0, {})
    assert oc in p.pilots                                     # on board
    p.release([oc], D + 120.0)                                # back at D + 120 + 90
    back = D + 120.0 + services.PILOT_RETURN_MIN["river"]
    p.dispatch(back + services.PILOT_STANDDOWN_IDLE_MIN - 5.0, {})
    assert oc in p.pilots                                     # not idle long enough
    t = max(back + services.PILOT_STANDDOWN_IDLE_MIN, services.PILOT_MIN_CALLOUT_MIN)
    p.dispatch(t, {"river": [t + 30.0]})                      # wanted soon, and the roster is on board
    assert oc in p.pilots
    p.dispatch(t, {})
    assert oc not in p.pilots and p.spells[-1] == ("river", 0.0, t)


def test_dispatch_calls_for_what_the_pilots_on_duty_cannot_meet_in_time():
    p = pool()
    p.take("river", 2, "A", 0.0)                              # both back at 180 + 90 = 270 at the earliest
    assert p.dispatch(0.0, {"river": [0.0, 10.0]}) == 2       # nobody back before a call could come
    p2 = pool()
    p2.take("river", 1, "A", 0.0)
    assert p2.dispatch(0.0, {"river": [0.0]}) == 0            # one rostered pilot is free
    assert p2.dispatch(0.0, {"river": [0.0, 0.0]}) == 1
    assert pool(preset="scarce").dispatch(0.0, {"river": [0.0] * 5}) == 0


def test_the_wait_for_a_pilot_counts_returns_and_calls():
    p = pool()
    p.take("river", 2, "A", 0.0)
    assert p.wait_min("river", 1, 0.0) == D                   # a call is sooner than a return (270)
    assert p.wait_min("river", 1, 0.0, calls=False) == pytest.approx(270.0)
    assert p.wait_min("river", 6, 0.0) == math.inf            # 2 rostered + 3 on call


def test_a_booking_moves_with_the_ship():
    p = pool()
    p.take("river", 2, "A", 0.0)
    p.book("river", 1, "B", 120.0, 0.0)
    p.retime("B", "river", 300.0, 10.0)
    oc = next(x for x in p.pilots if x.on_call)
    assert oc.bookings["B"] == 300.0 and oc.call_at == 300.0 - D


def test_fixed_behaves_as_the_pool_before_on_call_pilots():
    p = PilotPool({"sea": 3, "river": 2, "dock": 1}, preset="fixed")
    assert p.take("sea", 2, "A", 0.0) is not None
    assert p.take("sea", 2, "B", 0.0) is None
    got = p.take("sea", 1, "B", 0.0)
    assert got is not None and p.busy("sea", 0.0) == 3
    p.release(got, 60.0)
    assert not p.available("sea", 1, 61.0) and p.available("sea", 1, 181.0)
    assert p.book("river", 2, "C", 300.0, 0.0) and not p.book("river", 1, "D", 300.0, 0.0)
    assert p.dispatch(0.0, {"river": [0.0] * 3}) == 0 and p.callable("river") == 0


@pytest.mark.slow
def test_pilots_called_in_keep_the_invariants():
    import engine

    sim = engine.Simulation(start="2026-10-21 00:00", days=1.5, seed=11, warmup_days=0.0, container_mode="weeks",
                            checks=True, pilots="standard", pilot_base={"sea": 8, "river": 8, "dock": 3})
    sim.run(progress_hours=1e9)                               # check_invariants: the cap, the roster, on duty
    s = sim.summary(sim.ship_table())["pilots"]
    assert s["preset"] == "standard" and s["base"]["river"] == 8
    assert s["river"]["calls"] > 0 and s["river"]["on_call_paid_h"] > 0
    assert s["river"]["on_call_max"] <= sim.pilots.cap["river"]

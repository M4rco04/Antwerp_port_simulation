"""Strategy 1, local look-ahead control ("VTS 1, done well"): docs/strategies/port_management_strategies.md §4.

Every resource decides on its own, from what it sees now and in the next hour; no plan, no reservation beyond the
engine's own. The components, each with an option to switch it off (all off: the baseline):

    balance     routing: a ship is sent through the twin lock or lock complex with the shorter expected wait
                (lock_route: the avoid_locks hook when its locks are first drawn, set_avoid_locks for later voyages)
    sea_wait    routing: an arrival that is not cleared waits off the station when its expected wait is short,
                rather than going to anchor
    index       resources: within the baseline's classes, container ships late for their berth window go first
    reserve     resources: while a tide-dependent ship whose high water is near is waiting, every other pilot ship is
                held back whenever reserve_pilots river pilots or fewer, or reserve_boats pilot boats or fewer, can be
                had (reserve_mode "river"); every hold is recorded (Control.hold, "pilot_reserve")
    lookahead   locks: an idle chamber waits for a ship really coming when that is cheaper than making it wait a cycle
    chamber     locks: an inland craft queues at the chamber it can enter earliest (sea-going ships: the engine)
    jit         speed: a ship heading for a long lock queue slows down to arrive when it can go in

Options (with their defaults): the switches above (True, lookahead False), horizon_min 30, hysteresis_min 15,
complex_hysteresis_min 45, sea_wait_max_min 120, reserve_mode "river", reserve_window_min 90, reserve_pilots 2 and
reserve_boats 1 (reserve_mode "river" only), sea_weight 3.0, jit_sea_going False (sea-going ships under pilotage have
pilots and tugs booked for when they come out of the lock; slowing them is left off unless asked).

The river reserve holds a ship whatever zones it needs (a dock shift, a departure needing a dock pilot first) and
however many pilots the tide-dependent ship needs in which zones. Until 2026-11-29 its holds were not recorded, so
the wait they caused was in no figure of summary.json; they are now (summary.json "waiting", reason "strategy"), and
they are small: at 1.5 times the traffic with the standard pilots about 3 ship-hours a day, against some 300
ship-hours less waiting for a pilot than the baseline in the same runs.

The reserve by need (reserve_mode "need", tried 2026-11-29): in every zone the due tide-dependent ships' voyages pass,
the pilots they need are kept, and a boat for each that boards at sea; a ship is held back only when it would take
those. It held ships for 1 ship-hour in all, against 29 for the river reserve, but the pilot ships waited 16 ship-hours
a day longer (in every seed) and 2.6 % more container ships were over 12 h late (screening runs: x1.5, standard
pilots, seeds 2-5, 22.5 days; results/analysis/screen_fixes.py), so the river reserve stays the default.

lookahead is off by default since the 60-day evaluations (seeds 2-5, x1.0 and x1.5, against baselines 201 and 203):
a chamber held open for a ship coming kept every ship in it waiting (every class 3-9 % longer in the chamber at both
loads), while the sea-going ships it waited for gained in the queue about what they lost in the chamber (strategy 2's
screening runs found the same, docs/strategies/port_management_strategies.md).

The pilot reserve counts the pilots that can still be had within its window: free now, called and on their way, and
the on-call pilots the engine can still call when a call is met within the window (MODEL.md §13.1). With pilots called
in it only holds ships back once all the on-call pilots allowed are out; with the "fixed" pilots it is as before.
"""

from __future__ import annotations

import math

from strategies import _common as C
from strategies.baseline import Baseline

SWITCHES = ("balance", "sea_wait", "index", "reserve", "lookahead", "chamber", "jit")
MOST_PILOTS = 2                # the most pilots one ship needs in a zone (Ship.pilots_needed: two river pilots)


class LocalLookahead(Baseline):
    name = "local_lookahead"
    description = "S1: each resource on its own with a short look-ahead (lock balancing, look-ahead lockages, JIT speeds)"
    levers = ("clearance", "anchorage", "speed", "lock_route", "lock_chamber", "lockage")

    def start(self):
        o = self.options
        self.on = {k: bool(o.get(k, k != "lookahead")) for k in SWITCHES}
        self.horizon = float(o.get("horizon_min", 30.0))
        self.hyst = float(o.get("hysteresis_min", 15.0))
        self.hyst_complex = float(o.get("complex_hysteresis_min", 45.0))
        self.sea_wait_max = float(o.get("sea_wait_max_min", 120.0))
        self.reserve_mode = str(o.get("reserve_mode", "river"))
        if self.reserve_mode not in ("need", "river"):
            raise ValueError(f"reserve_mode is need or river, not {self.reserve_mode!r}")
        self.reserve_pilots = int(o.get("reserve_pilots", 2))
        self.reserve_boats = int(o.get("reserve_boats", 1))
        self.reserve_window = float(o.get("reserve_window_min", 90.0))
        self.sea_weight = float(o.get("sea_weight", 3.0))
        self.jit_sea_going = bool(o.get("jit_sea_going", False))
        self.slowed = {}                       # ship id -> lock it was slowed for
        self._step_cache = (None, None, None)  # (minute, LockModel, coming)

    # ------------------------------------------------------------------ shared per-step snapshots
    def snapshot(self):
        now = self.view.now
        if self._step_cache[0] != now:
            model = C.LockModel(self.view)
            self._step_cache = (now, model, C.coming(self.view, max(self.horizon, 180.0)))
        return self._step_cache[1], self._step_cache[2]

    def weight(self, ship):
        return self.sea_weight if ship.sea_going else 1.0

    # ------------------------------------------------------------------ routing: twin locks and complexes
    def best_avoid(self, ship, own):
        """A better avoid-set for this ship than its own, or None."""
        model, _ = self.snapshot()
        best, gain_best = None, 0.0
        for avoid, to in C.lock_alternatives(ship):
            frm = [l for l in own if l not in avoid]          # locks it would leave
            if not frm:
                continue
            gain = min(model.load(l) for l in frm) - min(model.load(l) for l in to)
            need = self.hyst_complex if len(to) + len(frm) > 2 or to[0] in ("Kallo", "Kieldrecht") else self.hyst
            if gain > need and gain > gain_best:
                best, gain_best = avoid, gain
        return best

    def avoid_locks(self, ship, default):
        if not self.on["balance"]:
            return None
        proxy = _WithAvoid(ship, default)
        best = self.best_avoid(proxy, default)
        return best

    def rebalance(self, ship):
        if not self.on["balance"] or ship.avoid_locks is None:
            return
        best = self.best_avoid(ship, tuple(ship.avoid_locks))
        if best is not None:
            self.control.set_avoid_locks(ship, best)

    # ------------------------------------------------------------------ clearance
    def on_request(self, ship):
        if ship.needs_pilot:
            return
        self.rebalance(ship)
        super().on_request(ship)

    def order(self, ship):
        base = self.view.default_priority(ship)
        late = 0.0
        if self.on["index"] and ship.cls == "container" and ship.scheduled_berth_min is not None and not ship.departing:
            late = max(self.view.now - ship.scheduled_berth_min, 0.0)
        return (base[0], -late, base[1])

    def tide_ship_due(self, waiting):
        """Is a waiting tide-dependent ship near its high water (so resources are kept for it)?"""
        if not self.on["reserve"]:
            return False
        now = self.view.now
        if not any(s.tide_dependent and s.ready for s in waiting):
            return False
        return any(0.0 <= hw - now <= self.reserve_window for hw in self.view.high_waters())

    def pilots_at_hand(self, zone):
        """Pilots of a zone that can be had within the reserve window: free now, called and on their way, and
        those the engine can still call when a call is met within the window (math.inf: no cap)."""
        v = self.view
        n = v.pilots_free(zone) + sum(1 for t in v.pilots_arriving(zone) if t <= self.reserve_window)
        if v.pilot_call_delay_min <= self.reserve_window:
            n += v.pilots_callable(zone)
        return n

    def short_of(self):
        """reserve_mode "river": few river pilots or pilot boats left (every other pilot ship is then held)."""
        return self.pilots_at_hand("river") <= self.reserve_pilots or self.view.pilot_boats_free() <= self.reserve_boats

    @staticmethod
    def boards_by_boat(ship, first_zone):
        """Does its pilot board it by boat (an arrival at the station or at anchor, its first stretch at sea or on the
        river), so that clearing it takes a pilot boat now (engine.pilot_available)?"""
        return (not ship.departing and ship.state in ("wait_clearance", "anchored")
                and first_zone in ("sea", "river"))

    def kept_for(self, tide_waits):
        """What is kept for the tide-dependent ships left waiting this round for the tide or a pilot (those the
        destination or the weather holds would not go at this high water): per zone, the pilots each needs in every
        zone its voyage passes (they are taken or booked when it is cleared), and a pilot boat for each that boards by
        boat. {"pilots": {zone: n}, "boats": n}."""
        view = self.view
        pilots, boats = {}, 0
        for ship, result in tide_waits:
            if result.reason not in ("tide", "pilot") or not result.route:
                continue
            zones = [z for z, _ in view.pilot_zones(result.route)]
            for z in dict.fromkeys(zones):
                pilots[z] = pilots.get(z, 0) + ship.pilots_needed(z)
            boats += 1 if self.boards_by_boat(ship, zones[0] if zones else None) else 0
        return {"pilots": pilots, "boats": boats}

    def takes_kept(self, ship, kept):
        """Would clearing this ship now take pilots or a boat kept for the tide-dependent ships? Yes when, in a zone its
        voyage passes, the pilots that can be had within the reserve window less its own would be fewer than are kept
        there, or it boards by boat with no more boats free than are kept. A ship whose checks fail is not held: it
        does not go anyway, and clear() records why."""
        view = self.view
        tight = {z for z, n in kept["pilots"].items() if self.pilots_at_hand(z) < n + MOST_PILOTS}
        boats_tight = kept["boats"] > 0 and view.pilot_boats_free() <= kept["boats"]
        if not tight and not boats_tight:
            return False                           # (no check needed: none of the kept can be taken)
        check = self.control.check(ship)
        if not check.ok or not check.route:
            return False
        zones = [z for z, _ in view.pilot_zones(check.route)]
        if any(z in tight and self.pilots_at_hand(z) - ship.pilots_needed(z) < kept["pilots"][z]
               for z in dict.fromkeys(zones)):
            return True
        return boats_tight and self.boards_by_boat(ship, zones[0] if zones else None)

    def on_tick(self, now):
        view, control = self.view, self.control
        waiting = [s for s in view.requests() if s.needs_pilot]
        keep = self.tide_ship_due(waiting)
        tide_waits, kept = [], None                # tide-dependent ships left waiting this round, what is kept for them
        for ship in sorted(waiting, key=self.order):   # (distress, then the tide-dependent ships, then the others)
            if not ship.ready:
                continue
            if keep and not ship.tide_dependent and not ship.distress:
                if self.reserve_mode == "river":
                    held = self.short_of()
                else:
                    kept = self.kept_for(tide_waits) if kept is None else kept
                    held = self.takes_kept(ship, kept)
                if held:
                    control.hold(ship, "pilot_reserve")
                    continue                       # kept for the tide-dependent ship this round
            self.rebalance(ship)
            result = control.clear(ship)
            if result.ok or result.removed or result.reason == "pilot_lost":
                continue
            if ship.tide_dependent:
                tide_waits.append((ship, result))
            self.not_cleared(ship, result)
        if self.on["jit"]:
            self.pace()

    def expected_wait(self, ship, result):
        """Minutes an uncleared arrival can expect to wait, by the check it failed (None: unknown or long)."""
        view = self.view
        if result.reason == "pilot":
            # until a pilot is back, on its way or called in (a check failed for a later stretch or a pilot boat
            # still costs a round)
            zones = view.pilot_zones(result.route) if result.route else []
            if not zones:
                return 30.0
            zone = zones[0][0]
            w = view.pilot_wait_min(zone, ship.pilots_needed(zone))
            return None if w == math.inf else max(w, view.round_min)
        if result.reason == "destination" and ship.terminal:
            for k in range(1, 9):
                at = view.now + 30.0 * k
                if any(b - a >= ship.loa for a, b in view.terminal_free(ship.terminal, at)):
                    return 30.0 * k
            return None
        if result.reason == "tide" and result.route:
            for k in range(1, 9):
                if view.tide_ok(ship, result.route, view.now + 30.0 * k):
                    return 30.0 * k
            return None
        return None

    def not_cleared(self, ship, result):
        if self.on["sea_wait"] and not ship.departing and ship.state == "wait_clearance" and ship.at_station:
            w = self.expected_wait(ship, result)
            if w is not None and w <= self.sea_wait_max:
                if self.control.wait_at_sea(ship, self.sea_wait_max).ok:
                    return
        super().not_cleared(ship, result)

    # ------------------------------------------------------------------ speed: just in time to the lock
    def jit_ok(self, ship):
        """May the just-in-time speeds pace this ship? Inland craft always; sea-going ships when asked."""
        return not ship.sea_going or self.jit_sea_going

    def jit_margin(self, ship):
        """Minutes before it can go in that a paced ship is to reach the lock."""
        return 10.0

    def lock_entry(self, model, lock, side, ship, ahead, ahead_sea):
        """Minutes until the ship can go into the lock: every ship queued or coming before it counts (ahead: ships
        coming before it, ahead_sea: the sea-going ones among them)."""
        return model.entry_min(lock, side, ship.loa, ship.beam, ahead=ahead)

    def pace(self):
        model, com = self.snapshot()
        for sid, lock in list(self.slowed.items()):
            s = self.view.ship(sid)
            if s is None:
                del self.slowed[sid]
            elif s.state != "sailing" or s.next_lock != lock:
                self.control.clear_speed(s)
                del self.slowed[sid]
        for (lock, side), ships in com.items():
            ahead = ahead_sea = 0
            for t, s in ships:
                entry = self.lock_entry(model, lock, side, s, ahead, ahead_sea)
                ahead += 1
                ahead_sea += 1 if s.sea_going else 0
                if entry is None or not self.jit_ok(s):
                    continue
                kn = C.jit_speed(s, entry - t, margin_min=self.jit_margin(s))
                if kn is not None and self.control.set_speed(s, kn).ok:
                    self.slowed[s.id] = lock

    # ------------------------------------------------------------------ locks
    def choose_chamber(self, ship, lock, options, default):
        # inland craft only: a sea-going ship goes before the craft queued at its side (lock priority 3 against 4),
        # which the estimate does not see, so it would think the ship's wait longer than it is; the engine's lock
        # planner also moves a sea-going ship to a chamber open at its side (MODEL.md §14). Phase 0 (run 0048): a
        # tanker moved this way at Terneuzen waited 0.88 h against 0.23 h
        if not self.on["chamber"] or len(options) < 2 or ship.sea_going:
            return None
        model, _ = self.snapshot()
        side = ship.next_lock_side
        if side is None:
            return None
        t = {c: model.entry_min(lock, side, ship.loa, ship.beam, chamber=c) for c in options}
        t = {c: v for c, v in t.items() if v is not None}
        if not t:
            return None
        best = min(t, key=t.get)
        return best if t[best] + 5.0 < t.get(default, float("inf")) else None

    def keep_lock_open(self, lock, chamber, default):
        if not self.on["lookahead"] or default:
            return None
        model, com = self.snapshot()
        c = model.chambers(lock).get(chamber)
        if c is None or c["state"] != "open":
            return None
        inside = [self.view.ship(i) for i in c["inside"]]
        if any(s is not None and (s.tide_dependent or s.ulcv) for s in inside):
            return None
        side, tc = c["side"], C.cycle_min(lock)
        u_in = sum(self.weight(s) for s in inside if s is not None)
        u_in += sum(self.weight(s) for s in (self.view.ship(i) for i in c["waiting_" + C.other_side(side)]) if s is not None)
        for eta, s in com.get((lock, side), ()):
            if eta > self.horizon:
                break
            if not model.room_left(lock, chamber, s.loa, s.beam):
                continue
            if self.weight(s) * tc > max(u_in, 0.5) * eta:
                return True
        return None


class _WithAvoid:
    """A ShipView whose avoid-set is the one about to be drawn (for the avoid_locks hook)."""

    def __init__(self, ship, avoid):
        self._ship, self._avoid = ship, tuple(avoid)

    def __getattr__(self, name):
        return getattr(self._ship, name)

    @property
    def avoid_locks(self):
        return self._avoid

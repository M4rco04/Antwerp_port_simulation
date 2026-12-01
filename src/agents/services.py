"""Pilots, pilot boats, tugs and boatmen (PLAN.md §6): pools of light agents with a state.

Fleet sizes come from the repo:
    tugs        data/equipment/tugs.csv (the 42 Antwerp harbour tugs), spread over the Antwerp tug
                bases seen in AIS (src/data/port_infrastructure.py TUG_BASES) in proportion to the
                vessels seen there; the other bases (Vlissingen, Terneuzen, ...) get the tugs AIS saw there
    pilot boats data/equipment/pilots_mdk.csv (the 8 LRD/MDK pilot tenders): one is busy for
                PILOT_BOAT_MIN for every boarding / landing at sea and at Vlissingen
    boatmen     data/equipment/pilots_brabo.csv (the Brabo boats, Antwerp's boatmen): one crew per
                mooring / unmooring at or behind the locks (regs §2, HPV 8.4.2)
    pilots      the repo has no count of pilots, so the pilots on duty are a scenario (PILOT_PRESETS). The
                "fixed" pool gives each zone PILOT_PEAK_FACTOR x the most ships that needed a pilot there at
                once in the AIS (port_infrastructure.PILOT_DEMAND), times (1 + return time / time on board)
                since AIS sees only the pilots on board, all on duty all the time. The other presets have a
                rostered base pool (PILOT_BASE) and on-call pilots, called in when the ships coming need more
                (PilotPool.dispatch) and ready PILOT_CALL_DELAY_MIN after the call, at most a cap of them at once:
                    standard  cap = the fixed pool - the base: no more pilots than "fixed", the top called in
                    elastic   no cap: how many pilots a run needs is a result, not a limit
                    scarce    no on-call pilots: the roster alone

A pilot works in one zone (sea: pilot station - Vlissingen; river: Vlissingen - Antwerp; dock:
behind the locks) and after a job is away for its zone's return time (PILOT_RETURN_MIN). The VTS books
the pilots for the later stretches of a voyage when it clears the ship (book): a booked pilot still
takes other jobs that end (time on board + return) before its booking. A booking is never for a time
before now (a change of zone close ahead needs a pilot free now), and taking the pilots of a zone uses
up all of the ship's bookings in that zone. A booking at least a call's delay ahead may go to an on-call
pilot who is not on duty yet: the pilot is called that delay before the booking. Jobs go to the rostered
pilots first, so on-call pilots fall idle and go off duty again.
Pilotage can be stopped for a while (suspend: the event pilots_off, sim/scenario_events.py): until then no pilot of
the zone takes a new job, is booked for one that would start before then, or is called in; pilots on board finish.
A tug sails from its base to the ship (TUG_SPEED_KN, straight line x DETOUR), assists, and sails back.
"""

from __future__ import annotations

import csv
import math
import sys
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EQUIPMENT = ROOT / "data" / "equipment"
PILOT_PEAK_FACTOR = 1.25
PILOT_RETURN_MIN = {"sea": 120.0, "river": 90.0, "dock": 30.0}      # assumed
PILOT_LEG_MIN = {"sea": 150.0, "river": 180.0, "dock": 60.0}        # assumed typical time on board
PILOT_BOAT_MIN = 30.0                                                # assumed, one transfer
BOOKING_EXPIRY_MIN = 360.0          # a pilot booking not taken up 6 h after its time lapses
PILOT_PRESETS = ("fixed", "standard", "elastic", "scarce")
PILOT_DEFAULT_PRESET = "standard"
# the rostered base pool: the 99th percentile of the pilots busy at once (on board or returning) in the model at
# present traffic, plus one, so that at x1.0 a call is needed about 1 % of the time (60-day runs 201 and the S3 and S4
# evaluations' baselines, seeds 2-5, after the warm-up; the river pilots held by the ships stuck at Zuid Everingen,
# MODEL.md §13.1, taken out: river 35, sea 33, dock 15)
PILOT_BASE = {"sea": 34, "river": 36, "dock": 16}
PILOT_CALL_DELAY_MIN = 60.0         # assumed: an on-call pilot is ready this long after the call
PILOT_STANDDOWN_IDLE_MIN = 60.0     # assumed: an on-call pilot free and idle this long goes off duty ...
PILOT_MIN_CALLOUT_MIN = 240.0       # assumed: ... once on duty this long (a call-out is paid for this much at least)
PILOT_LONG_ON_BOARD_MIN = 24 * 60.0  # a pilot on board one ship longer than this is an alert (summary: pilots.alerts)
TUG_SPEED_KN = 8.0
DETOUR = 1.3
KNOT_M_MIN = 1852.0 / 60.0


def _rows(path):
    with open(path, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f, delimiter=";"))


def _infrastructure():
    sys.path.insert(0, str(ROOT / "src" / "data"))
    import port_infrastructure
    return port_infrastructure


@dataclass
class Pilot:
    id: str
    zone: str
    ship: str | None = None
    free_at: float = 0.0
    since: float = 0.0                 # when it went on board its current ship
    bookings: dict = field(default_factory=dict)   # ship id -> time it is booked from (later stretches)
    on_call: bool = False              # an on-call pilot (not of the rostered base pool)
    on_duty: bool = True               # an on-call pilot: from its call until it goes off duty (before: reserved)
    call_at: float | None = None       # an on-call pilot not on duty yet: when it is to be called
    called_at: float | None = None     # an on-call pilot: when it was called (its duty starts then)
    arrives_at: float = 0.0            # an on-call pilot: ready from then (the call's delay after the call)
    kept: bool = False                 # called ahead by the strategy (Control.call_pilots): kept without a booking
    warned: bool = False               # its alert for a long time on board was given


class PilotPool:
    def __init__(self, sizes=None, preset="fixed", base=None, on_call=None):
        """sizes: the fixed pool per zone (default from the AIS, the module's docstring); preset: PILOT_PRESETS;
        base, on_call: {zone: n} overriding the preset's rostered pilots and on-call cap (None or math.inf: no cap)."""
        if sizes is None:
            demand = _infrastructure().PILOT_DEMAND
            # AIS shows the pilots on board; each is also away for the return trip afterwards
            sizes = {z: math.ceil(PILOT_PEAK_FACTOR * d["max"] * (1 + PILOT_RETURN_MIN[z] / PILOT_LEG_MIN[z]))
                     for z, d in demand.items()}
        if preset not in PILOT_PRESETS:
            raise ValueError(f"pilots: one of {', '.join(PILOT_PRESETS)}, not {preset!r}")
        full = dict(sizes)
        b = dict(full) if preset == "fixed" else {z: int(PILOT_BASE.get(z, full[z])) for z in full}
        for z, v in (base or {}).items():
            b[z] = int(v)
        c = {z: {"fixed": 0, "standard": max(full[z] - b[z], 0), "elastic": math.inf, "scarce": 0}[preset] for z in full}
        for z, v in (on_call or {}).items():
            c[z] = math.inf if v is None or v == math.inf else int(v)
        self.preset, self.full, self.base, self.cap = preset, full, b, c
        self.sizes = dict(b)                        # the rostered pilots per zone (the whole pool when "fixed")
        self.pilots = [Pilot(f"{z}_{i + 1}", z) for z, n in b.items() for i in range(n)]
        self.rank = {}                              # ship id -> when it asked the VTS, for the ships with bookings
        self.calling = any(v > 0 for v in c.values())   # may pilots be called in at all
        self._n_on_call = {z: 0 for z in b}         # on-call pilots made so far (their ids)
        self.calls = []                             # (zone, minute, why) of every call
        self.spells = []                            # (zone, from, to) of every on-call duty that ended
        self.jobs = []                              # (zone, on_call, from, to) of every job that ended (time on board)
        self.stopped = {}                           # zone -> minute until which pilotage is stopped (suspend)

    def _job_min(self, zone):
        return PILOT_LEG_MIN[zone] + PILOT_RETURN_MIN[zone]

    # ------------------------------------------------------------------ pilotage stopped
    def suspend(self, zones, until):
        """Stop pilotage in these zones until minute `until` (the event pilots_off): no new job, booking or call
        before then; pilots on board finish their voyage."""
        for z in zones:
            self.stopped[z] = max(self.stopped.get(z, float("-inf")), float(until))

    def off(self, zone, t):
        """Is pilotage of the zone stopped at minute t?"""
        return bool(self.stopped) and t < self.stopped.get(zone, float("-inf"))

    def resumes(self, zone, t):
        """The first minute from t at which the zone's pilotage is not stopped."""
        return max(t, self.stopped.get(zone, float("-inf"))) if self.off(zone, t) else t

    # ------------------------------------------------------------------ the on-call pilots
    def on_call_count(self, zone):
        """On-call pilots of the zone counted against its cap: on duty, on their way or reserved."""
        return sum(1 for p in self.pilots if p.on_call and p.zone == zone)

    def callable(self, zone):
        """How many more on-call pilots of the zone could be called now (math.inf: no cap)."""
        cap = self.cap.get(zone, 0)
        return cap if cap == math.inf else max(cap - self.on_call_count(zone), 0)

    def _new_on_call(self, zone):
        self._n_on_call[zone] += 1
        p = Pilot(f"{zone}_c{self._n_on_call[zone]}", zone, free_at=math.inf, on_call=True, on_duty=False)
        self.pilots.append(p)
        return p

    def _go_on_duty(self, p, now, why):
        p.on_duty, p.call_at, p.called_at = True, None, now
        p.arrives_at = p.free_at = now + PILOT_CALL_DELAY_MIN
        self.calls.append((p.zone, now, why))

    def call(self, zone, n, now, why="short"):
        """Call up to n on-call pilots of the zone now (ready after the call's delay). Returns how many."""
        if self.off(zone, now):
            return 0
        k = int(min(n, self.callable(zone)))
        for _ in range(k):
            self._go_on_duty(self._new_on_call(zone), now, why)
        return k

    def plan_call(self, zone, n, call_at, now):
        """Reserve up to n on-call pilots of the zone to be called at minute call_at (now at the earliest), kept
        without a booking (Control.call_pilots). Returns how many."""
        if self.off(zone, max(call_at, now)):
            return 0
        k = int(min(n, self.callable(zone)))
        for _ in range(k):
            p = self._new_on_call(zone)
            p.call_at, p.kept = max(call_at, now), True
        return k

    def maintain(self, now):
        """Every step: call the reserved on-call pilots whose time has come (not while pilotage is stopped); let go
        of those whose booking ended before they were called."""
        for p in [p for p in self.pilots if p.on_call and not p.on_duty]:
            if not p.bookings and not p.kept:
                self.pilots.remove(p)
            elif p.call_at is not None and p.call_at <= now and not self.off(p.zone, now):
                self._go_on_duty(p, now, "booking" if p.bookings else "strategy")

    def _spoken_for(self, p, until):
        """Has the pilot a booking that a job taken before `until` would run into?"""
        job = self._job_min(p.zone)
        return any(t < until + job for t in p.bookings.values())

    def dispatch(self, now, demand):
        """The on-call rule, once a planning round. demand: {zone: [minute, ...]}, one entry for each pilot the
        ships coming will want then (engine.pilot_demand). Each want is met by the pilot on duty or on its way
        that is free soonest, if it is free by the want's time or, for a want sooner than a call could be met,
        by when a pilot called now would come; for the wants left over pilots are called now (up to the cap).
        On-call pilots that no want needs, free and idle for PILOT_STANDDOWN_IDLE_MIN and on duty for
        PILOT_MIN_CALLOUT_MIN, go off duty. Returns the number called."""
        if not self.calling:
            return 0
        self._expire(now)
        delay = PILOT_CALL_DELAY_MIN
        called = 0
        for zone in self.base:
            # pilotage stopped: nobody is called (the wants wait for its end), and idle on-call pilots go off duty
            wants = [] if self.off(zone, now) else sorted(max(t, now) for t in demand.get(zone, ()))
            until = max([now + delay] + [max(t, now + delay) for t in wants])
            supply = sorted((self.expected_free(p, now), p.on_call, i) for i, p in enumerate(self.pilots)
                            if p.zone == zone and p.on_duty and not self._spoken_for(p, until))
            j = short = 0
            for t in wants:
                if j < len(supply) and supply[j][0] <= max(t, now + delay):
                    j += 1
                else:
                    short += 1
            idle = [self.pilots[i] for _, on_call, i in supply[j:] if on_call]
            for p in idle:
                if (p.ship is None and not p.bookings and now - max(p.free_at, p.arrives_at) >= PILOT_STANDDOWN_IDLE_MIN
                        and now - p.called_at >= PILOT_MIN_CALLOUT_MIN):
                    self.spells.append((p.zone, p.called_at, now))
                    self.pilots.remove(p)
            if short:
                called += self.call(zone, short, now)
        return called

    def long_on_board(self, now):
        """Pilots on board one ship for longer than PILOT_LONG_ON_BOARD_MIN, each named once."""
        out = []
        for p in self.pilots:
            if p.ship is not None and not p.warned and now - p.since > PILOT_LONG_ON_BOARD_MIN:
                p.warned = True
                out.append(p)
        return out

    def on_duty(self, zone, now):
        """Pilots of the zone on duty and there (on-call pilots on their way not counted)."""
        return sum(1 for p in self.pilots if p.zone == zone and p.on_duty and p.arrives_at <= now)

    def arriving(self, zone, now):
        """Minutes until each called pilot of the zone on its way is ready, soonest first."""
        return sorted(p.arrives_at - now for p in self.pilots if p.zone == zone and p.on_duty and p.arrives_at > now)

    def wait_min(self, zone, n, now, calls=True):
        """Minutes until n pilots of the zone can take a new job: free now, back from a job or on their way, then
        (calls) called now, a call's delay away. math.inf when there are not n."""
        job = self._job_min(zone)
        t = []
        for p in self.pilots:
            if p.zone == zone and p.on_duty:
                at = self.resumes(zone, self.expected_free(p, now))
                if not self._clash(p, at, at + job):
                    t.append(at - now)
        if calls:                                   # (a call is made once pilotage is not stopped)
            t += [self.resumes(zone, now) - now + PILOT_CALL_DELAY_MIN] * int(min(self.callable(zone), n))
        t.sort()
        return t[n - 1] if len(t) >= n else math.inf

    def retime(self, ship_id, zone, at, now):
        """Move the ship's bookings in a zone to minute `at` (a speed order changed when it gets there). A booking
        moved onto another ship's time of the same pilot stays: the pilot serves the ship that comes first."""
        for p in self.pilots:
            if p.zone == zone and ship_id in p.bookings:
                p.bookings[ship_id] = at
                if not p.on_duty:
                    p.call_at = max(at - PILOT_CALL_DELAY_MIN, now)

    def _expire(self, now):
        for p in self.pilots:                       # a booking not used long after its time lapses
            for k in [k for k, t in p.bookings.items() if now > t + BOOKING_EXPIRY_MIN]:
                del p.bookings[k]

    def _clash(self, p, start, end, ship_id=None, rank=None):
        """Another ship's booking of p would fall inside [start, end) or begin within one job of it. With rank
        (when the ship taking a pilot now asked the VTS), only the bookings of ships that asked before it count:
        first come, first served. Bookings counted whoever made them, so a ship that needed a pilot now lost
        every free one to the later stretches of ships cleared after it; at twice the traffic a ship ready to
        leave a quay waited days for a river pilot while the arrival booked onto its quay lay alongside holding
        one (a gridlock)."""
        job = self._job_min(p.zone)
        return any(k != ship_id and start - job < t < end
                   and (rank is None or self.rank.get(k, float("-inf")) <= rank) for k, t in p.bookings.items())

    def free(self, zone, now, ship_id=None, rank=None):
        """Pilots of the zone free now for ship_id: not on board, back from their last job, booked by
        this ship or with no other ship's booking before this job (time on board + return) ends."""
        self._expire(now)
        if self.off(zone, now):                     # pilotage stopped: no new job
            return []
        job = self._job_min(zone)
        return [p for p in self.pilots if p.zone == zone and p.on_duty and p.ship is None and p.free_at <= now
                and (ship_id in p.bookings or not self._clash(p, now, now + job, ship_id, rank))]

    def available(self, zone, n, now, ship_id=None, rank=None):
        return len(self.free(zone, now, ship_id, rank)) >= n

    def take(self, zone, n, ship_id, now, rank=None, choose=None):
        """n free pilots of the zone for ship_id, its own booked pilots first, then the rostered ones (so the
        on-call pilots fall idle and go off duty), or None. choose(free, n) -> the n to take (the VTS strategy's
        assign_pilots), or None for this order."""
        free = self.free(zone, now, ship_id, rank)
        free.sort(key=lambda p: (ship_id not in p.bookings, p.on_call))
        if len(free) < n:
            return None
        got = free[:n] if choose is None else choose(free, n)
        for p in got:
            p.ship, p.since = ship_id, now
        for p in self.pilots:                       # its other bookings in this zone are used up: a booked
            if p.zone == zone:                      # pilot it did not take would else stay blocked for hours
                p.bookings.pop(ship_id, None)
        return got

    def release(self, pilots, now):
        for p in pilots:
            self.jobs.append((p.zone, p.on_call, p.since, now))
            p.ship, p.free_at = None, now + PILOT_RETURN_MIN[p.zone]

    def expected_free(self, p, now):
        """When a pilot will be free again: on board, after its usual time on board and the return; an on-call
        pilot not called yet, a call's delay after it is to be called."""
        if not p.on_duty:
            return max(now, p.call_at if p.call_at is not None else now) + PILOT_CALL_DELAY_MIN
        if p.ship is not None:
            return max(now, p.since + PILOT_LEG_MIN[p.zone]) + PILOT_RETURN_MIN[p.zone]
        return max(now, p.free_at)

    def _bookable(self, zone, at, now, ship_id=None):
        """Pilots that will be back by `at` and have no other booking within one job of it, those on duty first. None
        for a job that would start while pilotage is stopped."""
        if self.off(zone, at):
            return []
        job = self._job_min(zone)
        return sorted((p for p in self.pilots if p.zone == zone and self.expected_free(p, now) <= at
                       and not self._clash(p, at, at + job, ship_id)),
                      key=lambda p: (not p.on_duty, self.expected_free(p, now)))

    def _to_call(self, zone, at, now):
        """On-call pilots not on duty yet that could be booked for `at`: none sooner than a call's delay away, nor
        any that would be called, or start, while pilotage is stopped."""
        if self.off(zone, at) or self.off(zone, at - PILOT_CALL_DELAY_MIN):
            return 0
        return 0 if at < now + PILOT_CALL_DELAY_MIN - 1e-9 else self.callable(zone)

    def can_book(self, zone, n, at, now, ship_id=None):
        self._expire(now)
        have = len(self._bookable(zone, at, now, ship_id))
        return have >= n or have + self._to_call(zone, at, now) >= n

    def book(self, zone, n, ship_id, at, now, rank=None):
        """Book n pilots of the zone for ship_id from time `at`; False (nothing booked) if not enough. The pilots
        on duty first; the rest on-call pilots, to be called a call's delay before `at`."""
        self._expire(now)
        got = self._bookable(zone, at, now, ship_id)[:n]
        if len(got) < n:
            if len(got) + self._to_call(zone, at, now) < n:
                return False
            for _ in range(n - len(got)):
                p = self._new_on_call(zone)
                p.call_at = at - PILOT_CALL_DELAY_MIN
                got.append(p)
        for p in got:
            p.bookings[ship_id] = at
        if rank is not None:
            self.rank[ship_id] = rank
        return True

    def cancel(self, ship_id):
        for p in self.pilots:
            p.bookings.pop(ship_id, None)
        self.rank.pop(ship_id, None)

    def booked(self, zone, now):
        return sum(len(p.bookings) for p in self.pilots if p.zone == zone)

    def busy(self, zone, now):
        """Pilots of the zone on a job: on board or on their way back (on-call pilots on their way to their
        first job not counted: PilotPool.arriving)."""
        return sum(1 for p in self.pilots if p.zone == zone and p.on_duty and p.arrives_at <= now
                   and (p.ship or p.free_at > now))


class CounterPool:
    """Identical units busy until a time (pilot boats, boatmen crews)."""

    def __init__(self, n, name):
        self.n, self.name, self.busy_until = n, name, [0.0] * n

    def available(self, now):
        return sum(1 for t in self.busy_until if t <= now)

    def take(self, now, minutes):
        for i, t in enumerate(self.busy_until):
            if t <= now:
                self.busy_until[i] = now + minutes
                return True
        return False

    def hold(self, now):
        """Take a unit until release() (open-ended)."""
        return self.take(now, math.inf)

    def release(self, now):
        for i, t in enumerate(self.busy_until):
            if t == math.inf:
                self.busy_until[i] = now
                return


def pilot_boats():
    return CounterPool(len(_rows(EQUIPMENT / "pilots_mdk.csv")), "pilot boats")


def boatmen():
    names = {r["Name"].replace(" ", "").upper() for r in _rows(EQUIPMENT / "pilots_brabo.csv")}
    return CounterPool(len(names), "boatmen")


@dataclass
class Tug:
    id: str
    name: str
    bollard_pull_t: float | None
    base: str
    x: float
    y: float
    ship: str | None = None
    free_at: float = 0.0


class TugPool:
    def __init__(self, places):
        """places: graph.graph["places"] with the tug bases; positions via the graph nodes."""
        self.places = places
        infra = _infrastructure()
        rows = _rows(EQUIPMENT / "tugs.csv")
        bases = [b for b in infra.TUG_BASES if b["name"] in places]
        antwerp = [b for b in bases if b["area"] == "antwerp_port"]
        total = sum(b["vessels"] for b in antwerp)
        share = [b["vessels"] / total * len(rows) for b in antwerp]
        counts = [int(v) for v in share]
        for i in sorted(range(len(antwerp)), key=lambda i: -(share[i] - counts[i]))[:len(rows) - sum(counts)]:
            counts[i] += 1
        self.tugs = []
        it = iter(rows)
        for b, n in zip(antwerp, counts):
            for _ in range(n):
                r = next(it)
                bp = r.get("Bollard pull (t)", "").split(" ")[0].replace(",", ".")
                self.tugs.append(Tug(r["Tug name"], r["Tug name"], float(bp) if bp.replace(".", "").isdigit() else None,
                                     b["name"], 0.0, 0.0))
        for b in bases:
            if b["area"] != "antwerp_port":
                self.tugs += [Tug(f"{b['name']}_{i + 1}", f"tug at {b['area']}", None, b["name"], 0.0, 0.0)
                              for i in range(b["vessels"])]
        self.base_xy = {}

    def bind(self, xy_of_node):
        for name, p in self.places.items():
            if p["kind"] == "tug_base":
                self.base_xy[name] = xy_of_node(p["node"])
        for t in self.tugs:
            t.x, t.y = self.base_xy[t.base]

    def request(self, n, x, y, ship_id, now, choose=None):
        """The n nearest free tugs; returns (tugs, ready time) or (None, None). choose(free, n) -> the n to send
        (free nearest first; the VTS strategy's assign_tugs), or None for the nearest."""
        free = [t for t in self.tugs if t.ship is None and t.free_at <= now]
        if len(free) < n:
            return None, None
        free.sort(key=lambda t: math.hypot(t.x - x, t.y - y))
        chosen = free[:n] if choose is None else choose(free, n)
        ready = now
        for t in chosen:
            t.ship = ship_id
            ready = max(ready, now + DETOUR * math.hypot(t.x - x, t.y - y) / (TUG_SPEED_KN * KNOT_M_MIN))
        return chosen, ready

    def release(self, tugs, x, y, now):
        """Done at (x, y): each tug sails back to its base."""
        for t in tugs:
            bx, by = self.base_xy[t.base]
            t.ship, t.free_at = None, now + DETOUR * math.hypot(bx - x, by - y) / (TUG_SPEED_KN * KNOT_M_MIN)
            t.x, t.y = bx, by

    def busy(self, now):
        return sum(1 for t in self.tugs if t.ship or t.free_at > now)

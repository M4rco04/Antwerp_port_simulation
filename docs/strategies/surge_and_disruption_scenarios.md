# Surge and disruption scenarios

Status: **built (30 November 2026), not run yet**: a traffic surge, pilotage stopped, a storm and a lock out of
service (MODEL.md §20, `src/sim/scenario_events.py`), each run beside its twin, and the measures of resilience
(`src/sim/resilience.py`). A fairway closed by an accident and a terminal out of service are designed (§3), not built.
The aim is to test how the strategies (baseline, S1–S4) handle a sudden surge of traffic for a few days, and how they
recover from a sudden event that takes part of the port away. It replaces the disruption wrapper B5 of
`port_management_strategies.md` (§3, §7). B5 made its closure through a strategy lever, `restrict`, which can only
restrict water, lasts at most 24 h and can be lifted. Here the events are inputs of the run, applied by the engine
alike for every strategy.

## 1. What is measured

Every event run has a **twin**: the same seed and settings without the event, run beside it. Up to the event the two
are one run (checked on every step of `timeseries.csv`: `identical_before`), so their difference is the event's doing
and nothing else. A storm parts them a little earlier, because ships act on it when they see it coming; the measures
then start where the runs part (`from_day`). From the pair, per seed (`resilience.csv`):

| Measure | Definition |
|---|---|
| Excess waiting | ship-hours waiting (for clearance, at anchor, in a lock queue, for a pilot: `timeseries.csv` → `waiting_ships`, planned anchor stays left out) in the event run less in the twin, from the event's start to the end of the run; also for the sea-going and the container ships. It is the area of the "resilience triangle" (Bruneau et al. 2003) |
| Peak backlog | the largest excess of ships waiting, and how many hours after the start |
| Recovery time | hours from the event's end until the 6-hour mean excess stays below max(10 % of the twin's waiting, 2 ships) for 24 h (the 10 % of the strategies doc, §7, made proof against single noisy steps). Censored (`recovered` = 0) if the run ends first |
| Cost of recovery | extra fuel (t), extra on-call pilot-hours, the extra delay of the container ships due to berth from the start (the same ships in both runs) and their share over 12 h late, calls dropped (`silent.next_call_dropped`), anchorage overflow (`silent.anchorage_full`), squeeze-pasts, and the event run's `jam` flag |

Strategies are compared in two ways:
- **Resilience:** a strategy's excess (event run less its own twin) against the baseline's on the same seed: the
  difference of differences, with a 95 % interval over the seeds (`py src/sim/resilience.py compare <set> <baseline
  set>`, and the setup page's comparison, which shows the `resilience.*` figures beside the others).
- **Under the event:** a strategy's event run against the baseline's event run, paired by seed as now.

## 2. The surge

`--event traffic_surge:day=14,days=3,factor=3,classes=sea_going` (named `traffic_surge` because "surge" in the model
is the storm surge of the water level, MODEL.md §4.2).

- **Which traffic (decided):** sea-going arrivals × 3 (container ships, bulk and general cargo ships, tankers), inland
  craft unchanged. A wave of sea-going ships is what a port gets when liner services bunch or after a closure
  elsewhere, while inland traffic follows the hinterland, which does not triple overnight. Other classes can be
  named (`classes=container`, `inland`, `all`, or class names joined by `+`). The model has been run with container
  ships at × 2.0 (sets 0039–0041) and with all traffic at × 1.5, never at × 3.
- **How.** The generator draws arrivals in time slices (`_containers_nhpp`, `_background`). In the surge window it
  first draws the usual arrivals, then extra ones at (factor − 1) × the same rate, with the same hour-of-day, weekday
  and daily (Cox) factors, from **streams of their own** (`surge_arrivals`, `surge_attributes`, spawned after the
  others) and numbered from 1,000,001. So every ship of the twin is also in the surge run, at the same time, with the
  same attributes (`tests/test_events.py`; over eight seeds and three days the extra ships were 1.99 × the usual
  ones). A sudden step; `ramp_h` ramps it in and out.
- **Containers** only in `nhpp` mode (replay and weeks cannot be scaled, PINNED.md), the mode of the evaluations.
- **Size.** At × 1.0 about 66 sea-going ships enter a day (record: 29.8 bulk and general cargo, 12.7 container
  ships, 18.5 tankers, 5.1 passenger ships). Three days at × 3 add about 370 sea-going ships, 76 of them container
  ships: six days' worth of container calls, which the four terminals (16 container ships alongside on average) can
  work off only with their spare quay length. Recovery will take days. The smoke runs (§6) set how long a run must
  go on after the surge.

## 3. The disruptions

`--event <kind>:day=14,hours=…,<where>`. An event is known to the strategies when it starts, with its end
(`View.events()`); a storm is also in `view.weather(minute)`, so it is seen coming. While pilotage is stopped the view
shows no pilot free or callable. The strategies are left unchanged, so their ordinary behaviour is what is tested. A
second wave could let them use the event's end, or make that end uncertain, which is where S4's robust scoring should
tell.

| Kind | The real thing | In the model | Built | What it tests |
|---|---|---|---|---|
| `pilots_off` | pilotage stops at short notice (industrial action; boarding at sea stopped): 36 h, all zones (or `zones=sea` …) | `PilotPool.suspend(zones, until)`: no pilot takes a new job, is booked for one that would start before the end, or is called in; pilots on board finish their voyage | yes | the backlog at sea and at the berths, the call-ins after it, S1's reserve, S3's pilot conflicts. It ends in a surge of its own |
| `storm` | 24 h at 9 Bft, gusts 1.35 × the wind (30.6 m/s), from 270°, 980 hPa, ramped over 3 h either side | the hours' weather replaced (never calmer than it was) before the water levels are made from it; every weather rule then applies as it is (no boarding at sea from 8 Bft but by shore-based pilotage, no sea-going start from 9, the ULCV limits, cranes stopped in gusts, the extra tug) and the storm surge follows from wind and pressure | yes | an announced closure: strategies can see it coming |
| `lock_out` | a ship hits a gate: a lock out of service, 48 h (`lock=Berendrecht`, …) | `Lock.out_until`: the lockage under way is finished, no other ship goes in. Ships waiting at it, or coming to its waiting place, go on by the other lock of the pair or of the complex where they can (`divert_from_lock`); new routes keep off it; a ship with no other way waits | yes | the lock planning of S1–S4. None of the four container terminals is behind a lock, so it hits bulk carriers, tankers and inland craft |
| `fairway_closed` | a ship aground or a collision closes a stretch to every ship, e.g. the Nauw van Bath for 24 h | an engine-owned `closed` restriction (every ship, no 24 h cap, not liftable by a strategy), visible in `view.restrictions()` | no | all traffic, both ways, inland craft too |
| `terminal_out` | a container terminal stops (systems, cranes, a strike), e.g. 48 h | the handling timer of its ships stops for the outage and their `leaves` moves; ships still berth while the quay has room | no | S2's quay lever, the JIT of the ships bound there |

Not built, and why each needs more than a hook:

- **`fairway_closed`:** today a cleared ship that meets a closure stops in the fairway in front of it. The VTS check
  must refuse a voyage that would enter the stretch while it is closed. A ship already under way must go to an
  anchorage nearby, as a ship waiting for a pilot does (MODEL.md §13.1).
- **`terminal_out`:** the stay is a timer (engine `_start_handling`); it must be stopped and restarted.

The storm is a profile set for the run (assumed): the weather record (KNMI Vlissingen, 1 November 2024 to 29 October
2026) has 13 episodes at 8 Bft or more, the longest 6 h, and a single hour at 9 Bft. Real storms would need a longer
KNMI record, which means fetching it.

**Decided (30 November 2026):** `pilots_off` 36 h, `storm` 24 h and `lock_out` 48 h, besides the surge.

## 4. The model under overload

Several valves of the model let a run escape an overload quietly. In an event run they are counted, because a port
that "recovers" by losing ships has not recovered:
- **Calls dropped:** a ship whose next berth zone stays full drops that call after 24 h (`NEXT_CALL_WAIT_MIN`). They
  are counted (`silent.next_call_dropped`, and against the twin in `resilience.csv`). Event runs can lengthen the wait
  without a code change (`--set engine.NEXT_CALL_WAIT_MIN=4320`), so that the demand stays.
- **Anchorages full:** ships then wait at sea (`silent.anchorage_full`, `no_anchorage`).
- **Deadlocks:** squeeze-pasts and the `jam` flag (6 h or more stuck under way) are model-health signals. A jammed
  event run is a model fault to fix before any strategy is judged on it.

## 5. What was built

- `src/sim/scenario_events.py`: the events (read from text, checked, written back), the storm profile, and the
  schedule the engine follows (`Scenario`: started and ended at the start of each step, logged as `event_start` and
  `event_end`).
- The generator's surge (`Generator(surges=...)`), the pilots' stop (`PilotPool.suspend`, `off`), the lock out of
  service (`Lock.out_until`; engine `lock_out`, `lock_back`, `divert_from_lock`, routes keeping off it), the storm in
  the weather (`Simulation`: the planning levels from the weather without it), `View.events()`.
- `timeseries.csv` → `event`, `waiting_ships`, `waiting_sea_going`, `waiting_container`; `summary.json` → `events`,
  `surge_ships`.
- `replicate.py --event` (with `--no-twin` to leave the twins out), `pipeline.py --event`, the Events box of the setup
  page's evaluation card; `src/sim/resilience.py` and `resilience.csv`, `resilience_results.csv`.
- **Off by default:** a run without events is the same run as before (checked: a run of 1.5 days, seed 3, gave the same
  ships and the same series as the code before the change).
- Tests: `tests/test_events.py` (the parts, and a short run of the model with all four events, invariants checked
  every step, against its twin). In a first check of one day with all four events at once the surge added 29 ships,
  three ships went on by another lock instead of Berendrecht and none passed it while it was out, the sea pilots on a
  job fell from 12 to 5 during the stop, the storm blew 9 Bft, no ship jammed, and the run was its twin's until the
  first event. The run with the events took about 2.5 times as long as its twin: ships waiting are checked again
  every round.

## 6. Runs

**Second iteration** (`run_plan_iteration2.md`): to keep every run independent of the others, the settings below that
smoke runs were to decide are fixed in advance at their worst case: every event run and its twin last 40 days, and
a ship whose next berth zone is full waits up to 72 h for it (`--set engine.NEXT_CALL_WAIT_MIN=4320`); there are no
smoke runs and no gate.

- **Settings:** those of the evaluations (× 1.0, pilots `standard`, `nhpp` containers, start 21 October, seeds 2–5),
  with the event from day 14 and the run to day 30 (at least 10 days after a 3-day surge, to be confirmed by the smoke
  runs). × 1.5 is left out: a × 3 surge on it is × 4.5 for three days.
- **Twins (decided):** each event run's twin runs beside it (`replicate.py` puts the two next to each other in its
  queue; with `--workers 2` they run together).
- **Smoke first:** the baseline on seed 2 with each event, one at a time. Look at the jam flag, calls dropped, run
  time and how long recovery takes, before any strategy runs.
- **Commands** (one set at a time; per strategy `--vts baseline`, `local_lookahead`, `chain_planning`,
  `equilibrium_guidance`, `evolutionary_guidance`):

```
py src/sim/replicate.py --label ev-surge-S0 --vts baseline --days 30 --warmup 12.5 --reps 4 --seed 2 --workers 2 --containers nhpp --pilots standard --no-validation --event traffic_surge:day=14,days=3,factor=3,classes=sea_going
py src/sim/replicate.py --label ev-pilots-S0 --vts baseline --days 30 --warmup 12.5 --reps 4 --seed 2 --workers 2 --containers nhpp --pilots standard --no-validation --event pilots_off:day=14,hours=36
py src/sim/replicate.py --label ev-storm-S0 --vts baseline --days 30 --warmup 12.5 --reps 4 --seed 2 --workers 2 --containers nhpp --pilots standard --no-validation --event storm:day=14,hours=24,bft=9
py src/sim/replicate.py --label ev-lock-S0 --vts baseline --days 30 --warmup 12.5 --reps 4 --seed 2 --workers 2 --containers nhpp --pilots standard --no-validation --event lock_out:day=14,hours=48,lock=Berendrecht
py src/sim/resilience.py compare results/replications/ev-pilots-S1 results/replications/ev-pilots-S0
```

  Berendrecht's ships can go on through Zandvliet beside it. `lock=Kieldrecht` is the harder case: its alternative,
  Kallo, is 310 × 50 m, and the larger ships wait.
- **Volume:** 4 events × 5 strategies × 4 seeds = 80 event runs and 80 twins. At about 1 min per simulated day at
  × 1.0, and longer while an event lasts, a pair of 30 days takes about 35–45 min side by side on an idle machine:
  about 50–60 h in all, one set at a time. The four events of one strategy and seed have the same twin, so 60 of
  the 80 twins repeat one another; running each twin once would save about a third of the time.

## 7. What the wave should show

- **H1, surge:** strategies that pace arrivals (S1's JIT, S2's speed orders, S3 and S4's start times) turn time at
  anchor into slower sailing. Less fuel and less anchorage overflow for the same backlog. Recovery is set by the
  terminals' spare quay length and differs little between strategies.
- **H2, pilotage stop:** the order in which the backlog is cleared decides the excess waiting. Strategies that clear
  by pilot need and tide (S1's reserve, S3's pilot conflicts) recover faster than first come, first served. On-call
  pilot-hours rise for all.
- **H3, storm:** strategies that see the storm coming in the weather (none uses it yet) gain nothing before it; after
  it, as H2.
- **H4, lock out of service:** the strategies' lock planning (S1's look-ahead is off by default, S3's lock game) meets
  a lock gone and its twin carrying both queues.
- **H5:** S2's degraded mode switches on during an event and off after it.

## 8. Decisions (30 November 2026)

1. **Surge traffic:** sea-going × 3.
2. **Disruptions:** pilotage stop, storm and lock out of service.
3. **Durations:** surge 3 days, pilotage stop 36 h, storm 24 h, lock out 48 h.
4. **Twins:** run beside each event run.

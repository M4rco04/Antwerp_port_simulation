# Run plan, second iteration: three machines, every run independent

Status: **plan (1 December 2026), not started.** It replaces `run_plan.md` (the first iteration's plan) for what is run
next. It is made for the worst case: no machine waits for another, reads another's results or depends on a setting
decided during the iteration, and a machine that fails takes nothing else with it. Two parts:

- **B. The strategies again**, at x1.0 and x1.5, 60 days, one baseline per load, all sets with the same code (every
  result before 28 November was made with code since changed, and each strategy had a baseline of its own).
- **C. The events** (`surge_and_disruption_scenarios.md`): a traffic surge, a pilotage stop, a storm and a lock out of
  service, each strategy with its own twins.

| Machine | Groups | Sets | Runs (each seed, and each twin) | About (this laptop, idle) |
|---|---|---|---|---|
| 1 (this laptop) | G3 (the traffic surge), G4 (the pilotage stop) | 10 | 80 | 34 h |
| 2 | G1 (the strategies at x1.0), G5 (the storm) | 10 | 60 | 28 h |
| 3 | G2 (the strategies at x1.5), G6 (the lock out of service) | 10 | 60 | 34 h |

The times are this laptop's when idle: about 50 s a simulated day at x1.0 and 90 s at x1.5 with two replications at
once; S2 about 2.3 x that at x1.0 and 1.5 x at x1.5, S3 1.1 x, S4 1.2 x; an event run taken as 1.3 x its twin (if it
is 2 x, C takes about a third longer). The first iteration's sets ran about twice as fast on another machine.
`docs/strategies/run_sheet_iteration2.csv` lists every run, one row each, with all its settings (§2).

## 1. Why the runs are independent

- **Nothing is decided during the iteration.** The event runs are long enough and keep their demand whatever happens:
  40 days (the event from day 14, so 23 to 26 days after it ends), and a ship whose next berth zone is full waits up to
  72 h for it instead of giving up the call after 24 h (`--set engine.NEXT_CALL_WAIT_MIN=4320`, in every event run and, through the same set,
  its twin). There are no smoke runs and no gate: no machine waits for another's result.
- **Six groups, each complete in itself.** G1 and G2 are the five strategies at one load (S0 is the reference of S1–S4);
  G3 to G6 are the five strategies under one event (every set has its twins, and S0 under the event is the reference
  of S1–S4). Every comparison is made inside a group, and a group runs whole on one machine. Machines with different
  Python, numpy or processors may give slightly different numbers for the same seed; inside a group that cannot
  happen, so the comparisons stay exact.
- **A machine that fails** loses only its own groups. They are run again from the start on another machine, all five
  sets of a group, never a part of one (a failed machine's folders are not used). A set that stops part-way on a
  working machine goes on with the same command and `--resume` added.
- **No check waits for a person.** Every run records its code, its jam flag and, for an event run, how it compares with
  its twin (`resilience.csv`: identical before the event, recovered or not). They are read at the end. A run with a
  jam is not used until its cause is known; nothing else stops for it.
- **The same code everywhere**, at a commit no push can move (`git checkout --detach 78e8faad`), and each machine's
  software recorded next to its results (step 0).

## 2. The settings of every run

| | B (the strategies) | C (the events) |
|---|---|---|
| Start, weather | `--start "2026-10-21 00:00" --weather bootstrap` | the same |
| Length | `--days 60 --warmup 15` (the port settles by day 12.5 at x1.0, 13.5 at x1.5: Welch on the first iteration's 60-day sets) | `--days 40 --warmup 12.5`, the event on day 14 |
| Seeds | `--seed 2 --reps 4`: seeds 2, 3, 4, 5 | seeds 2, 3, 4, 5, each with its twin (the same seed without the event, run beside it) |
| Containers, load | `--containers nhpp`; x1.0: `--container-rate 1.0 --background-rate 1.0`; x1.5: both 1.5 | `--containers nhpp --container-rate 1.0 --background-rate 1.0` |
| Pilots | `--pilots standard` (x1.5 keeps today's roster and cap: a test under a shortage of pilots) | the same |
| Strategy | `--vts baseline` (S0), `local_lookahead` (S1), `chain_planning` (S2), `equilibrium_guidance` (S3), `evolutionary_guidance` (S4), each at its defaults | the same |
| Overrides | none | `--set engine.NEXT_CALL_WAIT_MIN=4320` |
| Events | none | one of `"traffic_surge:day=14,days=3,factor=3,classes=sea_going"`, `"pilots_off:day=14,hours=36"`, `"storm:day=14,hours=24,bft=9"`, `"lock_out:day=14,hours=48,lock=Berendrecht"` |
| Other | `--workers 2 --no-validation` | the same |

Not given, so at their defaults in every run: bunching of the container calls on, the schedule's delays on, the other
traffic on, routing by lanes. `--workers 1` on a machine with less than 16 GB of memory gives the same results in twice
the time. On this laptop, not while the WSL/Gazebo simulation runs (it halves the speed).

**The run sheet** `docs/strategies/run_sheet_iteration2.csv`: one row per run, 300 in all (200 to run, and
100 for seeds 6 and 7 if §6 calls for them). Each row has every setting of its run in a column of its own: machine,
group, step, its number on the machine, label, event run / twin / run, seed, the event run a twin belongs to, strategy,
its code and options (the defaults, spelled out), the code commit, start, weather, days, warm-up, containers, the two
rates, bunching, delays, other traffic, routing, pilots, overrides, the event and every setting of it (day, hours;
factor, classes and ramp of the surge; zones of the pilotage stop; force, wind, gusts, direction, pressure and ramp of
the storm; the lock), workers, validation, the folder it is saved in, what it depends on (nothing, for every run to be
made), about how long it takes, the command that runs its set, and `done`.

## 3. On every machine, first

```
git fetch origin
git checkout --detach 78e8faad
git status --short src
py -m pytest tests -m "not slow" -q
```

`git status` must print nothing (no change to the code) and the tests must pass (about 2 min). From then on the
checkout does not move: no pull, commit or branch change while a set runs (§7 for sharing the results). Commands are
run from the repository's root, in PowerShell or Git Bash, one set at a time.

## 4. Machine 1 (this laptop): G3 and G4

10 sets, 80 runs, about 34 h on this laptop when idle. All of them start at once and depend on nothing; the steps may be run in any order.

| Step | Group | Label (results/replications/…) | Strategy | Load | Event | Days (warm-up) | Seeds | Runs | About |
|---|---|---|---|---|---|---|---|---|---|
| 1 | G3 | `it2-ev-surge-S0` | baseline (S0) | x1.0 | traffic surge x3 of the sea-going ships, day 14, 3 days | 40 (12.5) | 2, 3, 4, 5 | 4 + 4 twins | 2.6 h |
| 2 | G3 | `it2-ev-surge-S1` | local_lookahead (S1) | x1.0 | traffic surge x3 of the sea-going ships, day 14, 3 days | 40 (12.5) | 2, 3, 4, 5 | 4 + 4 twins | 2.6 h |
| 3 | G3 | `it2-ev-surge-S2` | chain_planning (S2) | x1.0 | traffic surge x3 of the sea-going ships, day 14, 3 days | 40 (12.5) | 2, 3, 4, 5 | 4 + 4 twins | 5.9 h |
| 4 | G3 | `it2-ev-surge-S3` | equilibrium_guidance (S3) | x1.0 | traffic surge x3 of the sea-going ships, day 14, 3 days | 40 (12.5) | 2, 3, 4, 5 | 4 + 4 twins | 2.8 h |
| 5 | G3 | `it2-ev-surge-S4` | evolutionary_guidance (S4) | x1.0 | traffic surge x3 of the sea-going ships, day 14, 3 days | 40 (12.5) | 2, 3, 4, 5 | 4 + 4 twins | 3.1 h |
| 6 | G4 | `it2-ev-pilots-S0` | baseline (S0) | x1.0 | pilotage stopped in all zones, day 14, 36 h | 40 (12.5) | 2, 3, 4, 5 | 4 + 4 twins | 2.6 h |
| 7 | G4 | `it2-ev-pilots-S1` | local_lookahead (S1) | x1.0 | pilotage stopped in all zones, day 14, 36 h | 40 (12.5) | 2, 3, 4, 5 | 4 + 4 twins | 2.6 h |
| 8 | G4 | `it2-ev-pilots-S2` | chain_planning (S2) | x1.0 | pilotage stopped in all zones, day 14, 36 h | 40 (12.5) | 2, 3, 4, 5 | 4 + 4 twins | 5.9 h |
| 9 | G4 | `it2-ev-pilots-S3` | equilibrium_guidance (S3) | x1.0 | pilotage stopped in all zones, day 14, 36 h | 40 (12.5) | 2, 3, 4, 5 | 4 + 4 twins | 2.8 h |
| 10 | G4 | `it2-ev-pilots-S4` | evolutionary_guidance (S4) | x1.0 | pilotage stopped in all zones, day 14, 36 h | 40 (12.5) | 2, 3, 4, 5 | 4 + 4 twins | 3.1 h |

```
# 0. this machine's software, recorded with its results
py -c "import sys, platform, numpy, pandas, scipy, networkx; open('results/replications/it2-environment-machine1.txt', 'w').write(chr(10).join([sys.version, platform.platform(), platform.processor(), 'numpy ' + numpy.__version__, 'pandas ' + pandas.__version__, 'scipy ' + scipy.__version__, 'networkx ' + networkx.__version__]) + chr(10))"
# 1. G3, it2-ev-surge-S0: baseline, x1.0, traffic surge x3 of the sea-going ships, day 14, 3 days; seeds 2, 3, 4, 5 and the twin of each
py src/sim/replicate.py --label it2-ev-surge-S0 --vts baseline --start "2026-10-21 00:00" --weather bootstrap --days 40 --warmup 12.5 --seed 2 --reps 4 --workers 2 --containers nhpp --container-rate 1.0 --background-rate 1.0 --pilots standard --no-validation --set engine.NEXT_CALL_WAIT_MIN=4320 --event "traffic_surge:day=14,days=3,factor=3,classes=sea_going"
# 2. G3, it2-ev-surge-S1: local_lookahead, x1.0, traffic surge x3 of the sea-going ships, day 14, 3 days; seeds 2, 3, 4, 5 and the twin of each
py src/sim/replicate.py --label it2-ev-surge-S1 --vts local_lookahead --start "2026-10-21 00:00" --weather bootstrap --days 40 --warmup 12.5 --seed 2 --reps 4 --workers 2 --containers nhpp --container-rate 1.0 --background-rate 1.0 --pilots standard --no-validation --set engine.NEXT_CALL_WAIT_MIN=4320 --event "traffic_surge:day=14,days=3,factor=3,classes=sea_going"
# 3. G3, it2-ev-surge-S2: chain_planning, x1.0, traffic surge x3 of the sea-going ships, day 14, 3 days; seeds 2, 3, 4, 5 and the twin of each
py src/sim/replicate.py --label it2-ev-surge-S2 --vts chain_planning --start "2026-10-21 00:00" --weather bootstrap --days 40 --warmup 12.5 --seed 2 --reps 4 --workers 2 --containers nhpp --container-rate 1.0 --background-rate 1.0 --pilots standard --no-validation --set engine.NEXT_CALL_WAIT_MIN=4320 --event "traffic_surge:day=14,days=3,factor=3,classes=sea_going"
# 4. G3, it2-ev-surge-S3: equilibrium_guidance, x1.0, traffic surge x3 of the sea-going ships, day 14, 3 days; seeds 2, 3, 4, 5 and the twin of each
py src/sim/replicate.py --label it2-ev-surge-S3 --vts equilibrium_guidance --start "2026-10-21 00:00" --weather bootstrap --days 40 --warmup 12.5 --seed 2 --reps 4 --workers 2 --containers nhpp --container-rate 1.0 --background-rate 1.0 --pilots standard --no-validation --set engine.NEXT_CALL_WAIT_MIN=4320 --event "traffic_surge:day=14,days=3,factor=3,classes=sea_going"
# 5. G3, it2-ev-surge-S4: evolutionary_guidance, x1.0, traffic surge x3 of the sea-going ships, day 14, 3 days; seeds 2, 3, 4, 5 and the twin of each
py src/sim/replicate.py --label it2-ev-surge-S4 --vts evolutionary_guidance --start "2026-10-21 00:00" --weather bootstrap --days 40 --warmup 12.5 --seed 2 --reps 4 --workers 2 --containers nhpp --container-rate 1.0 --background-rate 1.0 --pilots standard --no-validation --set engine.NEXT_CALL_WAIT_MIN=4320 --event "traffic_surge:day=14,days=3,factor=3,classes=sea_going"
# 6. G4, it2-ev-pilots-S0: baseline, x1.0, pilotage stopped in all zones, day 14, 36 h; seeds 2, 3, 4, 5 and the twin of each
py src/sim/replicate.py --label it2-ev-pilots-S0 --vts baseline --start "2026-10-21 00:00" --weather bootstrap --days 40 --warmup 12.5 --seed 2 --reps 4 --workers 2 --containers nhpp --container-rate 1.0 --background-rate 1.0 --pilots standard --no-validation --set engine.NEXT_CALL_WAIT_MIN=4320 --event "pilots_off:day=14,hours=36"
# 7. G4, it2-ev-pilots-S1: local_lookahead, x1.0, pilotage stopped in all zones, day 14, 36 h; seeds 2, 3, 4, 5 and the twin of each
py src/sim/replicate.py --label it2-ev-pilots-S1 --vts local_lookahead --start "2026-10-21 00:00" --weather bootstrap --days 40 --warmup 12.5 --seed 2 --reps 4 --workers 2 --containers nhpp --container-rate 1.0 --background-rate 1.0 --pilots standard --no-validation --set engine.NEXT_CALL_WAIT_MIN=4320 --event "pilots_off:day=14,hours=36"
# 8. G4, it2-ev-pilots-S2: chain_planning, x1.0, pilotage stopped in all zones, day 14, 36 h; seeds 2, 3, 4, 5 and the twin of each
py src/sim/replicate.py --label it2-ev-pilots-S2 --vts chain_planning --start "2026-10-21 00:00" --weather bootstrap --days 40 --warmup 12.5 --seed 2 --reps 4 --workers 2 --containers nhpp --container-rate 1.0 --background-rate 1.0 --pilots standard --no-validation --set engine.NEXT_CALL_WAIT_MIN=4320 --event "pilots_off:day=14,hours=36"
# 9. G4, it2-ev-pilots-S3: equilibrium_guidance, x1.0, pilotage stopped in all zones, day 14, 36 h; seeds 2, 3, 4, 5 and the twin of each
py src/sim/replicate.py --label it2-ev-pilots-S3 --vts equilibrium_guidance --start "2026-10-21 00:00" --weather bootstrap --days 40 --warmup 12.5 --seed 2 --reps 4 --workers 2 --containers nhpp --container-rate 1.0 --background-rate 1.0 --pilots standard --no-validation --set engine.NEXT_CALL_WAIT_MIN=4320 --event "pilots_off:day=14,hours=36"
# 10. G4, it2-ev-pilots-S4: evolutionary_guidance, x1.0, pilotage stopped in all zones, day 14, 36 h; seeds 2, 3, 4, 5 and the twin of each
py src/sim/replicate.py --label it2-ev-pilots-S4 --vts evolutionary_guidance --start "2026-10-21 00:00" --weather bootstrap --days 40 --warmup 12.5 --seed 2 --reps 4 --workers 2 --containers nhpp --container-rate 1.0 --background-rate 1.0 --pilots standard --no-validation --set engine.NEXT_CALL_WAIT_MIN=4320 --event "pilots_off:day=14,hours=36"
```

## 5. Machine 2: G1 and G5

10 sets, 60 runs, about 28 h on this laptop when idle. All of them start at once and depend on nothing; the steps may be run in any order.

| Step | Group | Label (results/replications/…) | Strategy | Load | Event | Days (warm-up) | Seeds | Runs | About |
|---|---|---|---|---|---|---|---|---|---|
| 1 | G1 | `it2-x1.0-S0` | baseline (S0) | x1.0 | none | 60 (15) | 2, 3, 4, 5 | 4 | 1.7 h |
| 2 | G1 | `it2-x1.0-S1` | local_lookahead (S1) | x1.0 | none | 60 (15) | 2, 3, 4, 5 | 4 | 1.7 h |
| 3 | G1 | `it2-x1.0-S2` | chain_planning (S2) | x1.0 | none | 60 (15) | 2, 3, 4, 5 | 4 | 3.8 h |
| 4 | G1 | `it2-x1.0-S3` | equilibrium_guidance (S3) | x1.0 | none | 60 (15) | 2, 3, 4, 5 | 4 | 1.8 h |
| 5 | G1 | `it2-x1.0-S4` | evolutionary_guidance (S4) | x1.0 | none | 60 (15) | 2, 3, 4, 5 | 4 | 2.0 h |
| 6 | G5 | `it2-ev-storm-S0` | baseline (S0) | x1.0 | storm of 9 Bft, day 14, 24 h | 40 (12.5) | 2, 3, 4, 5 | 4 + 4 twins | 2.6 h |
| 7 | G5 | `it2-ev-storm-S1` | local_lookahead (S1) | x1.0 | storm of 9 Bft, day 14, 24 h | 40 (12.5) | 2, 3, 4, 5 | 4 + 4 twins | 2.6 h |
| 8 | G5 | `it2-ev-storm-S2` | chain_planning (S2) | x1.0 | storm of 9 Bft, day 14, 24 h | 40 (12.5) | 2, 3, 4, 5 | 4 + 4 twins | 5.9 h |
| 9 | G5 | `it2-ev-storm-S3` | equilibrium_guidance (S3) | x1.0 | storm of 9 Bft, day 14, 24 h | 40 (12.5) | 2, 3, 4, 5 | 4 + 4 twins | 2.8 h |
| 10 | G5 | `it2-ev-storm-S4` | evolutionary_guidance (S4) | x1.0 | storm of 9 Bft, day 14, 24 h | 40 (12.5) | 2, 3, 4, 5 | 4 + 4 twins | 3.1 h |

```
# 0. this machine's software, recorded with its results
py -c "import sys, platform, numpy, pandas, scipy, networkx; open('results/replications/it2-environment-machine2.txt', 'w').write(chr(10).join([sys.version, platform.platform(), platform.processor(), 'numpy ' + numpy.__version__, 'pandas ' + pandas.__version__, 'scipy ' + scipy.__version__, 'networkx ' + networkx.__version__]) + chr(10))"
# 1. G1, it2-x1.0-S0: baseline, x1.0; seeds 2, 3, 4, 5
py src/sim/replicate.py --label it2-x1.0-S0 --vts baseline --start "2026-10-21 00:00" --weather bootstrap --days 60 --warmup 15 --seed 2 --reps 4 --workers 2 --containers nhpp --container-rate 1.0 --background-rate 1.0 --pilots standard --no-validation
# 2. G1, it2-x1.0-S1: local_lookahead, x1.0; seeds 2, 3, 4, 5
py src/sim/replicate.py --label it2-x1.0-S1 --vts local_lookahead --start "2026-10-21 00:00" --weather bootstrap --days 60 --warmup 15 --seed 2 --reps 4 --workers 2 --containers nhpp --container-rate 1.0 --background-rate 1.0 --pilots standard --no-validation
# 3. G1, it2-x1.0-S2: chain_planning, x1.0; seeds 2, 3, 4, 5
py src/sim/replicate.py --label it2-x1.0-S2 --vts chain_planning --start "2026-10-21 00:00" --weather bootstrap --days 60 --warmup 15 --seed 2 --reps 4 --workers 2 --containers nhpp --container-rate 1.0 --background-rate 1.0 --pilots standard --no-validation
# 4. G1, it2-x1.0-S3: equilibrium_guidance, x1.0; seeds 2, 3, 4, 5
py src/sim/replicate.py --label it2-x1.0-S3 --vts equilibrium_guidance --start "2026-10-21 00:00" --weather bootstrap --days 60 --warmup 15 --seed 2 --reps 4 --workers 2 --containers nhpp --container-rate 1.0 --background-rate 1.0 --pilots standard --no-validation
# 5. G1, it2-x1.0-S4: evolutionary_guidance, x1.0; seeds 2, 3, 4, 5
py src/sim/replicate.py --label it2-x1.0-S4 --vts evolutionary_guidance --start "2026-10-21 00:00" --weather bootstrap --days 60 --warmup 15 --seed 2 --reps 4 --workers 2 --containers nhpp --container-rate 1.0 --background-rate 1.0 --pilots standard --no-validation
# 6. G5, it2-ev-storm-S0: baseline, x1.0, storm of 9 Bft, day 14, 24 h; seeds 2, 3, 4, 5 and the twin of each
py src/sim/replicate.py --label it2-ev-storm-S0 --vts baseline --start "2026-10-21 00:00" --weather bootstrap --days 40 --warmup 12.5 --seed 2 --reps 4 --workers 2 --containers nhpp --container-rate 1.0 --background-rate 1.0 --pilots standard --no-validation --set engine.NEXT_CALL_WAIT_MIN=4320 --event "storm:day=14,hours=24,bft=9"
# 7. G5, it2-ev-storm-S1: local_lookahead, x1.0, storm of 9 Bft, day 14, 24 h; seeds 2, 3, 4, 5 and the twin of each
py src/sim/replicate.py --label it2-ev-storm-S1 --vts local_lookahead --start "2026-10-21 00:00" --weather bootstrap --days 40 --warmup 12.5 --seed 2 --reps 4 --workers 2 --containers nhpp --container-rate 1.0 --background-rate 1.0 --pilots standard --no-validation --set engine.NEXT_CALL_WAIT_MIN=4320 --event "storm:day=14,hours=24,bft=9"
# 8. G5, it2-ev-storm-S2: chain_planning, x1.0, storm of 9 Bft, day 14, 24 h; seeds 2, 3, 4, 5 and the twin of each
py src/sim/replicate.py --label it2-ev-storm-S2 --vts chain_planning --start "2026-10-21 00:00" --weather bootstrap --days 40 --warmup 12.5 --seed 2 --reps 4 --workers 2 --containers nhpp --container-rate 1.0 --background-rate 1.0 --pilots standard --no-validation --set engine.NEXT_CALL_WAIT_MIN=4320 --event "storm:day=14,hours=24,bft=9"
# 9. G5, it2-ev-storm-S3: equilibrium_guidance, x1.0, storm of 9 Bft, day 14, 24 h; seeds 2, 3, 4, 5 and the twin of each
py src/sim/replicate.py --label it2-ev-storm-S3 --vts equilibrium_guidance --start "2026-10-21 00:00" --weather bootstrap --days 40 --warmup 12.5 --seed 2 --reps 4 --workers 2 --containers nhpp --container-rate 1.0 --background-rate 1.0 --pilots standard --no-validation --set engine.NEXT_CALL_WAIT_MIN=4320 --event "storm:day=14,hours=24,bft=9"
# 10. G5, it2-ev-storm-S4: evolutionary_guidance, x1.0, storm of 9 Bft, day 14, 24 h; seeds 2, 3, 4, 5 and the twin of each
py src/sim/replicate.py --label it2-ev-storm-S4 --vts evolutionary_guidance --start "2026-10-21 00:00" --weather bootstrap --days 40 --warmup 12.5 --seed 2 --reps 4 --workers 2 --containers nhpp --container-rate 1.0 --background-rate 1.0 --pilots standard --no-validation --set engine.NEXT_CALL_WAIT_MIN=4320 --event "storm:day=14,hours=24,bft=9"
```

## 6. Machine 3: G2 and G6

10 sets, 60 runs, about 34 h on this laptop when idle. All of them start at once and depend on nothing; the steps may be run in any order.

| Step | Group | Label (results/replications/…) | Strategy | Load | Event | Days (warm-up) | Seeds | Runs | About |
|---|---|---|---|---|---|---|---|---|---|
| 1 | G2 | `it2-x1.5-S0` | baseline (S0) | x1.5 | none | 60 (15) | 2, 3, 4, 5 | 4 | 3.0 h |
| 2 | G2 | `it2-x1.5-S1` | local_lookahead (S1) | x1.5 | none | 60 (15) | 2, 3, 4, 5 | 4 | 3.0 h |
| 3 | G2 | `it2-x1.5-S2` | chain_planning (S2) | x1.5 | none | 60 (15) | 2, 3, 4, 5 | 4 | 4.5 h |
| 4 | G2 | `it2-x1.5-S3` | equilibrium_guidance (S3) | x1.5 | none | 60 (15) | 2, 3, 4, 5 | 4 | 3.3 h |
| 5 | G2 | `it2-x1.5-S4` | evolutionary_guidance (S4) | x1.5 | none | 60 (15) | 2, 3, 4, 5 | 4 | 3.4 h |
| 6 | G6 | `it2-ev-lock-S0` | baseline (S0) | x1.0 | Berendrecht out of service, day 14, 48 h | 40 (12.5) | 2, 3, 4, 5 | 4 + 4 twins | 2.6 h |
| 7 | G6 | `it2-ev-lock-S1` | local_lookahead (S1) | x1.0 | Berendrecht out of service, day 14, 48 h | 40 (12.5) | 2, 3, 4, 5 | 4 + 4 twins | 2.6 h |
| 8 | G6 | `it2-ev-lock-S2` | chain_planning (S2) | x1.0 | Berendrecht out of service, day 14, 48 h | 40 (12.5) | 2, 3, 4, 5 | 4 + 4 twins | 5.9 h |
| 9 | G6 | `it2-ev-lock-S3` | equilibrium_guidance (S3) | x1.0 | Berendrecht out of service, day 14, 48 h | 40 (12.5) | 2, 3, 4, 5 | 4 + 4 twins | 2.8 h |
| 10 | G6 | `it2-ev-lock-S4` | evolutionary_guidance (S4) | x1.0 | Berendrecht out of service, day 14, 48 h | 40 (12.5) | 2, 3, 4, 5 | 4 + 4 twins | 3.1 h |

```
# 0. this machine's software, recorded with its results
py -c "import sys, platform, numpy, pandas, scipy, networkx; open('results/replications/it2-environment-machine3.txt', 'w').write(chr(10).join([sys.version, platform.platform(), platform.processor(), 'numpy ' + numpy.__version__, 'pandas ' + pandas.__version__, 'scipy ' + scipy.__version__, 'networkx ' + networkx.__version__]) + chr(10))"
# 1. G2, it2-x1.5-S0: baseline, x1.5; seeds 2, 3, 4, 5
py src/sim/replicate.py --label it2-x1.5-S0 --vts baseline --start "2026-10-21 00:00" --weather bootstrap --days 60 --warmup 15 --seed 2 --reps 4 --workers 2 --containers nhpp --container-rate 1.5 --background-rate 1.5 --pilots standard --no-validation
# 2. G2, it2-x1.5-S1: local_lookahead, x1.5; seeds 2, 3, 4, 5
py src/sim/replicate.py --label it2-x1.5-S1 --vts local_lookahead --start "2026-10-21 00:00" --weather bootstrap --days 60 --warmup 15 --seed 2 --reps 4 --workers 2 --containers nhpp --container-rate 1.5 --background-rate 1.5 --pilots standard --no-validation
# 3. G2, it2-x1.5-S2: chain_planning, x1.5; seeds 2, 3, 4, 5
py src/sim/replicate.py --label it2-x1.5-S2 --vts chain_planning --start "2026-10-21 00:00" --weather bootstrap --days 60 --warmup 15 --seed 2 --reps 4 --workers 2 --containers nhpp --container-rate 1.5 --background-rate 1.5 --pilots standard --no-validation
# 4. G2, it2-x1.5-S3: equilibrium_guidance, x1.5; seeds 2, 3, 4, 5
py src/sim/replicate.py --label it2-x1.5-S3 --vts equilibrium_guidance --start "2026-10-21 00:00" --weather bootstrap --days 60 --warmup 15 --seed 2 --reps 4 --workers 2 --containers nhpp --container-rate 1.5 --background-rate 1.5 --pilots standard --no-validation
# 5. G2, it2-x1.5-S4: evolutionary_guidance, x1.5; seeds 2, 3, 4, 5
py src/sim/replicate.py --label it2-x1.5-S4 --vts evolutionary_guidance --start "2026-10-21 00:00" --weather bootstrap --days 60 --warmup 15 --seed 2 --reps 4 --workers 2 --containers nhpp --container-rate 1.5 --background-rate 1.5 --pilots standard --no-validation
# 6. G6, it2-ev-lock-S0: baseline, x1.0, Berendrecht out of service, day 14, 48 h; seeds 2, 3, 4, 5 and the twin of each
py src/sim/replicate.py --label it2-ev-lock-S0 --vts baseline --start "2026-10-21 00:00" --weather bootstrap --days 40 --warmup 12.5 --seed 2 --reps 4 --workers 2 --containers nhpp --container-rate 1.0 --background-rate 1.0 --pilots standard --no-validation --set engine.NEXT_CALL_WAIT_MIN=4320 --event "lock_out:day=14,hours=48,lock=Berendrecht"
# 7. G6, it2-ev-lock-S1: local_lookahead, x1.0, Berendrecht out of service, day 14, 48 h; seeds 2, 3, 4, 5 and the twin of each
py src/sim/replicate.py --label it2-ev-lock-S1 --vts local_lookahead --start "2026-10-21 00:00" --weather bootstrap --days 40 --warmup 12.5 --seed 2 --reps 4 --workers 2 --containers nhpp --container-rate 1.0 --background-rate 1.0 --pilots standard --no-validation --set engine.NEXT_CALL_WAIT_MIN=4320 --event "lock_out:day=14,hours=48,lock=Berendrecht"
# 8. G6, it2-ev-lock-S2: chain_planning, x1.0, Berendrecht out of service, day 14, 48 h; seeds 2, 3, 4, 5 and the twin of each
py src/sim/replicate.py --label it2-ev-lock-S2 --vts chain_planning --start "2026-10-21 00:00" --weather bootstrap --days 40 --warmup 12.5 --seed 2 --reps 4 --workers 2 --containers nhpp --container-rate 1.0 --background-rate 1.0 --pilots standard --no-validation --set engine.NEXT_CALL_WAIT_MIN=4320 --event "lock_out:day=14,hours=48,lock=Berendrecht"
# 9. G6, it2-ev-lock-S3: equilibrium_guidance, x1.0, Berendrecht out of service, day 14, 48 h; seeds 2, 3, 4, 5 and the twin of each
py src/sim/replicate.py --label it2-ev-lock-S3 --vts equilibrium_guidance --start "2026-10-21 00:00" --weather bootstrap --days 40 --warmup 12.5 --seed 2 --reps 4 --workers 2 --containers nhpp --container-rate 1.0 --background-rate 1.0 --pilots standard --no-validation --set engine.NEXT_CALL_WAIT_MIN=4320 --event "lock_out:day=14,hours=48,lock=Berendrecht"
# 10. G6, it2-ev-lock-S4: evolutionary_guidance, x1.0, Berendrecht out of service, day 14, 48 h; seeds 2, 3, 4, 5 and the twin of each
py src/sim/replicate.py --label it2-ev-lock-S4 --vts evolutionary_guidance --start "2026-10-21 00:00" --weather bootstrap --days 40 --warmup 12.5 --seed 2 --reps 4 --workers 2 --containers nhpp --container-rate 1.0 --background-rate 1.0 --pilots standard --no-validation --set engine.NEXT_CALL_WAIT_MIN=4320 --event "lock_out:day=14,hours=48,lock=Berendrecht"
```

## 7. Optional: seeds 6 and 7

Only after a group is done with seeds 2–5, on the machine that ran it, and only if its own figures call for it: when
for any headline figure (B: all ships waiting, pilot ships waiting, fuel; C: excess ship-hours waiting, recovery time)
two or more strategies have a paired interval that includes 0 while their mean difference is more than 2 % of the
reference's, all five sets of that group get seeds 6 and 7 (one more round of two seeds per set; a group is never
extended in part). Six seeds narrow an interval by about a third (t / √n: 1.59 at four seeds, 1.05 at six).

```
# machine 1, G3, it2-ev-surge-S0: seeds 6 and 7 added (with their twins), seeds 2-5 kept
py src/sim/replicate.py --label it2-ev-surge-S0 --vts baseline --start "2026-10-21 00:00" --weather bootstrap --days 40 --warmup 12.5 --seed 2 --reps 6 --workers 2 --containers nhpp --container-rate 1.0 --background-rate 1.0 --pilots standard --no-validation --set engine.NEXT_CALL_WAIT_MIN=4320 --event "traffic_surge:day=14,days=3,factor=3,classes=sea_going" --resume
# machine 1, G3, it2-ev-surge-S1: seeds 6 and 7 added (with their twins), seeds 2-5 kept
py src/sim/replicate.py --label it2-ev-surge-S1 --vts local_lookahead --start "2026-10-21 00:00" --weather bootstrap --days 40 --warmup 12.5 --seed 2 --reps 6 --workers 2 --containers nhpp --container-rate 1.0 --background-rate 1.0 --pilots standard --no-validation --set engine.NEXT_CALL_WAIT_MIN=4320 --event "traffic_surge:day=14,days=3,factor=3,classes=sea_going" --resume
# machine 1, G3, it2-ev-surge-S2: seeds 6 and 7 added (with their twins), seeds 2-5 kept
py src/sim/replicate.py --label it2-ev-surge-S2 --vts chain_planning --start "2026-10-21 00:00" --weather bootstrap --days 40 --warmup 12.5 --seed 2 --reps 6 --workers 2 --containers nhpp --container-rate 1.0 --background-rate 1.0 --pilots standard --no-validation --set engine.NEXT_CALL_WAIT_MIN=4320 --event "traffic_surge:day=14,days=3,factor=3,classes=sea_going" --resume
# machine 1, G3, it2-ev-surge-S3: seeds 6 and 7 added (with their twins), seeds 2-5 kept
py src/sim/replicate.py --label it2-ev-surge-S3 --vts equilibrium_guidance --start "2026-10-21 00:00" --weather bootstrap --days 40 --warmup 12.5 --seed 2 --reps 6 --workers 2 --containers nhpp --container-rate 1.0 --background-rate 1.0 --pilots standard --no-validation --set engine.NEXT_CALL_WAIT_MIN=4320 --event "traffic_surge:day=14,days=3,factor=3,classes=sea_going" --resume
# machine 1, G3, it2-ev-surge-S4: seeds 6 and 7 added (with their twins), seeds 2-5 kept
py src/sim/replicate.py --label it2-ev-surge-S4 --vts evolutionary_guidance --start "2026-10-21 00:00" --weather bootstrap --days 40 --warmup 12.5 --seed 2 --reps 6 --workers 2 --containers nhpp --container-rate 1.0 --background-rate 1.0 --pilots standard --no-validation --set engine.NEXT_CALL_WAIT_MIN=4320 --event "traffic_surge:day=14,days=3,factor=3,classes=sea_going" --resume
# machine 1, G4, it2-ev-pilots-S0: seeds 6 and 7 added (with their twins), seeds 2-5 kept
py src/sim/replicate.py --label it2-ev-pilots-S0 --vts baseline --start "2026-10-21 00:00" --weather bootstrap --days 40 --warmup 12.5 --seed 2 --reps 6 --workers 2 --containers nhpp --container-rate 1.0 --background-rate 1.0 --pilots standard --no-validation --set engine.NEXT_CALL_WAIT_MIN=4320 --event "pilots_off:day=14,hours=36" --resume
# machine 1, G4, it2-ev-pilots-S1: seeds 6 and 7 added (with their twins), seeds 2-5 kept
py src/sim/replicate.py --label it2-ev-pilots-S1 --vts local_lookahead --start "2026-10-21 00:00" --weather bootstrap --days 40 --warmup 12.5 --seed 2 --reps 6 --workers 2 --containers nhpp --container-rate 1.0 --background-rate 1.0 --pilots standard --no-validation --set engine.NEXT_CALL_WAIT_MIN=4320 --event "pilots_off:day=14,hours=36" --resume
# machine 1, G4, it2-ev-pilots-S2: seeds 6 and 7 added (with their twins), seeds 2-5 kept
py src/sim/replicate.py --label it2-ev-pilots-S2 --vts chain_planning --start "2026-10-21 00:00" --weather bootstrap --days 40 --warmup 12.5 --seed 2 --reps 6 --workers 2 --containers nhpp --container-rate 1.0 --background-rate 1.0 --pilots standard --no-validation --set engine.NEXT_CALL_WAIT_MIN=4320 --event "pilots_off:day=14,hours=36" --resume
# machine 1, G4, it2-ev-pilots-S3: seeds 6 and 7 added (with their twins), seeds 2-5 kept
py src/sim/replicate.py --label it2-ev-pilots-S3 --vts equilibrium_guidance --start "2026-10-21 00:00" --weather bootstrap --days 40 --warmup 12.5 --seed 2 --reps 6 --workers 2 --containers nhpp --container-rate 1.0 --background-rate 1.0 --pilots standard --no-validation --set engine.NEXT_CALL_WAIT_MIN=4320 --event "pilots_off:day=14,hours=36" --resume
# machine 1, G4, it2-ev-pilots-S4: seeds 6 and 7 added (with their twins), seeds 2-5 kept
py src/sim/replicate.py --label it2-ev-pilots-S4 --vts evolutionary_guidance --start "2026-10-21 00:00" --weather bootstrap --days 40 --warmup 12.5 --seed 2 --reps 6 --workers 2 --containers nhpp --container-rate 1.0 --background-rate 1.0 --pilots standard --no-validation --set engine.NEXT_CALL_WAIT_MIN=4320 --event "pilots_off:day=14,hours=36" --resume
# machine 2, G1, it2-x1.0-S0: seeds 6 and 7 added, seeds 2-5 kept
py src/sim/replicate.py --label it2-x1.0-S0 --vts baseline --start "2026-10-21 00:00" --weather bootstrap --days 60 --warmup 15 --seed 2 --reps 6 --workers 2 --containers nhpp --container-rate 1.0 --background-rate 1.0 --pilots standard --no-validation --resume
# machine 2, G1, it2-x1.0-S1: seeds 6 and 7 added, seeds 2-5 kept
py src/sim/replicate.py --label it2-x1.0-S1 --vts local_lookahead --start "2026-10-21 00:00" --weather bootstrap --days 60 --warmup 15 --seed 2 --reps 6 --workers 2 --containers nhpp --container-rate 1.0 --background-rate 1.0 --pilots standard --no-validation --resume
# machine 2, G1, it2-x1.0-S2: seeds 6 and 7 added, seeds 2-5 kept
py src/sim/replicate.py --label it2-x1.0-S2 --vts chain_planning --start "2026-10-21 00:00" --weather bootstrap --days 60 --warmup 15 --seed 2 --reps 6 --workers 2 --containers nhpp --container-rate 1.0 --background-rate 1.0 --pilots standard --no-validation --resume
# machine 2, G1, it2-x1.0-S3: seeds 6 and 7 added, seeds 2-5 kept
py src/sim/replicate.py --label it2-x1.0-S3 --vts equilibrium_guidance --start "2026-10-21 00:00" --weather bootstrap --days 60 --warmup 15 --seed 2 --reps 6 --workers 2 --containers nhpp --container-rate 1.0 --background-rate 1.0 --pilots standard --no-validation --resume
# machine 2, G1, it2-x1.0-S4: seeds 6 and 7 added, seeds 2-5 kept
py src/sim/replicate.py --label it2-x1.0-S4 --vts evolutionary_guidance --start "2026-10-21 00:00" --weather bootstrap --days 60 --warmup 15 --seed 2 --reps 6 --workers 2 --containers nhpp --container-rate 1.0 --background-rate 1.0 --pilots standard --no-validation --resume
# machine 2, G5, it2-ev-storm-S0: seeds 6 and 7 added (with their twins), seeds 2-5 kept
py src/sim/replicate.py --label it2-ev-storm-S0 --vts baseline --start "2026-10-21 00:00" --weather bootstrap --days 40 --warmup 12.5 --seed 2 --reps 6 --workers 2 --containers nhpp --container-rate 1.0 --background-rate 1.0 --pilots standard --no-validation --set engine.NEXT_CALL_WAIT_MIN=4320 --event "storm:day=14,hours=24,bft=9" --resume
# machine 2, G5, it2-ev-storm-S1: seeds 6 and 7 added (with their twins), seeds 2-5 kept
py src/sim/replicate.py --label it2-ev-storm-S1 --vts local_lookahead --start "2026-10-21 00:00" --weather bootstrap --days 40 --warmup 12.5 --seed 2 --reps 6 --workers 2 --containers nhpp --container-rate 1.0 --background-rate 1.0 --pilots standard --no-validation --set engine.NEXT_CALL_WAIT_MIN=4320 --event "storm:day=14,hours=24,bft=9" --resume
# machine 2, G5, it2-ev-storm-S2: seeds 6 and 7 added (with their twins), seeds 2-5 kept
py src/sim/replicate.py --label it2-ev-storm-S2 --vts chain_planning --start "2026-10-21 00:00" --weather bootstrap --days 40 --warmup 12.5 --seed 2 --reps 6 --workers 2 --containers nhpp --container-rate 1.0 --background-rate 1.0 --pilots standard --no-validation --set engine.NEXT_CALL_WAIT_MIN=4320 --event "storm:day=14,hours=24,bft=9" --resume
# machine 2, G5, it2-ev-storm-S3: seeds 6 and 7 added (with their twins), seeds 2-5 kept
py src/sim/replicate.py --label it2-ev-storm-S3 --vts equilibrium_guidance --start "2026-10-21 00:00" --weather bootstrap --days 40 --warmup 12.5 --seed 2 --reps 6 --workers 2 --containers nhpp --container-rate 1.0 --background-rate 1.0 --pilots standard --no-validation --set engine.NEXT_CALL_WAIT_MIN=4320 --event "storm:day=14,hours=24,bft=9" --resume
# machine 2, G5, it2-ev-storm-S4: seeds 6 and 7 added (with their twins), seeds 2-5 kept
py src/sim/replicate.py --label it2-ev-storm-S4 --vts evolutionary_guidance --start "2026-10-21 00:00" --weather bootstrap --days 40 --warmup 12.5 --seed 2 --reps 6 --workers 2 --containers nhpp --container-rate 1.0 --background-rate 1.0 --pilots standard --no-validation --set engine.NEXT_CALL_WAIT_MIN=4320 --event "storm:day=14,hours=24,bft=9" --resume
# machine 3, G2, it2-x1.5-S0: seeds 6 and 7 added, seeds 2-5 kept
py src/sim/replicate.py --label it2-x1.5-S0 --vts baseline --start "2026-10-21 00:00" --weather bootstrap --days 60 --warmup 15 --seed 2 --reps 6 --workers 2 --containers nhpp --container-rate 1.5 --background-rate 1.5 --pilots standard --no-validation --resume
# machine 3, G2, it2-x1.5-S1: seeds 6 and 7 added, seeds 2-5 kept
py src/sim/replicate.py --label it2-x1.5-S1 --vts local_lookahead --start "2026-10-21 00:00" --weather bootstrap --days 60 --warmup 15 --seed 2 --reps 6 --workers 2 --containers nhpp --container-rate 1.5 --background-rate 1.5 --pilots standard --no-validation --resume
# machine 3, G2, it2-x1.5-S2: seeds 6 and 7 added, seeds 2-5 kept
py src/sim/replicate.py --label it2-x1.5-S2 --vts chain_planning --start "2026-10-21 00:00" --weather bootstrap --days 60 --warmup 15 --seed 2 --reps 6 --workers 2 --containers nhpp --container-rate 1.5 --background-rate 1.5 --pilots standard --no-validation --resume
# machine 3, G2, it2-x1.5-S3: seeds 6 and 7 added, seeds 2-5 kept
py src/sim/replicate.py --label it2-x1.5-S3 --vts equilibrium_guidance --start "2026-10-21 00:00" --weather bootstrap --days 60 --warmup 15 --seed 2 --reps 6 --workers 2 --containers nhpp --container-rate 1.5 --background-rate 1.5 --pilots standard --no-validation --resume
# machine 3, G2, it2-x1.5-S4: seeds 6 and 7 added, seeds 2-5 kept
py src/sim/replicate.py --label it2-x1.5-S4 --vts evolutionary_guidance --start "2026-10-21 00:00" --weather bootstrap --days 60 --warmup 15 --seed 2 --reps 6 --workers 2 --containers nhpp --container-rate 1.5 --background-rate 1.5 --pilots standard --no-validation --resume
# machine 3, G6, it2-ev-lock-S0: seeds 6 and 7 added (with their twins), seeds 2-5 kept
py src/sim/replicate.py --label it2-ev-lock-S0 --vts baseline --start "2026-10-21 00:00" --weather bootstrap --days 40 --warmup 12.5 --seed 2 --reps 6 --workers 2 --containers nhpp --container-rate 1.0 --background-rate 1.0 --pilots standard --no-validation --set engine.NEXT_CALL_WAIT_MIN=4320 --event "lock_out:day=14,hours=48,lock=Berendrecht" --resume
# machine 3, G6, it2-ev-lock-S1: seeds 6 and 7 added (with their twins), seeds 2-5 kept
py src/sim/replicate.py --label it2-ev-lock-S1 --vts local_lookahead --start "2026-10-21 00:00" --weather bootstrap --days 40 --warmup 12.5 --seed 2 --reps 6 --workers 2 --containers nhpp --container-rate 1.0 --background-rate 1.0 --pilots standard --no-validation --set engine.NEXT_CALL_WAIT_MIN=4320 --event "lock_out:day=14,hours=48,lock=Berendrecht" --resume
# machine 3, G6, it2-ev-lock-S2: seeds 6 and 7 added (with their twins), seeds 2-5 kept
py src/sim/replicate.py --label it2-ev-lock-S2 --vts chain_planning --start "2026-10-21 00:00" --weather bootstrap --days 40 --warmup 12.5 --seed 2 --reps 6 --workers 2 --containers nhpp --container-rate 1.0 --background-rate 1.0 --pilots standard --no-validation --set engine.NEXT_CALL_WAIT_MIN=4320 --event "lock_out:day=14,hours=48,lock=Berendrecht" --resume
# machine 3, G6, it2-ev-lock-S3: seeds 6 and 7 added (with their twins), seeds 2-5 kept
py src/sim/replicate.py --label it2-ev-lock-S3 --vts equilibrium_guidance --start "2026-10-21 00:00" --weather bootstrap --days 40 --warmup 12.5 --seed 2 --reps 6 --workers 2 --containers nhpp --container-rate 1.0 --background-rate 1.0 --pilots standard --no-validation --set engine.NEXT_CALL_WAIT_MIN=4320 --event "lock_out:day=14,hours=48,lock=Berendrecht" --resume
# machine 3, G6, it2-ev-lock-S4: seeds 6 and 7 added (with their twins), seeds 2-5 kept
py src/sim/replicate.py --label it2-ev-lock-S4 --vts evolutionary_guidance --start "2026-10-21 00:00" --weather bootstrap --days 40 --warmup 12.5 --seed 2 --reps 6 --workers 2 --containers nhpp --container-rate 1.0 --background-rate 1.0 --pilots standard --no-validation --set engine.NEXT_CALL_WAIT_MIN=4320 --event "lock_out:day=14,hours=48,lock=Berendrecht" --resume
```

## 8. Sharing the results

When a machine's sets are done (or at a pause, never while a set runs):

```
git checkout main
git pull
git add results/replications/it2-environment-machine<n>.txt results/replications/it2-<its own labels>*
git commit -m "Iteration 2 results: <its groups>, machine <n>"
git push
git checkout --detach 78e8faad
```

Each machine commits only its own folders; the labels are unique, so the pushes do not conflict, in any order.

## 9. What is read out

**B**, inside G1 and inside G2: each strategy against S0, paired by seed (`results/analysis/compare_strategies.py`,
its `PAIRS` set to the `it2-` sets): all ships waiting and pilot ships waiting (ship-hours a day, planned anchor stays
left out), waiting for a pilot, held by the strategy, fuel and CO2 a day, container ships over 2 h and 12 h late,
on-call pilot-hours by zone, time in lock queues by class, anchorage overflow, squeeze-pasts and jams. Then G2
against G1, gain against gain (from two machines, so their differences, not their seeds, are compared): does a
strategy's gain grow with the load and the shortage of pilots?

**C**, inside each of G3 to G6: S1–S4 against S0 (`py src/sim/resilience.py compare results/replications/it2-ev-<event>-S<k>
results/replications/it2-ev-<event>-S0`): excess ship-hours waiting, peak backlog, recovery time, extra fuel and
on-call pilot-hours, extra delay of the container ships, calls dropped; and the event runs against each other as in
B. Hypotheses: `surge_and_disruption_scenarios.md` §7.

## 10. Before starting, and alongside

- `compare_strategies.py`: `PAIRS` for the `it2-` sets (done on any machine, after the runs; it reads only results).
- A strategy and seed have the same twin in all four events, so 60 of C's 80 twins repeat one another; they are kept,
  because sharing them would make the event groups depend on each other.
- Optional: one logged run to trace the container ships moored 12–18 h at DP World Antwerp Gateway in seed 4 (x1.5).
- Optional, after B: the ablations of `run_plan.md` phase 4, on the same seeds and on the machine of their group.

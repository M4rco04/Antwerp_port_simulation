# Results, second iteration (December 2026)

The runs of `run_plan_iteration2.md`: the five strategies at x1.0 and x1.5 (60 days, 15 of warm-up, seeds 2–7) and
four events at x1.0 (40 days, the event on day 14, each run with its twin; the surge and the pilotage stop seeds 2–5,
the storm and the lock seeds 2–7). Pilots `standard` everywhere (x1.5 keeps today's roster: a shortage of pilots).
Every comparison is paired by seed inside its group; ± is the 95 % interval over the seeds, ★ where it excludes 0.
Numbers: `results/analysis/it2_analysis.py` → `it2_strategies.csv`, `it2_events.csv`. The model code (`src/`) is the
same in every run (made at five commits that differ only in results and docs).

## Overview

| | S0 baseline | S1 local look-ahead | S2 chain planning | S3 equilibrium guidance | S4 evolutionary guidance |
|---|---|---|---|---|---|
| What it does | first come first served; tide-dependent ships first; defaults everywhere | rules on a 30-min horizon: pilot reserve for tide-dependent ships, just-in-time speed advice, lock balance | slots for pilots, locks and berths (quay lever) | a game among the ships each round, with a toll for the delay caused to others: start times and speeds | S3's game searched by a genetic algorithm against perturbed futures |
| x1.0: all ships waiting | 467 ship-h/day | −7 | **−10** | −2 | −2 |
| x1.0: waiting for a pilot | 258 ship-h | **−110 (−43 %)** | **−112** | **−109** | **−112** |
| x1.0: fuel | 1,459 t/day | **−7** | **−10** | **−44 (−3 %)** | **−45** |
| x1.5: all ships waiting | 1,275 ship-h/day | **−58 (−4.6 %)** | −56 | **−57** | **−61** |
| x1.5: pilot ships waiting | 371 ship-h/day | **−35** | **−43** | **−43** | **−30** |
| x1.5: waiting for a pilot | 3,272 ship-h | **−1,340 (−41 %)** | **−1,337** | **−1,274** | **−1,301** |
| x1.5: held by the strategy | 0 | +153 ship-h | +147 | +81 | +87 |
| x1.5: fuel | 2,252 t/day | **−54** | **−56** | **−111 (−4.9 %)** | **−105** |
| x1.5: containers > 2 h late | 58 % | **−8 points** | **−7** | **−6** | **−7** |
| Recovery from the events | (reference) | no difference | no difference | no difference | no difference (surge: −720 t extra fuel) |
| Realism (how near to practice) | the calibrated VTS; simpler than the real one, which plans ahead | **highest**: what a VTS could do with today's information and authority | medium: central slot planning with power over the quays | low–medium: outputs usable as advice, the game is not how a VTS works | lowest: decision support, not a live rule |

Bold: the interval excludes 0. Differences are the strategy's less the baseline's on the same seed.

**Reading.** At x1.0 every strategy cuts the waiting for a pilot by about 40 % but the total waiting hardly moves; at
x1.5, with pilots short, all four cut the total waiting by about 4.5 % and the containers more than 2 h late by 6–8
points, and the ships they hold back (80–150 ship-h) are far fewer than the waits for a pilot they save. S3 and S4
save twice the fuel of S1 and S2 (their start times and speeds); S3 matches S4 at much less computing and is the best
overall, while S1, the most realistic, matches the others on waiting and falls behind only on fuel. No strategy changes
how a port recovers from an event: recovery is set by capacity (pilots, quays), not by the order ships are cleared in.
The baseline is simpler than the real VTS, so these gains are an upper bound on what the strategies would add to
today's practice (`MODEL.md` §19 for how well the baseline reproduces the port).

## The strategies against the baseline

**× 1.0** (6 seeds; baseline value, then each strategy less the baseline)

| Figure | Baseline (S0) | S1 local look-ahead | S2 chain planning | S3 equilibrium guidance | S4 evolutionary guidance |
|---|---|---|---|---|---|
| All ships waiting, ship-h/day | 467 | -7 ± 9 | -10 ± 6 ★ | -2 ± 5 | -2 ± 12 |
| Pilot ships waiting, ship-h/day | 123 | +1 ± 10 | -2 ± 3 | +4 ± 7 | +2 ± 11 |
| Waiting for a pilot, ship-h | 258 | -110 ± 24 ★ | -112 ± 21 ★ | -109 ± 31 ★ | -112 ± 27 ★ |
| Held by the strategy, ship-h | 0 | +4 ± 2 ★ | +4 ± 1 ★ | +8 ± 1 ★ | +8 ± 2 ★ |
| Fuel, t/day | 1,459 | -7 ± 5 ★ | -10 ± 2 ★ | -44 ± 4 ★ | -45 ± 8 ★ |
| CO2, t/day | 4,672 | -23 ± 17 ★ | -32 ± 7 ★ | -142 ± 13 ★ | -144 ± 27 ★ |
| Container berth delay, h | 6.54 | -0.08 ± 0.24 | +0.08 ± 0.22 | +0.46 ± 0.48 | +0.26 ± 0.25 ★ |
| Containers > 2 h late, share | 0.33 | -0.01 ± 0.02 | -0.00 ± 0.02 | +0.01 ± 0.02 | +0.01 ± 0.02 |
| Containers > 12 h late, share | 0.15 | -0.00 ± 0.01 | +0.00 ± 0.01 | +0.01 ± 0.02 | +0.00 ± 0.01 |
| Sea on-call pilot-h | 100 | -11 ± 23 | -27 ± 25 ★ | -2 ± 29 | -7 ± 22 |
| River on-call pilot-h | 649 | -7 ± 93 | +79 ± 173 | +77 ± 125 | +48 ± 106 |
| Inland cargo in lock queues, h | 1.31 | -0.04 ± 0.01 ★ | -0.05 ± 0.02 ★ | -0.03 ± 0.02 ★ | -0.03 ± 0.02 ★ |
| Squeeze-pasts | 142 | -32 ± 71 | +10 ± 27 | -39 ± 36 ★ | +17 ± 59 |

**× 1.5** (6 seeds; baseline value, then each strategy less the baseline)

| Figure | Baseline (S0) | S1 local look-ahead | S2 chain planning | S3 equilibrium guidance | S4 evolutionary guidance |
|---|---|---|---|---|---|
| All ships waiting, ship-h/day | 1,275 | -58 ± 41 ★ | -56 ± 61 | -57 ± 44 ★ | -61 ± 43 ★ |
| Pilot ships waiting, ship-h/day | 371 | -35 ± 25 ★ | -43 ± 20 ★ | -43 ± 16 ★ | -30 ± 26 ★ |
| Waiting for a pilot, ship-h | 3,272 | -1340 ± 206 ★ | -1337 ± 201 ★ | -1274 ± 182 ★ | -1301 ± 231 ★ |
| Held by the strategy, ship-h | 0 | +153 ± 45 ★ | +147 ± 27 ★ | +81 ± 9 ★ | +87 ± 12 ★ |
| Fuel, t/day | 2,252 | -54 ± 11 ★ | -56 ± 16 ★ | -111 ± 16 ★ | -105 ± 21 ★ |
| CO2, t/day | 7,213 | -171 ± 36 ★ | -178 ± 51 ★ | -356 ± 51 ★ | -336 ± 66 ★ |
| Container berth delay, h | 10.72 | -0.07 ± 0.76 | -0.51 ± 0.98 | -0.75 ± 0.99 | -0.35 ± 0.72 |
| Containers > 2 h late, share | 0.58 | -0.08 ± 0.02 ★ | -0.07 ± 0.01 ★ | -0.06 ± 0.01 ★ | -0.07 ± 0.02 ★ |
| Containers > 12 h late, share | 0.24 | -0.00 ± 0.02 | -0.00 ± 0.02 | -0.01 ± 0.02 | -0.01 ± 0.02 |
| Sea on-call pilot-h | 3,348 | -249 ± 120 ★ | -219 ± 94 ★ | -5 ± 289 | -330 ± 187 ★ |
| River on-call pilot-h | 9,398 | -272 ± 435 | +365 ± 425 | +332 ± 496 | +29 ± 442 |
| Inland cargo in lock queues, h | 2.20 | -0.06 ± 0.05 ★ | -0.04 ± 0.13 | -0.04 ± 0.12 | -0.07 ± 0.10 |
| Squeeze-pasts | 432 | +6 ± 83 | -0 ± 92 | -6 ± 166 | +26 ± 94 |

## The strategies against S1 (local look-ahead) as the reference

S1 is the most realistic strategy (what a VTS could do with today's information and authority), so here it is the
reference: each strategy less S1 on the same seed. The first baseline (S0) is left out of this comparison.


**× 1.0** (6 seeds; S1's value, then each strategy less S1)

| Figure | S1 local look-ahead | S2 chain planning | S3 equilibrium guidance | S4 evolutionary guidance |
|---|---|---|---|---|
| All ships waiting, ship-h/day | 460 | -3 ± 14 | +5 ± 7 | +5 ± 4 ★ |
| Pilot ships waiting, ship-h/day | 124 | -3 ± 12 | +2 ± 12 | +1 ± 2 |
| Waiting for a pilot, ship-h | 148 | -1 ± 21 | +2 ± 14 | -2 ± 10 |
| Held by the strategy, ship-h | 4 | +0 ± 3 | +4 ± 3 ★ | +4 ± 3 ★ |
| Fuel, t/day | 1,451 | -3 ± 4 | -37 ± 8 ★ | -38 ± 8 ★ |
| CO2, t/day | 4,649 | -9 ± 12 | -119 ± 26 ★ | -121 ± 26 ★ |
| Container berth delay, h | 6.45 | +0.16 ± 0.36 | +0.55 ± 0.32 ★ | +0.35 ± 0.26 ★ |
| Containers > 2 h late, share | 0.32 | +0.01 ± 0.02 | +0.02 ± 0.02 ★ | +0.02 ± 0.01 ★ |
| Containers > 12 h late, share | 0.15 | +0.00 ± 0.01 | +0.01 ± 0.02 | +0.00 ± 0.01 |
| Sea on-call pilot-h | 89 | -16 ± 14 ★ | +9 ± 33 | +4 ± 25 |
| River on-call pilot-h | 642 | +86 ± 167 | +84 ± 108 | +56 ± 130 |
| Inland cargo in lock queues, h | 1.27 | -0.01 ± 0.01 | +0.01 ± 0.02 | +0.01 ± 0.01 |
| Squeeze-pasts | 110 | +42 ± 51 | -7 ± 64 | +50 ± 31 ★ |

**× 1.5** (6 seeds; S1's value, then each strategy less S1)

| Figure | S1 local look-ahead | S2 chain planning | S3 equilibrium guidance | S4 evolutionary guidance |
|---|---|---|---|---|
| All ships waiting, ship-h/day | 1,217 | +2 ± 67 | +1 ± 60 | -3 ± 48 |
| Pilot ships waiting, ship-h/day | 336 | -8 ± 16 | -8 ± 20 | +5 ± 39 |
| Waiting for a pilot, ship-h | 1,932 | +3 ± 108 | +66 ± 63 ★ | +39 ± 103 |
| Held by the strategy, ship-h | 153 | -6 ± 33 | -72 ± 42 ★ | -66 ± 50 ★ |
| Fuel, t/day | 2,198 | -2 ± 8 | -58 ± 8 ★ | -51 ± 19 ★ |
| CO2, t/day | 7,042 | -6 ± 25 | -184 ± 25 ★ | -165 ± 60 ★ |
| Container berth delay, h | 10.64 | -0.44 ± 0.84 | -0.68 ± 0.50 ★ | -0.27 ± 0.71 |
| Containers > 2 h late, share | 0.50 | +0.01 ± 0.02 | +0.02 ± 0.01 ★ | +0.01 ± 0.02 |
| Containers > 12 h late, share | 0.24 | +0.00 ± 0.01 | -0.00 ± 0.01 | -0.00 ± 0.01 |
| Sea on-call pilot-h | 3,100 | +30 ± 136 | +244 ± 314 | -81 ± 213 |
| River on-call pilot-h | 9,126 | +637 ± 239 ★ | +604 ± 383 ★ | +300 ± 313 |
| Inland cargo in lock queues, h | 2.14 | +0.01 ± 0.14 | +0.02 ± 0.13 | -0.01 ± 0.07 |
| Squeeze-pasts | 438 | -7 ± 69 | -12 ± 130 | +20 ± 130 |

**Under the events** (S1's value against its twin, then each strategy less S1)

| Event | Figure | S1 | S2 chain planning | S3 equilibrium guidance | S4 evolutionary guidance |
|---|---|---|---|---|---|
| surge | Excess ship-h waiting (all) | 7,183 | +1377 ± 653 ★ | +778 ± 1730 | +80 ± 1006 |
| surge | Peak excess, ships | 118 | +13 ± 16 | -0 ± 7 | -3 ± 15 |
| surge | Recovery, h after the end | 267 | -4 ± 74 | +38 ± 74 | -30 ± 197 |
| surge | Extra fuel, t | 10,345 | +397 ± 384 ★ | -288 ± 523 | -331 ± 252 ★ |
| pilots | Excess ship-h waiting (all) | 5,663 | -89 ± 387 | -250 ± 156 ★ | +105 ± 561 |
| pilots | Peak excess, ships | 182 | -2 ± 5 | -0 ± 4 | -2 ± 8 |
| pilots | Recovery, h after the end | 86 | +30 ± 180 | +34 ± 175 | +11 ± 219 |
| pilots | Extra fuel, t | 1,099 | +34 ± 194 | -64 ± 247 | +89 ± 233 |
| storm | Excess ship-h waiting (all) | 2,236 | +33 ± 440 | -109 ± 373 | -103 ± 395 |
| storm | Peak excess, ships | 104 | +2 ± 5 | +4 ± 7 | +5 ± 7 |
| storm | Recovery, h after the end | 120 | -5 ± 62 | -25 ± 64 | -14 ± 107 |
| storm | Extra fuel, t | 582 | +28 ± 168 | -32 ± 236 | -28 ± 287 |
| lock | Excess ship-h waiting (all) | 123 | +30 ± 318 | +71 ± 308 | +38 ± 169 |
| lock | Peak excess, ships | 23 | +1 ± 5 | -0 ± 4 | -0 ± 3 |
| lock | Recovery, h after the end | 31 | -0 ± 41 | +6 ± 61 | +8 ± 35 |
| lock | Extra fuel, t | -1 | +15 ± 84 | -43 ± 104 | -91 ± 126 |

**Reading.** Against S1 no strategy lowers the waiting, at x1.0 or x1.5: the cut in the waiting for a pilot (about
40 %) and in the total waiting at x1.5 (about 4.5 %) that S2–S4 showed against S0 is all S1's. What remains is fuel:
S3 and S4 save about 2.5 % more (37–58 t a day) with their start times and speeds, at about 2 points more container
ships over 2 h late, and (S3 at x1.5) some more waiting for a pilot; they hold ships back less than S1 does. S2 is S1
with about 600 more river on-call pilot-hours at x1.5. Under the events nothing changes the recovery; S2 does worse in
the surge (+1,377 excess ship-hours, +397 t of fuel), S3 a little better in the pilotage stop (−250 ship-hours), S4
saves 331 t of extra fuel in the surge. S1 with stronger just-in-time speed advice may close most of the fuel gap.


## The events

What each event did, the baseline against its twin (the same seed without the event):

| Event (seeds) | Excess ship-h waiting (all) | Peak excess, ships | Recovery, h after the end | Extra fuel, t | Extra on-call pilot-h | Extra container delay, h |
|---|---|---|---|---|---|---|
| Traffic surge ×3, sea-going, 3 days (4) | +8124 ± 3657 ★ | +126 ± 33 ★ | +306 ± 216 ★ | +10734 ± 2163 ★ | +4568 ± 670 ★ | +5.57 ± 6.05 |
| Pilotage stopped, all zones, 36 h (4) | +5587 ± 907 ★ | +182 ± 8 ★ | +99 ± 40 ★ | +1170 ± 352 ★ | +1124 ± 213 ★ | +1.84 ± 0.86 ★ |
| Storm 9 Bft, 24 h (6) | +2215 ± 259 ★ | +104 ± 8 ★ | +112 ± 77 ★ | +566 ± 154 ★ | +843 ± 132 ★ | +1.05 ± 0.63 ★ |
| Berendrecht out of service, 48 h (6) | +164 ± 90 ★ | +26 ± 9 ★ | +41 ± 56 | -14 ± 163 | -2 ± 104 | +0.14 ± 0.24 |

Each strategy less the baseline under the same event (★ only where significant):

| Event | Figure | S1 | S2 | S3 | S4 |
|---|---|---|---|---|---|
| surge | Excess ship-h waiting (all) | -941 ± 1518 | +436 ± 1755 | -163 ± 2984 | -861 ± 1502 |
| surge | Recovery, h after the end | -39 ± 261 | -44 ± 317 | -1 ± 213 | -70 ± 129 |
| surge | Extra fuel, t | -389 ± 435 | +8 ± 443 | -677 ± 932 | -720 ± 279 ★ |
| pilots | Excess ship-h waiting (all) | +76 ± 467 | -12 ± 313 | -174 ± 406 | +181 ± 732 |
| pilots | Recovery, h after the end | -13 ± 126 | +16 ± 81 | +21 ± 78 | -2 ± 121 |
| pilots | Extra fuel, t | -71 ± 146 | -38 ± 186 | -135 ± 173 | +17 ± 206 |
| storm | Excess ship-h waiting (all) | +21 ± 375 | +54 ± 304 | -88 ± 314 | -82 ± 283 |
| storm | Recovery, h after the end | +8 ± 113 | +3 ± 102 | -17 ± 104 | -6 ± 65 |
| storm | Extra fuel, t | +16 ± 277 | +44 ± 168 | -16 ± 99 | -12 ± 241 |
| lock | Excess ship-h waiting (all) | -41 ± 157 | -10 ± 244 | +30 ± 203 | -3 ± 146 |
| lock | Recovery, h after the end | -10 ± 49 | -11 ± 71 | -4 ± 73 | -2 ± 69 |
| lock | Extra fuel, t | +13 ± 157 | +28 ± 185 | -30 ± 190 | -78 ± 241 |

The surge needs up to 20 days to recover (482 h after its end at the longest; every run recovered within its 40 days);
the pilotage stop about 4 days, the storm about 5; Berendrecht out of service hardly shows, its traffic going through
Zandvliet beside it. Every event run was its twin's run until the event (the storm's from about 0.4 day before: ships
act on the forecast).

## Caveats

- **Jam flags:** 147 of the 258 runs (strategies, events and twins alike) have a ship stuck 6 h or more: in 118 a ship
  that missed its tide waiting a whole tide in the fairway before the depth hold is overridden (13 h,
  `movement.DEPTH_HOLD_MAX`), in 29 a ship stuck 6–8 h. No gridlock. The release is unrealistic (the ship then sails
  over water too shallow for it) and should be fixed before the next iteration.
- **Lock group, seeds 6 and 7:** S1–S4 ran on another machine than S0 (each event run with its twin on one machine, so
  the resilience of each set holds; their difference to S0 mixes two machines, whose software was not recorded).
- **Seeds:** the surge and the pilotage stop have four seeds.
- x1.5 lies outside the calibration (`MODEL.md` §19), and the baseline's reactive calling of pilots is probably more
  pessimistic there than a real roster would be.

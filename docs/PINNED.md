# Pinned for later

Things set aside on 10 November 2026, with what each one waits for.

## Experiments

- **Which experiments to run.** Several different ones are in mind; they are chosen after the model is finished
  and validated. The planning VTS and the selfish baseline of PLAN.md §8 belong here.

## Container handling

- **Crane model.** Crane rates are a placeholder: a fixed rate per crane, no shift pattern, no breakdowns, no
  crane-buffer blocking. The container handling part will be expanded.
- **Call sizes.** A container ship is at the berth for its scheduled stay whatever cranes it gets; the moves
  recorded are crane-hours, not box counts (MODEL.md §15.4). Replace with real call sizes, and a stay that depends
  on the cranes, when the handling model is expanded.
- **Arrival rate scenarios.** `--containers weeks` (a schedule of whole real weeks) replaces the fitted mode for
  normal runs. The fitted mode (`nhpp`) stays only because it can scale the arrival rate; it draws calls one by
  one, so calls at a terminal overlap more than a planned schedule lets them. A rate factor for weeks mode is
  still to do.

## Schedule delay

- **Delay sample.** Re-fitted on 12 November 2026 with a one-to-one match within ±84 h: 55 calls, mean 29 h,
  standard deviation 32 h (38 calls, 36 h and 26 h three days of AIS earlier: it still moves). The delay is real (MODEL.md §3), but the sample is small, and the second schedule
  file lies after the AIS record so far. Re-fit when the AIS record covers it. Still open: whether delays at a
  terminal go together (too few calls per terminal to tell), and why the schedule runs a day and a half early.

## Waiting for the new lock and inland data

New data on the locks and on inland movement is being gathered (18 November 2026). Until it is in, the lock and
inland items below are left as they are, and nothing more is fitted to them: the rest of the weekly pattern
(Zandvliet-Berendrecht still +34 % on the held-out days, Kreekrak, Kallo's low days), Hansweert's passage time,
the lock times and lock holds, Zandvliet-Berendrecht's 90th percentiles, the small sea-going ships on the canals,
the canal scaling per canal and Rijkswaterstaat's lock counts. Re-fit and re-validate them on the new data.

## Traffic data

- **AIS record.** Only live data can be collected, so the record grows by waiting. Re-fit when it is longer:
  the weekly pattern, rare classes and routes, and a part held out for validation all need it.
- **Weekly pattern of inland traffic.** Measured in the AIS (17 November 2026): at weekends a quarter to two fifths
  fewer inland passages at Hansweert, Terneuzen, Zandvliet-Berendrecht, Kieldrecht and on the river (none at
  Kreekrak and Kallo). Done in part (18 November 2026): a day-of-week factor on the arrivals, kept only where the
  entries show it, which is inland cargo craft alone (MODEL.md §19, `0030_weekday`). It barely moves the held-out
  lock counts and gives Kreekrak a weekend dip it does not have. The weekend dip at the locks is
  in cargo craft already in the area (at Zandvliet-Berendrecht over nine in ten of the inland passages), so the
  week is now on the stays too (18 November 2026, `0031_stay-week`): Zandvliet-Berendrecht on the held-out days
  from +48 % to +34 %, Terneuzen, Hansweert, Kieldrecht and Boudewijn-Van Cauwelaert nearer the record, Kreekrak
  a little further off. Kallo's low count on the held-out days is not the week (no dip on fitted weekends). Hold out whole weeks.
- **Hold-out split.** Done in part (17 November 2026): the model is fitted on 26 October to 12 November and
  measured again on 13 to 15 November, three whole days (MODEL.md §19). Three days are too few for a score of
  their own; they were used to test calibrated values. Extend the held-out days as the record grows, and do not
  re-fit on them.

## Locks

- **Lock outages and maintenance.** Not modelled. A natural scenario later.
- **Lock times.** The Antwerp locks use data/equipment/locks.csv with the operating time set half-way between its
  two readings (operation time, passage time), on the AIS passage times (MODEL.md §14, §19); at Boudewijn and Van
  Cauwelaert the AIS reads it as the passage time. Open: confirm at the
  source which it is; Kattendijk's 45 min is long for so small a lock; a sea-going ship's entry and exit times
  (12 and 8 min) are still assumed; the Terneuzen new lock is still assumed (ask North Sea Port).

- **Hansweert passage time.** With the published 15 min an inland craft takes 44 min to pass where the AIS has
  36 (MODEL.md §14, §19). Not the wait of 3 min for a second craft: without it at every lock (a test, four
  seeds) Hansweert is still 12 % slow and Kreekrak and Terneuzen become 21 % and 14 % fast, so it is kept.
  The excess lies within 400 m of the lock (40 against 26 min; from 400 m to 3 km the model is right). In the
  AIS Hansweert's lockage is 5 min shorter than Kreekrak's, the model's 4 min longer (15 against 11 min
  published, 2001). Open: (1) ask Rijkswaterstaat for Hansweert's operating time now; (2) a wait for a second
  craft only when one is coming (needs how far ahead a lock keeper looks); (3) the parts of a lock passage that
  fall on 5-minute steps or at one place (the craft drawn at the gate from half its sail-in; the sail-in at
  3.6 kn over the whole 1,200 m where the AIS speed is that of the last 600 m) put all three canal locks 5 to
  14 min over within 400 m.
- **Vlissingen town share.** Back at the AIS share, 0.094 (it was 0.036, calibrated): 12.2 inland passages a day
  off Vlissingen against 12.7 (`0028_vlissingen-ais`, five seeds).
- **Two inland craft abreast** at a berth (`ALONGSIDE_PER_BERTH`) is assumed. Not reached at today's traffic;
  find a source before runs with more traffic.

## Fuel and emissions

- **Validation (21 November 2026).** MODEL.md §17.1: main engine factor 1.19 set on MRV 2024, holds on MRV 2025
  (1.03); the area's fuel 0.98 of the same method on the AIS tracks (runs `0042`-`0044`), 1.05 with the port
  settled (30 November 2026, below). Open: container ships sail faster than the AIS's while they move (river 14.6
  against 12.3 kn), +37 % fuel (+30 % settled); LNG ships and CH4 not modelled. The berth fuel at -23 % and the
  fewer tankers and bulk carriers were those runs' short warm-up (-6 % settled). The AIS side of the AIS-track
  comparison is a scratch script: build it into validate.py (the model's side:
  results/analysis/fuel_vs_ais_tracks.py). Decided (21 November 2026): the fuel method is accepted as validated;
  the movement model is not to be changed for the container ships' speed, and the emission module must not make up
  for it (a factor there would hide a movement error behind a fuel one).
- **Validation, next.** The yearly totals of the Flemish (VMM, EMMOSS: on request) and Dutch (Emissieregistratie)
  inventories for the Scheldt and the ports; berth fuel from a source with hours at berth.
- **The AIS-track comparison after the fixes of 27 November 2026: rerun 30 November, one seed** (MODEL.md §17.1,
  run `val_x1.0_std_seed401`). The area's fuel is 1.05 of the AIS, not the 0.96–0.97 expected: runs `0042`-`0044`
  began with 2 days of warm-up and their port was still filling on the days measured (ships at a berth up a quarter
  to a third), so their berth fuel and their 0.98 were low; settled, the berth is 0.94 of the AIS. Manoeuvring fell
  from 112 to 92 t a day, as the fix led to expect. Open: more seeds (the seeds spread by about 5 %). The same run
  validates the code of that date against the AIS record (MODEL.md §19: unchanged seed by seed).
- **Not counted.** Tugs (EMEP Table 3-17 gives their power from GT; the tug list has no GT), pilot boats, and the
  container ships' time slowed at sea before the area (the fuel the virtual arrival saves).
- **Shallow water for sea-going ships.** Bolt's term is for inland hulls; the river leg of deep ships is likely low.
- **Assumed values to check or vary.** Tier II NOₓ for the whole fleet, MDO for all (scrubbers, LNG, shore power),
  the type splits of bulk/general cargo and tankers, the hotel load of river cruise ships, inland craft burning
  nothing while lying still.

## Scenarios

- **Scenario switches** (traffic factors and the like) are left for later; the fitted container mode can scale
  its rate, the weeks and replay modes cannot yet (above).
- **Read the `silent` block first** in any run with more traffic (MODEL.md §17): calls dropped or left out,
  destinations drawn again, waits for a berth, anchorages full, and where stuck ships were let past (most at
  km 20–25 off Terneuzen; no VTS hold was added there).

## Pilots

- **Pool sizes.** The `fixed` pool is still sized from the AIS peak; the roster of the other presets is the model's own
  99th percentile of pilots busy at present traffic, and the call delay (1 h) and the shortest call-out (4 h) are
  assumed (MODEL.md §13.1). Real numbers on duty would replace all three. Public figures found: about 340 Flemish pilots in four corps
  (Flows, October 2025), a rota of 6 days on call and 5 off, about 900 hours on the bridge a year
  (Beroepsvereniging van Loodsen). No split by corps or zone, and no count of the Dutch pilots working the
  Scheldt or of the Brabo dock pilots. Ask DAB Loodswezen, the Dutch Loodswezen (region Scheldemonden) and Brabo
  for pilots on duty per zone.
- **Anticipating arrivals** (pinned 28 November 2026). The pilot dispatcher (`PilotPool.dispatch`, fed by
  `engine.pilot_demand`) calls pilots in for ships waiting under way, ships the VTS could clear but for their pilots,
  ships a strategy holds to a set time and departures due, but not for arrivals: whether an arrival can go depends
  on its berth, known only when the VTS checks it, and calling for every arrival would also call for those that then
  anchor. So when the roster is out, an arrival that could go waits for a pilot called then, up to the call delay
  (4 days at ×1.5, `standard`: 18.6 ship-hours waiting for a pilot against 0.7 with `fixed`). Pinned because it
  changes how the default preset behaves: the ×1.0 runs would need checking against the AIS again (MODEL.md §19),
  recalibrating where they move, and every comparison run again. The design:
  1. *A read-only check at the ETA* (would the VTS clear the ship if it got there then?): a container ship's quay
     free at its quay ETA (the terminal's free stretches, planned departures counted); a berth of its zone free that
     takes it, or one whose ship is due to leave by then; ports and exits always; the tide and the CP windows only
     for tide-dependent and window ships, on their route from the station, computed once and kept; the weather gate
     at the ETA (an hour ahead, a forecast). It must not call `plan_route`, which draws the destination: drawn at
     another time, the ship could get another berth and a seed would no longer reproduce a run.
  2. *The ships counted*, each in its first pilot zone at the time it would want its pilot: ships sailing to the
     pilot station (their ETA there from the distance left and their speed, as AIS shows it); container ships held
     at sea (their entry time and the run to the station); ships lying out an anchor stay (when it ends); ships
     waiting for a berth (when the check first passes, which ties a departure to the arrival waiting for its quay).
     Calling after a clearance fails for want of a pilot stays as the fallback.
  3. *Strategies:* `Control.plan_start` also for ships not yet waiting (under way to the station, at anchor), for a
     strategy that means to hold an arrival; without a plan, the baseline's assumption (cleared on arrival).
  4. *Measured:* `pilots.arrival_forecast` in the summary, the arrivals forecast that were cleared within a round of
     coming, those forecast that were not (pilots called for nothing), those cleared that were not forecast. Weights
     by class (the observed share cleared) only if too many forecast are not cleared.
  5. *Later, ETA notices:* the generator draws arrivals a few hours ahead and holds them until their time, as the
     pilots get notice of a ship hours before it comes. The ships should be the same seed by seed, since arrivals and
     their attributes have their own random streams; a test has to show it.
  6. *Checks:* unit tests (the check says yes with the quay free at the ETA and no with it taken; it changes no
     target, candidate berth or random stream; `fixed` still reproduces the code before); a short `standard` run at
     ×1.5 against the one above (the ship-hours waiting for a pilot clearly down, a few more calls, most arrivals
     forecast cleared). About half a day for 1-4 and 6, half a day more for 5.

## Validation gaps (MODEL.md §19)

As of 17 November 2026, the baseline after the fifth round (`0029_baseline`: 125 of 135 numbers agree on the fitted
days, emergent 78 of 85, calibrated 36 of 39, input 11 of 11; 98 of 121 on the three days held out). Every calibrated
value holds on the days held out or is not shown either way there (MODEL.md §19). The baseline is now
`0031_stay-week` (18 November 2026, with the day-of-week factors on the arrivals and the stays): 126 of 135 and
96 of 121. The fourth round
(`0011_round3-barges-after-ship`) had 105 of 113; the fifth took calibration out and did not aim at the score.
The figures in the items below are the fourth round's unless they name the fifth.

- **Fifth round, new or changed.** Hansweert's inland median +24 % and its 90th percentile −22 % (Locks, above);
  bulk carriers at anchor 3.9 against 5.6 since the factor on their anchor stay was taken out (the stops at the
  river anchorages are not modelled); inland craft under way at sea 0.38 against 0.66; Kallo's sea-going median
  with the approaches 1.83 against 1.50 h; Kieldrecht's inland 90th percentile with the approaches 2.2 against
  4.3 h. On the days held out: inland craft through Kallo 24.8 a day against 11.8 and through
  Zandvliet–Berendrecht 75.6 against 53.1, tankers at anchor 11.1 against 6.2, inland tankers at berths 168
  against 127. Leads for when the record is longer.

- **Zandvliet–Berendrecht's 90th percentiles.** Inland craft 2.69 h against 2.17 h, sea-going ships 2.64 h against
  2.25 h, with both medians right (1.32 against 1.17 h, 1.80 against 1.75 h). The slow inland passages wait an hour
  to be called: the chambers' capacity at the busy hours. The time a sea-going ship takes to come in (30 min,
  calibrated) trades the two: at 18 min the inland craft are right and the sea-going ships 15 % fast. Needs the
  lock planning of the 500 m locks (lockages for inland craft alone, how barges are fitted around a sea-going ship).
- **Lock holds are calibrated, not observed.** Probability per lock (Kallo 0.25, Kieldrecht 0.16, Terneuzen 0.08,
  Kreekrak 0.06, Boudewijn and Van Cauwelaert 0.05) and a mean of 35 min, set on the 90th percentiles of the
  passage times. Those of Hansweert (0.20) and of Zandvliet and Berendrecht (0.10) did not hold on the days held
  out and were taken out; the others are not yet tested one by one. Ask the lock operators for stoppages.
- **Lock times set on the AIS, not on a source.** Van Cauwelaert 20 min
  (locks.csv: 45 min as a passage time), the time a sea-going ship takes to come in (Zandvliet and Berendrecht 30,
  Kieldrecht 26, Boudewijn and Van Cauwelaert 20, Kallo 14 min). Confirm at the source.
- **Sea-going ships under way in the docks** 3.21 against 2.76 (+16 %), with the piloted ones under way in the docks
  right (3.15 against 3.20). Probably the last of the approach to a berth counted both as sailing and in the
  mooring time for the unpiloted small ships; not changed.
- **Small sea-going ships on the canals** (Hansweert 0.08 a day against 0.47, Kreekrak 0.05 against 0.40, Royers
  0.12 against 0): a few ships a week, coasters to and from the Rhine that the fit puts on other routes.
- **Canal scaling per canal.** One factor for three canals leaves km 32 (−12 %), km 68 and km 72 (−10 %) short of
  inland craft.
- **Rijkswaterstaat's lock counts** (2017, 2018) and the AIS (2026) differ: Terneuzen 126 against 153 passages a day
  in the AIS, Kreekrak 189 against 174, Hansweert 113 against 99. The model follows the AIS (147, 170, 100) and so
  "differs" on all three. A newer count would settle it.
- **Container ships in the area** +10 % (28.6 against 25.9) with the ships at berths and at anchor right: time
  under way between the sea and the berth; the virtual arrival is planned at the class's speed.
- **Rebuild of the cached graph.** The place "terneuzen" was moved in the cached graph by hand to where
  places.CALL_PLACES now puts it; the next rebuild gives the same.

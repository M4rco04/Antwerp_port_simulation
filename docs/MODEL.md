# Antwerp Port Simulation — Mathematical Model and Mechanics

As of 14 November 2026.

## 1. Overview

The simulation is a time-stepped, agent-based model of all shipping on the Scheldt from the North Sea to Antwerp, with container ships modelled in full detail and all other traffic as stochastic background fitted to AIS observations. Every ship is an agent with its own hull, route, state and timers; port services (pilots, tugs, locks, berths, anchorages) are shared resources with queues.

- **Area.** The North Sea approaches (Wandelaar, Steenbank, Westhinder), the Western Scheldt (Vlissingen to the Dutch-Belgian border), the Lower Sea Scheldt up to Hoboken, the Antwerp docks behind the locks, and the canals and ports branching off (Ghent–Terneuzen, Zuid-Beveland, Schelde-Rijn, Albert canal, Vlissingen, Terneuzen).
- **Level 1 — container ships.** Full agents: dimensions from TEU, terminal and quay allocation, tidal berthing windows, STS crane handling, ULCV rules, full VTS clearance.
- **Level 2 — background traffic.** Bulk and general cargo, tankers, inland cargo, inland tankers and passenger ships. They use the same river, locks, anchorages, pilots and tugs, but their time at berth is a random dwell time instead of a handling model.
- **Time.** A fixed step of Δt = 5 minutes (the AIS snapshot interval). Processes shorter than a step are countdown timers in minutes, so no time is lost to rounding. A run usually covers 1–4 weeks after a warm-up of 2 days, whose ships are excluded from the statistics.
- **Randomness.** A run is reproducible from its seed. The seed feeds eight independent random streams: when ships arrive, what they are, the weather, durations (stays, mooring, anchor waits), choices (berths, exits, next calls), tie-breaks in the right of way, each ship's own speed and the holds of the locks (§14). A stream added at the end leaves the others as they were. Arrivals and weather do not depend on what happens in the port, so two configurations run with the same seed see the same ships in the same weather (common random numbers, §17). Choices, durations and speed are drawn per ship: each ship has a stream of its own for each, from the seed, the stream and its id, so that a draw one ship makes or does not make leaves every other ship's draws as they were. With one stream for all ships, a change that made one more draw for one ship moved every later draw of every other ship: in two two-day runs that differ only in the share of inland calls at the town of Vlissingen, 48 % of the sea-going ships came out exactly the same, and 65 % with a stream per ship (the rest differ because they meet ships that differ). The tie-breaks and the locks' holds are drawn per event from one stream each.

The sections follow the model's layers: the data and what is taken from it (§2), the environment — space, water and weather (§3–5) — the ships and how they are generated (§6–7), the step loop and the decision makers (§8–10), ship movement (§11), the resources (§12–15), the special rules for the largest container ships (§16), and the outputs and limitations (§17–18). Regulation references ("regs") point to the Antwerp and Scheldt port regulations as summarised for the model.

## 2. Data and what is taken from it

The model is built from seventeen datasets. Each one supplies either geometry, water, traffic behaviour or rules; nothing in the simulation is tuned by hand where a dataset can supply it.

| Dataset | Source | What is taken from it | How |
| --- | --- | --- | --- |
| AIS snapshots | Every 5 min, the whole area; 4,581 snapshots from 26 Oct to 12 Nov 2026 | Arrival rates, entry points, ship sizes, destinations, berth and anchorage times, berth use, tug and pilot-boat bases, mooring times, dock speeds, pilot demand, fairway centrelines, the area sea traffic uses, current calibration | The pipeline of §2.1 |
| Container schedule | Liner calls 20 Oct–9 Dec 2026, two files read together: vessel, TEU, scheduled berth arrival and departure, terminal code (466 calls, 7 whole weeks) | Container arrivals (replayed, drawn as whole weeks, or fitted), TEU per call, terminal, time at the berth | §6.1 |
| Depth chart | Rijkswaterstaat 20 m bed levels (surveys to 2024) converted to LAT with the NLLAT2018 separation; EMODnet bathymetry (\~115 m) elsewhere; blended over 200 m | Depth below LAT of every sea, Western Scheldt and Dutch port cell | Cell value = chart value at the cell (§3.2) |
| Port soundings | Port of Antwerp-Bruges sounded bed levels (TAW), 5 m raster | Depths of the Zeeschelde and the Antwerp docks | Median of the raster within 25 m of the cell, TAW converted to LAT (§3.2) |
| Harbour-master berth register | Port of Antwerp-Bruges, every berth: allowed draught, sounded depth (TAW), minimum under-keel clearance, category, quay type | Berth limits; depth at berths without soundings; berth suitability for tankers and sea-going ships | §3.3, §15 |
| Company plots | Port of Antwerp-Bruges harbour-master map, layer 20: every plot of port land with its company and activity (wet bulk, refining, chemicals, containers, ...) | Tanker berths where the berth register gives no berth type | Nearest plot within 150 m of the berth (§15.2) |
| Lock operating times | Rijkswaterstaat, Capaciteit Zeeuwse sluizen (2001), table 3: operating time per lockage of Kreekrak, Hansweert and Terneuzen; IVS90 passage time at Kreekrak (45 min, 1998) | Gate and levelling times of those locks; a check on passage times | §14 |
| Lock counts | Rijkswaterstaat waterways report for the national market and capacity analysis (NMCA, 2017): commercial passages a year at Kreekrak (69,058) and Hansweert (41,112) | Inland arrival scale (§6) | Passages a day compared with the model's |
| Tank-barge stretches | Port of Antwerp-Bruges nautical port map, "Tankvaart" layer: 141 stretches with their blue-cone class | Where inland tankers lie when no tanker berth is free | Cells within 30 m of a stretch (§15.2) |
| Lock registrations | Rijkswaterstaat IVS90 data for 2014 and 2018, analysed by Deltares (2021): passages by ship class, lockages, empty lockages and arrivals by hour and weekday at the Kreekrak and Terneuzen locks | Calibration targets for the locks (ships per lockage, empty lockages, passages per day) | Values taken from the memo's vector charts (§14) |
| Berth catalogue | Charted berth slots with polygons and quay lines | Quay lines of the terminals, berth positions and the cells that serve them | §15 |
| OpenStreetMap water and locks | Water polygons and lock gate lines | Water mask where the chart has no data (canals, docks); lock chamber positions | §3.1, §14 |
| Navigation chart layers | Buoys, anchorages (official polygons or circles where published), traffic separation schemes | Fairway outline, regulated stretches between named buoys, anchorage areas and anchor berths | §3.4, §12 |
| Tide gauges | Rijkswaterstaat 10-minute water levels at 11 gauges (Westkapelle, Cadzand, Vlissingen, Terneuzen, Hansweert, Walsoorden, Bath, Schaar van den Oord, Liefkenshoek, Kallo lock, Antwerp Loodsgebouw), about 2 years | Harmonic tide per gauge, LAT, surge model | §4.1–4.2 |
| Weather | KNMI station 310 Vlissingen, hourly wind, gusts, direction, pressure and visibility | Weather sequences, surge input, weather gates | §5 |
| Current atlas | Flanders Hydraulics Research, Stroomatlas Zeeschelde (2022, SCALDIS model): depth-averaged speeds every half hour for spring and neap tide | Calibration of the Zeeschelde currents | The 95th percentile of the vector speeds on each map (§4.4) |
| Regulations and port documents | Port and Scheldt regulations, COLREG, terminal equipment and quay-allocation notes, the tug and pilot-tender fleet lists | Rules (flags, encounter bans, weather limits, berthing windows, ULCV rules), crane counts and productivity, fleet sizes | Encoded as rules and constants |

### 2.1 How AIS becomes distributions

1. **Positions.** Snapshots taken seconds apart by two collectors are counted once. A gap of more than 12 minutes between snapshots is collector downtime, and its time is excluded from all rates.
2. **Visits.** A ship's positions are split into visits: a new visit starts when the ship reappears elsewhere after more than 6 hours, or when it has been out of the area: under way on one side of a silence of 6 hours or more, with both ends in a zone at the edge of the area or both at sea (out by a canal or by sea and back the same way). The second rule held for inland craft only until the validation (§19): a sea-going ship to Ghent and back, or out to sea and back by the same lane, stayed one visit and its way back was never an arrival. A gap caused by downtime never starts a visit.
3. **Classes.** Container: the name is in the schedule, is a container line's name, or the ship is cargo of 250 m or more. Sea-going bulk/general cargo and tankers: a valid IMO number. Inland cargo and inland tankers: no valid IMO number and LOA ≥ 50 m. Passenger ships. Service craft and unknown types are dropped.
4. **Scheldt only.** A visit is kept if the ship gets east of the Vlissingen–Breskens line, enters a Scheldt port or canal, or waits with a Scheldt destination. North Sea through traffic and Zeebrugge-only calls are dropped.
5. **Entry point.** Each visit is assigned the place it entered by: a sea gate (west, north or south-west edge of the area), an anchorage (widened by 1.5 km), or a port or canal box.
6. **Censoring.** A ship first seen within 20 minutes of a collector start was already in the area and is not an arrival. The observed exposure is the collector's uptime: T = 374.9 h for the current fits (all four fitted modules are made from the same record).
7. **Stops.** A stop is lying still (< 1 kn) for at least 30 minutes within 1 km. It is a berth stop, an anchorage stop or other. In a lock zone a stop under 3 h is a lock passage, not a berth call.

From these, the fitted quantities are:

- **Arrival rate** of class c at source s, and its hour-of-day factor (counts per hour of day over the exposure in that hour, smoothed over 3 hours and normalised to mean 1):

```math
\lambda_{c,s} = \frac{N_{c,s}}{T}, \qquad f_c(h) = \frac{\tilde n_c(h) / T(h)}{\frac{1}{24}\sum_{k} \tilde n_c(k) / T(k)}
```

- **Day-of-week factor** of class c, on three levels (Monday to Friday, Saturday, Sunday, local time): the entries in each level over its observed hours, over the class's overall rate. A class keeps it only if its daily rates (days with at least 12 observed hours) differ between weekdays and weekends by Welch's t-test at 0.05 over the number of classes (Bonferroni); otherwise its factor is 1 every day. It is fitted on the fitted days only (`--until`, §19). Only inland cargo craft keep one (p = 0.001): 1.12 on a weekday, 0.74 on a Saturday, 0.56 on a Sunday. Inland tankers come out at p = 0.04, with slightly more entries at weekends, which across eight classes is chance.
- **Day-of-week factor on the stays** of class c (`STAY_END_FACTOR`), on the same three levels: the berth stays that end on each kind of day per hour lying at a berth then, over the class's overall rate, kept by the same test over the five classes whose stays are drawn (inland cargo, inland tanker, bulk, tanker, passenger), on the fitted days only. A stay's timer counts down at the factor of the local day, so its stays end that much more or less often; over a week the factors average 1, so the mean stay is kept. Inland cargo craft: 1.18 on a weekday, 0.52 on a Saturday, 0.57 on a Sunday (p = 0.0002); passenger ships 1.03, 0.90, 0.90 (p = 0.009); inland tankers p = 0.09 (with the inland stops, a craft not heard for 6 h gone), the sea-going classes p > 0.7: 1. Container stays at the terminals are the schedule's and are not touched.

- **Ship attributes:** the list of whole observed ships per class and per class and destination (LOA, beam, the draught reported on arrival, dangerous-goods category), resampled as a unit so the correlations between dimensions, and between a ship's size and where it goes, are kept. Draughts outside 0.5–17.5 m, and inland draughts above 5 m, count as not reported.
- **Draught change:** the departure draught over the arrival draught of each visit where both were seen, resampled per class (§15.5).
- **Calls:** inland craft, bulk carriers and tankers call at several places on one visit (the sea-going ones make two calls a visit: 58 h at berths, 45 h of it at the longest). Their stops of at least 1 h, with successive stops in one zone merged, give the first call (the destination), each call's stay, and the probability of each next zone or of leaving after a call. An inland craft not heard for 6 h has left, so a stop of one never spans that gap. Inland stays are then scaled so that they reproduce the craft lying in port by Little's law (mean stay = craft lying in port / calls per hour), because with many stays still going on when the data ends the lognormal's tail is an extrapolation. The craft lying in port are the hours of their berth stops over the length of the record. Counting the fixes heard lying still instead (as was done until the validation, §19) takes a berthed craft for gone whenever it is not heard, which is one snapshot in three for dry-cargo craft and one in two for tankers.
- **Destination** given class and source: the berth zone of the visit's first call (inland craft, bulk carriers, tankers) or of its longest stop (container and passenger ships), or the exit it left by when it never stopped. **Exit** given class and last berth zone. Both are empirical frequencies.
- **Time at berth and at anchor:** a lognormal per class (and per berth zone where there are enough stops), fitted by maximum likelihood. A stop still running when the data ends is right-censored; stops under 0.5 h (3 h in lock zones) are never recorded, so the likelihood is left-truncated there. With d\_i = 1 for a completed stop of x\_i hours and truncation point t\_i:

```math
\ell(\mu,\sigma) = \sum_i \Big[ d_i \big(\ln\phi(z_i) - \ln\sigma - \ln x_i\big) + (1-d_i)\ln\big(1-\Phi(z_i)\big) - \ln\big(1-\Phi(\tfrac{\ln t_i-\mu}{\sigma})\big)\Big], \quad z_i = \frac{\ln x_i - \mu}{\sigma}
```

- **Container dimensions from TEU:** log-log regressions on the 111 scheduled ships seen in AIS (R² 0.81–0.89), with correlated residuals drawn through the Cholesky factor L of their covariance:

```math
\begin{pmatrix}\ln \mathrm{LOA}\\ \ln B\\ \ln T\end{pmatrix} = \begin{pmatrix}3.204\\1.405\\0.788\end{pmatrix} + \begin{pmatrix}0.277\\0.259\\0.190\end{pmatrix}\ln \mathrm{TEU} + L\,z, \qquad z \sim N(0, I_3)
```

- **Schedule delay:** actual start of the AIS berth stop minus the scheduled arrival; drawn by resampling the observed values. Lines and calls of a ship are paired one to one within ±84 h (half a week: a weekly service's call is never paired with the line of another week), and only lines scheduled at least 84 h inside the AIS period count, so that no delay within the window goes unseen: 55 calls, mean 29 h, median 30 h, standard deviation 32 h. The delay is real, not a pairing error: matched calls lie at their line's terminal, stay as long as scheduled (departure delay minus arrival delay: mean −0.4 h) and mostly keep their order at a terminal (Kendall τ 0.6 to 1.0). Nine in ten container ships sail from the sea to their berth without anchoring (median 6.3 h), so the delay is lateness at sea, not waiting in the area. The drawn delay is shifted by −6 h (calibrated, §19): the AIS delay already holds the wait for a quay, and the model adds its own (the berth plan on paper moved the ships 4 h on average, and they waited 2 h more: 35 h late against the AIS's 29 h).
- **Port infrastructure:** berth use per class (berth stops ≥ 0.5 h within 150 m of a berth; a tanker berth has ≥ 2 tanker calls making ≥ 50 % of its calls); tug and pilot-boat bases (600 m clusters of their stops with ≥ 50 vessel-hours from ≥ 2 vessels); mooring and unmooring times (§15.3); dock speeds (median and 95th percentile of sea-going ships under way per dock basin); the most ships needing a pilot at once per zone (§13).
- **Geometry:** the fairway centrelines are fitted to the tracks of large ships, and the sea grid covers only where Scheldt traffic sails (§3.1). Ships' speeds over ground calibrate the Western Scheldt currents (§4.4).

## 3. Spatial model

The water is a graph of about 67,000 cells (nodes) joined by edges, laid only on water that ships use. Every distance is computed in a metric projection (UTM zone 31N), never in degrees.

### 3.1 The mesh

| Grid | Cell | Orientation | Where |
| --- | --- | --- | --- |
| Sea | 250 × 250 m | Grid-aligned | Inside the AIS area, only where Scheldt-bound traffic sails (the AIS tracks dilated by 4 cells) and over the anchorages (+ 500 m) |
| River | 200 m along × 50 m across | Follows the fairway centreline | Western Scheldt from Vlissingen, Zeeschelde to Hoboken |
| Canal | 200 × 50 m | Follows the canal centreline | Ghent–Terneuzen, Zuid-Beveland, Schelde-Rijn, up to the area edge |
| Port | 50 × 50 m | Grid-aligned | Antwerp docks, Terneuzen, Vlissingen(-Oost), Breskens |

- **Centrelines.** The river and canal centrelines are fitted to the AIS tracks of large ships, so the curvilinear grid follows where ships actually sail. Canal grids are laid before the river grid, so the wide river grid never claims canal water where the two run close.
- **Edges.** Neighbouring cells within a grid are joined; the grids are stitched by "link" edges to the nearest cells of the other grid (up to 2 per cell, within 250 m, 330 m at sea). An edge is kept only if all of 11 points sampled along it are water (the depth chart, and OpenStreetMap water within 20 m where the chart has no data). Only the largest connected part is kept.
- **Edge length** is its Euclidean length in metres; it is the routing weight.

### 3.2 Depths

Every cell has a depth below LAT (lowest astronomical tide; negative on drying banks).

- **Sea, Western Scheldt and Dutch ports:** the chart value at the cell. An edge's depth is the shallowest of its sampled points.
- **Zeeschelde and Antwerp docks:** the port's sounded bed levels. The cell's depth is the median of the 5 m raster within 25 m of its centre, used when at least 30 % of those pixels hold a sounding. Bed levels are in TAW and converted to depth below LAT at the nearest tide gauge: with z the bed level in TAW, 2.33 m the TAW–NAP offset and LAT\_g the gauge's LAT in NAP,

```math
d_{\mathrm{LAT}} = \mathrm{LAT}_g - (z_{\mathrm{TAW}} - 2.33)
```

An edge between two such cells takes the shallower of the two.

- **Where no data exists**, a nominal depth per zone, taken from the governing draught or lock sill: Zeeschelde 14.5 m, Upper Sea Scheldt 8.8 m, Antwerp north docks 13.6 m, left-bank docks 14.0 m, central docks 10.3 m, city docks 6.4 m, Deurganckdok 18.7 m, Ghent–Terneuzen canal 13.75 m, Zuid-Beveland and Schelde-Rijn canals 6.0 m.
- **Lock approaches.** Where the chart misses a dredged approach (Hansweert, the Walcheren canal), the shortest way of at most 3 km from the lock's tidal side to main-channel water as deep as the lock's deepest sill is set to that sill depth.

### 3.3 Locks, basins and berth access

- **Locks.** Each lock is one node. The cells inside its chambers are removed and gate edges join the lock node to the water at both ends (depth = the chamber's sill). Any remaining connection between a lock's two sides (a link across a dike, a thin quay) is found as a minimum edge cut between the sides and removed, so a ship can only pass through the lock.
- **Basins.** The water behind locks is split into basins with a fixed managed level instead of the tide (Antwerp docks +4.30 m TAW, Ghent–Terneuzen canal +2.13 m NAP, others NAP 0).
- **Berth access.** Every berth must be reachable by a ship at its allowed draught. For each 10 cm draught class, a widest-path search from the deepest river cell finds, for every cell, the deepest draught that can reach it: the path whose shallowest point is deepest, counting mean high water on tidal water, the fixed level in basins, and at a lock its sill plus the level on the side the ship comes from. With D(e) the depth of edge e plus that level,

```math
W(v) = \max_{\text{paths } P \to v} \; \min_{e \in P} D(e)
```

A berth whose access W is less than its allowed draught plus its minimum under-keel clearance has its access path deepened to exactly that value (about 77 cells). Locks are never deepened. An independent check confirms all 697 berths with an allowed draught are reachable at that draught.

### 3.4 Cell attributes

- **Lane offset:** the signed distance from the channel axis, positive on the right bank looking upstream (starboard for an inbound ship). Lane = offset / 50 m.
- **Fairway:** in the Western Scheldt, inside the lateral buoys of the main fairway (the union of convex hulls of every 6 consecutive buoys); in the Zeeschelde, within 150 m of the axis (no buoy data); off Vlissingen below the first buoy, within 500 m; at sea, the buoyed channels and the deep-water route; canals entirely.
- **Speed zone:** sea (pilot station to Vlissingen), river (Vlissingen to Antwerp), canal, dock — the legs of the planning speeds (§7).
- **Speed limit:** none on the river (only safe speed applies); in the docks, the canals and within reach of the locks (not the river passing the lock heads), the median AIS speed of sea-going ships there, since no published number exists and ships sail at the limit. Inland craft have their own AIS medians in the docks and canals.
- **Main dock waterways:** the right-bank route from Kreekrak to Royers and the left-bank route to Kallo, which have right of way over side docks (§11.4).
- **Regulated stretches:** the stretches with encounter rules (Pas van Borssele, Nauw van Bath, Bocht van Bath and others), each defined between named buoys or chainages along the axis.
- **Clearance:** the distance from a cell's centre to the edge of the water. The mesh's edges are drawn on a 25 m raster, the drawing is closed over the gaps between grid lines, and a Euclidean distance transform DT gives the distance to non-water. A border cell stands for water half a lane beyond its centre:

```math
c(n) = \mathrm{DT}(n) - 25\,\mathrm{m} + \tfrac{1}{2}\,\mathrm{lane}(n), \qquad c = 1000\,\mathrm{m} \text{ at sea}
```

A ship of beam B fits on a cell when c(n) ≥ B/2.

### 3.5 The coarse graph

For long-range planning (a future planning VTS), the cells are grouped into regions around seed cells spaced about 4 km at sea, 2 km on the river and canals and 800 m in the port; each seed is the deepest cell of its block, so the coarse graph follows the channels. Every lock, anchorage and terminal is a region of its own. Each cell belongs to the seed it reaches first through the water (a multi-source Dijkstra), so a region never jumps across land. Two touching regions are joined by a coarse edge carrying its length, its crossing depth (the deepest fine edge across the border) and the deepest region cell.

## 4. Water: tide, surge, depth and current

All water levels are metres above LAT, the same datum as the depths, so the water under a ship is simply depth plus level.

### 4.1 Astronomical tide

Each gauge g has a harmonic tide fitted by least-squares harmonic analysis to about two years of 10-minute observations, with about 60 constituents including the shallow-water overtides (M4, MS4, M6, …) that make the Scheldt tide asymmetric (short rise, long fall):

```math
\eta_g(t) = Z_g + \sum_{k} f_k(t)\, A_{g,k} \cos\big(\omega_k t + V_k(t) + u_k(t) - \varphi_{g,k}\big)
```

with Z the mean level, A and φ the fitted amplitude and phase, ω the constituent's speed, and f, u, V the nodal and astronomical corrections. Each gauge's LAT is the lowest level of 19 years of its predicted tide, which puts the tide on the chart datum.

### 4.2 Surge

The surge (observed level minus tide) is explained per gauge by a linear regression on the North Sea wind stress over the previous two days and the air pressure, both from the Vlissingen weather station. With U the wind speed and θ the direction it blows from, the stress components towards east and north are τx = −U² sin θ and τy = −U² cos θ, and

```math
s_g(t) = \beta_0 + \sum_{\ell \in L} \big(\beta_{x,\ell}\,\tau_x(t-\ell) + \beta_{y,\ell}\,\tau_y(t-\ell)\big) + \sum_{\ell \in \{0,12\}} \gamma_\ell\,\big(1013 - p(t-\ell)\big), \quad L = \{0,3,6,9,12,18,24,36,48\}\ \mathrm{h}
```

The residual is an AR(1) process, available as optional noise for stochastic runs. The level at a gauge is η\_g(t) + s\_g(t), with the surge computed from the simulated weather (§5), so a storm raises the water.

### 4.3 Level at a cell and passability

- A tidal cell takes its level from the two gauges either side of it along the estuary, interpolated by its position between them (weight w): h(n,t) = (1 − w) h\_a(t) + w h\_b(t). A cell behind locks keeps its basin's fixed level.
- A ship needs a depth of draught plus under-keel clearance: 10 % of the draught for sea-going ships on tidal water, at most 0.6 m (the berth register's minimum) behind the locks, 0.3 m for inland craft. A cell or edge is passable when

```math
d(n) + h(n,t) \;\ge\; T + \mathrm{UKC}
```

- Routes and the VTS check use this condition. Under way a ship also checks the cells ahead against its draught alone: masks computed once per time step and draught class (rounded up to 0.5 m) and shared by all ships of that class. A ship that has missed its tide stops and waits for the water (logged as `hold_depth`; after 13 h it proceeds, logged).

### 4.4 Tidal current

The current along the estuary comes from conservation of water. The estuary is cut into 500 m slices along its axis (chainage s from the mouth). The water passing a slice is what is needed to raise or lower everything upstream of it, plus the tidal storage above the head of the mesh (Upper Sea Scheldt, Rupel, Durme, Nete), which fills later than the head itself, minus the river's outflow:

```math
Q(s,t) = \sum_{j \ge s} S_j(h_j)\,\frac{\partial h_j}{\partial t} \;+\; S_{\mathrm{up}}\,\frac{\partial h_{\mathrm{head}}}{\partial t}(t - \tau) \;-\; Q_{\mathrm{river}}
```

```math
u(s,t) = k(s)\,\frac{Q(s,t) + Q_{\mathrm{river}}}{A(s,h)} \;-\; \frac{Q_{\mathrm{river}}}{A(s,h)}
```

- S\_j(h) is the wet surface of slice j at level h and A(s,h) the wet cross-section (wet volume of the slice over its length), both from the mesh's own cells, smoothed over 5 slices and never below 80 % of the 10 km running median. Positive u is flood (upstream).
- Q\_river = 120 m³/s (the mean Scheldt discharge at Schelle).
- **Western Scheldt:** k = 0.94, fitted on AIS. Within each passage of a ship, its speed through the water hardly changes, so its speed over ground minus the passage mean is regressed on the modelled current along its track (54,000 positions of 1,650 passages; R² 0.33).
- **Zeeschelde:** calibrated on the current atlas. For each atlas section (Prosperpolder–Boudewijnsluis, Boudewijnsluis–Antwerpen, Antwerpen–Hoboken), the section mean of |u| at each half hour of the model's own spring and neap tides (tidal coefficient 1.12 and 0.84 at Antwerp), timed on high water at Antwerp, is fitted by least squares to the atlas's 95th-percentile speed, which stands for the fairway. The fit gives one scale per section, the upstream storage and its lag:

| Parameter | Value |
| --- | --- |
| Scale k, Prosperpolder–Boudewijnsluis | 1.31 |
| Scale k, Boudewijnsluis–Antwerpen | 1.44 |
| Scale k, Antwerpen–Hoboken | 0.84 |
| Upstream storage S\_up | 25 km² (bounded to 5–25 km², the area of that water) |
| Lag τ of the upstream storage | 60 min |
| Fit error against the atlas | 0.15 m/s RMSE (0.64 before) |

- k(s) is piecewise linear along the chainage: the Western Scheldt value up to Bath, a ramp to the first atlas section, then each section's value with 2 km transitions, so the current has no jumps.
- The scales also correct the mesh's cross-sections, which are too narrow up the river, and turn the cross-section mean into the fairway speed.
- **Effect on a ship.** The speed over ground is the speed through the water plus the current along the ship's heading, times a response factor r: 1 in the Western Scheldt, and 0.335 in the Zeeschelde, where AIS shows that pilots take back most of a fair or foul tide. r is the slope of the same within-passage regression on the atlas current.

```math
v_{\mathrm{SOG}} = v_{\mathrm{STW}} + r\, u(s,t)\, \cos\alpha
```

where α is the angle between the ship's heading and the upstream direction of its cell.

## 5. Weather

The weather is a sequence of real observed days, resampled in whole-day blocks, so fog that lasts the night, a storm that lasts a day, the daily cycle and the links between wind, gusts, pressure and visibility are kept without being modelled.

- **Block bootstrap.** Each simulated day d is a complete observed day (24 hourly records) drawn uniformly from all years of the Vlissingen record whose day of year lies within 45 days of d's, with the circular distance |doy′ − doy| taken modulo 365. A replay mode uses the observed hours of the simulated dates instead, where the record has them.
- **Variables per hour:** 10-minute mean wind U (m/s), highest gust, direction, pressure, visibility. Visibility is decoded from the station code: codes 0–49 are × 100 m, 56–79 are (code − 50) km, 80–89 are 30 km + (code − 80) × 5 km.
- **Beaufort force** from the mean wind, by the standard upper bounds 0.3, 1.6, 3.4, 5.5, 8.0, 10.8, 13.9, 17.2, 20.8, 24.5, 28.5, 32.7 m/s.
- **Uses:** the surge input (§4.2), the weather gates below, crane stops and extra tugs (§15), and the speed cap in restricted visibility (§11.6).

### 5.1 Weather gates

Before clearing a ship, the VTS asks whether the weather lets it start. A ship that fails any gate waits (at anchor, at its berth or in port) and is asked again at the next planning round.

| Gate | Ships | Rule |
| --- | --- | --- |
| Visibility | Marginal ships (LOA ≥ 300 m, B ≥ 45 m or T ≥ 12.5 m) | No start below 1,000 m |
| Gas tankers (IMO2) | Sea-going tankers carrying gas | 1,000 m at sea, 2,000 m upstream of the De Nolle–Nieuwe Sluis line |
| ULCV through a lock | Container ships ≥ 350 m or B ≥ 51 m | No start above 5 Bft |
| ULCV to or from a tidal terminal | Same | No start above 6 Bft arriving or 7 Bft leaving, and the forecast must stay within the limit for 3 h after its arrival |
| Deep-draught anchorages | T ≥ 12.5 m at Everingen or Put van Terneuzen | No departure at 7 Bft or more |
| Cruise ships at the locks | Passenger LOA 170–200 m / 200–265 m | At most 7 / 6 Bft |
| Extreme weather | All sea-going ships | No start at 9 Bft or more (assumed threshold) |
| Pilot boarding at sea | Ships boarding a pilot at sea | At 8 Bft or more only ships shore-based pilotage can take (LOA ≤ 175 m, T ≤ 8 m, no gas tankers) |

The forecast used for the 3 h trend is the simulated weather itself: the model assumes a perfect forecast.

## 6. Ship generation

Container ships come from the liner schedule, either replayed or as a Poisson process fitted to it; every other class arrives by a non-homogeneous Poisson process fitted to AIS.

Inland craft that come in by the Schelde-Rijn canal, the Kanaal door Zuid-Beveland and the Ghent-Terneuzen canal are scaled by the factor k = 1.30 to the passages of those canals' locks. In the AIS record itself (craft changing basin, §19) inland craft pass Kreekrak 174, Hansweert 99 and Terneuzen 130 times a day, 403 in all (423 before the craft lying beside a lock, whose position falls on either side of it, were taken out of the count, §19); Rijkswaterstaat counts 189 and 113 commercial passages a day at the first two (NMCA 2017) and 126 at Terneuzen (IVS90 2018, Deltares 2021). The fitted trips give 315: a craft out and back by one lock with no call heard in between is one trip, and a craft first heard inside the port has no lock on its way in. Of the 315, 26 are made by craft that came in elsewhere and leave by a canal, so k = (403 − 26) / (315 − 26). The trips added by k are the ones the AIS missed: out and back with one short call. A share 1 − 1/k of the scaled trips (23 %) therefore makes its first call and leaves, without the chain of further calls a heard visit makes (§10.1); with the whole chain for all of them a fifth too many inland craft passed the dock locks (§19). The stays of the scaled craft are shortened so that the number of craft lying in port stays at the AIS value: the AIS stays of the calls it heard also hold the trips it missed, and those add one call each, so the stays are divided by 1 + (k − 1)/C, with C = 2.0 the calls of a visit of a craft from the canals that makes its whole chain (measured in the model). Dividing by k itself, right while every added trip made the whole chain, left 9 % too few dry-cargo craft at berths once they made one call (§19). Every inland craft was scaled until the validation; that put a third too many on the river past Antwerp, where every trip is heard. k is set again after a re-fit of the rates.

### 6.1 Container ships

**Replay mode.** Every schedule line is one ship. Its berth time is the scheduled arrival plus a delay Δ drawn from the 55 observed delays (resampled with replacement; switchable off); the berth plan is then made again on paper as in weeks mode (below), and the ship enters the area 8 h before its berth time:

```math
t_{\mathrm{berth}} = t_{\mathrm{sched}} + \Delta, \qquad t_{\mathrm{enter}} = t_{\mathrm{berth}} - 8\,\mathrm{h}
```

Ships due to enter before the run starts are dropped; the warm-up fills the port instead.

**Entry timed to the berth time (virtual arrival).** 8 h is the earliest a ship enters. When it would enter, its planned voyage is worked out: the approach to the pilot station, boarding (20 min), the route to the middle of its terminal's quay at its planning speed (speed limits and 60 min per lock included), 10 min per pilot change and the mean mooring time for its length. A ship that would berth before its berth time slows down at sea and enters that much later:

```math
t_{\mathrm{enter}} = \max\big(t_{\mathrm{berth}} - 8\,\mathrm{h},\; t_{\mathrm{berth}} - t_{\mathrm{voyage}}\big)
```

So a ship that meets no delay berths at its berth time, not before it, and a ship that is late is not held. The terminal also tells a ship of a later berth time when its quay will still be taken: if the ships lying there, by when they are to leave (§15.1), leave no stretch for it at its berth time, its berth time becomes the first half hour within 24 h at which one comes free. Planned on its berth time alone, a ship whose quay was still taken entered the area and waited off the pilot station for it; once the stays had the AIS's long tail (§15.4) that put 29.2 container ships in the area against 25.9 (§19). The time slowed at sea is recorded per ship and is not time in the area. This applies in both modes, to ships bound for one of the four modelled terminals.

**Weeks mode.** A schedule made for the run from whole weeks of the real one, for runs of any length and start date. Liner services are weekly (of the gaps between a vessel's repeat calls, 54 % are a multiple of 7 days), so a real week is a set of calls that fits the quays. Week k of the run is one of the schedule's 7 whole weeks drawn at random, and its calls are moved to that week with their weekday, hour, ship, terminal and stay; delays are drawn as in replay mode. The berth plan is then made again on paper with the ships as late as they are, as a terminal's planner does: the lengths (from TEU, plus a 22.5 m gap) of the ships at a terminal over a call's whole stay against the terminal's quay; a call that does not fit is moved to when a ship there has left, and the ship is told (it slows down at sea, below). This covers a ship still at the quay where two drawn weeks join, a late ship that would meet the next one, and the hours in which the schedule itself puts more ship length at a quay than the model has (4 % of hours at DP World, 6 % at PSA Noordzee, never at the other two). In 60 days it moves about one call in twenty, by 12 to 24 h, with delays or without: late ships do not make the plan harder to keep.

**Fitted mode.** Berth arrivals are drawn one by one, so calls at one terminal overlap as a planned schedule never lets them; use weeks mode unless the arrival rate itself is to be changed. Berth arrivals form a Cox process: a Poisson process whose rate varies with the weekday and hour (Brussels time) and is multiplied by a random factor per day, because liner calls bunch (the schedule's calls per day have variance 18.7 against a mean of 9.8; a plain Poisson process would have them equal).

```math
\lambda(t) = \bar\lambda \cdot w_{\mathrm{dow}(t)} \cdot f_{\mathrm{hour}(t)} \cdot G_{\mathrm{day}(t)} \cdot \rho, \qquad G \sim \mathrm{Gamma}(k, 1/k)
```

- λ̄ = calls / hours over the whole days of the schedule (0.41 per hour, 9.8 per day).
- w = calls per occurrence of each weekday, over their mean (Monday 0.81 to Sunday 1.44). f = calls per hour of day, smoothed over 3 hours, over their mean. Both have mean 1.
- The gamma shape k matches the extra variance left after the weekday pattern. With m\_d the expected count of day d and n\_d the observed one, Var(n) = m + m²/k gives

```math
k = \frac{\sum_d m_d^2}{\sum_d (n_d - m_d)^2 - \sum_d m_d} = 23.6
```

- ρ scales the whole rate for scenarios (+20 % traffic: ρ = 1.2).
- In each 5-minute step the number of arrivals is Poisson(λ Δt), with the rate taken at the berth time the entering ships will have (8 h ahead). Each arrival is one schedule line drawn uniformly, which keeps its TEU, terminal code and scheduled time at berth together.

**Both modes.**

- **Size:** LOA, beam and draught from TEU with correlated scatter (§2.1). The draught is capped at 16 m and at the deepest draught its terminal's quay allows for a ship of that length, since a real ship calls loaded to what the berth allows.
- **Stay and cranes:** the time at the berth is the scheduled stay times a ratio drawn for the call (§15.4), at most 96 h; the paper berth plan uses the same stay. The crane count the terminal would give comes from TEU (§15.4). A line without a departure time gets the stay of a random line of its size class.
- **Terminal:** the schedule code maps to MPET, DP World Antwerp Gateway, PSA Noordzee or PSA Europa; a line without a code (one in seven, small ships of a median 1,300 TEU) gets a berth zone drawn from where such lines' ships call in the AIS (39 % right-bank docks, 28 % left-bank docks, 22 % Deurganckdok, 6 % river quays, 6 % elsewhere in the port) and, in a terminal zone, one of its terminals by the schedule's shares. They used to draw from the other lines' codes, so nearly all went to a terminal and the docks lacked their container ships (§19). Other codes go to the dock zone where that code's ships berth in AIS, with the schedule's own time at berth as the dwell.
- **Entry point:** a sea gate drawn from the AIS shares of container ships.
- **Calls the schedule does not list:** the AIS has 2.5 container ships a day calling without a line in the schedule, against 8.7 a day that it lists; nearly all carry a container line's name and 86 % call in Deurganckdok (§2.1, §19). They are added in replay and weeks mode as a Poisson stream at that rate for the zones with a terminal (Deurganckdok: MPET, whose shareholder line most of them sail for; the river quays: the two PSA terminals), each with the size and stay of a schedule line of those terminals drawn at random, at a random time, with no delay (there is no scheduled time to be late against) and through the paper berth plan. The one in ten that berth in the right-bank docks are added there too, with the size and stay of a line of the code ACOT (the right-bank container berths).

### 6.2 Background traffic

For each class c and entry source s, the number of ships entering in a step is

```math
N_{c,s} \sim \mathrm{Poisson}\big(\lambda_{c,s}\, f_c(h)\, \Delta t\big)
```

| Class | Rate | Main sources |
| --- | --- | --- |
| Inland cargo | 4.28 /h (103 /day) | Schelde-Rijn canal, Zuid-Beveland canal, Ghent–Terneuzen canal, Albert canal |
| Inland tanker | 2.85 /h (68 /day) | Schelde-Rijn canal, Zuid-Beveland canal, Antwerp port |
| Bulk / general cargo | 1.22 /h (29 /day) | North and south-west sea gates, Westhinder anchorage, Ghent–Terneuzen canal |
| Tanker | 0.78 /h (19 /day) | North and south-west sea gates, Westhinder anchorage |
| Passenger | 0.28 /h (7 /day) | Schelde-Rijn canal, Upper Sea Scheldt, Albert canal |

Each new ship gets:

1. **Destination** drawn from P(destination | class, source): a berth zone, a port, or straight through to an exit.
2. **Attributes:** one whole observed ship of its class that went to that destination, or of its class where fewer than 5 did (LOA, beam, draught, dangerous-goods category). A missing beam is LOA/7, a missing draught the class median. A ship entering from or leaving to a canal behind a lock is redrawn (up to 100 times) until it fits that lock's largest chamber: Schelde-Rijn 320 × 24 m, Zuid-Beveland 280 × 24 m, Albert canal 180 × 22 m.
3. **Later, at the berth:** a dwell time from the lognormal of its class and zone, and an exit from P(exit | class, berth zone).

A ship entering at an anchorage starts at anchor and asks the VTS for clearance like any other arrival (one that needs no pilot weighs anchor and sails at once); one entering from sea that needs a pilot first sails to its pilot station (Wandelaar, or Steenbank for northern arrivals when it can reach the river from there at any tide). Time at anchor is not drawn: it emerges from the VTS and the queues, and the AIS anchorage waits serve only as a check.

## 7. Ship attributes and regulatory flags

Every rule in the model keys on a handful of flags derived from a ship's class, length (LOA), beam (B), draught (T) and dangerous-goods category. Sea-going classes are container, bulk/general cargo, tanker and passenger; inland craft are inland cargo and inland tanker.

| Flag | Definition |
| --- | --- |
| Needs a pilot | Sea-going and (LOA > 80 m or a tanker) |
| Pilots needed on the river | 2 if LOA ≥ 340 m or B ≥ 51 m, or on a voyage through a lock with LOA ≥ 300 m or B ≥ 45 m; else 1. One elsewhere |
| Tugs | Sea-going ships by length: ≥ 350 m 3 arriving / 2 leaving; ≥ 250 m 2 / 2; ≥ 150 m 1 / 1; shorter none. A tanker over 120 m at least 1. Plus 1 in strong wind (§15) |
| Boatmen | Sea-going and LOA ≥ 80 m: one boatmen crew per mooring and unmooring in Antwerp |
| ULCV | Container ship with LOA ≥ 350 m or B ≥ 51 m |
| Marginal | Sea-going and (LOA ≥ 300 m, B ≥ 45 m or T ≥ 12.0 m): needs a permit |
| Marginal for visibility | Sea-going and (LOA ≥ 300 m, B ≥ 45 m or T ≥ 12.5 m) |
| Tide-dependent | T > 13.10 m: can only sail in a tidal window |
| Oversized | River and sea: LOA ≥ 210 m or T ≥ 10 m; Oostgat–Sardijngeul: 170 m or 7 m; above Doel–Lillo: 170 m or 8 m; docks: LOA ≥ 200 m, B ≥ 27 m and T ≥ 10 m |
| Gas tanker (IMO2) | Sea-going tanker in hazard category A |
| Under-keel clearance | 10 % of T for sea-going ships (at most 0.6 m behind the locks), 0.3 m for inland craft |

**Speed through the water.** Container ships, bulk carriers and tankers sail at the planning speeds of the joint nautical rules, by leg and direction, times a sailing factor; other classes at a class speed. Each ship's speed is its class's times a factor of its own, drawn once, lognormal with median 1 and a standard deviation of the logarithm of 0.10, kept within 0.75 to 1.30 (calibrated, §19): with one speed for a whole class the 90th percentiles of the sailing times were 12 to 17 % short. Planned voyage times (the berth time, §6.1) use the class speed.

| Class | Arriving, sea | Arriving, river | Leaving, sea | Leaving, river |
| --- | --- | --- | --- | --- |
| Container, T ≤ 14.5 m | 15.0 kn | 13.0 kn | 16.0 kn | 12.0 kn |
| Container, T > 14.5 m | 14.5 kn | 12.5 kn | 15.5 kn | 11.5 kn |
| Bulk / general cargo, tanker | 12.0 kn | 12.0 kn | 12.0 kn | 10.0 kn |
| Passenger | 12 kn | 12 kn | 12 kn | 12 kn |
| Inland cargo and tanker | 9 kn | 9 kn | 9 kn | 9 kn |

The sailing factor is calibrated so that the median sailing time between two river sections (km 8 off Vlissingen and km 62 at CP) and between 3.10° E and km 8 is the AIS one (§19):

| Sailing factor | Arriving, sea | Arriving, river | Leaving, sea | Leaving, river |
| --- | --- | --- | --- | --- |
| Container | 0.90 | 1.14 | 0.95 | 1.35 |
| Bulk / general cargo, tanker | 1.00 | 1.06 | 1.07 | 1.37 |

The planning speeds are for planning: out of the river ships sail faster than they say (the AIS median speed over ground is 11.5 kn for bulk carriers and tankers and 13.7 kn for container ships, against 10 and 12 kn). The factor also makes up for what the model loses on the way: its path over the mesh is 3 % longer than a ship's track, and a ship behind a slower one waits for room to pass on the allowed side. The inland speed is set the same way on the sailing time between km 32 and km 48 (AIS median speed over ground 8.6 kn; 8 kn gave 1.4 h where the AIS has 1.17 h). Down the river an inland craft sails 8 % faster through the water than up it (calibrated, §19: with one speed both ways the way up took the AIS's 1.17 h and the way down 1.26 h).

The sea leg runs from the pilot station to Vlissingen, the river leg from Vlissingen to Antwerp. In the docks and on the last 1,500 m before a berth or lock, ships slow to the dock speed (§11.6).

## 8. Time stepping and the ship's life cycle

Each 5-minute step runs the same seven stages in a fixed order, and every ship moves through one state machine whose two gates are the VTS clearances.

1. **Environment:** the water level at every cell for this step (tide, surge, basins); the current field is precomputed for the whole run.
2. **Arrivals:** new ships from the generators enter at their source.
3. **VTS:** every third step (15 minutes) the planning round of §9; ships also ask at the moment they are ready.
4. **Resources:** the locks advance their chambers; timers count down (boarding, pilot changes, mooring, handling, dwell), and finished ones move their ships on.
5. **Movement:** proposals, resolution and the simultaneous move of §11.
6. **Route ends:** ships that reached the end of a route arrive at their berth, lock, anchorage, pilot change or exit.
7. **Logging:** counts by state, resources in use and the weather; every ship's position every step (a ship under way as its distance along its route and its sideways offset, a ship lying still as its node, recorded whenever its state or node changes).

```mermaid
stateDiagram-v2
    direction LR
    [*] --> Spawned
    Spawned --> ToStation
    ToStation --> WaitClearanceIn
    WaitClearanceIn --> Boarding: cleared
    WaitClearanceIn --> ToAnchorage: not cleared
    ToAnchorage --> Anchored
    Anchored --> Boarding: cleared
    Boarding --> Sailing
    Sailing --> AlongTheWay
    AlongTheWay --> Sailing
    Sailing --> Mooring: at its berth
    Mooring --> AtBerth
    AtBerth --> WaitClearanceOut: dwell or handling done
    WaitClearanceOut --> Unmooring: cleared
    Unmooring --> Exited: sails to its exit
    Exited --> [*]
    ToStation: To station
    WaitClearanceIn: Wait clearance (arrival)
    ToAnchorage: To anchorage
    AlongTheWay: Pilot change, wait pilot, lock queue, in lock
    AtBerth: At berth
    WaitClearanceOut: Wait clearance (departure)
```

*A ship asks the VTS for clearance twice: to come in and to leave.*

A ship needing no pilot skips the station and the anchorage; it still asks the VTS before every voyage, and the baseline clears it the moment it asks when its route and destination exist (§9). Ships calling at Vlissingen, Terneuzen or Breskens lie in port for their dwell instead of the berth states. A ship whose voyage can never be made (no route even at high water, no berth that fits) is first put right where the cause is a draw made apart from the ship itself (§10.2, Feasibility: its draught lowered to what the berth or the canal takes, another berth zone drawn, a further call left out); only when that fails is it removed at the check that finds it, with the reason logged. Removals were 22 a run and are now one in five runs (§19).

## 9. Vessel traffic service (VTS)

What the VTS decides is a strategy, kept apart from the model: the engine holds the queue of requests, runs the checks and carries out the strategy's orders, and offers it the choices it makes elsewhere (berths, anchorages, exits, the locks a ship keeps off, pilots, tugs, lock chambers and priorities, when a lockage starts), the speeds of ships under way and restrictions on stretches of water. Every order is checked, so a strategy cannot break the rules or the physics. docs/VTS_API.md is the guide; `src/strategies/` holds the strategies. This section describes the baseline (`strategies/baseline.py`), the strategy the model is calibrated with.

The baseline is a first-come-first-served gatekeeper: every 15 minutes it walks the open clearance requests in priority order and lets a ship start when five checks pass. Apart from booking the pilots a voyage needs (and a ULCV's lock chamber) it makes no reservations and no optimisation; every choice offered to it it leaves to the engine's default. A planning VTS is future work, to be written as a strategy.

**Who asks.** Every ship asks before every voyage. A ship that needs a pilot asks on reaching its pilot station, at anchor, when ready to leave its berth, or when leaving a port, and is cleared in the round. A ship without a pilot (inland craft, small ships) asks when it is ready to sail (entering the area, leaving a berth, moving on to its next call, weighing anchor on its way); the baseline clears it at once when its route and destination exist (no weather or tide check: its master keeps to those, and under way the mesh stops it for the water, §4.3), and one that cannot go is tried again after a back-off of 30 minutes doubling to 8 hours, as before the strategy API. A ship under way to its anchorage keeps its request but is skipped until it lies there.

**One destination per round.** Each round the VTS chooses the ship's destination once (a dock berth drawn earlier is kept while it stays free) and every check, and the reservation on clearance, uses that same choice. (Choosing again for the destination check could draw another berth than the one the route goes to: the ship was then booked at one berth and moored at the other, on top of the ship that got it.)

**Order.** Requests are sorted by (priority class, request time): 0 a ship in distress, 1 a tide-dependent ship (T > 13.10 m), 3 all others. The request time is that of the present voyage: a departure counts from when the ship is ready to leave (earlier versions kept the time it first asked to come in, which put every departure ahead of every waiting arrival). A cleared ship receives a clearance rank that later gives it right of way on the water (§11.4).

**The checks, in order:**

1. **Route.** A route exists from where the ship lies to its target for its depth need, length and beam (§10), sought at the run's lowest water first, else the deep channel for a tide-bound voyage (§10.2). A voyage to a sea exit is draught-checked only up to its pilot station (§10.1). If none exists even at the usual high water, the voyage is infeasible and the ship is removed with its reason logged.
2. **Weather.** No weather gate stops it (§5.1).
3. **Tide.** The whole route stays deep enough at the time the ship gets to each cell, leaving now and leaving 60 minutes later (the regulations require at least a 60-minute window at the start). With s\_i the distance along the route to cell i and v the planning speed of its leg, the arrival times and the test are

```math
t_i = t_0 + \sum_{k=1}^{i} \frac{s_k - s_{k-1}}{v_k}, \qquad d(n_i) + h(n_i, t_i) \ge T + \mathrm{UKC} \;\; \forall i, \quad t_0 \in \{t,\; t + 60\,\mathrm{min}\}
```

Lock, anchorage and approach nodes are skipped in this test (they have no water of their own), and so is the open-sea leg from the pilot station to a sea exit.

Bulk carriers and tankers also keep the arrival windows of regs §8.6: T 13.5–14.5 m at CP no later than HW + 1 h; T above 14.5 m to the right-bank locks at CP within HW ± 15 min, and to Kieldrecht at the lock's approach (taken for the Deurganckdok mouth) from HW to HW + 40 min, with HW the high water at Antwerp.

4. **Pilot.** Enough pilots are free for the first pilot stretch of the voyage (§13.1; two on the river for the largest ships), a free pilot boat for a boarding at sea or at Vlissingen, and pilots can be booked for every later stretch of the voyage (river after Vlissingen, docks after a lock, sea after Vlissingen going out) for the time the ship gets there: its arrival time at each change of pilot stretch from its planning speed plus 60 min per lock on the way, booked from 30 min before, but never from before now (a change only minutes ahead needs a pilot free now). On clearance these pilots are booked. Bookings are per pilot and per time: a pilot may hold several, and a booking at time t keeps the pilot only for the job starting then (its zone's usual time on board plus return: sea 150 + 120 min, river 180 + 90, docks 60 + 30). A pilot can therefore be booked, or take a job now, whenever that job would not overlap another ship's booking of it; a pilot on board is expected back after its usual time on board plus the return; a booking not taken up 6 h after its time lapses, and when a ship takes the pilots of a zone, all its bookings in that zone end. With pilots called in (§13.1, every preset but `fixed` and `scarce`), a later stretch at least an hour ahead can always be booked while the on-call cap allows (the pilot is called an hour before), and a ship refused only for its pilots is counted by the pilot dispatcher, which calls one in.
5. **Destination.** The ship's terminal has a free stretch of quay that fits it, or a berth in its zone is free.

A ship that fails a check keeps its request and is tried again at the next round; the first failing check is logged as its waiting reason (route, weather, tide, pilot, destination). A ship the strategy keeps back on purpose waits for the strategy (reason "strategy": it says so with `Control.hold`, or its checks passed and it was not cleared). Every strategy is compared on the whole wait (summary.json `waiting`, after the warm-up, in ship-hours, from the time series so that ships still waiting at the end count): by state (waiting for clearance, sailing to and lying at anchor, waiting for a pilot under way, in a lock queue), less the planned anchor stays (those ships enter the area with, and inland craft's stops on their way: input, the same for every strategy, reported apart), for every ship and for the pilot ships alone, and the pilot ships' wait for clearance by its reason. The wait for a pilot alone (§13.1) leaves out a ship the strategy holds, and a strategy that holds ships for pilots would look better on it than it is (S1's reserve and S3's later starts were in no figure before 2026-11-29). summary.json `jam` flags a run in which a ship was stuck under way (not moving, or waiting for room on the mesh) for 6 h or more, with the longest stuck, the ship and when: such a run is read for the jam first. summary.json `code` is the git commit, branch and changes not committed it was made with (src/sim/provenance.py). An arriving ship at the pilot station that is not cleared at once is sent to an anchorage (§12); if no allowed anchorage has room or can be reached now, it waits at the station and is sent at a later round.

**Why the queue used to jam (run 0012).** In the 7-day run 0012 the VTS queue grew steadily, from 12 requests at day 2 to 96 at day 7 (34 of them at anchor), and ships waited up to 165 h. The causes, all fixed:

| Cause | Effect in run 0012 |
| --- | --- |
| A later pilot was booked from 30 min before the ship's arrival at the change, even when that was in the past: no pilot can be free before now, so the booking could never be made | Every departure from Vlissingen (the sea stretch begins 500 m out) and every ship at the Vlissingen roads waited for the VTS forever with reason "pilot" (about 25 ships at the end) |
| The pilot zone was taken cell by cell, and anchorage nodes (which have no zone) counted as river: an anchored ship at Westhinder took a river pilot, a ship leaving the Vlissingen roads changed pilot twice in its first kilometre | 177 pilot changes less than 40 min after the previous one, 138 waits for a sea pilot, the 16 sea pilots kept busy |
| Routes were planned at LAT everywhere, also in the docks, whose water stands about 5 m above LAT: every voyage to or from a dock for a ship deeper than the dock's depth below LAT fell back to a route at the water level of the moment, the shortest path across whatever was deep enough just then, which then failed the tide check | Dock voyages of 9–11 m ships held for "tide" for days |
| A voyage to a sea exit was draught-checked all the way to the exit cell, which lies on the banks at the edge of the AIS area (9 m at the north exit), while arrivals from the same cell sail to the station without a draught check | Departures deeper than about 8 m alternated between "no route" and "tide" for over 100 h |
| An arrival at the station for which no anchorage could be reached was left at the station and never sent again | 66 ships stuck at the station for the rest of the run |
| The destination check drew the destination again (a random free berth) | The reserved berth could differ from the one the route went to (berth double-booking) |

**On clearance** the VTS orders, in this order: the lock chamber reservation for a ULCV (§16); the pilots for the first zone; tugs ordered to meet the ship 15 km before its berth (buoy 35 for arrivals from sea) or at its berth when leaving; boatmen; and the ship starts boarding (20 minutes) or unmooring.

## 10. Destinations and routing

A route is a least-cost path (Dijkstra) on the fine mesh, using only water deep and wide enough for the ship: on the river it follows the ship's lane on the starboard side of the buoyed fairway, and passing a lock carries a penalty (10 km of route). For an inland craft Zandvliet and Berendrecht cost 1.2 km more and Kieldrecht 1 km more: inland craft keep off the sea locks at the head of the big docks where another lock will do (the AIS has 43 % of their right-bank lock passages there and half of the left bank's, where routes by length alone gave 58 % and 60 %; calibrated, §19).

### 10.1 Choosing the target

- **Container ship to a terminal:** the position on the quay (best fit, with a fair queue after 24 h; §15.1) where the ship's length plus the mooring gap to each neighbour fits on quay whose berths allow its draught and accept sea-going ships (§15.1). The target cell is the reachable berth cell nearest the middle of that stretch. A full quay means wait; a quay that can never fit the ship makes the voyage infeasible (a ULCV first tries a fallback terminal, §16).
- **Ship to a berth zone:** a berth in the zone that fits it, drawn among the free ones, weighted by the calls AIS saw there by ships of its class. A berth fits when the harbour master's limits allow it (allowed draught, maximum length and beam, sea-going or inland category, tanker berth only for tankers and only tankers at tanker berths); where those limits are missing, the berth's depth plus the water level (mean tide + 1 m on tidal berths) must exceed T + 0.3 m. A ship longer than a berth lies across the free berths next to it along the same quay, which it holds for its stay; with no such quay free it waits. The berth must be reachable at the ship's draught. Where no berth of the zone could ever take the ship, the draw is put right instead of the ship being removed: a container ship of the schedule, whose draught is drawn from its TEU, has it lowered in half metres (not below 8.0 m) to the deepest a berth of the zone allows, as a real one calls loaded to what the berth allows; any other sea-going ship draws another zone, by its class's destinations, among the zones that have a berth for it (three ships in five runs, §19).
- **Inland craft to a waiting place.** The zone "antwerp_other" is the port away from a charted berth: lock approaches, waiting places, small quays. Nine in ten of the inland craft's calls there (44 a day), and three in four of the sea-going ships', lie on the river side of the locks, but nine in ten of the zone's charted berths lie behind them. The side is therefore drawn first, by those AIS shares. An inland craft on the river side then lies alongside (it takes no berth) at a place drawn by where the AIS has these calls along the river: 71 % at km 68–72 (off Lillo and Deurganckdok), 20 % at km 64–67 (off the Zandvliet locks), 5 % at km 75–78 and 4 % above. A sea-going ship draws a berth of its side as above. Drawn by the berths' AIS calls alone, 89 % of these calls went through a dock lock and back (§19).
- **Ship to a port or an exit:** that place's cell. A sea-going ship whose call is at Zeebrugge (2.5 % of the bulk carriers' first calls, 1.6 % of the tankers'), on the Ghent–Terneuzen canal, the Albert canal, the Upper Sea Scheldt or the two Dutch canals lies there for a fitted stay and then makes its next call or leaves, as at any place of call; until §19 it left the model there, although two in three of the bulk carriers that call at Zeebrugge first go on to Antwerp, and one bulk-carrier call in fourteen in the right-bank docks is followed by a call on the Albert canal, with the voyage back out through the locks never made. A sea-going ship in from sea and out to sea with no call heard but heard on the Ghent–Terneuzen canal called up the canal, beyond the area (§2.1): it sails to the canal's end of the model, is away for a stay of its class and comes back out through the Terneuzen lock; while away it is not counted in the area (§19). It leaves by the exit drawn for its berth zone and its entry point, so a ship in from the canals leaves the way such ships leave in the AIS. Vlissingen lies at the median of its AIS calls, at Vlissingen-Oost (nine calls in ten are there, 7 km up-river of the town), except for 9.4 % of the inland craft's calls there, drawn once a call, which lie at the town (the inner harbour and the Walcheren canal: 41 of 435 inland calls in the AIS), so that those craft pass the river section off Vlissingen. The share is the AIS one. It was calibrated to 3.6 % on those passages until the fifth round (§19): with 9.4 % they were 16.1 a day against 12.7, but 83 inland craft a run were then leaving by the sea past Vlissingen because of an error in the feasibility test (§10.2); with that put right, 3.6 % gave 8.9 a day and 9.4 % gives 12.2 (run `0028`, five seeds). Terneuzen lies at the median of its AIS calls too, 1.1 km from its lock (it lay 440 m from it, inside the kilometre by which a lock passage is timed, §19). A ship too deep for its planned sea exit uses another one. A voyage to a sea exit is routed for the ship's draught only as far as the pilot station on the way out (Steenbank for the north exit, Wandelaar for the others), where the sea pilot would leave; from there it sails the open sea to the exit like an arrival's approach, keeping to water deep enough for it wherever there is any. The sea gates are snapped to water at least 20 m deep. The sea mesh covers only the AIS tracks, with no way from the north gate to Wandelaar except through the Oostgat and the river, so a ship too deep for the Oostgat at the usual high water enters and leaves by the west gate. The sea pilot leaves the ship there by pilot boat (the ship does not wait if none is free), so a departure's sea pilot is on board from Vlissingen to the station, as an arrival's is.

### 10.2 The route: lanes in the buoyed fairway

On the river, ships hold the starboard side of the buoyed fairway and follow it, rather than taking the shortest line. Under IALA A the buoyage runs from the sea: going upstream, green buoys are to starboard and red ones to port.

For every river cell, its position across the main fairway, p, is measured from the buoys themselves. The red buoys, joined in buoy-number order (they are numbered from the sea), form the red line, and the green buoys the green line. With d_red and d_green a cell's distances to them and w the channel's width there:

```math
p = \frac{d_{\mathrm{red}}}{d_{\mathrm{red}} + d_{\mathrm{green}}} \;\text{inside}, \qquad p = -\frac{d_{\mathrm{red}}}{w} \;\text{beyond the red line}, \qquad p = 1 + \frac{d_{\mathrm{green}}}{w} \;\text{beyond the green line}
```

So p = 0 on the red line and 1 on the green line, whatever the bends. Both lines are resampled every 25 m and smoothed with a Gaussian of 300 m, so p changes smoothly through the bends instead of zigzagging from buoy to buoy.

**Lanes from AIS.** The lanes are placed where ships actually sail. AIS fixes of sea-going ships (container, bulk/general cargo, tanker) of 100 m or more under way at 5 kn or more are split by direction (course against the upstream direction of the river). For each 500 m along the channel (the smoothed line midway between the buoy lines; above the buoys, the chainage), the median p of each direction is that direction's lane, filled across bins with too few fixes (fewer than 6), smoothed along the river (rolling median and mean over 5 bins) and kept on its own half: upstream 0.55–0.95, downstream 0.05–0.45. Typical values: upstream 0.6–0.7 and downstream 0.25–0.35; in the Bocht van Bath the upstream lane lies at 0.55, close to the middle where the deep water is. Above the last buoy (the Zeeschelde, without buoy data) the fairway is a band of 150 m either side of the axis, and p is measured across the axis per 250 m of chainage.

**Side channels.** Besides the main fairway, the buoys mark side channels of the Western Scheldt (Schaar van de Spijkerplaat, Everingen, Zuid Everingen, Middelgat, Vaarwater langs Hoofdplaat, Vaarwater langs de Paulinapolder, Vlissingen roads) and secondary channels at sea (Deurloo, Geul van de Rassen, Geul van de Walvischstaart, Domburger Rassen). Each channel is outlined as the union of the convex hulls of every 4 consecutive buoys along it, widened by 60 m. In each side channel, every cell gets its position across that channel, p_c, the same way as p.

Each ship holds a lane, a target position for its direction of travel:

| Ships | Main fairway | Side channels | Other river water |
| --- | --- | --- | --- |
| Sea-going (pilot required) | the AIS lanes | avoided | avoided |
| ULCVs and tide-dependent ships | the AIS lanes, 30 % closer to the middle | avoided | avoided |
| Small sea-going ships (80 m or less, no compulsory pilot) | the AIS lanes, 0.15 closer to the starboard edge | 0.75 / 0.25 of the channel | a small surcharge |
| Inland craft | at or beyond the starboard edge | 0.75 / 0.25 of the channel | a small surcharge |

The cost of a move along the river to a cell is its length times

```math
f = \min\Big(6,\; 1 + 2\,|p - p^{*}| + 0.5\,[p \notin [0,1]]\Big)
```

for sea-going ships. For small ships and inland craft it is 1 + 2|p_c − p*| in a side channel, the same lane rule in the main fairway (inland craft: 1 + 2 max(0, 1 − p) upstream and 1 + 2 max(0, p) downstream, so only being too far into the fairway costs), and 1.3 in unmarked water. Whether a channel can be used at all is still the depth rule; these costs only choose among water deep enough. The secondary channels at sea are drawn but routing at sea keeps the plain keep-right rule.

With these costs the far side of a channel costs about twice the distance. Moves across the river cost their length. Where there is no lane (at sea, in the docks and canals), the plain keep-right rule applies: the weight is raised by 30 % where a move runs upstream on the left bank or downstream on the right bank. Passing a lock costs 10 km of extra distance, so locks are used only when needed:

```math
w(u,v) = \ell(u,v)\, f(u,v) + 5\,\mathrm{km}\,[\text{lock gate edge}]
```

A run can switch the lanes off (routing "shortest"), which leaves only the keep-right rule everywhere.

An edge may be used only when:

- its depth plus the water level is at least T + UKC;
- through a lock, a chamber is long, wide and deep enough (sill depth plus the level on the ship's side ≥ T + UKC);
- an anchorage is the start or the end, never a way through;
- for a ship with B/2 > 25 m, both its cells have clearance c ≥ B/2 (§3.4). If no such route exists, a route without that condition is taken and logged as narrow.

**Water level.** A route is sought in two steps, with h(n, t) the water level at cell n at time t (tide and surge, §4; in the docks the constant dock level):

1. at the lowest water of the whole run, h_min(n) = min over t of h(n, t): valid at any time;
2. for a tide-bound ship, the deep channel: every cell passable at the usual high water (the median over the run of each tide's high water), with a cell that lacks s metres at h_min costing (1 + 20 s) times its length. The route keeps to the deepest water, and the VTS tide check (§9) finds the time to sail it.

Both are cached: where a ship sails does not depend on when it sails. A route is never sought for the level of the moment, except for a detour or a trip to an anchorage: that takes any cell wet just then and fails the tide check further along.

Because the level at a cell is a weighted mean of the gauges with non-negative weights, A ≥ 0, the lowest water is bounded below cheaply from the gauges' own minima, which is what is used:

```math
h_{\min}(n) \;\ge\; \sum_g A_{ng}\, \min_t L_g(t) + c_n
```

**Cache.** Routes are cached by (start, target, depth need on tidal water and in the docks in 0.5 m classes, LOA in 25 m classes, beam in 5 m classes, lane profile, locks avoided). A detour search that failed is not repeated within the same hour.

**Locks.** Royers and Kattendijk, which AIS shows almost nobody using, are taken only when there is no other way. A sea-going ship draws first the lock complex into each dock system by the AIS shares of sea-going passages: Zandvliet–Berendrecht or Boudewijn–Van Cauwelaert for the right bank (four in five, one in five), Kieldrecht or Kallo for the left bank (two in three, one in three). The share of the second complex is weighted up (Boudewijn–Van Cauwelaert × 1.32, Kallo × 1.9, calibrated, §19; Kallo × 1.35 left its sea-going passages 18 % short): a ship too wide or too deep for the complex it drew takes the other one, and those are all ships that drew the smaller locks, so by the shares alone 17 % of the right bank's sea-going passages went by Boudewijn–Van Cauwelaert and 27 % of the left bank's by Kallo, where the AIS has 21 % and 33 %. Which complex a ship takes is the lock planners' choice, not the shortest route: by route Kallo is 3 to 6 km longer to every left-bank berth and no ship took it, and the river beyond Zandvliet (lanes, keep-right) cost more than the docks, so one in six took Boudewijn or Van Cauwelaert (§19). Then of the locks side by side (Zandvliet and Berendrecht, Boudewijn and Van Cauwelaert) each ship draws one by the AIS shares of sea-going or inland passages. Inland craft take the sea locks at the head of the big docks only when they save that much route: 1.35 km is added to a passage of Zandvliet or Berendrecht and 3.5 km to one of Kieldrecht (calibrated, §19: with 2 km at Kieldrecht 34 inland passages a day against 25; with 3.5 km 52 % of the left bank's, as in the AIS). A ship takes a lock it did not draw only if its choice will not do (size, sill); ships at least 43 m wide prefer Berendrecht (regs §8).

**Feasibility.** Whether a ship can ever reach a target is tested once per ship size with one search from the source to all cells at the usual high water. The size is a class (length to the next 50 m, beam to the next 5 m) so that the searches are few; a voyage that fails by its class is tested again by the ship's own length (to the metre) and beam (to the decimetre). Without the second test a craft of 22 to 24 m beam counted as 25 m wide and "could not" pass the 24 m chambers of Kreekrak and Hansweert: 83 inland craft a run left by the sea instead of by their canal, and a dozen ships a run were removed (§19).

A voyage that still fails is put right where the cause is a draw made apart from the ship's draught, and the ship plans again: a further call it cannot reach is not made (the ship goes on to what follows; 20 calls in five runs); a sea-going ship that enters from a canal deeper than the canal carries has its draught lowered in half metres (not below 2.5 m) to what gets it to its target, since it came through that canal. Only a voyage that neither helps is removed rather than left waiting forever (one ship in five runs). Each of these is counted in the run's summary (§17).

**Segments.** The route is split at each lock: the ship sails to the lock, queues, passes it, then continues on the next segment.

### 10.3 Detours

A ship blocked for several steps looks for a detour round the cells other hulls hold: a shortest path from its position to the farthest free cell of its own route within 3 km ahead, inside a 3.6 km circle and using only free cells (when overtaking, also avoiding the other ship's starboard side and bow). If one exists, it replaces that part of the route.

The coarse graph (§3.5) is built for a future planning VTS (route reservations); the present routing runs on the fine mesh directly.

## 11. Movement on the water

Ships are hulls of their real length and beam moving along their routes; each step, every ship proposes a move from the same starting state, and conflicts are resolved in right-of-way order, so no ship gains from being processed first.

### 11.1 Hull geometry

- **Centre line.** A sailing ship's hull is the polyline along its route from its bow back over its length: the route's cumulative distance s is known, the bow is at s\_bow and the stern at s\_bow − LOA. The ship can be longer and wider than the cells it covers.
- **Cells covered.** The route cells under the centre line, and every cell within B/2 plus half a cell of it, found by sampling the centre line every 25 m. These cells tell who blocks whom and keep detours clear.
- Lock, anchorage and approach nodes hold no hull: the resource holds the ship there.

### 11.2 Separation

Two hulls conflict when their centre lines (as polylines) come closer than the required distance, the sum of the half-beams plus a clearance of 20 % of the wider beam, and shifting sideways cannot make up the difference:

```math
D_{ij} = \frac{B_i + B_j}{2} + 0.2\,\max(B_i, B_j), \qquad \sigma_i = \max\Big(0,\, \frac{L(n_i) - B_i}{2}\Big)
```

with L(n) the lane width of the ship's cell (50 m on the river, 250 m at sea, the cell size in port), or more once the ship has been given room to stand aside (below). Which ships are near each other is found from where their hulls lie, not from shared cells: a short hull between two rows of 200 m river cells covers no cell.

**How two ships stand apart.** Whether a shift separates two ships depends on how they lie, judged where the hulls are closest (same way when the local headings have cos ≥ 0.7, opposite when ≤ −0.7, crossing otherwise, so a ship following a bend alongside another is not crossing it). With y\_ij the distance across the heading from one hull to the other:

```math
d_{ij}^{\max} = \begin{cases} |y_{ij}| + \sigma_i + \sigma_j & \text{side by side: each moves away from the other} \\ \sigma_i + \sigma_j & \text{exactly in line and meeting, each to its starboard, or overtaking on the other's port side} \\ |\sigma_i - \sigma_j| & \text{exactly in line on the same side (one behind the other)} \\ d_{ij} & \text{crossing: it waits for the other (ships that already touch may move, to part)} \end{cases}
```

and the ships conflict when this stays below D\_ij. A ship whose way is blocked on its starboard side by a ship sailing the same way takes the port side of the lane if that is free and the stretch allows overtaking.

**Standing aside.** A ship blocked for 10 minutes by a ship coming the other way, by one stuck under way, or by one stopped for a pilot change moves aside into the water that is there: the room to its side, up to 150 m, with its whole hull in water at least its draught + 0.5 m deep now. It returns to its lane once clear. Only with no such room for either ship do the two pass after 1 h, logged as `squeeze_past`; they stay allowed until they are clear of each other, and until then neither is held to the overtaking rules against the other (§11.5). With only their hulls let through, two craft out of one Terneuzen lockage left side by side, each on the other's starboard side, refused each other every move for 45 h, with 110 ships stopped behind them (a run at 1.5 times the traffic, 2026-11-29).

**Drawn positions.** A ship that uses the sideways room stands off its centre line by the share of it it needs, away from the ship it is passing, and that offset is recorded with its position (§17), so the viewer draws two ships passing in one lane side by side rather than one over the other:

```math
\ell_i = \text{dir}_i \cdot \sigma_i \cdot \min\Big(1,\; \max_j \frac{D_{ij} - d_{ij}}{d_{ij}^{\max} - |y_{ij}|}\Big)
```

### 11.3 The step

1. **Proposal.** Each sailing ship wants to advance its bow by v\_SOG × Δt along its route, from its position at time t (§11.6).
2. **Resolution.** Ships are processed in right-of-way order (§11.4). Each takes the farthest position up to its proposal for which both the swept hull (from its old bow to its new bow, with its length behind) and the new hull conflict with no other ship (the positions already granted to higher-ranked ships, the current positions of the rest), on the starboard side of its lane or, to overtake, on the port side (§11.2), and no traffic rule forbids the move (§11.5). A ship stopped by one processed after it tries again, up to 3 passes.
3. **Apply.** All granted moves are applied together, giving the positions at t + Δt.

A ship whose granted move is zero accumulates blocked steps; after 3 it seeks a detour (§10.3), at most 15 detours per step across the fleet.

### 11.4 Right of way

The ranking is lexicographic; the first key that differs decides:

1. a ship in distress or not under command;
2. an oversized ship in a regulated stretch;
3. in the docks, a ship oversized for the docks;
4. in the docks, a ship on a main dock waterway over one in a side dock or leaving a lock;
5. on the river, a ship in the fairway over one crossing or entering it;
6. the VTS clearance rank (earlier first);
7. a seeded random tie-break.

### 11.5 Traffic rules

**Encounter bans.** Before a ship enters a regulated stretch, it is checked against the ships under way in that stretch in the other direction (meeting) or the same direction (overtaking). Ships stuck for 3 steps or more do not count as passing through.

| Rule | Stretch | Forbidden | Pair |
| --- | --- | --- | --- |
| Sardijngeul | Sardijngeul | Meeting, overtaking | Both ships ≥ 80 m |
| ULCV | Pas van Borssele, Nauw van Bath | Meeting | A ULCV and a gas tanker, special transport or oversized ship |
| Gas tankers | Pas van Borssele, Bocht van Bath | Meeting, overtaking | A gas tanker and a special transport, an oversized ship or another gas tanker |
| Walsoorden | Walsoorden harbour mouth (1 km) | Meeting, overtaking | Two oversized ships |

**Spacing.** Between buoy 35 and the coordination point CP, a ULCV and a ship of 300 m or more sailing the same way keep at least 3 nautical miles apart.

**Overtaking.** A move overtakes when it brings the ship alongside or past another ship under way in the same direction (headings within cos ≥ 0.7) that is ahead of it and within 400 m sideways. With u the other ship's heading unit vector and p the overtaker's new position relative to the other's bow, the lateral offset is

```math
\delta = u_x\,p_y - u_y\,p_x \qquad (\delta > 0:\ \text{on its port side})
```

The move is refused where a regulated stretch bans overtaking for the pair, and, on the river, in the docks and in canals, when it passes on the other ship's starboard side (δ < −L/2): ships overtake on the port side. A detour to overtake keeps clear of the other ship's starboard side within 1.5 km of its bow.

**Release valves.** A ship held 12 steps (1 h) by an encounter rule is let through by the VTS. A ship blocked 12 steps by a ship coming the other way, or by a ship that is itself stuck under way (a knot: ships stopped across each other's way, several abreast, queues behind them), may pass that ship and every other stuck ship on its way ahead, its hull and the overtaking rules above waived between them (§11.2, standing aside); ships waiting at a lock or berth are a queue and are not passed. The time blocked keeps counting through detours and resets only when the ship moves. A ship stuck 36 steps (3 h) detours without the lanes. All of these are logged, so their frequency is an output.

### 11.6 Speed

```math
v_{\mathrm{SOG}} = \min\Big( v_{\mathrm{STW}} + r\,u\cos\alpha,\; v_{\mathrm{limit}}(n),\; v_{\mathrm{vis}} \Big)
```

- v\_STW is the sailing speed of the ship's class, leg and direction (§7: the planning speed times its sailing factor); the current term is §4.4.
- v\_limit is the cell's limit (AIS dock speed in the docks and lock approaches, inland craft their own: 7.0 kn in the docks, 7.2 kn in the canals, 3.6 kn in the lock approaches where sea-going ships keep 2.5 kn; none on the river. The 3.6 kn is the mean of the inland craft's AIS speeds under way near a lock; their median, 3.1 kn, is the speed of the last metres before stopping), and within 1,500 m of a lock at most the dock speed. Not before a berth: the mooring time (§15.3), fitted on the AIS from 1 km off the berth to lying still, holds that approach, and slowing as well counted it twice (sea-going ships under way in the docks 3.9 at once against 2.8 in the AIS, §19).
- In restricted visibility (assumed values): at most 8 kn below 1,000 m and 5 kn below 500 m.

## 12. Anchorages

An arriving ship that the VTS cannot clear goes to the nearest anchorage it is allowed to use and that has room; there it waits with a pilot request until a later planning round clears it. A container ship bound for a terminal whose quay is taken, or whose tide is wrong, does not anchor at once: a ship with a berth time is told before it is there and loses the time at sea. It waits off the pilot station (in the area, not at anchor) for up to 18 h and only then anchors like any other ship (sent to anchor at once, one container ship in four anchored where the AIS has one in eight, §19).

**Which anchorages.** The regulations' rules give the allowed set, filtered to those with room:

| Ship | Allowed anchorages |
| --- | --- |
| Dangerous cargo that must show signals | Wielingen Noord |
| Tide-dependent, T ≥ 14 m | Wielingen Zuid |
| All others | Rede Vlissingen (both parts), Westhinder, Oostdyck, Everingen A–E, Put van Terneuzen A–B, Springergeul, Zuid Everingen, Marlemon, Schaar van Ouden Doel |

Among the allowed ones with room, the ship takes the sea anchorages first, which lie outside the pilotage area, then the nearest one, if its route (at the run's lowest water, else the deep channel) passes the tide check. To any but a sea anchorage it takes a sea pilot, who leaves at the anchorage. If none can be reached, or no pilot is free, it waits where it is and the VTS sends it at its next round.

A ship that enters the area at an anchorage lies there for a draw from the fitted anchor stay (§2.1) before it asks the VTS. That stay is fitted on the sea anchorages only (Westhinder, Oostdyck, Schouwenbank), where these ships lie, and scaled so that arrivals × mean stay gives the number of bulk carriers, tankers and container ships at anchor there (Little's law, as for the inland stays). The arrivals are the entries from those anchorages; the anchor stops also hold departing ships and ships anchoring again, and with them the stays came out too short. The scaling may lengthen a stay by a quarter at most (the tail is an extrapolation): tankers 69 h against 61 h fitted, bulk carriers 46 h, container ships 37 h. About 1.2 of the 5.6 bulk carriers at anchor in the AIS lie at the river anchorages (Everingen, Rede Vlissingen), stopping on the way in, which the model does not do, so the model has fewer at anchor (3.9 against 5.6, §19). Until the fifth round their time was added to the stay at sea by a factor of 1.30 on a bulk carrier's drawn stay, calibrated on that number; it is taken out, because it put the time in the wrong place and four bulk carriers too many in the area (81.2 against 77.4; 77.4 without it). One container ship in nine (the AIS share of their entries) comes in at anchor: it enters its anchor stay earlier than it would and lies at Westhinder (or the anchorage drawn) before it asks for clearance, so that it still berths at its berth time; slowed at sea instead, as all of them were, the model had 0.4 container ships at anchor against 2.1. The ships at anchor are the hours of their anchor stops over the length of the record: 4.1 bulk carriers and 8.6 tankers at Westhinder.

**Inland craft anchor on the way.** The AIS has 130 anchor stops of dry-cargo craft and 33 of inland tankers in 375 h, nearly all at Everingen (mean stay 2.7 h and 10.4 h): about one craft of each class at anchor at once. An inland craft whose route passes within 4 km of one of its class's anchorages (drawn by the AIS shares of the anchor stops) stops there with probability 0.19 (dry cargo) or 0.23 (tankers), once a visit (0.15 and 0.18 gave 0.85 and 0.78 at anchor): it sails to the anchorage, lies there for a draw from its class's fitted anchor stay and then sails on to the destination it had. The probabilities are calibrated on the craft at anchor at once (§19); before, no inland craft anchored.

 Counted by the fixes heard lying at anchor they were 1.5 and 3.1, because an anchored ship that far out is heard in two snapshots of five, and the stays were scaled to 14 and 21 h where the stops give 40 and 58 h (validation, §19).

**Room.** Anchorage areas are official polygons, official circles, or the hull of their boundary buoys where only those are published. A ship at anchor swings round its anchor on a circle of radius

```math
R = \mathrm{LOA} + 5\,\max(d, 5\,\mathrm{m})
```

(about five times the water depth of chain). A ship fits in an area anchorage when:

- there is a cell deep enough (depth + tide ≥ T + 1 m) whose distance to every anchored ship j is at least R + R\_j (the circles do not overlap);
- and the swing circles together cover at most 55 % of the area: π R² + Σ π R\_j² ≤ 0.55 A. The first ship always fits.

An anchor berth (a single official position) holds one ship whose R is within the berth's radius. Within an area, a ship anchors at the free cell farthest from the ships already there, and it is drawn at that cell (earlier runs drew every ship of an anchorage at the anchorage's one node).

**Queue and limits.** Departure order follows the VTS priority (§9): distress, then tide-dependent ships, then first come first served by pilot request time. A stay over 24 hours raises an event (the regulations' maximum stay in the Western Scheldt); the ship is not removed.

## 13. Pilots, pilot boats, boatmen and tugs

These are pools of light agents with a state (free, on a job, returning). A ship that needs one waits until enough are free; nothing is pre-booked except at clearance.

### 13.1 Pilots

- **Zones.** A pilot works in one zone: sea (pilot station to Vlissingen), river (Vlissingen to Antwerp) or dock (behind the locks; canals count as docks). Pilots change at Vlissingen (sea to river) and at a lock (river to dock), each change taking 10 minutes; a ship arriving at a change with no pilot free for the next zone waits there.
- **Pilot stretches.** A voyage's pilot stretches are read from the zones of the water cells along its route (lock, anchorage and approach nodes have no zone of their own: an anchorage at sea is not "river"). A lock always ends a stretch. Between locks, a run of another zone shorter than 3 km is sailed with the pilot already on board: it joins the stretch before it, or, at the start of the voyage, the one after it. So a departure from Vlissingen to sea takes a sea pilot at once (rather than a river pilot for the first 500 m), and a ship leaving the Vlissingen roads keeps its river pilot through the kilometre of sea cells it crosses. The first stretch gives the pilot taken at clearance, the others the bookings (§9), and the stretch the ship's bow is in decides when a ship changes pilot under way.
- **The AIS-sized pool.** No count of pilots was available, so each zone's pool is sized from AIS: the most ships that needed a pilot at once in that zone, N\_max, times a peak factor of 1.25, times the extra time each pilot is away on the return trip (AIS sees only pilots on board):

```math
P_z = \Big\lceil 1.25\; N_{\max,z} \Big(1 + \frac{t_{\mathrm{return},z}}{t_{\mathrm{leg},z}}\Big) \Big\rceil
```

| Zone | N\_max (AIS) | Time on board (assumed) | Return time (assumed) | Pool P\_z | Roster B\_z | On-call cap (standard) |
| --- | --- | --- | --- | --- | --- | --- |
| Sea | 31 | 150 min | 120 min | 70 | 34 | 36 |
| River | 27 | 180 min | 90 min | 51 | 36 | 15 |
| Dock | 13 | 60 min | 30 min | 25 | 16 | 9 |

Published figures give no pool per zone: about 340 Flemish pilots in four corps (Flows, October 2025), on call 6 days in 11, about 900 hours on the bridge a year (Beroepsvereniging van Loodsen); the Dutch pilots on the Scheldt and the Brabo dock pilots are not counted in them (docs/PINNED.md).

- **Pilots on duty: a scenario, and a result.** With no real numbers on duty, how many pilots there are is a choice of the run (`--pilots`, `services.PILOT_PRESETS`), and how many a run needed is one of its results:

| Preset | On duty | Use |
| --- | --- | --- |
| `fixed` | the whole pool P\_z, all the time | the model as calibrated before the presets (the same run, seed by seed) |
| `standard` (default) | a roster B\_z, and on-call pilots called in up to P\_z − B\_z at once | comparisons: the same most pilots as `fixed`, the ones above the roster called in, an hour away |
| `elastic` | the roster, and on-call pilots without a cap | how many pilots a strategy or a scenario needs |
| `scarce` | the roster alone | a shortage of pilots |

The roster B\_z is the 99th percentile of the pilots busy at once (on board or returning) in the model at present traffic, plus one (the 60-day runs 201 and the S3 and S4 baselines, seeds 2–5, after the warm-up, the pilots held by the ships stuck at Zuid Everingen taken out): at ×1.0 a pilot is called in about 1 % of the time, at ×1.5 most of the time (river: a median of 33 busy, a 95th percentile of 46). The evaluations at ×1.5 keep this roster and cap (`standard`), not scaled with the traffic, so they test the strategies on a shortage of pilots as well as a fuller port (decided 2026-11-30).

- **Calling pilots in.** An on-call pilot is ready an hour after the call (`PILOT_CALL_DELAY_MIN`, assumed). Every planning round the pilot dispatcher (`PilotPool.dispatch`, the engine's rule, the same for every strategy) counts the pilots the ships coming will want within the hour and a round: ships waiting under way for a pilot; ships the VTS checked this round that could go but for their pilots (the destination is checked for them too, although it comes after the pilots in the checks of §9); ships a strategy holds to a set time (`Control.plan_start`); departures due to be ready at their berth or port. Arrivals are not anticipated: whether one can go depends on its berth, which the VTS knows only when it checks the ship (a design for anticipating them is pinned in docs/PINNED.md). Each want is met by the pilot on duty or on its way that is free soonest, if it is free by the want's time, or, for a want sooner than a call could be met, by when a pilot called now would come; for the wants left over, pilots are called now. A booking for a later stretch (§9) at least an hour ahead may go to an on-call pilot not yet on duty, who is then called an hour before it. Jobs go to the rostered pilots first, so on-call pilots fall idle; one that is free, has been idle for an hour and on duty for at least 4 h (`PILOT_MIN_CALLOUT_MIN`, a call-out paid for that long at least, assumed) goes off duty. A strategy may call pilots ahead itself only with the `pilot_calls` lever declared (`Control.call_pilots`).
- **What is measured** (summary.json `pilots`, after the warm-up): per zone the pilots busy (mean, median, 95th and 99th percentile, most) and on duty, the calls, the on-call pilot-hours (on duty, a call-out counted as 4 h at least; and on board), and the share of the time the on-call cap was reached; the pilot boats busy (95th percentile, share of the time all eight were out); the ship-hours spent waiting for a pilot, under way and for clearance; and an alert for a pilot on board one ship for more than 24 h (the sign of the Zuid Everingen fault below).
- **Bookings and speed orders.** A booking is timed from the ship's planning speed; when the VTS orders a speed (§9), the ship's bookings move to when it will get there at that speed (they used to stay, so a ship slowed down left its booked pilots waiting).

- **Use.** At clearance the ship takes the pilots its first zone needs (two on the river for the largest ships, §7) and books those of its later zones (§9); at each change it drops them, takes its booked pilots, and the dropped ones become free after their zone's return time.
- **Waiting for a pilot.** If no pilot is free when a ship reaches a change anyway (the booking's estimate was too early), it does not wait in the fairway: it goes to an anchorage within 5 km on the river or at sea (the Vlissingen roads, the Schaar van Ouden Doel), or off the mesh where it is in the docks, and sails on when a pilot is free. The anchorage must take the ship, by the rules of anchoring (regs §11.3: its length, draught and cargo), and the ship must be able to sail from it at high water; else it waits where it is. If no route leads on from where it waited, it starts again from where it left the fairway. Until 27 November 2026 the nearest anchorage was taken whatever its depth: ships of 10–12 m out of the Terneuzen lock were put on Zuid Everingen, found no route out again and lay in the state `pilot_change` until the end of the run with their river pilot on board, burning fuel at 20 % MCR (§17.1). In the 60-day runs 201–204 that was 1–7 ships a run at normal traffic and 7–31 at 1.5 times the traffic, on average up to 9.6 of the 51 river pilots.

### 13.2 Pilot boats and boatmen

- **Pilot boats:** the 8 pilot tenders of the fleet list. Each boarding or landing at sea or at Vlissingen takes one boat for 30 minutes; boarding takes 20 minutes.
- **Boatmen:** 42 crews (the Brabo boats). Every mooring and unmooring of a sea-going ship of 80 m or more behind the locks holds one crew for the whole manoeuvre.

### 13.3 Tugs

- **Fleet:** the 42 Antwerp harbour tugs of the fleet list, spread over the Antwerp tug bases found in AIS in proportion to the vessels seen at each (largest remainders get the rounding), plus the tugs AIS saw at the other bases (Vlissingen, Terneuzen, …).
- **Number needed:** §7, plus one for sea-going ships of 200 m or more at 6 Bft or more (assumed).
- **Assignment.** The tugs are ordered when an arriving ship is 15 km from its berth, or when a departing ship is ready: the n nearest free tugs are taken. Each sails to the ship at 8 kn along the straight line times a detour factor of 1.3; the manoeuvre starts when the last one arrives, and afterwards each sails back to its base the same way:

```math
t_{\mathrm{ready}} = t + \max_{k \le n} \frac{1.3\, \lVert x_k - x_{\mathrm{ship}} \rVert}{8\,\mathrm{kn}}
```

## 14. Locks

Each lock is a resource of one or more chambers, each running its own cycle of countdown timers and packing ships in two dimensions.

| Lock | Chambers (length × width, sill) |
| --- | --- |
| Berendrecht | 500 × 68 m, 13.6 m TAW (preferred for B ≥ 43 m) |
| Zandvliet | 500 × 57 m, 13.6 m |
| Kieldrecht | 500 × 68 m, 17.8 m |
| Kallo | 310 × 50 m, 12.58 m |
| Boudewijn | 360 × 45 m, 10.33 m |
| Van Cauwelaert | 270 × 35 m, 9.83 m |
| Royers | 180 × 22 m, 6.42 m |
| Kattendijk | 25 m wide, 6.4 m (nominal) |
| Terneuzen | 427 × 55 m and 290 × 40 m, 13.75 m; 260 × 24 m, 6.0 m (nominal) |
| Kreekrak, Hansweert | Two chambers each: 320 × 24 m at Kreekrak, 280 × 24 m at Hansweert; 6.0 m (nominal) |
| Vlissingen (Walcheren canal) | 24 m and 10 m wide (nominal) |

**Waiting places and the call to the chamber.** A ship bound into a lock joins its queue when it is 1,200 m from the gate: it waits at the lock's waiting places in the outer harbour, off the approach channel and more than a kilometre from the lock, so ships coming out of the lock find the approach free. In the AIS half or more of the waiting for the sea locks is done that far out (inland craft lie still 16 min within 1 km of Zandvliet and Berendrecht before they pass and 32 min at 1 to 4 km); at 800 m the wait lay inside the kilometre by which a passage is timed at the 500 m locks and outside it at the others. The ship stays at its waiting place until it is called: when its chamber lies open at its side, or will by the time the ship can be at the gate (5 min to spare). It then sails in, sea-going ships at 2.5 kn and inland craft (and sea-going ships no longer than a barge) at 3.6 kn, the AIS speeds in the lock approaches, and may go into the chamber once it is at the gate. A sea-going ship takes longer still to come in at the sea locks of Antwerp (tugs, lines, the change of pilot): it passes them 20 to 35 min slower than an inland craft in the AIS, where the chamber's entry and exit times alone give 10. This is added to its sail-in, calibrated per lock on the median passage time of the sea-going ships (§19): Zandvliet and Berendrecht 30 min, Kieldrecht 26, Boudewijn and Van Cauwelaert 20, Kallo 14. (Called as soon as its chamber had closed at the other side, a ship lay 20 min at the gate where the AIS has it pass straight in: inland craft took 64 min through Terneuzen for the AIS's 52.) A chamber with a ship called to its side does not leave empty; with ships in it, it waits for an inland craft up to 12 min from when the first went in, and for a sea-going ship until it is in: the lockage is planned around it. (With the 12 min for the sea-going ships too, a fifth to a third of them missed the chamber they were called to at the Antwerp sea locks and lay an hour at the gate, §19.) The barges go in after the sea-going ship: a craft that would share a chamber with a sea-going ship called to it and still sailing in is called so that it is at the gate when that ship is (called at once, the craft went in first and lay in the chamber while the ship came in; this took Terneuzen's sea-going 90th percentile from 1.68 h to 1.52 h, but left Zandvliet–Berendrecht's inland craft at 1.32 h against 1.17 h, §19), and the room of a called ship of higher priority is kept for it, so that the craft at the gate do not fill the chamber it is coming for. A sea-going ship waiting for a chamber away from its side moves to another chamber of the lock that lies open at its side, takes it at the water there is and has room for it in its next lockage, as the lock planner would move it (at Terneuzen, three chambers, it waited for its own while another stood open, §19). A pilot change at a lock is made in the chamber during the lockage and takes no time of its own. A ship leaving a lock is put back on the mesh at the gate only when there is room; until then it waits in the chamber.

**Choosing a chamber.** A ship queues at a chamber that is big enough (LOA ≤ length, B ≤ width) and deep enough (T + UKC ≤ sill depth + level, the level being the lower of the two sides: with the higher one a ship of 7 to 10 m was sent to Terneuzen's 6 m chamber at high water on one side and lay at its gate until the tide came, up to 7 h, with two deep chambers at work beside it). First it takes a chamber that lies open at its side, is not letting ships out the other way, and has room for it with those inside and waiting there: it can go in at once. (Without this rule a barge joined a group waiting for a chamber across the canal while another stood open at its side; inland craft took 1.4 h to pass Terneuzen and 1.05 h Hansweert where the AIS has 0.92 and 0.67 h, §19. Terneuzen now carries about 1.5 ships a lockage.) Otherwise, like a lock master, it fills one chamber before starting another: it joins the chamber whose group on its side (waiting, or inside and still loading) it still packs into, the biggest group first. Only when there is no such group does it take the chamber with the fewest ships waiting on its side, preferring one already at its level, then the narrowest. (Taking the fewest-waiting chamber every time spread the traffic over Terneuzen's three chambers, giving 1.2 ships per lockage where Rijkswaterstaat's registrations give about 1.8 of the modelled classes, §2.) Each ship receives a turn number; a chamber's queue on each side is sorted by (VTS priority class, turn).

**Packing.** Ships in a chamber are placed by greedy first fit in two dimensions: ships sorted by (LOA descending, beam descending, turn), each placed at the first free corner, sorted by distance along then across the chamber, where its rectangle (LOA × B) fits inside the chamber and keeps 10 m lengthwise and 2 m sideways from every ship already placed. Every placement adds two new corners (behind it and beside it). The biggest ship thus goes at the front, and a later, smaller ship may fill a gap.

**Cycle (level-changing lock).** With the chamber open at side S:

1. the ships inside, which came from the other side, leave one by one (8 min each; 1.5 min for ships up to 135 m), the ships up to 135 m first: an inland craft does not wait behind the sea-going ships it shared the chamber with;
2. the ships waiting at S enter one by one, as long as the packing still fits them (12 min each; 2 min for ships up to 135 m), in queue order but among the ships of one priority the sea-going ones first: an inland craft then goes in beside a sea-going ship that is in the chamber, in half a minute (the ship's own entry holds the chamber that long anyway);
3. the gates close (5 min);
4. levelling takes a time that grows with the level difference between the two sides:

```math
t_{\mathrm{level}} = 5\,\mathrm{min} + 3\,\mathrm{min/m} \times |h_a - h_b|
```

5. the gates open (5 min) at the other side, and the cycle repeats from there.

The gates wait so that a lockage carries more than one ship: up to 3 minutes from when the first ship went in, while there is room for another, and up to 3 minutes before sailing empty for a ship on the far side. These waits and the times of small ships to enter and leave are calibrated on the time an inland craft takes to pass Hansweert, Kreekrak and Terneuzen in the AIS (§19); they were 10 min, 4 min and 3 min, then 5 min for the waits. Not for a tide-dependent ship or one that has the chamber to itself.

**Holds.** A lock does not work without a break: now and then a lockage is held, for a ship announced and not there yet, a shift change, a bridge over the lock head, a fault. No source gives how often or how long. With a probability per lock, a loaded or called chamber waits before its gates close for a time drawn from an exponential distribution with a mean of 35 min: Kallo 0.25, Kieldrecht 0.16, Terneuzen 0.08, Kreekrak 0.06, Boudewijn and Van Cauwelaert 0.05, none at Zandvliet, Berendrecht and Hansweert (calibrated on the 90th percentile of the inland craft's passage times, §19: without holds the medians were right and the 90th percentiles a quarter to two fifths short). Not for a lockage with a sea-going ship in it or called for one (VTS priority 3: under pilotage and with tugs ordered; with the holds on every lockage the sea-going ships' passage times spread a fifth wider than in the AIS), a tide-dependent ship, or one that has the chamber to itself. (Before the ships waited away from the lock, the queues of Zandvliet–Berendrecht, Boudewijn–Van Cauwelaert and Terneuzen alone gave the AIS spread there and those locks had no holds.) Zandvliet and Berendrecht had 0.10 and Hansweert 0.20 until the fifth round (§19): the 90th percentiles of Zandvliet–Berendrecht are over the AIS with the holds and without, on the fitted days and on the days held out; Hansweert's 90th percentile is 1.50 h on the fitted days and 0.83 h on the three days held out, so the hold was fitted to something those days do not show. The holds have a random stream of their own (§1).

The levels are the tide on the tidal side and the basin's fixed level on the other.

Where Rijkswaterstaat gives a lock's operating time (closing, levelling and opening: "bedieningstijd schutproces", Capaciteit Zeeuwse sluizen, 2001), that time replaces steps 3 to 5, with half of it levelling and a quarter for each gate movement: Kreekrak 11 min, Hansweert 15 min, Terneuzen east chamber 20.5 min, Terneuzen west lock 26.5 min. Hansweert's was set to 6 min until the fifth round (calibrated on the 36 min an inland craft takes to pass it in the AIS, median of 1,121 passages; the model takes 44 min with 15). It is back at the published 15 min: in the AIS a craft is 26 min within 400 m of the lock, which fits a lockage of 15 min with entry and exit and not one of 6; the 6 min made up for time the model loses outside the chamber and gave the lock two thirds more capacity than it has, which would have hidden a queue there in a run with more traffic. The excess that is left (§19) lies within 400 m of the lock: 40 min there against the AIS's 26, while from 400 m to 3 km the model is right (31 against 32 min). In the AIS a Hansweert lockage is 5 min shorter than Kreekrak's (26 against 31 min within 400 m), which fits the published 15 min with entry and exit and no wait for a second craft; the model waits 3 min for one also when none is in sight (nearly every lockage at Hansweert carries one craft). Without that wait at every lock (a test with `--set locks.BUNDLE_HOLD_MIN=0`, four seeds, not kept) Hansweert's inland median falls from 0.73 to 0.67 h (AIS 0.60), but Kreekrak's from 0.67 to 0.59 h (AIS 0.75) and Terneuzen's from 0.78 to 0.75 h (AIS 0.87): the wait is kept, and Hansweert's excess is something of its own. The Antwerp locks take theirs from data/equipment/locks.csv: Zandvliet 40 min, Berendrecht 35, Kieldrecht 30, Kallo 30, Boudewijn 40, Van Cauwelaert 45, Royers 15, Kattendijk 45. Its source calls the figure operation time and passage time. As the time of one whole passage (the ship sails in, the gates close, the level is made, they open, it sails out) the operating time would be the figure less a ship's entry and exit; as the operating time alone it would be the figure itself. The AIS decides between the two as far as it can (§19): a sea-going ship takes 1.75 h from 1 km before Zandvliet or Berendrecht to 1 km beyond, 1.4 h at Kieldrecht and 1.3 h at Boudewijn and Van Cauwelaert, where the first reading gave 1.35, 1.0 and 1.3 h and the second would give a third of an hour more at each. The operating time is set half-way: the figure less half the entry and exit of the ships the lock takes (12 + 8 min sea-going; 2 + 1.5 min at Royers and Kattendijk, which take inland craft): 30, 25, 20, 20, 13 and 43 min at Zandvliet, Berendrecht, Kieldrecht, Kallo, Royers and Kattendijk. At Boudewijn and Van Cauwelaert the AIS reads the figure as the passage time (half-way, inland craft took 2.1 h to pass where the AIS has 1.1 h, sea-going ships 1.9 h against 1.3 h, and Van Cauwelaert was at work all day): the figure less the whole entry and exit, 20 and 25 min. Van Cauwelaert, which carries four in five inland craft of its complex, is set to 20 min (calibrated, §19): with 25 min an inland craft took 77 min to pass the complex where the AIS has 60 min; with 15 min it took 55 min, and the sea-going ships 67 min against the AIS's 81 min. The new Terneuzen lock keeps the formula above. Entry and exit times are first estimates.

**Tidal gate.** A lock of the tidal-gate type lets ships pass straight through (10 min each) while the two levels differ by less than 0.10 m, and works as above otherwise.

**Exclusive use.** A container ship of 350 m or more gets an empty chamber, reserved for it from a given time (§16): no other ship enters that chamber after the reservation starts.

## 15. Terminals, berths and handling

Container terminals are quay lines on which ships are placed by length; other berths hold one ship each; a container ship's time at berth is its call size over its crane rate, and every other ship's is a random dwell.

### 15.1 Quay allocation (container terminals)

A terminal's quay is a polyline built from the quay-side edges of its berth polygons; positions along it are quay metres s.

- **One quay:** berth slots drawn with a gap of under 60 m between them count as one stretch of quay (PSA Europa's and PSA Noordzee's slots leave 50 m on quays that are straight and unbroken, and a 340 m ship found no place across the gap).
- **Free stretches:** the quay minus the stretches occupied by moored ships, each occupying \[s₀ − g, s₀ + LOA + g\] with a mooring gap g = 22.5 m (Antwerp's 20–25 m).
- **Planned for the arrival:** the quay is booked when the ship is cleared, for the time it gets there. For a ship at sea (at the pilot station or a sea anchorage) that is its planned voyage later (§6.1), less 1 h: the metres of a ship planned to have left by then count as free, so the next ship sails in while the one before it is still working. A ship's planned leaving is the end of its stay plus 1 h for unmooring; both hours are assumed. A ship that arrives while the one before it is still there (it waits for its tide or a pilot) waits off the quay until it has left. For a ship already on the river or in the docks the quay must be free now. Before, the quay had to be free at clearance and was held empty for the 6 h of the voyage in: a call took 36 h of quay for 30 h of stay, and DP World and PSA Noordzee, half used on paper, filled up (replications 0002: every ship there more than 12 h late).
- **Suitable stretches:** the parts of the quay whose berths allow the ship's draught and, for a sea-going ship, are sea-going berths.
- **Position:** the shortest free and suitable stretch at least LOA long (best fit), the ship lying at its start, so long and deep stretches stay free for the long ships that need them. No fit means the quay is full and the ship waits.
- **Quay clear on arrival:** a ship moors once no ship that has arrived lies within the gap of its stretch, to 1 mm (the booking's own tolerance is 10⁻⁶ m). Without the millimetre, a ship booked at the start of a free stretch, a full gap after the ship before it, came back a rounding error inside that gap (490.14285714285717 + 22.5 − 22.5 = 490.1428571428571: about 1.5 % of positions), and the later of the two to arrive waited alongside for the other's whole stay, with its river pilots and tugs: C4873, 62 h at DP World Antwerp Gateway (a run at 1.5 times the traffic, traced 2026-11-29).
- **Fair queue:** ships waiting for quay at a terminal queue in order of arrival. Once the first in that queue has waited 24 h, later ships get no quay at that terminal before it, so a long or deep ship that needs a large stretch is not passed over indefinitely by smaller ones. The first ship holds the others back only while quay is what it waits for: one that has room by now and waits for its tide, a pilot or the VTS leaves the queue (such a ship kept DP World's quay empty for four days with seven ships at anchor behind it).

| Terminal | STS cranes | Moves per crane-hour | Cranes per ship at most | Other rules |
| --- | --- | --- | --- | --- |
| MPET (Deurganckdok) | 41 | 37 | 9 | Ships > 210 m moor bow to the river |
| DP World Antwerp Gateway (Deurganckdok) | 13 | 40 | — | Ships > 210 m moor bow to the river |
| PSA Noordzee | 14 | 37 | — | Ships > 300 m at berths S901–S905 berth and leave only on the rising tide or up to 1 h after high water |
| PSA Europa | 10 | 33.5 | — | — |

**Tidal windows.** Berthing and leaving wait for the windows above. In the Deurganckdok a ship not moored bow to the river leaves only on the rising tide.

### 15.2 Other berths

A berth in a dock zone holds one ship that fits it (§10.1). When none is free the ship waits for one. An inland tanker lies at a tank-barge stretch of the zone (below); any other inland craft, or a tanker when no stretch has room, that finds no berth free lies beside a berth that is taken, one craft beside each berth of the zone that it could take (assumed: two abreast). When those places are taken too it waits where it is for room, and the wait is counted (§17). Until the fifth round it lay alongside without limit, so that no number of inland craft could fill a zone; at today's traffic the limit is not reached (no wait in five runs). A ship whose next call has no berth free waits for one at the berth it lies at, for up to 24 h (it was 6 h, after which the call was not made and the shortage of berths did not show); after 24 h it leaves all the same, so that two ships waiting for each other's berth do not wait for ever (one ship in five runs). Tanker berths take only tankers, and tankers only tanker berths, unless nothing in the zone would fit even when empty. In that case a sea-going ship takes a berth of the other kind, and an inland craft lies alongside at the zone without taking a berth: an inland tanker at a container terminal is a bunker barge alongside a ship.

Whether a berth is a tanker berth comes from three sources, in this order:
1. the harbour master's berth type (Tankinstelling, gas and tank installation, tank cleaning) or quay type (Tanker): 745 of 1,021 berths;
2. otherwise, the company plot behind the berth (havenmeester map layer 20, nearest plot within 150 m): wet bulk, refining and chemicals count as tanker berths, while services and unknown activities say nothing. On the berths that also have a harbour master's type this agrees 90 % of the time (chemicals 60 %);
3. otherwise, the AIS calls (§2.1: at least 2 tanker calls making at least 50 % of the calls), which agree 78 % of the time.

**Tank-barge stretches.** The harbour master marks 141 stretches of quay (42 km) where inland tank barges may lie, by the blue cones they may carry (nautical port map, "Tankvaart"). A barge with dangerous goods (AIS hazard category) does not use a no-cone stretch, and one without does not use a stretch reserved for one-cone barges. The barges on a stretch lie end to end, 10 m apart. The tanker takes the reachable stretch of its zone with the most room left.

### 15.3 Mooring and unmooring

A manoeuvre starts when the ship's tugs have arrived and, behind the locks, a boatmen crew is free. Its duration is fitted to AIS (the time from the last fix 1 km or more from the berth to lying still, and the reverse when leaving), as a line in LOA with lognormal noise:

```math
t = (a + b\,\mathrm{LOA})\, e^{\varepsilon}, \qquad \varepsilon \sim N(0, \sigma^2)
```

| Manoeuvre | a (min) | b (min/m) | σ | Ships observed |
| --- | --- | --- | --- | --- |
| Arrival, docks | 19.2 | 0.012 | 0.41 | 489 |
| Arrival, tidal quays | 17.8 | 0.009 | 0.40 | 48 |
| Departure, docks | 14.3 | 0.017 | 0.45 | 476 |
| Departure, tidal quays | 15.0 | 0 | 0.65 | 58 |

### 15.4 Container handling

- **Time at the berth:** the call's scheduled stay S (scheduled departure minus arrival; median 25 h, 20 h under 3,000 TEU to 40 h above 14,000 TEU) times a ratio R drawn for the call, at most 96 h (longer is lay-up or repair, §18). A line's stay is a plan: R is the hours an AIS call matched to its line lay in port over the hours its line gives it, drawn from the ten matched calls of the call's berth zone whose scheduled stay is nearest its own (a short line overruns more than a long one): at Deurganckdok median 0.98 and mean 1.16, at the river terminals 0.87 and 0.96, in the docks 1.41 and 1.94 (`container_calls.SCHEDULE_STAY_RATIO`, with a random stream of its own, §1). Before, the stay was S less the mooring and an allowance of 150 min for leaving, calibrated on the median: it gave the AIS's median time at the berth (24.9 h) but 14 % too few container ships at berths, since the long stays were missing (§19). The cranes are a placeholder (docs/PINNED.md): they are shared out as below and shown, but do not set the stay. The moves recorded for a call are S · n · r, crane-hours rather than a count of boxes. Two earlier rules were dropped: a uniform draw of moves by size class gave stays of 10 to 30 h against the schedule's 20 to 40 h; the work of the scheduled stay with all the cranes a ship of its size gets asked for more cranes than a terminal has (DP World: 13 cranes, about three ships at once wanting 5 to 8 each), so ships stayed 41 h for 30 h scheduled, the quay filled and nine in ten ships there berthed more than 12 h late (run 0039).
- **Cranes:** the terminal gives by size 2, 3, 5, 6 or 8 cranes (same TEU classes), capped by the crane density (one crane per 45 m of ship), the terminal's cap per ship and the cranes free (n_full is the same without the last term):

```math
n = \min\big(n_{\mathrm{wanted}}(\mathrm{TEU}),\; \lfloor \mathrm{LOA}/45 \rfloor,\; n_{\max},\; n_{\mathrm{free}}\big), \qquad t_{\mathrm{handling}} = \frac{M}{n\, r}
```

with r the terminal's moves per crane-hour. A ship that finds no free crane stays its scheduled stay all the same and gets cranes as they come free (waiting for one before the stay began added 8 h to the 33 h scheduled at DP World).

- **Wind:** handling pauses while gusts exceed 20 m/s (assumed crane stop).
- When handling ends, the ship draws its exit and asks the VTS for departure clearance.
- **Cranes during a call:** a ship working with fewer cranes than it should have takes more as they come free, its remaining time shortened accordingly; a ship gives up its cranes when the work is done, not when it sails.

### 15.5 Background ships

River cruise ships (class passenger, draught under 4.5 m) count as inland craft and need no pilot. Their time at berth is a lognormal draw for their class and berth zone (§2.1); ships calling at a port outside Antwerp (Vlissingen, Terneuzen, Breskens) lie there for that time without a berth model, at the nearest water they can reach if they are too deep for the mesh's way in. Inland craft also call in the canal zones, and after a call may sail on to their next call (§2.1). So may a bulk carrier or a tanker: after its stay it leaves its berth for a berth in the next zone the way a departing ship leaves (clearance, pilot, tugs, unmooring), holding its old berth until it has unmoored and its new one from the clearance on; if no berth is free there for 6 h it leaves the port instead. A sea-going ship that calls on the Ghent-Terneuzen canal lies at the canal's end of the model for its stay and comes back out through the lock. Sea-going ships then take their departure draught: the arrival draught times a resampled change from visits that came in about as deep (a ship that comes in deep has cargo to unload), at most the limit for leaving (regs §8: 15.2 m for container ships, 14.5 m for bulk carriers and tankers), the berth's allowed draught, and what they can sail away with. Then they ask for clearance (if they need a pilot) or leave.

## 16. Rules for the largest container ships (ULCV)

A ULCV (container ship with LOA ≥ 350 m or B ≥ 51 m) carries every general rule plus the rules below.

| Rule | Mechanism |
| --- | --- |
| Two river pilots | §7, §13.1 |
| Tugs | 3 arriving, 2 leaving (§7) |
| Weather | At most 5 Bft for a voyage through a lock; at a tidal terminal at most 6 Bft arriving and 7 Bft leaving, holding for 3 h after its arrival (§5.1) |
| Encounters | No meeting with gas tankers, special transports or oversized ships in the Pas van Borssele and Nauw van Bath; 3 nm from ships of 300 m or more between buoy 35 and CP (§11.5) |
| Empty lock chamber | Reserved from the moment the ship reaches CP (below) |
| Lock traffic held | Ships leaving the big locks wait while it passes (below) |
| Fallback berth | When its terminal has no room (below) |

**Empty chamber from CP.** When the VTS clears a ULCV whose route passes a lock, the deepest chamber that fits it is reserved for it from its estimated time at CP (the coordination point at Zuid-Saeftinghe), or, if the route does not pass CP, from 60 minutes before it reaches the lock. With d the distance along the route and v its river planning speed:

```math
t_{\mathrm{reserve}} = t_{\mathrm{clear}} + \frac{d_{\mathrm{CP}}}{v} \quad\text{or}\quad t_{\mathrm{clear}} + \max\Big(\frac{d_{\mathrm{lock}}}{v} - 60\,\mathrm{min},\, 0\Big)
```

From then on no other ship enters that chamber.

**Lock traffic held.** For Zandvliet, Berendrecht, Terneuzen and Hansweert, the chainage of each lock's river side is known. While a ULCV under way on the river is within 5 km of it, ships that would leave that lock towards the river stay in the chamber; they leave as soon as no ULCV is within that distance.

**Fallback berth.** If a ULCV's own terminal has no suitable free stretch of quay, it takes the first of PSA Noordzee, PSA Europa, MPET and DP World Antwerp Gateway that does, and the change is logged.

## 17. Outputs and statistics

A run records every ship's timeline, every event, and the state of the port each step; the statistics are computed over ships that entered after the warm-up.

| Output | Contents |
| --- | --- |
| Ship table | Per ship: class, dimensions, TEU, source, destination, terminal, exit; entry and end time; scheduled and actual berth arrival and departure; ready time; minutes spent in each state (sailing, lock queue, in lock, to station, waiting for clearance, at anchor, boarding, pilot change, mooring, at berth, unmooring) |
| Event log | Every state change and every rule event with its time and details: clearances and the VTS's waiting reason, weather holds, reroutes, refused overtakes, encounter overrides, deadlock passes, lock reservations and ULCV holds, fallback berths, draught caps, removals with their reason |
| Time series | Each step: ships in the area by state, pilots busy per zone, tugs, pilot boats and boatmen busy, wind force and visibility |
| Positions | Every ship's position and state every step, for animation and for comparison with the AIS snapshots: a ship under way as its route, its bow's distance along it and its sideways offset from the centre line (m, + = starboard: passing or overtaking in one lane, §11.2); a ship lying still as its node: its own cell at an anchorage, the lock in a lock, its waiting place before a lock in a lock queue, else where it lies (a berth, a port, the pilot station). Ships that lie at the same node are fanned out by the viewer, each keeping its place in the fan while it lies there, since a resource holds them there, not a place in the water. The bow is recorded before the ship reaches the end of its route (a median 0.5 km before a berth), so the viewer sails it the rest of the way within that step, at its speed of the step before (along the route when the node is the route's end, else in a straight line), and the same way out when it leaves; a ship lying at the end of the route it came by is drawn along that route when zoomed in |
| Summary | Ships generated and finished, ships still in the area, removals, mean ships at anchor, per class the count and mean hours in the area, mean use of each resource; how often each release valve fired, in all and per 1,000 ships; container ships against their berth time (mean and median delay, shares more than 1 h early, more than 2 h and 12 h late, mean time slowed at sea); the VTS strategy, its levers, the choices it made other than the default and the orders refused (docs/VTS_API.md §9) |

**Shortages the model works around.** The summary counts what the model does to keep going where a real port would show a shortage (block `silent`): a further call dropped after 24 h without a berth, a further call left out because no berth or route fits, a destination drawn again, an inland craft waiting for room at a zone, an anchorage full or out of reach. With them come the removals by reason (`removed_why`) and the places where a ship stuck behind another was let past (`squeeze_where`, by 5 km of the river). At today's traffic they are few (§19); in a run with more traffic they are the first place to look, since a shortage that is worked around does not show in the waiting times.

**Time in port** of a ship is decomposed by state, so time at anchor, on the river, in locks, at berth and in handling add up to its total. A container ship's delay against the schedule is its actual minus scheduled berth time.

**Memory.** The ships' positions every step are written to a binary file during the run (engine.PositionLog, 21 bytes a row; 14 MB for the 31.7-day run, where the list in memory took about 200 MB), and the validation builds the fixes once for both windows, with a fix every step for a ship lying still only from a day before the first window (its numbers are the same as with every fix of the run). One replication of the standard run peaks at 2.3 GB (2.8 GB before): 1.2 GB at the end of the run, 1.1 GB more while it is validated. The positions file of a run that is stopped is left in the system's temporary folder.

**Replications.** One run is one draw. `src/sim/replicate.py` runs a configuration with several seeds and gives every result as a mean with its 95 % confidence interval (Student's t over the replications). Because arrivals and weather have their own random streams (§1), two configurations run on the same seeds are compared seed by seed, which is much tighter than comparing two means.

**Choosing the warm-up.** The same script applies Welch's procedure: the ships in the area per step, averaged over the replications and smoothed with a moving average of one day, plotted against time. The warm-up is where that curve stops rising; the script suggests the first time after which it stays inside the band it keeps over the last half of the run, and warns when that is later than the warm-up used.

**Verification.** `tests/` holds the checks that must pass whatever the traffic. The parts are tested against hand calculations (lock packing, the duration of one lockage, an inland craft going in beside a sea-going ship and leaving before it, a lockage held only when it draws a hold, quay allocation, crane counts, the pilot pool, the random streams and that a stream added at the end leaves the others as they were). The whole model is run with its invariants checked after every step: every ship that entered is in the area or done; one ship per berth; ships moored at a terminal do not overlap and their cranes add up to no more than the terminal has; ships in a lock chamber lie inside it and apart; pilots are on board ships in the area only; no negative times; a ship's times in its states add up to its time in the area; a seed reproduces a run exactly.

**Warm-up.** The run starts empty; ships entering in the first 2 days (by default) are excluded from the statistics, so they cover a port that has filled up.

### 17.1 Fuel and exhaust emissions

Every step, every ship in the area burns fuel for what it is doing, and its exhaust follows from the fuel and the energy (`src/sim/emissions.py`). It is bookkeeping only: it reads the ships' states, the distance each made good in the step, its draught and the water and current where it is, and draws no random numbers, so a run is the same run with it or without it (§1), and two strategies run on the same seeds are compared ship by ship. The sources are in `ecology/`: the Fourth IMO GHG Study 2020 (IMO), the EMEP/EEA guidebook 2023, chapter 1.A.3.d (EMEP), MAN's Basic principles of ship propulsion (MAN), the Dutch EMS protocol for inland shipping (EMS, 2018) and Bolt's estimate of the energy use of inland ships (Bolt, 2003).

**Engines of a sea-going ship.** The model knows no ship's engines. A ship gets the mean main engine power (MCR) and design speed v\_ref of its type and size in the 2018 fleet (IMO Table 35): container ships by TEU; bulk carriers, general cargo ships and tankers by deadweight, which is estimated from the hull (MAN Table 1.01: block coefficient C\_B and lightweight over deadweight; L\_pp = 0.97 LOA, assumed):

```math
\mathrm{DWT} = \frac{1.025\, C_B\, L_{pp}\, B\, T}{1 + \mathrm{lwt}/\mathrm{dwt}}, \qquad (C_B,\ \mathrm{lwt/dwt}) = (0.80, 0.20)\ \text{bulk and general cargo},\ (0.76, 0.30)\ \text{tankers},\ (0.70, 0.40)\ \text{gas carriers}
```

Below 10,000 t a ship of the class bulk/general cargo takes the general-cargo bins, above it the bulk carriers'; tankers below 60,000 t the chemical tankers', above it the oil tankers'; a tanker carrying gas (hazard category A) the gas carriers' by a cargo volume of 1.5 m³ a tonne (all three assumed). Main engines of 5,000 kW and more are two-stroke (slow-speed, SSD), smaller ones four-stroke (MSD), after MAN Table 1.01.

**Main engine under way.** The power follows the Admiralty formula of IMO (eq. 8), with the speed through the water v\_STW, at most the MCR:

```math
P_{ME} = \min\Big(k\,\frac{P_{ref}\,(v_{STW}/v_{ref})^3\,(T/T_{ref})^{0.66}}{\eta_w\,\eta_f},\ \mathrm{MCR}\Big), \qquad \eta_w = 0.909,\ \eta_f = 0.917,\ k = 1.19
```

- v\_STW is the distance the ship made good in the step over the step, less the physical current along its heading (§4.4: the current itself, not the part of it that ships' speed over ground shows; a ship held still against a current needs power too).
- P\_ref is the MCR, 0.75 MCR for container ships of 14,500 TEU or more (IMO p. 65: their listed speed is a service speed). T\_ref is the draught of a container ship's TEU (§2.1) and the deepest draught of the visit for the other ships.
- η\_w is the weather modifier of coastal waters (within 5 nm of the shore, as all of the area is) and η\_f the hull-fouling one (IMO p. 64).
- k is calibrated on the EU MRV reports of 2024 (below, Validation): with the fleet means alone the ships burnt 12 % less at sea than they reported.

**Main engine lying still.** Off at a berth and at anchor (IMO Table 16). While a timer runs under way (boarding, pilot change, mooring and unmooring) 20 % MCR; at a lock, waiting for a pilot, and waiting at the quay before mooring or unmooring starts (its quay still taken, the tide, tugs or boatmen) 1 % MCR (EMEP Table 3-20: manoeuvring at 20 %; hotelling at 20 % for 5 % of the time). Until 27 November 2026 the wait before (un)mooring counted at 20 % MCR, so a ship lying off a quay still taken burnt as if it were mooring for hours.

**Auxiliary engines and boilers.** By type, size and IMO phase (IMO Table 17): at berth, anchored, manoeuvring or at sea. Under way a ship is manoeuvring below 5 kn or in the docks, else at sea (IMO Table 16). Ships of less than 150 kW have none, of 150 to 500 kW an auxiliary of 5 % of the main engine (IMO p. 68).

**Fuel.** The North Sea is an emission control area at 0.10 % sulphur, so every sea-going ship burns MDO/MGO (IMO Table 18). The specific fuel consumption (IMO Table 19, engines built from 2001) is 165 g/kWh for a slow-speed main engine, 175 for a medium-speed one, 185 for auxiliaries and 320 for boilers, the main engine's raised at low load (IMO eq. 10):

```math
\mathrm{SFC}_{ME}(\ell) = \mathrm{SFC}_{base}\,(0.455\,\ell^2 - 0.710\,\ell + 1.280), \qquad \ell = P_{ME}/\mathrm{MCR}
```

```math
m_{fuel} = \big(P_{ME}\,\mathrm{SFC}_{ME} + P_{AE}\,\mathrm{SFC}_{AE} + P_{B}\,\mathrm{SFC}_{B}\big)\,\Delta t
```

**Exhaust of a sea-going ship.** CO₂ = 3.206 × fuel (IMO Table 21), SOₓ = 2 × 0.97753 × 0.001 × fuel (IMO eq. 15). NOₓ and PM₁₀ are the energy of each engine times the EMEP Tier 3 factors for MDO (Table 3-15), "cruise" for a ship at sea and "manoeuvring/hotelling" otherwise; the NOₓ factors are for Tier 0 engines and are lowered by the Tier II reduction for the whole fleet (Table 3-6: 36 % for slow-speed, 23 % for medium-speed engines; an assumed fleet average). Boilers count for fuel, CO₂ and SOₓ only.

**Inland craft.** Their power comes from the resistance of Bolt (2003), which is made for inland hulls in shallow and narrow water:

```math
R = 53\,\big(\log_{10}(u_{rel} L) + 4\big)^{-2} (LB + 2LT)\,u_{rel}^2 + C_p\,\tfrac12 \rho V^2 BT + C_z\,\rho g z BT, \qquad P_b = 2\,u_{rel}\,R
```

with C\_p = 0.15, C\_z = 0.2, and P\_b in kW for R in kN. On wide water the flow along the hull is faster in shallow water, V\_eff = V / (1 − e^{4(1 − h/T)}), with h the depth under the craft now (depth below LAT plus the tide or the basin level; h/T at least 1.15); in a canal the return flow u and the drop of the water z of Schijf are added, with the canal's section taken as twice the cell's clearance (§3.4) times its depth; u\_rel = max(V + u, V\_eff). The power is at most the craft's installed power, fitted to the mean craft of classes M1–M8 in Bolt's survey (Table 1): P\_inst = 0.43 (LBT)^0.96 kW. The method reproduces Bolt's own powers for M1–M6 within 1 % (tests/test_emissions.py). Auxiliaries add 13 % to the main engine's fuel (EMS annex A) and are not counted apart, so a craft lying still burns nothing. The emissions are the EMS fleet factors of 2017 in g/kWh (Tables 17 and 18) by tonnage category (L1 below 75 m, L2 to 100 m, L3 above), interpolated in the engine load between those at 25 % and at 100 %; the fuel is the CO₂ over 3.173 (EMS Table 15). River cruise and day-trip ships (passenger ships of inland draught) sail the same way and run a hotel load at all times, taken from IMO Table 17 for the nearest sea-going kind (assumed): 450 kW (580 kW manoeuvring) for those of 80 m and more, as small cruise ships, and 190 kW for the rest, as passenger ferries.

**Books.** Each step's fuel is put down to one of four activities, the ones the management of the port changes:

| Activity | States |
| --- | --- |
| Sailing | Under way above 5 kn through the water, outside the docks |
| Manoeuvring | Under way at 5 kn or less or in the docks; boarding, pilot change, mooring, unmooring (while their timer runs) |
| Waiting | At anchor, waiting for clearance away from a berth, at or in a lock, waiting for a pilot, waiting at the quay before (un)mooring starts |
| Berth | At the berth, in a port, waiting for clearance at the berth |

**Outputs.** The ship table gives every ship's fuel, CO₂, NOₓ, SOₓ and PM₁₀ (kg) and its fuel by activity; the time series the area's totals of every step; the summary (block `emissions`) the tonnes emitted in the area after the warm-up, in all, a day, by activity and by class, as an inventory counts them (by when they were emitted, whichever ship), the tonnes per call of the ships that came and left after the warm-up, and those of the whole run. The viewer shows the totals up to the playhead on the map and each ship's in its card; in the statistics, the fuel by activity over time, the emissions added up, and the table by class. A strategy is compared on the tonnes after the warm-up of runs on the same seeds (§17, replications).

**Orders of magnitude.** A 14,000 TEU container ship at 12 kn through the water needs 11.8 MW (19 % MCR) at 192 g/kWh, about 2.6 t of fuel an hour with its auxiliaries; at berth 1.3 MW of auxiliaries and 0.6 MW of boiler, 0.44 t an hour. A 110 m inland craft at 9 kn needs 0.85 MW in deep water and 1.0 MW (its installed power) in water 4 m deep. In the runs `0042`–`0044` (21 October, 14 days, seeds 1–3) the area burns 1,480 t of fuel and emits 4,750 t of CO₂ and 60 t of NOₓ a day after the warm-up. Two fixes of 27 November 2026 lower that by about 1 % each at normal traffic (more at 1.5 times the traffic), and the validation below was made before them: the wait before (un)mooring counted at standby (screening runs from 21 October, seeds 2–5: manoeuvring 97 → 80 t a day of about 1,500) and no ship stuck off Terneuzen at 20 % MCR (§9, waiting for a pilot; about 16 t a day in the 60-day runs 201–202).

**Validation.** Two sources, each checking a different part (`src/data/fit_mrv_calibration.py`; the comparison with the AIS tracks was run as a script, docs/PINNED.md):

1. *The engines at sea: EU MRV.* The sea-going ships of the AIS record are matched by IMO number to their MRV reports (ecology/: 2024 and 2025; full reports, at least 500 h at sea): 574 ships in 2024 and 851 in 2025, three quarters of the container ships and bulk carriers seen and half of the tankers. For each, the method's fuel an hour at the ship's mean speed at sea (distance over hours at sea) is set against the fuel an hour at sea it reported (its fuel less what it burnt in EU ports, over its hours at sea). With IMO's fleet means alone the median was 0.88 in 2024 and 0.91 in 2025. k is set on 2024 alone (median 1.00) and checked on 2025, held out:

| MRV 2025, held out | Ships | Model / MRV, median | Middle half |
| --- | --- | --- | --- |
| Container ships | 160 | 1.01 | |
| Bulk carriers and general cargo ships | 466 | 1.03 | |
| Tankers | 225 | 1.04 | |
| All | 851 | 1.03 (fuel-weighted 1.00) | ±0.29 in logs, ship by ship |

A ship's own error repeats from one year to the next (correlation 0.75): it is its engine against the fleet mean, while a ship's reported fuel an hour at sea changes by ±16 % from year to year. One k for all types, because the types' own values of 2024 (0.95, 0.86, 0.87) did not hold on 2025. MRV also shows what the model leaves out: 5 % of these ships run (partly) on LNG, 6–9 % of their fuel, for which the model's CO₂ is 14 % too high; and their CH₄ and N₂O add 2 % to the CO₂ as CO₂-equivalent (9 % on the LNG ships). It cannot check the berth (no hours at berth), the inland craft (not reported), NOₓ, SOₓ or PM.

2. *The simulation's activity: the same method on the AIS tracks.* The fuel is computed the same way from the AIS fixes of the days the runs share with the record (26 October to 4 November, 7.85 observed days): each fix with its speed through the water (speed over ground less the model's current there), its depth and tide, its draught; a moving fix stands for the time to the next one when that is within 15 minutes, else for one snapshot (as validate.py counts ships under way), a fix lying still for the time to the next (at most 6 h), and what lies between a moving fix and a still one is lying still. Against the mean of three runs (`0042`–`0044`, seeds 1–3, the same days, started on 21 October with 2 days of warm-up) and, since 30 November 2026, one run with the port settled (`val_x1.0_std_seed401`, the validation run of §19: seed 401, 11 days of warm-up, the code of that date). The model's side is its fuel summed from 26 October 01:00 to 4 November 00:00, which gives the three runs' figures back exactly (`results/analysis/fuel_vs_ais_tracks.py`); the AIS side was not computed again, as nothing in it depends on the model's code:

| | AIS, t a day | Model, `0042`–`0044`, t a day (± sd of the seeds) | Model / AIS | Model, port settled, t a day (one seed) | Model / AIS |
| --- | --- | --- | --- | --- | --- |
| Fuel | 1,623 | 1,588 ± 77 | 0.98 | 1,701 | 1.05 |
| CO₂ | 5,199 | 5,086 ± 247 | 0.98 | 5,448 | 1.05 |
| NOₓ | 57.5 | 65.7 ± 2.7 | 1.14 | 66.2 | 1.15 |
| SOₓ | 2.86 | 2.82 ± 0.15 | 0.99 | 3.06 | 1.07 |
| PM₁₀ | 1.23 | 1.35 ± 0.05 | 1.10 | 1.36 | 1.11 |
| Sailing | 708 | 817 ± 27 | 1.15 | 829 | 1.17 |
| Manoeuvring | 75 | 112 ± 6 | 1.49 | 92 | 1.23 |
| Waiting | 107 | 93 ± 18 | 0.87 | 92 | 0.86 |
| At berth | 733 | 567 ± 37 | 0.77 | 688 | 0.94 |
| Container ships | 488 | 671 ± 29 | 1.37 | 636 | 1.30 |
| Bulk / general cargo | 246 | 222 ± 10 | 0.90 | 260 | 1.06 |
| Tankers | 679 | 536 ± 69 | 0.79 | 653 | 0.96 |
| Inland cargo | 86 | 81 ± 2 | 0.94 | 76 | 0.88 |
| Inland tankers | 72 | 62 ± 1 | 0.86 | 60 | 0.83 |
| Passenger ships | 52 | 16 ± 3 | 0.30 | 16 | 0.31 |

**The port settled (30 November 2026).** The first three runs were still filling the port on the days measured: their ships at a berth rose by a quarter to a third from the first of those days to the last, where in the settled run they stay level (307 on the first day, 313 on the last), and the fuel at berth rose with them. Settled, the berth comes to 0.94 of the AIS, the tankers to 0.96 and the bulk carriers to 1.06, and the area's fuel to 1.05, one seed where the three above spread by about 5 %. Manoeuvring fell from 112 to 92 t a day, as the fix of 27 November led to expect (a ship waiting for its quay, the tide, tugs or boatmen before it (un)moors is at standby, no longer at 20 % MCR).

The area's fuel and CO₂ agree; the split does not, and the totals agree partly because the parts err both ways:

- *Container ships* +37 % (+30 % with the port settled) with as many in the area (0.99): they sail faster than real ones while they move, on the river a median of 14.6 kn over the ground against 12.3 kn, at sea 14.1 against 12.6 kn, which the cube of the speed makes some 65 % more power on the river. Their sailing times agree (§19) because the sailing factors (§7) were set on them, and the model's ships lose time standing behind others and on a longer path, which the faster sailing makes up. The fix belongs in the movement (a speed nearer the AIS's, with less time lost), not here.
- *At berth* −23 %, *tankers* −21 % and *bulk carriers* −10 % in the first runs: there were fewer of them in the area than the AIS shows (0.86 of the AIS's tankers and bulk carriers in this measure), the port still filling (above), and the tankers' boilers at berth made the difference large. With the port settled: −6 %, −4 % and +6 %.
- *Inland craft* within 6–14 % (12 and 17 % with the port settled), as many fewer as there are fewer craft (fuel per craft within 5 %, first runs). *Passenger ships*: the AIS has 27 in the area and the model 7: ferries and harbour boats the model leaves out (§2.1), not their fuel.
- *NOₓ* +14 % (+15 % settled): sailing and manoeuvring, where the factors are highest, are high.

For comparing strategies the totals and their differences on the same seeds are sound; a strategy that changes how container ships sail, or moves time between berth and sailing, carries the errors of that part.

## 18. Assumptions, approximations and limitations

The largest gaps are the simple VTS, the short AIS record, and a set of durations and thresholds the sources do not give.

**Decision making**

- The baseline VTS is first come first served with five checks. It books pilots for a whole voyage but makes no reservations of river stretches or lock slots (except a ULCV's chamber), plans no horizon and optimises nothing; the pilot bookings rest on assumed typical times on board, so a ship sometimes still waits for its pilot (off the fairway). Other strategies plug into the strategy API (docs/VTS_API.md): the four port strategies S1–S4 (docs/strategies/port_management_strategies.md; S2 rebuilt on 27 November 2026 after its slot plan held ships whose resources were free, §5.0 there); a selfish baseline (to measure the price of anarchy) is not built yet. A strategy sees a ship only when it reaches the edge of the area: announced arrivals are not modelled.
- A container ship is timed to berth at its berth time (§6.1), but the terminal keeps no window for it: quay goes to whoever asks first, so a ship can find its quay taken by one that is late or early. In the fitted arrival mode calls at one terminal overlap more than a planned schedule lets them (docs/PINNED.md).
- The weather forecast is perfect: the 3-hour ULCV wind trend reads the simulated weather itself.

**Data**

- The AIS record covers 17 days (375 observed hours of entries), so background traffic has no weekly pattern and rare classes and routes rest on few ships. Only live data can be collected, so the record grows by waiting. Draught is what a ship reported, not its design draught.
- Container ships the schedule does not list are added at the AIS rate with the size and stay of a random schedule line (§6.1); the one in ten that berth outside the four terminals are not.
- A ship that can never reach its destination has the draw put right where it can be (draught, berth zone, further call: §10.2) and is removed only otherwise (one in five runs). Everything the model does to keep going where a real port would show a shortage is counted in each run's summary (§17): calls left out, destinations drawn again, waits for a berth, anchorages full.
- The limit of two inland craft abreast at a berth (§15.2) is assumed, and is not reached at today's traffic: it matters for runs with more.
- Pilot pool sizes are derived from AIS with assumed times on board and return times; no official count was found.

**Water and space**

- Depths in the canals and Dutch ports are nominal where the chart has no data; about 35 lock-approach cells and about 77 berth-access cells are set by rule rather than measured.
- Basin levels behind the locks are approximate managed levels.
- The current is one value across the river (the same in the channel and over the shallows), zero at sea and in the docks, and has no wind-driven part. Where the mesh's cross-sections are off, the current is locally wrong (about 1.6 kn at Liefkenshoek, up to 4.3 kn ebb at Hoboken, against an atlas fairway speed of about 2.5 kn), although each atlas section matches on average.
- The Zeeschelde fairway is taken as 150 m either side of the axis (no buoy data upstream of the border).
- No squat, wind drift or bank effects; under-keel clearance is a fixed share of the draught.

**Processes**

- Lock durations are published for Kreekrak, Hansweert and two Terneuzen chambers (§14). The Antwerp locks have a time each (data/equipment/locks.csv) that its source calls operation time and passage time; the operating time is set half-way between the two readings, on the AIS passage times (§14). For the Terneuzen new lock the gate and levelling times are assumed, and so are the entry and exit times and the hold for more ships at every lock: no public source gives them, and a ship in a chamber is heard by AIS about once, too seldom to time a lockage (docs/PINNED.md).
- Container handling uses a fixed rate per crane; the crane-buffer blocking model of the terminal documentation (buffer of 4 containers, yard clearance N(240 s, 30 s)) is not applied.
- Assumed thresholds without a published value: the extreme-weather ban at 9 Bft, no sea boarding at 8 Bft, crane stop at 20 m/s gusts, the extra tug at 6 Bft, and the speed caps in restricted visibility.
- Release valves (an encounter rule overridden after 1 h, a hold for depth overridden, a deadlock passed after 1 h) keep the model moving; how often each fires is a result of every run (§17).
- Service craft (dredgers, tugs on other work) and Zeebrugge traffic are not simulated.

**Fuel and emissions (§17.1)**

- No ship's own engine is known: each has the mean main engine and design speed of its type and size in the 2018 world fleet (IMO), and the deadweight that sets the size of a bulk carrier or a tanker is estimated from its dimensions. Fuel per ship is uncertain by tens of per cent; totals are firmer, and the differences between strategies on the same seeds firmer still.
- Assumed: Tier II NOₓ for the whole sea-going fleet; MDO for every sea-going ship (no scrubbers, no LNG, no shore power); the engine type from the power; the split of the classes bulk/general cargo and tanker into IMO's types; the gas carriers' cargo volume; the GT of a sea-going passenger ship; the hotel load of river cruise ships.
- Shallow water raises the power of inland craft only (Bolt); the Admiralty formula of the sea-going ships has no shallow-water term, so on the river their power is likely on the low side. No wind or waves beyond IMO's average weather modifier.
- Inland craft lying still burn nothing beyond the 13 % added to their sailing (EMS): in the model their waiting costs no fuel.
- Tugs, pilot boats and the time container ships are slowed at sea before they enter the area (§6.1) are not counted. LNG-fuelled ships (6–9 % of the sea-going fuel in MRV) are taken for MDO, and CH₄ and N₂O are not counted (2 % CO₂-equivalent). Validated at sea against EU MRV and in the area against the same method on the AIS tracks (§17.1); not against the Flemish and Dutch inventories (EMMOSS, Emissieregistratie), nor at berth or for inland craft against anything measured.
- Container ships sailing in the model burn 37 % more than on the AIS tracks: they sail faster while they move (§17.1). Berth fuel is 23 % low (fewer tankers and bulk carriers in the area).

## 19. Validation and calibration

**Method.** `src/sim/validate.py` measures the model and the AIS record the same way. Both are a list of fixes every 5 minutes (who, when, where, how fast): the model's positions are turned into fixes at the mesh node of the bow, with a ship being moored, unmoored or taking a pilot at sea or on the river counted as moving, as a real one is, and a ship lying at a berth or in a port given a fix there, lying still, as the AIS hears it (without it a barge that called within 2 km of a lock and then passed it was timed from its last fix before the call: Kieldrecht's inland 90th percentile came out at 2.8 h against 1.8 h). From those fixes it counts ships passing eight sections of the river and a line across the western approach (3.10° E), times passages between two sections, counts ships under way per zone and piloted ships under way, and finds lock passages as a ship changing basin (with the locks taken out the water falls apart into basins; the passage is timed from 1 km before the lock to 1 km beyond, the crossing of that kilometre interpolated between two fixes where no fix lies near it; a ship through a lock and back within the hour lies beside it and has not passed). What a list of fixes cannot give, because a ship lying still is heard in half the snapshots or fewer, comes from the stops of the AIS pipeline (hours of stops over the length of the record) and from the ships' states in the model: ships in the area, at a berth, at anchor. The model is run over the days of the record (26 October to 12 November: the container schedule is replayed, and its calls a day differ from week to week). Container ships laid up (a stop of more than 96 h) or at Zeebrugge, which the model leaves out by design (§18), are not counted in the record. Nor are "sea-going" craft under 50 m, in the record or in the model: workboats and tugs with an IMO number (a 35 m multicat passed the Terneuzen lock ten times in the record, a 33 m tug eight times in five days), service craft that the model leaves out by design (§18). A ship waiting for a lock is heard where it waits: in the model it has a fix there, lying still, and one under way while it sails in to the gate (a sea-going ship coming into a lock under tugs makes under 1 kn for most of it and is not under way as the AIS counts it); without them a passage was timed from the ship's last fix before it joined the queue, and only when that fix happened to lie in the right ring (a quarter of the inland passages of Terneuzen were timed, the slow ones). A sea-going ship away on a call beyond the area (up the Ghent canal, §10.1) is not in the area while it is away. An inland craft not heard for 6 h has left the area (its berth stops are cut there, §2.1, and so is its time in the area). The record's uncertainty is its day-to-day spread over its 15 whole days (a bootstrap for medians); the model's is the spread of its replications. A number agrees when the difference is within twice the combined standard error or within a tolerance (15 % for most counts, 10 % for times, 25 % for inland counts).

Every number is labelled by what it can show: **I** input (the model draws it from that very number: a check of the generator), **C** calibrated (a parameter was set to fit it), **E** emergent (nothing was set to it). The model was fitted on the AIS record of 26 Oct to 12 Nov 2026, so on those days the emergent numbers are the validation proper. Since the fifth round (below) the days that followed, 13 Nov 00:00 to 15 Nov 18:15 (three whole days, 796 snapshots), are held out: nothing is fitted on them, the same run goes on through them, and every number is measured on them a second time (columns `h.*` beside the fitted days' `v.*`). Three days are few: the record's own uncertainty there is large and some of its numbers are not usable (the 90th percentile of the container ships' time to the berth is 412 h in it), so the held-out days serve to tell a calibrated value that holds from one fitted to the noise of the fitted days, not as a score of their own. Sailing times and lock passage times are calibrated numbers. Two numbers come from outside the AIS: Rijkswaterstaat's lock counts (2017, 2018) and the port's own count of sea-going calls (13,655 in 2020, 10,608 from January to September 2021: 37 to 39 a day).

```bash
py src/sim/validate.py observe
py src/sim/replicate.py --start "2026-10-15 01:00" --days 28 --warmup 11 --reps 5 --seed 401 --workers 5 --containers replay --label validation
py src/sim/validate.py compare results/replications/<id>_validation
# with the days held out (fifth round); two workers on a machine with 16 GB
py src/sim/replicate.py --start "2026-10-15 01:00" --days 31.72 --warmup 11 --measure-until 28 --holdout 28.9583 31.7188 --reps 5 --seed 401 --workers 2 --containers replay --label validation
# scored as in the table of scores below: the fitted days against the record with the lock times with their approaches
# (the default observed.json lacks those 22 numbers), then the days held out
py src/sim/validate.py compare results/replications/validation --observed results/validation/observed_insample_wide.json
py src/sim/validate.py compare results/replications/validation --prefix h. --observed results/validation/observed_holdout.json --name validation_holdout
# one constant changed for a run, without editing the code
py src/sim/replicate.py ... --set locks.BUNDLE_HOLD_MIN=0 --label no-blind-hold
```

**Calibration.** The first comparison (five 21-day runs) agreed on the inputs but on 30 of 65 emergent numbers. Each gap was traced to a cause before anything was changed; the causes, in the AIS processing as much as in the model: A second round (14 November 2026, the rows from "Sea-going ships under way in the docks" on) went through the gaps that were left; half of what it found was in the measurement, not in the model. A third round (the rows from "Container ships anchoring" on) added the mechanisms the second had found missing. A fourth (15 November 2026, the rows from "Sea-going lock passages at Terneuzen 21 a day" on) went on with the locks, the inland craft from the canals and the container ships' stays.

| Gap | Cause | Change |
| --- | --- | --- |
| Sea-going lock passages at Terneuzen a quarter of the AIS; bulk carriers a third short in the area | A sea-going ship out of the area and back (to Ghent up the canal, out to sea by one lane) stayed one visit in the AIS pipeline, so its way back was no arrival | A ship out and back is a new visit whatever its class (§2): bulk carriers entering 25 → 30 a day, tankers 16 → 18.5 |
| Ships at anchor a quarter, inland craft at berths two thirds of the AIS | Stays were scaled to the ships heard lying still, but a ship lying still is heard in half the snapshots or fewer | Scaled to the hours of the stops (§2.1, §12) |
| Bulk carriers and tankers at berths three quarters; too few lock passages | The fit kept one call a visit; these ships make two | Every call fitted and sailed (§2.1, §15.5) |
| Sea-going passages off Vlissingen 60 against 106 | Vlissingen lay at the town; nine calls in ten are at Vlissingen-Oost | Placed at its calls (§10.1) |
| River sailing a third too slow leaving, sea legs 10 % | The planning speeds are for planning | A sailing factor on them (§7), calibrated on the median sailing times |
| Inland craft took 1.3 to 1.6 h through Hansweert, Kreekrak, Terneuzen against 0.7 to 0.9 h | Entry, exit and gate holds | 2 / 1.5 min for small ships, 5 min holds (§14); calibrated |
| Inland craft at km 88 a third too many | All inland craft were scaled to the lock counts, also those that pass no canal lock | Only those from the canals (§6.2), k = 1.37 |
| No sea-going ship through Kallo, one in six through Boudewijn–Van Cauwelaert | Routes take the shortest way; lock planners do not | Complex drawn by AIS shares (§10.2) |
| Container ships at the terminals 10.7 against 12.4; container calls in the docks almost none | The schedule lacks a fifth of the calls, and lines without a code went to terminals | Unlisted calls added at the AIS rate; uncoded lines placed where their ships call (§6.1) |
| Container ships at anchor 0.4 against 2.1 | All early ships slowed at sea | One in nine comes in at anchor (§12) |
| Sea-going ships under way in the docks 3.9 against 2.8 | The last 1.5 km to a berth was sailed slowly and counted again in the mooring time | Slow approach only before locks (§11.6) |
| Sea-going ships calling on the Ghent canal never came back out through Terneuzen | They left the model at the canal | They lie there and come back (§10.1) |
| Inland craft took 2.1 h through Boudewijn–Van Cauwelaert against 1.1 h, sea-going ships 1.9 against 1.3 h | Van Cauwelaert, with four in five inland craft of the complex, locked all day (about 52 min a lockage, 28 a day); the lockage was 30 and 35 min half-way between the two readings of data/equipment/locks.csv | Its figure read as the passage time there: 20 and 25 min (§14); inland 1.4 h, sea-going 1.4 h |
| Sea-going passages of Boudewijn–Van Cauwelaert 7.4 against 10.8 a day, of Kallo 3.6 against 5.5 | A ship that does not fit the complex it drew takes the other one: all of them ships that drew the smaller locks | The second complex's share weighted up, × 1.32 and × 1.35 (§10.2): 8.8 and 4.6 |
| Inland craft through Kieldrecht 38 a day against 25 | 1 km added to its route did not keep them off it | 2 km (§10.2): 37 a day; the left bank's inland count is set by the canal scaling (below) |
| Sailing-time 90th percentiles 12 to 17 % short | Every ship of a class sailed at one speed | A speed factor per ship (§7): 3 to 10 % short |
| Bulk carriers at anchor 3.9 against 5.6 | Their stops at the river anchorages on the way are not modelled | Anchor stay × 1.25 (§12): 5.2 |
| Kieldrecht inland 90th percentile 2.8 h against 1.8 h | The model gave no fix to a ship lying at a berth, so a call near a lock counted as time to pass it | A fix where it lies, as the AIS has (validation): 1.65 h |
| Inland craft took 1.38 h through Terneuzen against 0.92 h, 1.05 h through Hansweert against 0.67 h; sea-going ships 1.31 h through Terneuzen against 1.0 h | A barge joined the group waiting for a chamber on the far side while another chamber stood open at its own side (median wait 29 min at Terneuzen); inland craft approached the locks at the sea-going ships' 2.5 kn | A chamber open at the ship's side with room comes first (§14); inland craft at their own AIS lock-approach speed, 3.1 kn (§11.6). Terneuzen 1.23 h inland, 1.12 h sea-going; Hansweert 0.84 h; Kreekrak 0.80 h (1.02 before) |
| Sea-going ships under way in the docks 4.1 against 2.8, inland craft 37 against 27, and more the longer the run | The measurement: a ship that unmoored and left the area within the step (an exit next to its berth, a call on the Ghent canal) kept its last fix, "manoeuvring", to the end of the run | Its fixes end when it leaves (validation): 3.0 and 26 on the same runs |
| Container ships entering 10.5 a day against 11.8, at berths 12.9 against 20.1 | The runs measured 1 to 14 November, the record 26 October to 12 November: the schedule has 7.9 calls a day in the first and 9.3 in the second. The record counted lines by their scheduled time, the model ships by their entry (a day later). Of the 20.1 at berths, 3.2 lay over four days (lay-up, repair) and 0.6 at Zeebrugge, which the model leaves out by design | The run starts on 15 October 01:00 with a warm-up of 11 days, so it measures the days of the record. The record counts the lines that enter in it (12.7 a day), and no container stops over 96 h or at Zeebrugge (16.2 at berths, 25.9 in the area) |
| Inland craft never at anchor (AIS: 1.07 and 0.87 at once) | The fitted anchor stops of inland craft (163 in the record, nearly all at Everingen) were not used | A craft passing one of its anchorages stops there with probability 0.15 / 0.18 (§12); calibrated |
| Too many inland craft at the dock locks (263 passages a day against 213), under way in the docks, and past km 72 to km 88 | "antwerp_other" is the calls away from a charted berth: 44 a day by inland craft, nine in ten at waiting places on the river (off Lillo and Deurganckdok, off the Zandvliet locks). Its berth was drawn by the berths' AIS calls, and nine in ten of its charted berths lie behind the locks: 89 % of these calls went through a dock lock and back | The side of the locks by the AIS share, and on the river the stretch by the AIS (§10.1): Boudewijn–Van Cauwelaert 97 a day against 91 (116 before), km 80 48 against 52 (63 before) |
| Terneuzen: inland craft 3.3 h at the 90th percentile against 1.8 h | The place "Terneuzen" lay 440 m from its lock, inside the kilometre by which a passage is timed: a call there counted as time to pass the lock | Placed at the median of its AIS calls, 1.1 km off (§10.1) |
| Lock passage times: only the passages with a fix in a ring of 800 m were timed, 7 % of the model's inland passages of Terneuzen (the slow ones; AIS 44 %) | A craft at 9 kn sails 1,400 m between two fixes | The crossing of the ring is interpolated between the fix outside and the fix inside when they are 15 min apart or less (validation): two and a half times as many passages timed in the record (Hansweert 1,121 for 464), its inland medians 5 to 10 % lower (Hansweert 0.60 h for 0.67 h), no longer in steps of 5 minutes |
| Lock passages counted in the record that are none | A craft lying beside a lock, its position falling on either side of it: through and back within the hour | Such pairs are not counted (validation): Kreekrak 174 inland passages a day for 186, Zandvliet–Berendrecht 37 sea-going for 40; the canal scaling follows, k = 1.30 for 1.37 (§6.2) |
| Inland craft took 0.82 h through Hansweert against 0.67 h (0.60 h timed the new way), 1.38 h through Boudewijn–Van Cauwelaert against 1.08 h (1.00 h) | Hansweert is faster than Kreekrak in the AIS, though its published operating time (2001) is longer; Van Cauwelaert carries four in five inland craft of its complex. The lock approach was sailed at the median of the AIS speeds there, which is the speed of the last metres | Operating time 9 min at Hansweert and 20 min at Van Cauwelaert, gate waits of 3 min (§14); the approach at the mean AIS speed, 3.6 kn (§11.6); inland craft leave a chamber before the sea-going ships in it (§14). Calibrated |
| The cached graph held each lock's durations as they were when it was built | A change of the durations in the code did not reach the runs | The engine takes them from the code at the start of a run |
| Container ships berthed 34 to 37 h behind the schedule against 29 h | The AIS delay already holds the wait for a quay; the model added its own (4 h in the paper berth plan, 2 h waiting) | The drawn delay shifted by −6 h (§2.1); calibrated |
| Inland craft took 1.27 h from km 48 to km 32 against 1.17 h (the way up right); sea-going ships 2.63 h from km 62 to km 8 against 2.50 h | One inland speed both ways; the factor on the leaving ships | Inland craft 8 % faster down the river (§7); sailing factor of the ships leaving on the river 1.35 and 1.37 for 1.29 and 1.31 (§7). Calibrated |
| Container ships anchoring: one in four against one in eight in the AIS, 2.6 at anchor against 2.1 | A ship whose quay was taken, or whose tide was wrong, when it asked for clearance was sent to anchor at once (one in six of those not entering at anchor, 7 h at the median) | It waits off the pilot station for up to 18 h, as a ship told beforehand loses the time at sea, and anchors only then (§12): one in eight, 2.1 at anchor |
| Container ships 27.9 h at the berth (median) against 24.9 h | The scheduled stay runs to the departure; the model lay still for all of it and left afterwards. (Not, as first thought, a wait the model added: its ships leave within minutes of the end of the work.) In the AIS the ships of the schedule lie still 3 to 5 h less than their lines say | The work ends 150 min, and the mooring, before the scheduled departure (§15.4); calibrated: 24.9 h |
| Lock times: medians right, 90th percentiles of the inland craft a quarter to two fifths short at Hansweert, Kreekrak, Kallo and Kieldrecht | The model's locks never stopped | A lockage is held now and then, with a probability per lock, for 35 min on average (§14); calibrated on those 90th percentiles. One probability for all locks put Zandvliet–Berendrecht, Boudewijn–Van Cauwelaert and Terneuzen 20 to 45 % over: their own queues give the spread. Hansweert's operating time 8 min for 9 (the holds add to the median) |
| Inland craft a fifth to a quarter too long through the sea locks | Each craft added its own entry to a lockage a sea-going ship had made long, and left behind the ships | It goes in beside a sea-going ship in half a minute, the sea-going ships first (§14), and leaves before them. Worth 3 to 5 min: not the main cause (below) |
| Sea-going ships whose first call is at Zeebrugge left the model there (two in three of the bulk carriers go on to Antwerp) | Zeebrugge was an exit | A place of call for sea-going ships (§10.1): about one more ship a day up the river |
| Inland craft in the area 201 and 193 against 226 and 218, with the right number at berths | The record: a craft not heard for 6 h has left, and its berth stops are cut there, but its time in the area was not (14 dry-cargo craft and 29 tankers at once were in the area and nowhere) | Its time in the area is cut there too (validation): record 220 and 197 |
| Sea-going lock passages at Terneuzen 21 a day against 25 | The record: workboats and tugs under 50 m with an IMO number counted as sea-going (a 35 m multicat passed Terneuzen ten times) | Craft under 50 m not counted as sea-going, in the record or the model (validation): record 23.5, model 22.1 |
| A lock passage timed from the ship's last fix before it joined the queue, and only when that fix lay in the ring (a quarter of Terneuzen's inland passages, the slow ones) | The model gave no fix to a ship waiting at a lock, nor one under way while it sails in | A fix where it waits, lying still, and one under way as it sails in to the gate (validation) |
| Inland craft at the lock waited inside the kilometre by which a passage is timed; inland craft 1.45 h through Zandvliet–Berendrecht against 1.17 h, 1.02 h through Terneuzen against 0.87 h | The queue was joined 800 m from the gate and the ship sailed up to the gate at once | Waiting places at 1,200 m, the ship called to its chamber and sailing in when called (§14): 1.22 h and 0.89 h |
| Inland craft through Kieldrecht 34 a day against 25, through Zandvliet–Berendrecht 86 against 71 | Every trip added by the canal scaling k made the whole chain of calls of a heard visit | A share 1 − 1/k of them makes one call (§6), and the dock locks cost an inland craft more of the route (§10.2): 28.0 and 76.4 |
| Container ships at berths 14.0 against 16.2 | A stay taken from the schedule cannot give the few ships that lie much longer than their line says | The ratio of the AIS stay to the scheduled one drawn per call, capped at 96 h (§15.4): 17.3 |
| Sea-going ships through Zandvliet–Berendrecht 1.94 h (90th percentile 2.96 h) against 1.75 h (2.25 h), Boudewijn–Van Cauwelaert 1.57 h (2.24) against 1.35 h (1.93) | Once called, the ships at the gate went in and the chamber closed after 12 min without the sea-going ship still sailing in: a fifth to a third of the ships missed the chamber they were called to and lay an hour at the gate | A chamber waits for a called sea-going ship (§14), the time it takes to come in calibrated per lock: 1.80 h (2.64) and 1.32 h (1.73) |
| Inland craft in the area 195 and 181 against 220 and 197, at berths 147 and 149 against 161 and 156 | The stays of the scaled craft were divided by k while the added trips made one call | Divided by 1 + (k − 1)/C, C = 2.0 the calls of a visit from the canals (§6): 212 and 197, at berths 164 and 164 |
| Container ships in the area 29.2 against 25.9 | A ship slowed at sea for its berth time even when its quay would not be free then, and came to anchor | It slows to when its quay will be free (§6.1): 28.6 |
| Terneuzen: sea-going ships 1.75 h at the 90th percentile against 1.33 h | With three chambers a ship waited for its own while another stood open at its side; the barges at the gate filled the chamber a called ship was still sailing in for | It moves to the open chamber; the barges go in after the ship and its room is kept (§14): 1.68 h, then 1.52 h |

**Result** (five 28-day replications from 15 October 01:00, warm-up 11 days, so that the 17 days measured are the days of the record; record ± a 95 % interval). "Model before" is the third calibration round, before the fourth (`0008_mechanisms`, measured before the record dropped craft under 50 m and before the fixes to the measurement at the locks, so its lock times and sea-going counts are not quite comparable).

**Arrivals**

| | Kind | Record | Model before | Model | Difference | |
| --- | --- | --- | --- | --- | --- | --- |
| bulk and general cargo ships entering, a day | I | 29.8 ± 2.7 | 29.2 | 29.2 ± 2.0 | -2 % | agrees |
| container ships entering, a day | I | 12.7 ± 1.7 | 12.5 | 12.5 ± 0.5 | -2 % | agrees |
| inland cargo craft entering, a day | I | 140 ± 6 | 139 | 139 ± 2 | -1 % | agrees |
| inland tankers entering, a day | I | 91.2 ± 5.3 | 91.3 | 91.3 ± 1.6 | +0 % | agrees |
| passenger ships entering, a day | I | 5.06 ± 1.12 | 4.88 | 4.88 ± 0.26 | -3 % | agrees |
| tankers entering, a day | I | 18.5 ± 2.1 | 18.6 | 18.6 ± 0.2 | +1 % | agrees |

**River traffic**

| | Kind | Record | Model before | Model | Difference | |
| --- | --- | --- | --- | --- | --- | --- |
| km 8, off Vlissingen: inland, passages a day | E | 12.7 ± 1.4 | 10.3 | 11.8 ± 0.6 | -7 % | agrees |
| km 8, off Vlissingen: sea-going, passages a day | E | 105 ± 7 | 106 | 107 ± 3 | +1 % | agrees |
| km 32, Terneuzen to Hansweert: inland, passages a day | E | 179 ± 21 | 161 | 157 ± 3 | -12 % | agrees |
| km 32, Terneuzen to Hansweert: sea-going, passages a day | E | 80.9 ± 3.1 | 77.6 | 76.7 ± 1.1 | -5 % | agrees |
| km 48, Hansweert to Bath: inland, passages a day | E | 92.0 ± 11.5 | 95.9 | 92.0 ± 1.1 | +0 % | agrees |
| km 48, Hansweert to Bath: sea-going, passages a day | E | 80.5 ± 3.4 | 77.7 | 76.8 ± 1.2 | -5 % | agrees |
| km 62, Bath to the Zandvliet locks: inland, passages a day | E | 91.4 ± 10.9 | 95.9 | 91.9 ± 1.1 | +1 % | agrees |
| km 62, Bath to the Zandvliet locks: sea-going, passages a day | E | 80.7 ± 2.9 | 77.8 | 76.8 ± 1.2 | -5 % | agrees |
| km 68, Zandvliet to Deurganckdok: inland, passages a day | E | 132 ± 13 | 127 | 118 ± 3 | -11 % | agrees |
| km 68, Zandvliet to Deurganckdok: sea-going, passages a day | E | 45.5 ± 3.5 | 43.3 | 43.4 ± 0.7 | -5 % | agrees |
| km 72, Deurganckdok to Boudewijn: inland, passages a day | E | 103 ± 9 | 98.8 | 92.8 ± 2.4 | -10 % | agrees |
| km 72, Deurganckdok to Boudewijn: sea-going, passages a day | E | 22.0 ± 3.9 | 18.0 | 20.2 ± 0.9 | -8 % | agrees |
| km 80, Kallo to Antwerp: inland, passages a day | E | 51.7 ± 9.1 | 47.8 | 48.8 ± 1.5 | -6 % | agrees |
| km 80, Kallo to Antwerp: sea-going, passages a day | E | 3.67 ± 1.31 | 3.56 | 3.84 ± 0.31 | +5 % | agrees |
| km 88, above Antwerp: inland, passages a day | E | 46.4 ± 9.1 | 43.2 | 44.0 ± 1.4 | -5 % | agrees |
| km 88, above Antwerp: sea-going, passages a day | E | 2.07 ± 1.28 | 1.84 | 2.24 ± 0.26 | +8 % | agrees |
| sea, 3.10°E (Wandelaar to Wielingen): sea-going, passages a day | E | 78.9 ± 4.8 | 75.2 | 74.8 ± 3.0 | -5 % | agrees |
| sea-going ships calling at Antwerp (the port's statistics, 2020 and 2021), a day | E | 38.1 ± 1.6 | 38.8 | 38.0 ± 1.1 | -0 % | agrees |

**Sailing times**

| | Kind | Record | Model before | Model | Difference | |
| --- | --- | --- | --- | --- | --- | --- |
| sea-going, km 8 to km 62, median, h | C | 2.67 ± 0.07 | 2.72 | 2.68 ± 0.03 | +1 % | agrees |
| sea-going, km 62 to km 8, median, h | C | 2.50 ± 0.08 | 2.53 | 2.52 ± 0.03 | +1 % | agrees |
| inland, km 32 to km 48, median, h | E | 1.17 ± 0.01 | 1.17 | 1.17 | +0 % | agrees |
| inland, km 48 to km 32, median, h | E | 1.17 ± 0.03 | 1.17 | 1.17 | +0 % | agrees |
| sea-going, sea to km 8, median, h | C | 1.83 ± 0.05 | 1.85 | 1.83 | -0 % | agrees |
| sea-going, km 8 to sea, median, h | C | 1.67 ± 0.03 | 1.67 | 1.67 | +0 % | agrees |

**Ships under way**

| | Kind | Record | Model before | Model | Difference | |
| --- | --- | --- | --- | --- | --- | --- |
| dock: inland, ships | E | 27.0 ± 2.2 | 24.1 | 26.6 ± 0.4 | -2 % | agrees |
| dock: sea-going, ships | E | 2.76 ± 0.17 | 3.12 | 3.21 ± 0.12 | +16 % | differs |
| river: inland, ships | E | 25.5 ± 2.9 | 24.7 | 24.5 ± 0.7 | -4 % | agrees |
| river: sea-going, ships | E | 13.0 ± 0.5 | 12.1 | 12.2 ± 0.7 | -6 % | agrees |
| sea: sea-going, ships | E | 10.0 ± 0.6 | 10.5 | 10.5 ± 0.3 | +5 % | agrees |

**Piloted ships under way**

| | Kind | Record | Model before | Model | Difference | |
| --- | --- | --- | --- | --- | --- | --- |
| dock, mean, ships | E | 3.20 ± 0.22 | 3.08 | 3.15 ± 0.12 | -1 % | agrees |
| dock, 95th percentile, ships | E | 6.93 ± 0.49 | 6.20 | 6.60 ± 0.48 | -5 % | agrees |
| river, mean, ships | E | 13.4 ± 0.6 | 12.0 | 12.1 ± 0.7 | -9 % | agrees |
| river, 95th percentile, ships | E | 19.9 ± 1.1 | 18.4 | 18.8 ± 0.7 | -5 % | agrees |
| sea, mean, ships | E | 11.2 ± 0.6 | 12.1 | 12.2 ± 0.4 | +9 % | agrees |
| sea, 95th percentile, ships | E | 16.7 ± 0.9 | 18.8 | 18.8 ± 1.1 | +13 % | agrees |

**Locks**

| | Kind | Record | Model before | Model | Difference | |
| --- | --- | --- | --- | --- | --- | --- |
| Boudewijn-Van Cauwelaert: inland passing, a day | E | 91.3 ± 6.3 | 98.1 | 102 ± 2 | +12 % | agrees |
| Boudewijn-Van Cauwelaert: sea-going passing, a day | E | 9.87 ± 1.67 | 9.18 | 8.84 ± 0.82 | -10 % | agrees |
| Hansweert: inland passing, a day | E | 98.7 ± 9.6 | 103 | 99.7 ± 2.5 | +1 % | agrees |
| Kallo: inland passing, a day | E | 23.3 ± 2.2 | 24.0 | 25.0 ± 2.0 | +7 % | agrees |
| Kallo: sea-going passing, a day | E | 5.47 ± 1.35 | 4.78 | 6.47 ± 0.78 | +18 % | agrees |
| Kieldrecht: inland passing, a day | E | 25.4 ± 4.2 | 34.1 | 28.0 ± 1.6 | +10 % | agrees |
| Kieldrecht: sea-going passing, a day | E | 10.0 ± 0.9 | 9.51 | 8.76 ± 0.99 | -12 % | agrees |
| Kreekrak: inland passing, a day | E | 174 ± 11 | 168 | 166 ± 3 | -4 % | agrees |
| Terneuzen: inland passing, a day | E | 130 ± 16 | 123 | 123 ± 3 | -5 % | agrees |
| Terneuzen: sea-going passing, a day | E | 23.5 ± 2.9 | 21.1 | 22.0 ± 1.6 | -6 % | agrees |
| Zandvliet-Berendrecht: inland passing, a day | E | 71.1 ± 10.0 | 86.3 | 76.4 ± 2.2 | +7 % | agrees |
| Zandvliet-Berendrecht: sea-going passing, a day | E | 37.1 ± 1.8 | 35.0 | 34.6 ± 1.4 | -7 % | agrees |
| Boudewijn-Van Cauwelaert: inland, time to pass, median, h | C | 1.00 ± 0.01 | 1.08 | 1.10 ± 0.03 | +10 % | agrees |
| Boudewijn-Van Cauwelaert: inland, time to pass, 90th percentile, h | C | 1.74 ± 0.10 | 1.58 | 1.86 ± 0.11 | +7 % | agrees |
| Boudewijn-Van Cauwelaert: sea-going, time to pass, median, h | C | 1.35 ± 0.10 | 1.22 | 1.32 ± 0.03 | -2 % | agrees |
| Boudewijn-Van Cauwelaert: sea-going, time to pass, 90th percentile, h | C | 1.93 ± 0.23 | 1.66 | 1.73 ± 0.10 | -11 % | agrees |
| Hansweert: inland, time to pass, median, h | C | 0.60 ± 0.01 | 0.63 | 0.67 ± 0.01 | +13 % | agrees |
| Hansweert: inland, time to pass, 90th percentile, h | C | 1.50 ± 0.11 | 1.33 | 1.51 ± 0.06 | +1 % | agrees |
| Kallo: inland, time to pass, median, h | C | 0.84 ± 0.07 | 1.00 | 1.00 | +19 % | agrees |
| Kallo: inland, time to pass, 90th percentile, h | C | 1.81 ± 0.37 | 1.49 | 1.98 ± 0.16 | +9 % | agrees |
| Kallo: sea-going, time to pass, median, h | C | 1.25 ± 0.10 | 1.22 | 1.25 ± 0.03 | +0 % | agrees |
| Kallo: sea-going, time to pass, 90th percentile, h | C | 2.02 ± 1.03 | 1.88 | 1.83 ± 0.24 | -9 % | agrees |
| Kieldrecht: inland, time to pass, median, h | C | 0.92 ± 0.05 | 1.07 | 1.00 | +9 % | agrees |
| Kieldrecht: inland, time to pass, 90th percentile, h | C | 1.86 ± 0.27 | 1.84 | 2.09 ± 0.14 | +12 % | agrees |
| Kieldrecht: sea-going, time to pass, median, h | C | 1.42 ± 0.06 | 1.37 | 1.49 ± 0.02 | +5 % | agrees |
| Kieldrecht: sea-going, time to pass, 90th percentile, h | C | 1.93 ± 0.14 | 2.11 | 2.02 ± 0.13 | +4 % | agrees |
| Kreekrak: inland, time to pass, median, h | C | 0.75 ± 0.01 | 0.80 | 0.77 ± 0.01 | +3 % | agrees |
| Kreekrak: inland, time to pass, 90th percentile, h | C | 1.44 ± 0.07 | 1.34 | 1.38 ± 0.03 | -4 % | agrees |
| Terneuzen: inland, time to pass, median, h | C | 0.87 ± 0.05 | 1.02 | 0.88 ± 0.03 | +1 % | agrees |
| Terneuzen: inland, time to pass, 90th percentile, h | C | 1.79 ± 0.08 | 2.12 | 1.84 ± 0.09 | +3 % | agrees |
| Terneuzen: sea-going, time to pass, median, h | C | 1.00 ± 0.02 | 1.08 | 0.97 ± 0.03 | -3 % | agrees |
| Terneuzen: sea-going, time to pass, 90th percentile, h | C | 1.33 ± 0.05 | 1.79 | 1.52 ± 0.06 | +14 % | agrees |
| Zandvliet-Berendrecht: inland, time to pass, median, h | C | 1.17 ± 0.04 | 1.45 | 1.32 ± 0.03 | +13 % | agrees |
| Zandvliet-Berendrecht: inland, time to pass, 90th percentile, h | C | 2.17 ± 0.12 | 2.32 | 2.69 ± 0.10 | +24 % | differs |
| Zandvliet-Berendrecht: sea-going, time to pass, median, h | C | 1.75 ± 0.03 | 1.64 | 1.80 ± 0.03 | +3 % | agrees |
| Zandvliet-Berendrecht: sea-going, time to pass, 90th percentile, h | C | 2.25 ± 0.09 | 2.28 | 2.64 ± 0.08 | +18 % | agrees |
| Hansweert: commercial passages, Rijkswaterstaat's count, a day | C | 113 ± nan | 103 | 100 ± 3 | -11 % | differs |
| Kreekrak: commercial passages, Rijkswaterstaat's count, a day | C | 189 ± nan | 172 | 170 ± 3 | -10 % | differs |
| Terneuzen: commercial passages, Rijkswaterstaat's count, a day | C | 126 ± nan | 146 | 147 ± 3 | +17 % | differs |

**Ships in the area**

| | Kind | Record | Model before | Model | Difference | |
| --- | --- | --- | --- | --- | --- | --- |
| bulk and general cargo ships at anchor, ships | C | 5.62 ± 0.72 | 5.24 | 5.81 ± 1.07 | +3 % | agrees |
| bulk and general cargo ships at a berth, ships | I | 55.7 ± 3.7 | 57.2 | 60.0 ± 3.5 | +8 % | agrees |
| bulk and general cargo ships in the area, ships | E | 77.4 ± 4.3 | 76.9 | 81.2 ± 4.6 | +5 % | agrees |
| container ships at anchor, ships | E | 2.06 ± 0.43 | 2.09 | 2.28 ± 0.39 | +11 % | agrees |
| container ships at a berth, ships | I | 16.2 ± 1.4 | 14.0 | 17.3 ± 0.9 | +6 % | agrees |
| container ships in the area, ships | E | 25.9 ± 1.7 | 24.6 | 28.5 ± 1.0 | +10 % | agrees |
| inland cargo craft at anchor, ships | E | 1.07 ± 0.25 | 0.99 | 1.23 ± 0.09 | +14 % | agrees |
| inland cargo craft at a berth, ships | C | 161 ± 7 | 160 | 164 ± 9 | +2 % | agrees |
| inland cargo craft in the area, ships | E | 220 ± 7 | 206 | 212 ± 10 | -4 % | agrees |
| inland tankers at anchor, ships | E | 0.87 ± 0.32 | 0.73 | 0.79 ± 0.14 | -9 % | agrees |
| inland tankers at a berth, ships | C | 156 ± 14 | 165 | 164 ± 4 | +5 % | agrees |
| inland tankers in the area, ships | E | 197 ± 14 | 196 | 197 ± 4 | -0 % | agrees |
| tankers at anchor, ships | C | 9.64 ± 0.74 | 10.4 | 10.0 ± 1.9 | +4 % | agrees |
| tankers at a berth, ships | I | 42.4 ± 1.9 | 42.5 | 41.2 ± 2.7 | -3 % | agrees |
| tankers in the area, ships | E | 67.4 ± 2.1 | 65.1 | 63.5 ± 4.3 | -6 % | agrees |

**Container ships**

| | Kind | Record | Model before | Model | Difference | |
| --- | --- | --- | --- | --- | --- | --- |
| share that anchors before berthing | E | 0.12 ± 0.05 | 0.12 | 0.14 ± 0.02 | +15 % | agrees |
| at the four terminals, ships | E | 12.4 ± 0.8 | 11.3 | 12.9 ± 0.6 | +4 % | agrees |
| berthing against the schedule, mean, h | I | 28.9 ± 8.6 | 29.0 | 30.6 ± 1.2 | +6 % | agrees |
| 3.10°E to the berth, median, h | E | 4.92 ± 0.12 | 5.08 | 5.03 ± 0.04 | +2 % | agrees |
| time at the berth, median, h | I | 24.9 ± 2.4 | 24.9 | 24.3 ± 1.2 | -3 % | agrees |

Over all 113 numbers, the 90th percentiles included: emergent 62 of 66 agree (59 after the third round, 59 after the second, 50 after the first), calibrated 31 of 35 (32, 27, 25), input 12 of 12 (12, 11, 11); 49 numbers lie within 5 % of the record (47 after the third round), 81 within 10 % (82), 107 within 20 % (101). Of the 92 numbers that are not 90th or 95th percentiles, 41 lie within 5 % and 66 within 10 %. Of the eight that differ, three are Rijkswaterstaat's counts, which the model cannot meet together with the AIS (below). Runs, all on the same seeds: `results/replications/early/0008_val0` (before any calibration), `early/0014_validation-final` (the first calibration; reproduced as `0001_baseline`), `0002_bvc-passage-time`, `0003_lock-chamber-choice`, `0004_calibration-2`, `0005_calibration-3` (the first round), `0006_calibration-4` and `0007_calibration-5` (the second round), `0008_mechanisms` (the third round) and `0009_lock-queue-fixes`, `0010_round2-lock-call-stays`, `0011_round3-barges-after-ship` (the fourth round: the tables above; 106 of 113 agree in `0010`, the difference between the two at the edge of the tolerances).

**Fifth round: calibration taken out, and demand no longer lost (16 and 17 November 2026).** The tables above are those of the fourth round (`0011`). The fifth round did not aim at a better score. It asked of each calibrated value whether it stands for something real, using the days held out (Method), and it looked for what the model did silently to ships it could not handle, because the model is to be run with more traffic and a value or a rule that hides a shortage would hide it there too. The number of fitted numbers rose from 113 to 135 (the lock passages are also timed with their approaches, 3 km either side).

| Found | Cause | Change |
| --- | --- | --- |
| Hansweert's operating time was 6 min where the published one is 15 | Set on the passage time. In the AIS a craft is 26 min within 400 m of the lock, which a lockage of 6 min cannot give; the 6 min made up for time lost outside the chamber and gave the lock two thirds more capacity than it has | The published 15 min (§14). The passage is now 24 % long at the median (0.74 against 0.60 h): shown, not hidden (below) |
| Holds at Zandvliet and Berendrecht (0.10) and Hansweert (0.20) | Zandvliet–Berendrecht's 90th percentiles are over the AIS with and without them. Hansweert's 90th percentile is 1.50 h on the fitted days and 0.83 h on the days held out | Taken out (§14) |
| Bulk carriers' anchor stay × 1.30 | Stood for stops at the river anchorages, but lengthened the stay at sea: 81.2 bulk carriers in the area against 77.4 | Taken out (§12): 77.4 in the area; 3.9 at anchor against 5.6, which now differs |
| 22 ships a run removed as infeasible | (a) The feasibility test took the beam to the next 5 m: 22 to 24 m counted as 25 m and did not pass the 24 m chambers of Kreekrak and Hansweert. (b) Container ships bound for a berth zone with a draught drawn from their TEU that no berth there allows. (c) A zone drawn that has no berth for the ship. (d) A sea-going ship entering from a canal deeper than the canal carries; a further call beyond a canal too shallow for the ship | (a) Tested again by the ship's own size; (b) and (d) the draught lowered to what the berth or the canal takes; (c) another zone drawn; a further call that cannot be reached is left out (§10). Removals 22.2 → 16.4 → 4.4 → 0.2 a run |
| 83 inland craft a run left by the sea past Vlissingen | The same beam error: their canal "could not be reached", and the exit fell back to the sea | Gone with (a): one a run |
| Share of the inland calls at Vlissingen made at the town: 3.6 %, where the AIS has 9.4 % | Calibrated on the passages off Vlissingen, which the 83 craft above had inflated | The AIS share (§10.1): 12.2 passages a day against 12.7 (8.9 with 3.6 %) |
| A ship whose next call had no berth free left the port after 6 h | With more traffic the calls that found no berth would not be made, and the shortage would not show | It waits up to 24 h (§15.2): one call dropped in five runs |
| Inland craft lay alongside at a full zone without limit | No number of inland craft could fill a zone | One craft beside each berth, else it waits (§15.2; assumed). Not reached at today's traffic |
| A ship stuck behind another for good was let past without a trace | — | Counted by place (§17): 276 in five runs, 120 of them at km 20–25 (a few knots of ships off Terneuzen), 74 in the docks |
| An arrival that found its anchorage full or out of reach | — | Counted (§17): 110 and 33 in five runs. An inland craft goes on without its anchor stop; a sea-going ship waits at the pilot station and is sent at a later round |

Scores, five seeds each (a number agrees as in Method; the mean difference is the mean of |model − record| / record, capped at 1):

| Run | State | Fitted days: agree | mean diff. | Held-out days: agree | mean diff. | Removed a run |
| --- | --- | --- | --- | --- | --- | --- |
| `0017_kept-removals` | Hold-out measured; bulk anchor factor and the holds at Zandvliet–Berendrecht out | 127 of 133 | 8.5 % | 97 of 122 | 19.0 % | — |
| `0018_hansweert-published` | Hansweert 15 min, no hold | 121 of 135 | 9.4 % | 96 of 122 | 20.1 % | 22.2 |
| `0021_loss-fixes` | Draught of container ships to a zone, zone drawn again, next call waits 24 h, alongside limit | 120 of 133 | 9.3 % | 97 of 122 | 19.5 % | 16.4 |
| `0023_reach-fix` | Feasibility by the ship's own size | 125 of 135 | 9.5 % | 95 of 122 | 19.2 % | 4.4 |
| `0024_canal-draught` | Draught from a canal, unreachable further call left out | 122 of 135 | 9.3 % | 98 of 122 | 18.1 % | 0.2 |
| `0028_vlissingen-ais` | Inland calls at the town of Vlissingen at the AIS share | 126 of 135 | 8.8 % | 97 of 122 | 18.5 % | — |
| `0029_baseline` | A random stream per ship (§1), positions on disk (§17): the baseline | 125 of 135 | 8.9 % | 98 of 121 | 18.3 % | — |
| `0030_weekday` | Day-of-week factor on the arrivals (§2.1) | 126 of 135 | 9.1 % | 95 of 121 | 18.7 % | — |
| `0031_stay-week` | Day-of-week factor on the stays (§2.1): the new baseline | 126 of 135 | 9.2 % | 96 of 121 | 18.4 % | — |
| `val_x1.0_std_seed401` | The code of 30 November 2026 (pilots `standard`, §13.1; the fixes of 27–29 November), **seed 401 alone**: `0031`'s seed 401 alone has 118 of 133, 9.1 %, 79 of 121, 23.4 % | 117 of 133 | 9.6 % | 78 of 121 | 23.2 % | 0 |

Up to `0024` the fitted days went from 127 of 133 agreeing to 122 of 135, and the held-out days from 97 of 122 to 98: what was taken out had been fitted to the fitted days. In `0024` emergent 76 of 85 agree, calibrated 35 of 39, input 11 of 11; 98 of 135 lie within 10 %. In `0028` emergent 81 of 85, calibrated 34 of 39, input 11 of 11; 97 within 10 %. The Vlissingen share changes one draw of each inland call there, which shifts the later draws of a seed, so `0028` and `0024` are not paired seed by seed as other pairs of runs are: the moves elsewhere (Terneuzen's sea-going 90th percentile now differs, the sailing-time 90th percentiles to km 8 now agree) are within what another set of draws gives. A run with `--set locks.BUNDLE_HOLD_MIN=0` (four of five seeds before it was stopped for lack of memory; not kept) tested the lockage without the wait for a second craft: see Hansweert below.

The 13 fitted numbers that differ in `0024`, of which `0028` puts right inland craft off Vlissingen (8.9 against 12.7 a day; 12.2 in `0028`) and the two 90th percentiles of the sailing time to km 8: inland craft under way at sea (0.38 against 0.66); Hansweert's inland median (0.74 against 0.60 h, 1.18 against 0.96 h with the approaches) and 90th percentile (1.17 against 1.50 h); bulk carriers at anchor (3.9 against 5.6); the 90th percentiles of the sailing time between the sea and km 8, both ways (10 % short); sea-going ships under way in the docks (+15 %); sea-going ships through Royers (0.25 a day against none); Kallo's sea-going median with the approaches (1.83 against 1.50 h); Kieldrecht's inland 90th percentile with the approaches (2.2 against 4.3 h); Rijkswaterstaat's count at Terneuzen. On the days held out 24 of 122 differ, among them inland craft through Kallo (24.8 a day against 11.8) and Zandvliet–Berendrecht (75.6 against 53.1), tankers at anchor (11.1 against 6.2), inland tankers at berths (168 against 127) and container ships at the terminals (9.4 against 12.6); with three days of record these are leads to follow when the record is longer, not findings.

**The baseline** (`0029_baseline`, 17 November 2026) is the model as it stands after the fifth round, with a random stream per ship (§1): emergent 78 of 85 agree on the fitted days, calibrated 36 of 39, input 11 of 11; 98 of 121 on the days held out. It is set against `0028` number by number with the seed-by-seed test, but a stream per ship draws every number anew, so that test is too strict here: the few verdicts that change lie at the edge of their tolerance, and the one run result that moved, the hours of the passenger ships in the area (25.0 to 31.2 h), is the tail of their stays (median 24 h, 99th percentile 368 h): their distributions do not differ (Mann-Whitney p = 0.17).

**The calibrated values against the days held out** (baseline; fitted days / days held out, difference from the record):

| Value | Set on | Fitted | Held out | |
| --- | --- | --- | --- | --- |
| Sailing factors (§7) | median sailing times, sea to km 8 and km 8 to km 62 | 0 to +1 % | −3 to +5 % | holds |
| Speed of each ship, spread 0.10 (§7) | 90th percentiles of the sailing times | −11 to 0 % | −22 to +14 % | holds, but for the 90th percentile from km 8 to sea (−11 % and −22 %: ships slowing at sea for their berth time, not modelled) |
| Inland craft 8 % faster down the river (§7) | inland median from km 48 to km 32 | 0 % | +12 % (up: +8 %) | not shown either way: on the days held out the craft were faster both ways, which the factor (a difference between the ways) does not touch |
| Inland lock approach 3.6 kn (§11.6) | inland medians at Hansweert, Kreekrak, Terneuzen | +21, −11, −10 % | +34, −12, −8 % | the mean AIS speed there, as much measured as set; Hansweert, §14 |
| Lock holds (§14): Kallo, Kieldrecht, Terneuzen, Kreekrak, Boudewijn–Van Cauwelaert | inland 90th percentiles | −7 to +15 % | −10 to +10 % | holds |
| Time a sea-going ship takes to come into the sea locks (§14) | sea-going medians at the Antwerp locks | −8 to −2 % | −9 to +9 % | holds |
| Van Cauwelaert 20 min (§14) | inland median of Boudewijn–Van Cauwelaert | +9 % | 0 % | holds |
| Complex factors, Boudewijn–Van Cauwelaert × 1.32, Kallo × 1.9 (§10.2) | sea-going passages per complex | −8 to +2 % | −10 to +54 % | not shown: Kallo +54 % is 4.9 a day against 3.2, a dozen ships in three days |
| Route cost of the sea locks for inland craft (§10.2) | inland passages at the dock locks | +6 to +10 % | +12 to +95 % | not shown: the days held out are a Friday, a Saturday and a Sunday (below) |
| Inland craft anchoring on the way (§12) | inland craft at anchor | +12 %, 0 % | 1.06 against 0.21, −5 % | not shown: a rare stop, three days |
| Canal scaling k = 1.30 (§6.2) | inland passages at the canal locks | −13 to +4 % | −3 to +20 % | holds on the fitted days; the days held out: below |
| Container delay shifted −6 h (§2.1) | berthing against the schedule | +7 % | — | cannot be tested: no schedule call matched in the days held out |

Nothing calibrated fails on the days held out. Where it is not shown, the cause is the days themselves: three of them, two at a weekend. **Inland traffic has a weekly pattern** that the model does not have (§18): in the AIS an inland craft passes Hansweert 99 times on a weekday and 70 at a weekend, Terneuzen 132 and 87, Zandvliet–Berendrecht 73 and 46, Kieldrecht 27 and 18, km 32 182 and 120 (Kreekrak 164 and 156, Kallo 21 and 24: no pattern). The model runs every day at the mean, so on days held out that are mostly weekend it has a quarter to a half too many inland craft at those locks. The days held out need to be more and to cover whole weeks.

**The day-of-week factor** (`0030_weekday`, 18 November 2026) puts the weekly pattern on the arrivals where the entries show it, which is only for inland cargo craft (§2.1). It does not put the days held out right. Inland passages a day on those days, record / `0029` / `0030`: Zandvliet–Berendrecht 53 / 78 / 79, Kallo 12 / 23 / 23, Terneuzen 104 / 125 / 116, Hansweert 88 / 102 / 100, Kieldrecht 23 / 30 / 27, Kreekrak 175 / 174 / 161; none of the moves is significant seed by seed, and the score moves by about what another set of draws gives. The lock counts drop at weekends for inland craft as a whole, but the entries only for cargo craft; Kreekrak has no weekend dip in the AIS and the factor gives it one. The two largest excesses, Zandvliet–Berendrecht (+47 %) and Kallo (+95 %), do not move at all. On the fitted days the model agrees at both (74 against 71 and 24 against 23 a day) and it stays level on the days held out, while the record falls, to 0.75 and 0.51 of its fitted level. Two causes:

- *Zandvliet–Berendrecht is the week, but not in the entries.* In the AIS its inland cargo craft pass 51 times on a fitted weekday and 25 at a weekend (tankers 27 and 21), and over nine in ten of its inland passages are by craft heard for more than 3 h before (in the area already, moving between berths or leaving), not by craft arriving. A factor on the entries cannot reach them: the craft in port would have to move less at weekends, which the stays (§2.1) do not do. The same holds, less strongly, at Terneuzen and Hansweert.
- *Kallo is the days.* It has no weekend dip on the fitted days (22 to 27 inland passages on each weekend day, against 17 to 36 on weekdays), but 12, 15 and 8 on 13 to 15 November, with its sea-going passages low from 9 November too. No works on the lock were found. Three days, a few dozen craft: a lead, not a finding.

The factor is kept because the data carry it.

**The day-of-week factor on the stays** (`0031_stay-week`, 18 November 2026) makes the craft in port lie still at weekends as well (§2.1). The fitted days do not move (126 of 135; nothing moved seed by seed). On the days held out the inland passages fall where the record has a weekend dip, all moves significant seed by seed: record / `0030` / `0031`, Zandvliet–Berendrecht 53 / 78.5 / 71.4, Terneuzen 104 / 116 / 110, Hansweert 88 / 100 / 97, Kieldrecht 23 / 27 / 25, Boudewijn–Van Cauwelaert 84 / 97 / 91; the inland flows on the river and the craft under way in the docks and on the river come nearer the record too. Kallo moves little (23 to 20.5, against 12), as expected of a drop that is not the week, and Kreekrak, with no weekend dip in the AIS, goes the other way (161 to 155, against 175). Zandvliet–Berendrecht is still a third over: its weekend dip in the AIS is about 45 %, the model's stays still run out at half speed through the weekend, and the Friday held out was low too (68 against about 80). With three days held out nothing more is fitted to them.

**After the pilots and the fixes** (`val_x1.0_std_seed401`, 30 November 2026; one seed, for lack of time). Between `0031` and this run came, among other things, the VTS interface for strategies (docs/VTS_API.md), the fuel and exhaust module (§17.1), pilots on duty as a roster with pilots called in (§13.1, `standard`), and the fixes of 27 to 29 November: the wait before (un)mooring, ships stuck off Terneuzen, the Terneuzen canal jam, the quay check on arrival. Against `0031`'s own seed 401 the score does not move: 117 of 133 fitted numbers agree against 118, 78 of 121 on the days held out against 79. With one seed the model has no interval of its own, so fewer numbers agree than with five; Kieldrecht's sea-going times with the approaches had too few passages in one seed to be scored. What moved are lock 90th percentiles, which one seed cannot tell from noise: Zandvliet–Berendrecht sea-going 2.69 to 2.83 h (record 2.25) and Kieldrecht inland 1.92 to 2.41 h (record 1.86), both a little beyond the range of `0031`'s five seeds, and Terneuzen sea-going 1.77 to 1.61 h (record 1.33). The paired table is `validation_vs_0031_seed401.csv` in the run's folder (`results/analysis/validation_vs_0031.py`). The same run settles the port for the fuel check (§17.1).

**What the model does not reproduce, and why.** The numbers in the list below are those of the fourth round, except where the fifth round is named. Added by the fifth round:

- **Hansweert** takes an inland craft 44 min to pass where the AIS has 36 (median; 71 against 58 min with the approaches), with its 90th percentile short on the fitted days (1.17 against 1.50 h) and long on the days held out (1.12 against 0.83 h). The whole excess lies within 400 m of the lock (inland medians, one run of three days against the fitted days: 40 min against 26; from 400 m to 1 km 10 against 10, from 1 to 3 km 21 against 22). Within 400 m the model is over at all three canal locks, Kreekrak +5 min, Terneuzen +10, Hansweert +14, and those three are where its lock passage is built of parts that each take a whole step or are drawn at one place: the craft is put at the gate from half its sail-in on (§17, positions), the sail-in runs at 3.6 kn over the whole way from the waiting place where the AIS speed is that of the last 600 m, and the events of the lockage fall on 5-minute steps. Kreekrak and Terneuzen make it back further out; Hansweert does not, and its lockage in the AIS is 5 min shorter than Kreekrak's where the model's is 4 min longer (15 against 11 min published). The 3-minute wait for a second craft is applied also when none is in sight (nearly every lockage at Hansweert carries one craft), but it is kept: without it (the test above, four seeds) Hansweert's median falls to 0.67 h, still 12 % over, and Kreekrak's to 0.59 h (AIS 0.75, −21 %) and Terneuzen's to 0.75 h (AIS 0.87, −14 %), which would both differ. A wait only for a craft that is coming (the lock keeper sees it) would be the logical rule; it needs how far ahead a lock keeper looks, which no source gives, and at best gives the no-wait result at Hansweert. Left as it is, with the published operating time: the passage is 12 to 24 % long, and a queue at Hansweert in a run with more traffic is, if anything, early.
- **Bulk carriers at anchor** 3.9 against 5.6: the stops at the river anchorages on the way in are not modelled (§12).

No set of parameter values brings every number within 5 % of the record, and the record does not support it: for most numbers its 95 % interval is 6 to 40 % wide (15 whole days of AIS), so a model within 5 % of all of them would be fitted to the noise of those days. What can be asked is that the differences have no pattern the model could remove. Those that remain:

- **Zandvliet–Berendrecht's 90th percentiles** are long: inland craft 2.69 h against 2.17 h (the one lock time that differs), sea-going ships 2.64 h against 2.25 h, with the medians close (1.32 against 1.17 h, 1.80 against 1.75 h). The slow inland passages wait about an hour to be called: the chambers' capacity in the busy hours. The time a sea-going ship takes to come in (30 min, calibrated on its median) trades the two: at 18 min the inland craft were right and the sea-going ships 15 % fast; at 24 min (screening, two seeds) the sea-going median fell 8 % and the inland craft did not clearly gain. What is missing is how the planners of the 500 m locks fit barges around a sea-going ship and when they run lockages for barges alone, which is not published. Elsewhere the inland medians are 10 to 19 % long (Kallo 1.00 against 0.84 h, Hansweert 0.67 against 0.60 h, Boudewijn–Van Cauwelaert 1.10 against 1.00 h), Terneuzen's sea-going 90th percentile 14 % (1.52 against 1.33 h), all within the tolerance.
- **The lock holds** that give the inland 90th percentiles their spread (§14) are calibrated, not observed: how often and how long a lock really stops is not published. Those of Zandvliet, Berendrecht and Hansweert did not hold on the days held out and are taken out (fifth round); the others (Kallo, Kieldrecht, Terneuzen, Kreekrak, Boudewijn, Van Cauwelaert) have not been tested that way one by one.
- **Inland craft at the dock locks**: Boudewijn–Van Cauwelaert +12 % (102 a day against 91.3), Kieldrecht +10 % (28.0 against 25.4), Zandvliet–Berendrecht +7 %, all within the tolerance, with the craft on the river past them 10 % short (km 68 118 against 132, km 72 93 against 103). The choice between the river and the docks for calls within one zone is merged in the fit.
- **Sea-going ships through Kallo +18 % and Kieldrecht −12 %** (6.47 and 8.76 a day against 5.47 and 10.0; together 15.2 against 15.5): a ship that moves to a chamber open at its side (§14) moves between them; the complex's factor (§10.2) was set before that rule.
- **Small sea-going ships on the canals and the city locks**: Hansweert 0.08 a day against 0.47, Kreekrak 0.05 against 0.40, Royers 0.12 against none (ships whose only route that fits is through Royers). A few ships a week; the fit has no class for the coasters to the Rhine.
- **Sea-going ships under way in the docks** +16 % (3.21 against 2.76; 3.12 before the record dropped craft under 50 m), with the piloted ships under way in the docks right (3.15 against 3.20): the unpiloted small ships, probably the last of the approach to a berth counted both as sailing and in the mooring time.
- **Container ships in the area** +10 % (28.6 against 25.9), with those at berths (17.3 against 16.2) and at anchor (2.28 against 2.06) close: their time under way between the sea and the berth (median 5.03 h against 4.92 h, 90th percentile 6.04 against 5.82 h).
- **Inland craft between Terneuzen and Hansweert** (157 a day at km 32 against 179) are short: the scaling factor on the craft from the canals is one number for three canals (§6.2), set on their locks together.
- **Rijkswaterstaat's lock counts** (2017 and 2018) no longer agree with the AIS of 2026 at each lock: Terneuzen 126 against 153 passages a day in the AIS (130 inland craft and 23 sea-going ships), Hansweert 113 against 99, Kreekrak 189 against 174. The model follows the AIS (147, 100 and 170 by its own count of lockages) and so differs from all three.
- **Piloted ships under way** are −9 % on the river (12.1 against 13.4) and +9 % at sea, with the passages −5 % and the sailing times right: probably ships under way that go nowhere on the river (shifting at an anchorage, turning off a berth), which the model's ships do not do.
- **Spread of the sailing times at sea.** The 90th percentiles from 3.10° E to km 8 are 10 % short (a speed of its own per ship, §7, is not enough there; at sea ships also slow for their berth time).
- **Container ships planned at their class's speed.** Each ship sails at a speed of its own (§7), but the time a container ship is let in for its berth time is planned at its class's speed: a fast one can moor more than 2 h before its berth time.
- **Out of scope by design** (taken out of the record's count, above): container ships laid up or under repair, and container calls at Zeebrugge.

## 20. Events: surges and disruptions

An event is an input of a run, like the traffic factors: the engine applies it at its time for every VTS strategy
alike, and no strategy can lift it (`src/sim/scenario_events.py`; the experiment design is
`docs/strategies/surge_and_disruption_scenarios.md`). It is given as text, `--event kind:key=value,...` to
`pipeline.py` and `replicate.py` (repeatable) or in the Events box of the setup page's evaluation card. `day` is the
day of the run it starts on (warm-up included), `hours` or `days` its length.

| Event | Default | In the model |
| --- | --- | --- |
| `traffic_surge` | 3 days, `factor=3`, `classes=sea_going` (container ships, bulk and general cargo ships, tankers), `ramp_h=0` | In its window the generator draws, after the usual arrivals of each 5-minute slice, extra ones at (factor − 1) × the slice's rate (its hour, weekday and daily factor) from two random streams of its own (`surge_arrivals`, `surge_attributes`), numbered from 1,000,001 (C1000001, B1000002 …). Container ships only in `nhpp` mode |
| `pilots_off` | 36 h, all zones (`zones=sea+river+dock`) | From its start no pilot of the zones takes a new job, is booked for one that would start before its end, or is called in (`PilotPool.suspend`); pilots on board finish their voyage, and idle on-call pilots go off duty as usual. Ships wait for clearance with the reason `pilot`, or at a pilot change as for any missing pilot (§13.1) |
| `storm` | 24 h, 9 Bft (the middle of the force, 22.7 m/s), gusts 1.35 × the wind, from 270°, 980 hPa, ramped over 3 h either side | The hours of the run's weather are replaced (never calmer than they were) before the water levels are made from it, so the storm surge of the water follows (§4.2). Every weather rule then applies as it is (§5.1: no boarding at sea from 8 Bft but by shore-based pilotage, no sea-going start from 9 Bft, the ULCV limits, cranes stopped in gusts, the extra tug). The levels the planning is set on (the run's lowest water, its usual high water, which high waters count) are those without the storm, as in its twin |
| `lock_out` | 48 h, `lock=` one of the locks (Berendrecht, Zandvliet, Kieldrecht, Kallo, Boudewijn, Van Cauwelaert, Terneuzen …) | From its start the lock takes no ship in; a lockage under way is finished and its ships let out (`Lock.out_until`). Ships waiting at it, and ships that come to its waiting place, go on from there by another way if there is one (`divert_from_lock`: the other lock of the pair or of the complex, `TWIN_LOCKS`, `LOCK_COMPLEXES`); new routes keep off it while it is out; a ship that has no other way waits for it. None of the four container terminals is behind a lock |

**What the strategies know.** An event is in `View.events()` from its start, with its end (as announced, which is
its real end); not before. A storm is in the weather, which strategies and the weather gates read ahead, so it is
seen coming. While pilotage is stopped the view shows no pilot free or callable.

**Output.** `summary.json` → `events` (each event with its start and end minute) and `surge_ships`; `events.csv` →
`event_start`, `event_end`, `lock_out_diverted` (with the lock taken instead); `timeseries.csv` → `event` (the kinds in
force) and `waiting_ships`, `waiting_sea_going`, `waiting_container` (every ship kept from going on, WAITING_STATES,
planned anchor stays left out).

**Twins and resilience.** `replicate.py --event` runs each seed's twin, the same seed and settings without the events,
beside it (`twin/rep_<seed>/`). With the common random numbers (§1: streams per purpose, a stream per ship, new
streams spawned after the old ones, surge ships numbered apart) the two are one run until the event starts, checked
on every step (`resilience.identical_before`; a storm parts them a little earlier, as ships act on it when they see it
coming). `src/sim/resilience.py` then reads per seed the excess of ships waiting over the twin, its sum (ship-hours),
its peak, the recovery time (hours from the event's end until the excess, averaged over 6 h, stays within 10 % of the
twin's waiting or 2 ships for 24 h), the extra fuel and on-call pilot-hours, the extra delay of the container ships due
from the start, and the calls dropped, anchorages full and squeeze-pasts more than the twin's (`resilience.csv`,
`resilience_results.csv`; `resilience.py compare <set> <reference set>` sets a strategy's against the baseline's, seed
by seed). The setup page's comparison shows them beside the other figures.

**Assumed, and not modelled.** The storm's profile (a block of one force with ramps) and gust factor; that a lock out
of service fails whole (a lock here is one chamber; Terneuzen, Kreekrak and Hansweert, with several, fail whole too);
that ships already sailing for a lock out of service go on to its waiting place before they turn. A ship whose next
berth zone stays full drops that call after 24 h (`NEXT_CALL_WAIT_MIN`, §15.2), which under a surge removes demand: it
is counted (`silent.next_call_dropped`), and runs that should keep every call can lengthen the wait with
`--set engine.NEXT_CALL_WAIT_MIN=...`. Not built: a fairway closed by an accident and a terminal out of service
(the design: `docs/strategies/surge_and_disruption_scenarios.md` §3).

## 21. Results of the second iteration (December 2026)

Full tables: `docs/strategies/results_iteration2.md`. The five strategies at x1.0 and x1.5 (60 days, seeds 2–7) and
four events (40 days, each run with its twin), paired by seed against the baseline (bold: the 95 % interval excludes 0):

| | Baseline | S1 local look-ahead | S2 chain planning | S3 equilibrium guidance | S4 evolutionary guidance |
|---|---|---|---|---|---|
| x1.0: waiting for a pilot | 258 ship-h | **−43 %** | **−43 %** | **−42 %** | **−44 %** |
| x1.0: fuel | 1,459 t/day | **−0.5 %** | **−0.7 %** | **−3.0 %** | **−3.1 %** |
| x1.5: all ships waiting | 1,275 ship-h/day | **−4.6 %** | −4.4 % | **−4.5 %** | **−4.8 %** |
| x1.5: waiting for a pilot | 3,272 ship-h | **−41 %** | **−41 %** | **−39 %** | **−40 %** |
| x1.5: fuel | 2,252 t/day | **−2.4 %** | **−2.5 %** | **−4.9 %** | **−4.7 %** |
| x1.5: containers > 2 h late | 58 % | **−8 pt** | **−7 pt** | **−6 pt** | **−7 pt** |
| Recovery from events | surge 306 h, pilotage stop 99 h, storm 112 h, lock 41 h | no difference | no difference | no difference | no difference |
| Realism | calibrated VTS, simpler than practice | highest | medium | low–medium | lowest |

S3 is the best overall (waiting and twice the fuel saving of S1/S2), S1 the most realistic; no strategy changes how the
port recovers from an event. The baseline is simpler than the real VTS, so the gains are an upper bound.

**Against S1 as the reference** (the most realistic strategy; the first baseline left out; bold: the interval
excludes 0):

| | S1 local look-ahead | S2 chain planning | S3 equilibrium guidance | S4 evolutionary guidance |
|---|---|---|---|---|
| x1.0: all ships waiting | 460 ship-h/day | -0.6 % | +1.2 % | **+1.1 %** |
| x1.0: waiting for a pilot | 148 ship-h | -0.9 % | +1.1 % | -1.3 % |
| x1.0: fuel | 1,451 t/day | -0.2 % | **-2.6 %** | **-2.6 %** |
| x1.0: containers > 2 h late | 32 % | +1 pt | **+2 pt** | **+2 pt** |
| x1.5: all ships waiting | 1,217 ship-h/day | +0.1 % | +0.1 % | -0.2 % |
| x1.5: waiting for a pilot | 1,932 ship-h | +0.1 % | **+3.4 %** | +2.0 % |
| x1.5: fuel | 2,198 t/day | -0.1 % | **-2.6 %** | **-2.3 %** |
| x1.5: containers > 2 h late | 50 % | +1 pt | **+2 pt** | +1 pt |
| Recovery from events | reference | no difference (surge: worse) | no difference | no difference |

Against S1 none of the others lowers the waiting; S3 and S4 add about 2.5 % less fuel at about 2 points more late container ships. S1 holds the waiting gains on its own.

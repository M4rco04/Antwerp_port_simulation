# Antwerp Port Simulation

## Table of Contents

- [1. Introduction](#1-introduction)
  - [1.1 About the project](#11-about-the-project)
  - [1.2 Scope](#12-scope)
  - [1.3 Further documentation](#13-further-documentation)
- [2. Theoretical Background](#2-theoretical-background)
  - [2.1 Agent-based, time-stepped simulation](#21-agent-based-time-stepped-simulation)
  - [2.2 The waterway as a graph](#22-the-waterway-as-a-graph)
  - [2.3 Tide, surge and current](#23-tide-surge-and-current)
  - [2.4 Ship arrivals](#24-ship-arrivals)
  - [2.5 Ship movement and right of way](#25-ship-movement-and-right-of-way)
  - [2.6 Locks, berths and traffic management](#26-locks-berths-and-traffic-management)
  - [2.7 Fuel and emissions](#27-fuel-and-emissions)
  - [2.8 Container capacity: the TEU](#28-container-capacity-the-teu)
- [3. Project Structure](#3-project-structure)
  - [3.1 Directory tree](#31-directory-tree)
  - [3.2 Main entry points](#32-main-entry-points)
- [4. Installation and Running](#4-installation-and-running)
  - [4.1 Installation](#41-installation)
  - [4.2 Running from the setup page](#42-running-from-the-setup-page)
  - [4.3 Running from the command line](#43-running-from-the-command-line)
- [5. Input Data](#5-input-data)
  - [5.1 Live AIS data](#51-live-ais-data)
  - [5.2 Container schedules with TEU data](#52-container-schedules-with-teu-data)
  - [5.3 Entry probabilities from AIS](#53-entry-probabilities-from-ais)
  - [5.4 Background traffic and container calls from AIS](#54-background-traffic-and-container-calls-from-ais)
  - [5.5 Port equipment](#55-port-equipment)
- [6. Environment Model](#6-environment-model)
  - [6.1 Navigation graph](#61-navigation-graph)
  - [6.2 Coarse routing graph](#62-coarse-routing-graph)
  - [6.3 Cell attributes and traffic rules](#63-cell-attributes-and-traffic-rules)
  - [6.4 Places, sources and destinations](#64-places-sources-and-destinations)
  - [6.5 Locks](#65-locks)
  - [6.6 Anchorages](#66-anchorages)
  - [6.7 Depths in the docks and the Zeeschelde](#67-depths-in-the-docks-and-the-zeeschelde)
  - [6.8 Berth data from the harbour master](#68-berth-data-from-the-harbour-master)
  - [6.9 Terminals and berths](#69-terminals-and-berths)
  - [6.10 Tides and wind surge](#610-tides-and-wind-surge)
  - [6.11 Tidal currents](#611-tidal-currents)
  - [6.12 Arrays for the step loop](#612-arrays-for-the-step-loop)
- [7. Simulation and Agents](#7-simulation-and-agents)
  - [7.1 Agent modules](#71-agent-modules)
  - [7.2 Fairway lanes](#72-fairway-lanes)
  - [7.3 Traffic rules in movement](#73-traffic-rules-in-movement)
  - [7.4 Traffic handling](#74-traffic-handling)
  - [7.5 ULCVs](#75-ulcvs)
  - [7.6 Weather](#76-weather)
  - [7.7 Infeasible voyages](#77-infeasible-voyages)
- [8. VTS Strategies](#8-vts-strategies)
  - [8.1 Available strategies](#81-available-strategies)
  - [8.2 Comparing strategies](#82-comparing-strategies)
- [9. Results and Viewer](#9-results-and-viewer)
  - [9.1 Output files](#91-output-files)
  - [9.2 The viewer](#92-the-viewer)
- [10. Testing and Validation](#10-testing-and-validation)
  - [10.1 Tests](#101-tests)
  - [10.2 Validation](#102-validation)
- [11. Assumptions and Limitations](#11-assumptions-and-limitations)
  - [11.1 Assumed values](#111-assumed-values)
  - [11.2 Simplifications](#112-simplifications)

## 1. Introduction

### 1.1 About the project

This project simulates the ship traffic of the Port of Antwerp and its approaches: from the North Sea, over the
Western Scheldt and the Zeeschelde, through the locks, to the berths in the docks and back. It is a time-stepped,
agent-based model written in Python. Every ship is an agent with its own hull, route and state; pilots, tugs, locks,
berths and anchorages are shared resources with queues.

Its main use is to compare strategies of the vessel traffic service (VTS): the same traffic, in the same weather, is
run under different strategies, and the waiting times, delays, fuel and emissions are compared.

**Award:** the project won 1st place at the 69th Barbórka Scientific Conference of AGH Student Scientific Circles
(*69. Barbórkowa Konferencja Naukowa Studenckich Kół Naukowych AGH*), in the section Computer Science and
Teleinformatics – Section A (*Informatyka i teleinformatyka – sekcja A*), on 7 December 2026.

### 1.2 Scope

- **Area:** the North Sea approaches, the Western Scheldt, the Zeeschelde up to Hoboken, the Antwerp docks, and the
  canals and ports that branch off (Ghent–Terneuzen, Zuid-Beveland, Schelde-Rijn, Albert Canal, Vlissingen, Terneuzen).
- **Container ships** are modelled in full detail: size from TEU, quay allocation, cranes, tidal windows and the rules
  for ultra-large container vessels (ULCVs).
- **Background traffic** (bulk and general cargo, tankers, inland craft, passenger ships) is stochastic, fitted to AIS data.
- **Time step:** 5 minutes.

### 1.3 Further documentation

The model itself (its mathematics, every mechanic, and what is taken from each dataset) is described,
independent of the code, in [docs/MODEL.md](docs/MODEL.md).

| Document | Contents |
|---|---|
| [docs/MODEL.md](docs/MODEL.md) | The full model: mathematics, mechanics, data, assumptions, validation and results |
| [docs/VTS_API.md](docs/VTS_API.md) | How to write a VTS strategy and compare it with others |
| [docs/strategies/port_management_strategies.md](docs/strategies/port_management_strategies.md) | Design and options of strategies S1–S4 |
| [docs/strategies/results_iteration2.md](docs/strategies/results_iteration2.md) | Results of the second iteration (December 2026) |
| [docs/PINNED.md](docs/PINNED.md) | Things set aside for later |
| [src/data/AIS_FITTING.md](src/data/AIS_FITTING.md) | How the AIS snapshots become probability distributions |
| [data/charts/README.md](data/charts/README.md) | The depth charts and their vertical datum |
| [PLAN.md](PLAN.md) | The original design plan ("PLAN.md §" in the text) |
| [port_regulations_agent_rules.md](port_regulations_agent_rules.md) | The port and Scheldt regulations as agent rules ("regs §" in the text) |

## 2. Theoretical Background

This chapter summarises the ideas behind the model. The complete equations, with their calibration, are in
[docs/MODEL.md](docs/MODEL.md); the section is given in brackets.

### 2.1 Agent-based, time-stepped simulation

Time advances in fixed steps of Δt = 5 minutes. In each step the model updates the environment, lets new ships in, runs
the VTS (every third step), advances the locks and timers, moves the ships and logs the result. Each ship follows a
state machine from its arrival to its exit (MODEL.md §8).

A run is reproducible from its seed. Arrivals and weather have random streams of their own, so two strategies run on
the same seed meet the same ships in the same weather (common random numbers). Their results can therefore be compared
seed by seed (MODEL.md §1, §17).

### 2.2 The waterway as a graph

The water is a graph: cells are nodes, and edges join neighbouring cells without crossing land. A ship of draught $T$
can use cell $n$ at time $t$ only when the charted depth $d$ plus the water level $h$ covers its draught and its
under-keel clearance (UKC) (MODEL.md §3, §4.3):

```math
d(n) + h(n,t) \ge T + \mathrm{UKC}
```

### 2.3 Tide, surge and current

The water level at a gauge is the astronomical tide, a sum of harmonic constituents, plus a surge that depends on wind
stress and air pressure. The current follows from the conservation of water: the flow through a cross-section is what is
needed to raise or lower the water upstream of it (MODEL.md §4). It changes a ship's speed over the ground (SOG)
relative to its speed through the water (STW):

```math
v_{\mathrm{SOG}} = v_{\mathrm{STW}} + r\,u\cos\alpha
```

where $u$ is the current, $\alpha$ the angle between the ship's heading and the upstream direction, and $r$ the share of
the current that ships' speeds actually show in AIS.

### 2.4 Ship arrivals

Background ships of class $c$ from source $s$ arrive by a non-homogeneous Poisson process, with a rate $\lambda_{c,s}$ and
an hour-of-day factor $f_c(h)$ fitted to AIS (MODEL.md §6):

```math
N_{c,s} \sim \mathrm{Poisson}\big(\lambda_{c,s}\, f_c(h)\, \Delta t\big)
```

Container ships are replayed from the liner schedule or drawn from a process fitted to it.

### 2.5 Ship movement and right of way

Ships are hulls of their real length and beam. In every step each ship proposes a move; conflicts are resolved in
right-of-way order and the granted moves are applied together, so no ship gains from being processed first. Two hulls
with beams $B_i$ and $B_j$ must stay this far apart, less what they can shift sideways in their lanes (MODEL.md §11):

```math
D_{ij} = \frac{B_i + B_j}{2} + 0.2\,\max(B_i, B_j)
```

### 2.6 Locks, berths and traffic management

- **Locks** run a cycle of entry, gate closing, levelling and exit. Ships are packed into a chamber in two dimensions by
  a greedy first fit (MODEL.md §14).
- **Container quays** are lines on which ships are placed by their length; the number of cranes sets the handling rate
  (MODEL.md §15).
- **The VTS** decides when a ship may sail. It checks the route, the weather, the tide, the pilots and the berth. The
  order of clearance and the other choices belong to an exchangeable strategy (MODEL.md §9).

### 2.7 Fuel and emissions

Fuel is computed for every ship and step from its activity, its engine power and its speed through the water; the
emissions follow from the fuel and the energy. This is bookkeeping only: it does not change how ships move
(MODEL.md §17.1).

### 2.8 Container capacity: the TEU

A TEU (Twenty-foot Equivalent Unit) is the standard international unit used to measure shipping container capacity and cargo volume, based on a metal intermodal container that is 20 feet long (6.1 meters).

- Dimensions: A standard 20-foot TEU container measures roughly 20 feet long, 8 feet wide, and 8.5 to 9.5 feet tall.
- Capacity Equivalents:
  - 1 standard 20-foot container = 1 TEU
  - 1 standard 40-foot container = 2 TEUs (also called an FEU, or Forty-foot Equivalent Unit)

## 3. Project Structure

### 3.1 Directory tree

```text
Antwerp_port_simulation/
├── README.md
├── PLAN.md                  design plan
├── requirements.txt         Python dependencies
├── pytest.ini               test configuration
├── src/
│   ├── data/                AIS collector, fitting scripts and the fitted distributions
│   ├── environment/         navigation graph, depths, tide, current, weather, locks, terminals
│   ├── agents/              ships, traffic generator, movement, VTS, pilots and tugs
│   ├── strategies/          VTS strategies
│   ├── sim/                 engine, pipeline, replications, validation, emissions, events
│   ├── ui/                  setup page
│   └── viz/                 run viewer
├── tests/                   pytest suite
├── docs/                    model description, strategy API, strategy designs and results
├── data/
│   ├── ais/                 AIS snapshots
│   ├── schedules/           container schedules with TEU
│   ├── equipment/           tugs, pilots and locks
│   ├── berths/              harbour master's berth data
│   ├── charts/              depth and navigation charts
│   ├── tides/               water levels, tide model and current calibration
│   ├── weather/             KNMI weather record
│   └── inland_trips/        weekly IVS inland shipping data
├── slots_cords/             berth slots by quay number
├── ecology/                 sources for the fuel and emission model
├── cache/                   built navigation graph and other cached files
└── results/
    ├── runs/                one folder per run
    ├── replications/        sets of runs with several seeds
    ├── evaluations/         strategy evaluations started from the setup page
    ├── validation/          numbers measured on the AIS record
    └── analysis/            analysis scripts and their tables
```

### 3.2 Main entry points

| Script | Purpose | Described in |
|---|---|---|
| `src/ui/app.py` | Setup page: configure, start and follow runs | [4.2](#42-running-from-the-setup-page) |
| `src/sim/pipeline.py` | One run from the command line | [4.3](#43-running-from-the-command-line) |
| `src/sim/replicate.py` | The same configuration with several seeds | [8.2](#82-comparing-strategies) |
| `src/sim/validate.py` | Compares the model with the AIS record | [10.2](#102-validation) |
| `src/viz/build_viewer.py` | Builds the viewer of a run | [9.2](#92-the-viewer) |
| `src/environment/antwerp_port.py` | Builds the navigation graph | [6.1](#61-navigation-graph) |
| `src/data/ais_collector.py` | Collects live AIS data | [5.1](#51-live-ais-data) |

## 4. Installation and Running

### 4.1 Installation

Install the dependencies, preferably in a virtual environment:

```bash
pip install -r requirements.txt
```

The commands in this document use `py`, the Python launcher for Windows; on other systems use `python`. Run them from
the root of the repository.

### 4.2 Running from the setup page

Start the setup page, set the run up and press **Start run**:

```bash
py src/ui/app.py                    # opens http://127.0.0.1:8800
```

Every run gets the next id and its own folder, `results/runs/<id>/` (0001, 0002, ...), with its settings
(`config.json`), progress (`status.json`), log (`run.log`), the simulation output and its viewer
(`viewer.html`), which the page links to. `results/runs/index.html` lists all runs. One run goes at a
time; it can be stopped from the page.

### 4.3 Running from the command line

From the command line the same pipeline runs:

```bash
py src/sim/pipeline.py --days 7 --label baseline --open      # or: py src/sim/engine.py --days 7
```

More examples:

- `py src/sim/pipeline.py --days 14 --warmup 2 --seed 1` (or the setup page, `py src/ui/app.py`) runs the time-stepped simulation (Δt = 5 min) into `results/runs/<id>/` with its viewer.
- `py src/sim/engine.py --start "2027-01-04 00:00" --days 14 --containers nhpp --container-rate 1.2` runs with fitted container arrivals (+20 %).

While a run is going:

- **Progress:** it logs a status line every `--progress-hours` simulated hours (default 2): ships in the area, finished,
  removed, sailing, blocked, at berth, at anchor, waiting for the VTS, lock queue, busy pilots and tugs, and seconds per
  simulated day.
- **Time limit:** it stops and saves after `--max-minutes` of wall-clock time (default 60); the summary then says
  `stopped_early`. A 7-day run takes about 10 minutes.

`--no-delays` berths containers at their scheduled time; `--no-background` runs containers only.

The viewer is built at the end of a command-line run only with `--viewer` or `--open`; it can also be built later ([9.2](#92-the-viewer)).

## 5. Input Data

### 5.1 Live AIS data

`src/data/ais_collector.py` streams ship positions from [aisstream.io](https://aisstream.io) for the
Scheldt approach (51 23.33N 002 31.03E, 51 43.08N 002 36.68E, 51 28.02N 004 17.98E, 51 10.81N 004 26.03E).
Every 5 minutes it writes a snapshot to `data/ais/<date>/<time>Z.json` (plus `data/ais/latest.json`)
and commits + pushes it.

```bash
pip install -r requirements.txt
echo AISSTREAM_API_KEY=your-key > .env              # .env is gitignored
py src/data/ais_collector.py --once --no-push       # 60 s test run, no git
py src/data/ais_collector.py                        # run forever, push every 5 min
```

### 5.2 Container schedules with TEU data

`data/schedules` contains csv files with data regarding Vessel, TEU, Voyage, Arrival, Departure, Terminal.

The unit is explained in [2.8](#28-container-capacity-the-teu).

### 5.3 Entry probabilities from AIS

`src/data/fit_entry_probabilities.py` reads all snapshots in `data/ais/`, classifies the ships
(container, bulk/general, tanker, inland cargo, inland tanker, passenger, service, unknown) and finds
where each visit entered: open sea (west / north / south-west edge), an anchorage (Westhinder,
Everingen, ...) or a port/canal feeding the Scheldt (Antwerp docks, Albert Canal, Upper Sea Scheldt,
Schelde-Rijn canal, Hansweert, Terneuzen, Ghent canal, Vlissingen, Breskens). It writes the fitted
tables to `src/data/entry_probabilities.py`; re-run it when more AIS data is in.

```bash
py src/data/fit_entry_probabilities.py --plot entries.png
```

```python
import entry_probabilities as E
E.p_source("container")                  # P(source | class), Scheldt-bound traffic
E.p_category("tanker")                   # P(sea / anchorage / port_channel / non_scheldt | class)
E.arrival_rate("inland_cargo", "albert_canal", hour=14)   # entries per hour
E.sample_source("bulk_general", rng)     # rng: numpy Generator or random.Random
```

### 5.4 Background traffic and container calls from AIS

Two more fits share the visit pipeline in `src/data/ais_pipeline.py` (visits, entries, stops at
berths and anchorages; Antwerp split by quay number from `slots_cords/`):

```bash
py src/data/fit_background_traffic.py   # -> src/data/background_traffic.py
py src/data/fit_container_calls.py      # -> src/data/container_calls.py
```

- `background_traffic.py`: whole ships to bootstrap (LOA, beam, draught, DG category), destination
  per class and entry source (origin-destination), exit after the berth stay, lognormal time at
  berth and at anchor (censoring-aware), anchorage choice, lock passage times.
- `container_calls.py`: TEU -> LOA / beam / draught power laws with correlated residuals, berth
  arrival/departure delay versus the schedule CSV, time from entering the area to berthing, and
  where each schedule terminal code berths.

```python
import background_traffic as B, container_calls as C
B.sample_destination("tanker", rng, source="sea_north")   # e.g. "antwerp_right_bank_docks"
B.sample_berth_dwell("inland_tanker", rng)                 # hours
C.dimensions_for_teu(14000, rng)                           # {"loa": ..., "beam": ..., "draught": ...}
C.sample_arrival_delay(rng)                                # hours late against the schedule
```

### 5.5 Port equipment

`data/equipment` contains csv files with data regarding the port equipment, such as pilots, tugs, etc.

#### Tugs

`data/equipment/tugs.csv` contains the list of tugs operating in the port of Antwerp, with their name, IMO number, Bollard Pull (in tons), dimensions, and max draft. Data about some tugs is not publicly available for free, so some fields are left empty.

#### MDK pilotage

`data/equipment/pilots_mdk.csv`

The pilots of the Agency for Maritime Services and Coast (MDK in Dutch) bring the largest ships safely to and from the port. They are active in Bruges as well as in Antwerp, on the North Sea and on the Scheldt. The pilot comes on board via a fast boat or a helicopter.

#### Brabo Group dock pilots

`data/equipment/pilots_brabo.csv`

Once you pass the lock in Antwerp, you can call on the Brabo Group dock pilots. These pilots have an excellent knowledge of the port regulations and the port infrastructure. They know the depth of the water, the channels and the moorings of pipelines.

## 6. Environment Model

### 6.1 Navigation graph

`src/environment/antwerp_port.py` builds `cache/antwerp_scheldt_graph.pkl` (+ an HTML viewer):
a 250 x 250 m grid at sea (only where Scheldt-bound AIS traffic sails, plus anchorages),
a 200 x 50 m grid along the fairway centreline of the Western Scheldt / Zeeschelde and the
canals, and a 50 x 50 m grid in the ports. No edge crosses land. Nodes carry lon/lat, region,
zone and depth (m below LAT, negative = drying); edges carry length and their shallowest depth.

```bash
py src/environment/antwerp_port.py --no-browser      # ~3 min; --refresh-osm re-downloads OSM water
```

```python
from antwerp_port import find_route, nearest_node
path = find_route(G, nearest_node(G, 2.62, 51.42), G.graph["terminals"][0]["access_node"],
                  draught_m=14.0, ukc_m=0.5)      # never uses an edge shallower than 14.5 m
```

### 6.2 Coarse routing graph

`graph.graph["coarse"]` (`src/environment/coarse_graph.py`) is what the VTS plans on: 583 regions
(seeds every 4 km at sea, 2 km on the river and canals, 800 m in the docks, plus every lock, anchorage
and terminal) and about 1,000 edges. Each fine node has `coarse_node` (its region); each fine edge
across a border has `coarse_edge`, so a reservation on a coarse edge covers those cells.

```python
import coarse_graph as CG
C = graph.graph["coarse"]
cpath = CG.coarse_route(C, graph.nodes[a]["coarse_node"], graph.nodes[b]["coarse_node"],
                        draught_m, ukc_m, loa_m, beam_m, G=graph, level=water_level)
fine = CG.refine(graph, C, cpath, a, b, draught_m, ukc_m, loa_m, beam_m, water_level=water_level)
cache = CG.RouteCache(C, graph)      # coarse routes by (start, end, draught class, size class)
```

The coarse search is optimistic (`crossing_depth_m`: the deepest edge across a region border).
`refine` then finds the fine path inside the corridor of regions along the coarse route, and falls back
to the whole graph if the corridor is too shallow. On test routes it gives the same lengths, locks and
refusals as `find_route`. A coarse route takes about 2.5 ms (fine A* over the whole estuary takes 150–300 ms); a cached one about 30 µs.

### 6.3 Cell attributes and traffic rules

`src/environment/navigation_rules.py` gives every node:

- `lane_offset_m` and `lane`: the signed distance from the estuary axis (canals: their centreline) and the
  lane number (50 m lanes). Positive is the right bank looking upstream, so starboard for an inbound ship.
- `fairway`, by area:

  | Area | How the fairway is defined |
  |---|---|
  | Western Scheldt | Inside the Rijkswaterstaat lateral buoys of the main fairway |
  | Zeeschelde | ±150 m of the axis (assumed; no buoy data) |
  | Vlissingen precautionary area | ±500 m (assumed) |
  | Sea | Hulls of the Wielingen, Oostgat and Sardijngeul buoys, plus the Belgian deep-water route and traffic lanes |
  | Canals | All cells |
  | Docks | None |
- `speed_zone`: `sea`, `river`, `canal` or `dock`. These are the legs of the JA22 planning speeds
  (`planning_speed_kn()`); the sea leg ends at Vlissingen.
- `speed_limit_kn`: none on the river (only "safe speed" applies there). No published dock limit was found,
  so it is the 95th percentile of sea-going ships under way in AIS: 8.8 kn in the right-bank docks,
  6.8 kn in the left-bank docks, 7.7 kn within 600 m of a lock (`lock_precaution` cells, HPV 8.3.6).
- `main_waterway`: `right_bank` (kanaaldok B3 past Zandvliet/Berendrecht, B2, B1, Hansadok, 5th Havendok,
  Amerikadok, Albertdok) or `left_bank` (Verrebroekdok, Waaslandkanaal to Kallo), regs §2.5. Each is traced
  through the dock basin, ±100 m. `dock_priority(a, b)` gives the right of way:
  1. a ship not under command;
  2. a dock-oversized ship (two oversized ships follow the standard rules);
  3. a ship on the main waterway, over one coming out of a side dock or a lock.
- `stretches`: the regulated stretches (regs §6) the cell lies in: Sardijngeul, Vlissingen Roads,
  Pas van Borssele, Walsoorden harbour mouth, Nauw and Bocht van Bath, buoy 35 to CP.
  `encounter_conflicts(stretches, a, b, "meet" | "overtake")` names the rules that forbid an encounter;
  `min_spacing_m()` gives the 3 nm rule.
  - **Limits set by charted buoys:** Pas van Borssele (buoys 9–15, around buoy 13), Nauw van Bath (66–77, around
    buoy 75) and Bocht van Bath (77–83). The regulations name these stretches but give no limits, so the end buoys are my choice.
  - **Still approximate:** Vlissingen Roads and the Walsoorden harbour mouth (±1 km).

### 6.4 Places, sources and destinations

`graph.graph["places"]` (`src/environment/places.py`):

- every entry source of `entry_probabilities.py`, snapped to a node; exits use the same node;
- virtual `approach` nodes beyond the three sea gates (virtual arrival);
- the Wandelaar and Steenbank pilot stations (Steenbank approximate);
- pilot changes at Vlissingen and at every lock;
- 15 tug bases and 7 pilot-boat bases from AIS;
- reference points: CP, buoy 35, De Nolle–Nieuwe Sluis, Antwerp Roads.

`graph.graph["destinations"]` maps every destination of `background_traffic.py` to a node, plus, for the
Antwerp berth zones, the berths in them.

### 6.5 Locks

Every lock is a single graph node (`type="lock"`) joined to both sides by `lock_gate` edges;
`G.graph["locks"]` maps a lock name to its node, and `G.nodes[n]["lock"]` is a
`src/environment/locks.py` `Lock` object holding the chambers (length x width, sill), the two
sides (zone, tidal or not, gate nodes), a queue per chamber, 2-D packing (LOA x beam, greedy
first fit, biggest at the front), the ULCV empty-chamber rule and the level-changing cycle
(PLAN.md §7). Load the pickle with `src/environment` on `sys.path`.

```python
lock = G.nodes[G.graph["locks"]["Berendrecht"]]["lock"]
lock.request(ShipRequest("MSC X", loa=366, beam=51, draught=14.0, from_side="b", container=True), now=0)
events = lock.step(now=0, dt=5, levels={"a": 4.3, "b": 4.5})   # water levels above datum, m
```

### 6.6 Anchorages

Every anchorage is a single node (`type == "anchorage"`) whose `anchorage` attribute is an
`Anchorage` object (`src/environment/anchorages.py`); `graph.graph["anchorages"]` maps a name to its node.

- Comes from the chart polygons (Westhinder, Wielingen N/Z, Vlissingen Roads, Everingen A–E, Put van
  Terneuzen A–B, ...) plus Schaar van Ouden Doel (one Rijkswaterstaat point, 400 m radius). Oostdyck and
  Schouwenbank lie outside the graph and hang on a `virtual` edge.
- **Capacity:** anchor berths take one ship whose swing circle (LOA + 5 × depth of chain) fits their
  radius. Areas take ships while swing circles cover ≤ 55 % of the area; the first ship always fits.
  A ship lies on the free cell farthest from the others, deep enough at the current tide.
- **Queue:** `request_pilot()`, then `departure_queue()` orders by priority (distress, tide-dependent,
  ordered ahead, FCFS), then by pilot request time. `step(now)` reports ships over 24 h in the Western Scheldt.
- `choose_anchorage(pool, loa, draught, ...)` applies the type rules of regs §11.3 (dangerous goods with
  signals: Wielingen Noord only; tide-dependent T ≥ 14 m: Wielingen Zuid; ...).
- Routes never pass through an anchorage node, only start or end there.
- A ship that finds no pilot free at a pilot change waits off the fairway at the nearest anchorage within 5 km that
  takes it (the rules above) and that it can sail from at high water, else where it is (`engine.off_fairway_node`).
  Until 27 November 2026 deep ships out of the Terneuzen lock were put on Zuid Everingen, too shallow for them, and
  stayed there with their pilot until the end of the run.
- Not yet placed: Liefkenshoek, Meestoof, Oosterweel, Rede van Antwerpen (positions needed from the NtM).

### 6.7 Depths in the docks and the Zeeschelde

`py src/environment/fetch_port_soundings.py` downloads the port authority's sounded bed levels (`gepeilde_diepte`
ImageServer, m TAW, exported at 5 m) to `data/charts/antwerp_port_soundings_taw.tif`. Every cell the raster covers
takes the median bed level within 25 m of its centre, converted to depth below LAT at its gauge (depth_source
`port_sounding`, about 10,300 cells). This replaces the nominal dock and Zeeschelde depths. Those were a median
1.7 m too deep, and up to 10 m in places. A check against the raster at random cells: median difference 0.01 m,
96 % within 1 m.

Depth sources of the water cells after a build:

| Source | Cells | Where |
|---|---|---|
| `chart_LAT` | ~46,200 | sea and Dutch Western Scheldt (Rijkswaterstaat 20 m / EMODnet) |
| `port_sounding` | ~10,300 | Antwerp docks and Zeeschelde (port soundings) |
| `nominal` | ~6,900 | canals, Dutch ports (Vlissingen, Terneuzen), corners outside the soundings |
| `berth_sounding` | ~140 | berth cells without a cell sounding: the harbour master's berth value |
| `berth_access` | ~80 | deepened so a berth's permitted draught can get in: median 1.9 m (max 6.3 m) deeper than the measured bed |
| `lock_approach` | 35 | Hansweert, Walcheren and Terneuzen approaches, which the chart shows as drying: unmeasured, to replace with real data |

Lock chambers in the berth layer (type `Sluis`) are not treated as berths.

### 6.8 Berth data from the harbour master

`py src/environment/fetch_berth_data.py` downloads the Port of Antwerp-Bruges harbour master's berth layer
(`havenmeesterkaart` MapServer, layer 58) to `data/berths/havenmeester_ligplaatsen.geojson`. The graph builder
uses it as its berth source; Zeebrugge berths are left out, and `slots_cords/` remains only as a fallback.

- **What each berth gets:** permitted draught, sounded and design depth (m TAW), minimum UKC, maximum ship
  length / beam, berth category (sea-going / inland), quay and berth type, mooring side and swing time.
- **Tankers:** the official tanker quays replace the AIS guess.
- **Depth:** berth cells take their sounded depth, converted from TAW to LAT at the nearest gauge.
- **Access guarantee:** for every 10 cm draught class, the builder finds the deepest way from the main channel
  to each berth. It counts the fixed level in the docks, mean high water on tidal water, and only locks deep
  enough for that draught. Wherever that way is shallower than the permitted draught + UKC, it is deepened to
  exactly that (depth_source `berth_access`). Locks are never deepened.
  Last build: 676 berths reachable as charted, 28 needed deepening (420 cells).
- **Simulation:** a ship fits a berth when its draught is within the permitted draught, its category and size
  are allowed, and tankers use only tanker quays.

`py src/environment/check_berth_access.py` checks the guarantee independently with the simulation's router.
Last run: all 704 berths with a permitted draught and graph cells are reachable at that draught.

### 6.9 Terminals and berths

- **`graph.graph["berths"]`**: all 914 charted berth slots, each with:
  - size: length, width and size class (seagoing, inland, small craft);
  - quay edge and graph nodes;
  - depth, and whether it is tidal or behind a lock;
  - zone;
  - AIS calls per class, and whether it is a tanker berth (166; tankers may moor only there, regs §10.5).
- **`graph.graph["terminals"][i]["resource"]`**: a `Terminal` (`src/environment/terminals.py`), with:
  - a quay line built from the berth polygons;
  - first-fit placement along the quay, keeping a 22.5 m gap to neighbouring ships;
  - STS cranes, capped at floor(LOA/45) per ship and at 9 per ship at MPET;
  - handling time;
  - head-out mooring in Deurganckdok for ships over 210 m;
  - the tide window at Noordzee S901–S905 (regs §8.10).
- **Terminal codes:** MPET is quay code 1742 (east side of Deurganckdok) and DP World Antwerp Gateway is
  1700. The schedules show this; the earlier builder had them the other way round.
- **Mooring and unmooring times** come from AIS (`src/data/port_infrastructure.py`,
  `mooring_minutes(loa, kind, area)`).

### 6.10 Tides and wind surge

```bash
py src/environment/fetch_tide_data.py   # 2 years of 10-min water levels (Rijkswaterstaat, 11 gauges
                                        # Westkapelle -> Antwerpen) + hourly KNMI wind/pressure (Vlissingen)
py src/environment/fit_tide.py          # -> data/tides/tide_model.pkl (~15 min)
py src/environment/antwerp_port.py --no-browser   # rebuild: tide gauges on the nodes, lock sills to LAT
```

`fit_tide.py` fits per gauge a harmonic tide (UTide, ~68 constituents incl. the shallow-water
overtides), the gauge's LAT (lowest of 19 years of predicted tide, so tide heights and chart depths
share a datum), and a surge model (water level minus tide explained by 48 h of wind stress and
air pressure, rest as AR(1) noise); plus an hourly wind Markov chain (Beaufort class x 8 directions)
to drive the surge in the simulation. `src/environment/tide.py` gives levels in m above LAT:

```python
from tide import TideModel, node_level, tidal_window
model = TideModel.load()
levels = model.levels(times, weather)            # per gauge: tide + surge (weather: hourly, or None)
weather = model.sample_weather("2026-11-01", 24 * 14, rng)
ok = tidal_window(G, path, model, departures, speed_kn=12, draught_m=15.5, ukc_m=1.55)
```

Tidal graph nodes interpolate between the two gauges either side of them (`tide` attribute);
basins behind locks keep a fixed level (`basin`, `tide.BASIN_LEVELS_NAP_M`).

### 6.11 Tidal currents

`src/environment/currents.py` derives the along-river current from the tide by continuity: the flow
through a cross-section is the water needed to raise or lower everything upstream (wet surface x
dh/dt, from the graph's cells and the tide model), divided by the wet cross-section, plus the
tidal storage above Hoboken (Upper Sea Scheldt, Rupel), which fills with a lag behind Antwerp.
Calibration (`data/tides/current_calibration.json`):

- **Zeeschelde** (Bath to Hoboken): on the Flemish current atlas (`fit_currents_atlas.py`;
  Stroomatlas Zeeschelde, Flanders Hydraulics Research 2022, WL rapporten 18_085_1, SCALDIS model).
  `data/tides/zeeschelde_stroomatlas.csv` holds the fairway speed (95th percentile of the vectors)
  of every half-hourly map for spring and neap tides. One scale per atlas section
  (Prosperpolder–Boudewijnsluis, Boudewijnsluis–Antwerpen, Antwerpen–Hoboken), the storage above
  Hoboken (bounded by the area of that water, 5–25 km²) and its lag are fitted. The scales also
  correct the graph's cross-sections, which are too narrow up the river.
- **Western Scheldt**: on AIS (`fit_currents.py`: within each passage, speed over the ground vs the
  modelled current).
- **SOG response**: AIS also shows that in the Zeeschelde ships' speed over ground swings much less
  than the current (pilots take back part of a fair or foul tide); `fit_currents.py` measures the
  share (`sog_response`), and the simulation adds the current times that share to a ship's speed.

```bash
py src/environment/fit_currents_atlas.py                    # Zeeschelde from the atlas
py src/environment/fit_currents.py --plot currents.png      # then Western Scheldt + SOG response
```

```python
from currents import CurrentModel
field = CurrentModel(G, model).compute(times, weather)          # m/s per 500 m slice, + = flood
field.speed_over_ground(G, u, v, i_time, stw_kn=12)            # kn over the ground on edge u -> v
ok = tidal_window(G, path, model, departures, 12, 15.5, 1.55, currents=CurrentModel(G, model))
```

### 6.12 Arrays for the step loop

`cache/antwerp_scheldt_graph.arrays.npz` (`src/environment/fast_graph.py`) holds the graph as numpy arrays
(node fields and CSR adjacency):

```python
from fast_graph import FastGraph, PassabilityCache
fg = FastGraph.load(A.DEFAULT_OUTPUT.with_suffix(".arrays.npz"), graph).bind_tide(tide_model)
level = fg.levels(tide_model.levels(times))[k]          # every node, m above LAT
path = fg.route(a, b, draught_m, ukc_m, loa_m, beam_m, level=level)
fine = CG.refine(graph, C, cpath, a, b, draught_m, ukc_m, loa_m, beam_m, fast=fg, level=level)
```

- **Routing** follows the same rules as `find_route` and gives the same paths, but takes 20–110 ms instead of 0.5–3 s.
- **Water levels** at every node for 48 times take 16 ms.
- **Passability masks**: `PassabilityCache` keeps one per step and draught class.

## 7. Simulation and Agents

### 7.1 Agent modules

The agents are in `src/agents/`:

| Module | What it does |
|---|---|
| `ship.py` | One `Ship` class for both levels. Derived flags from regs §2 (pilot, ULCV, marginal, tide-dependent, oversized by zone, IMO2 gas, boatmen, tugs needed). A state machine (sail → pilot station → VTS → anchorage / boarding → sailing → lock → mooring → berth → departure → exit) with timers. Minutes per state are kept for the KPIs. |
| `generator.py` | Containers replayed from the schedule (`--containers replay`, default): TEU gives dimensions, call size and cranes; the AIS schedule delay is optional; ships enter 8 h before berthing at a sea source. Or (`--containers nhpp`) a Poisson process fitted to the schedule: 9.8 calls/day × weekday factor × hour-of-day factor (Brussels time) × a daily gamma factor (shape 23.6) for the bunching of liner calls, each arrival one schedule line drawn at random (TEU, terminal, time at berth); `--container-rate` scales it, `--no-bunching` drops the daily factor; runs can lie outside the schedule's dates. A container's TEU-drawn draught is capped at what its terminal's quay allows. Background traffic is a non-homogeneous Poisson process per class and source, from `entry_probabilities`, with bootstrapped AIS ships and destinations.  Ships entering from or leaving to a canal behind a lock (Schelde-Rijn, Zuid-Beveland, Albert) are redrawn until they fit its largest chamber. |
| `movement.py` | Ships as hulls: a centre line along the route over the ship's length, with its real beam, so ships can be longer and wider than the cells. Two hulls must stay (B1 + B2) / 2 + 20 % of the wider beam apart, less what they can shift sideways inside their lanes ((lane − B) / 2 each): in full when they keep opposite sides of the lane (meeting, or overtaking on the other's port side), only the difference when they keep the same side (one behind the other), so a ship cannot sail into the one ahead and at most two fit abreast. A ship standing off its centre line to pass is drawn there (`lateral_m`). Two-phase moves are resolved by priority, checking the swept hull. Speed is the JA22 planning speed plus current, capped by the cell's limit. The encounter rules of regs §6 and the 3 nm spacing are applied. Blocked ships detour round the other hulls (head-on: the lower-ranked ship gives way); a deadlock with no detour is let through after an hour. |
| `vts.py` | The simple VTS: first come first served, tide-dependent ships first. A ship is cleared when its route exists (planned for the run's lowest water, else the lowest water of the next 7 h, else the level now; to a sea exit draught-checked only up to the pilot station), the tide holds along it leaving now and 60 min later, a pilot (two for the largest ships) for its first pilot stretch and a pilot boat are free, pilots can be booked for its later stretches (never for a time before now), and its berth or quay has room (the destination is chosen once per round). Otherwise it is sent to an anchorage (regs §11), again at later rounds if none could be reached. This is the engine's side; the order of clearance and what a ship not cleared does are the strategy's (VTS strategies above; the baseline reserves nothing and optimises nothing). See docs/MODEL.md §9 for why the queue used to jam. |
| `services.py` | Pools with fleet sizes from the repo: 42 tugs (`tugs.csv`) at the AIS tug bases, plus the tugs AIS saw at Vlissingen, Terneuzen and Zeebrugge; 8 pilot boats (`pilots_mdk.csv`); 42 boatmen crews (`pilots_brabo.csv`, the Brabo boats). The repo has no pilot count, so pilots per zone = 1.25 × the AIS peak demand (`PILOT_DEMAND`) × (1 + return time / time on board): 16 sea, 42 river, 21 dock. |

### 7.2 Fairway lanes

By default (`routing: lanes`, a choice on the setup page, `--routing` on the command line) ships on the
river hold the starboard side of the buoyed fairway and follow it, instead of the shortest path
(`src/environment/lanes.py`): sea-going ships the middle of their starboard half, ULCVs and
tide-dependent ships a little more towards the middle, inland craft at or beyond the starboard edge
(out of the main fairway). Inland craft and small sea-going ships (80 m or less, no compulsory pilot)
also use the buoyed side channels of the Western Scheldt (Schaar van de Spijkerplaat, Everingen, Zuid
Everingen, Middelgat, Vaarwater langs Hoofdplaat / de Paulinapolder) where they are deep enough,
keeping to the starboard side there; larger ships keep out of them. `routing: shortest` keeps the
shortest path with only a keep-right preference. The viewer draws the lateral buoys, every buoyed
channel (main route, side channels, secondary channels at sea) and the two main-fairway lanes
("Buoyed fairway and lanes" layer).

### 7.3 Traffic rules in movement

Implemented in `movement.py`.

- **Right of way:**
  1. ships in distress;
  2. an oversized ship in a regulated stretch;
  3. in the docks, a dock-oversized ship, then the main waterway over side docks and lock exits (regs §2.5, §10.2);
  4. on the river, the fairway over ships crossing or entering it (regs §5.2);
  5. then the VTS order.
- **Overtaking:** refused where a regulated stretch bans it (Sardijngeul, IMO2, Walsoorden; regs §6). On the river, in the
  docks and canals it is allowed only on the other ship's port side (regs §5.4); detours keep off its starboard side.
  Refusals are logged as `overtake_denied`.
- **Two river pilots** for LOA ≥ 340 m or B ≥ 51 m, and for LOA ≥ 300 m or B ≥ 45 m on a voyage through a lock (regs §8.8).

### 7.4 Traffic handling

- Ships queuing for a lock or moored at a berth are off the route cells.
- **Passing:** whether two ships can pass follows from their beams and lane widths (see `movement.py`). Two barges pass in one 50 m lane; two ULCVs need two lanes between them.
- **Wide ships** are routed only over cells with room for half their beam on each side (`src/environment/clearance.py`, distance to the edge of the water). If no such route exists they take the narrow one, logged as `narrow_route`.
- **Deadlocks:** two ships in a head-on or crossing deadlock with no way round pass after an hour (logged as `squeeze_past`).
- A ship held by an encounter rule for an hour is let through (logged as `encounter_rule_overridden`).

### 7.5 ULCVs

ULCVs are container ships ≥ 350 m or ≥ 51 m wide (regs §8.9, §8.11, JA22).

- **Already applied:** 2 river pilots, 3 / 2 tugs, an exclusive lock chamber, the wind limits, and the encounter and
  3 nm rules.
- **Lock empty from CP:** when the VTS clears a ULCV through a lock, the deepest chamber that fits is reserved from its
  ETA at CP (or 1 h before the lock if its route does not pass CP). No other ship enters it from then on
  (`lock_reserved`).
- **Lock traffic held:** while a ULCV under way passes within 5 km of the river side of Zandvliet, Berendrecht,
  Terneuzen or Hansweert, ships leaving those locks towards the river wait inside (`held_for_ulcv`,
  `released_after_ulcv`).
- **Fallback berth:** a ULCV whose terminal has no suitable free quay goes to the first of Noordzee, Europa, MPET or
  DP World Gateway that has one (`fallback_berth`).

### 7.6 Weather

Implemented in `src/environment/weather.py` and `src/agents/weather_gates.py`.

- **Source:** hourly wind, gusts, pressure and visibility. Each simulated day is a real KNMI Vlissingen day from the
  same season (block bootstrap); `--weather replay` uses the observed dates where the record covers them.
- **Surge:** the wind drives the tide model's surge, so storms change the water level.
- **Gates of regs §9, checked by the VTS before clearing a ship:**
  - visibility < 1,000 m: marginal ships don't start;
  - IMO2 gas tankers need 1,000 m at sea and 2,000 m on the river;
  - ULCV: > 5 Bft for a voyage through a lock; > 6 / > 7 Bft arriving / leaving a tidal terminal, holding until ETA + 3 h;
  - T ≥ 12.5 m may not leave Everingen / Put van Terneuzen at ≥ 7 Bft;
  - cruise ships at the locks: max 7 / 6 Bft by length.
- **Assumed thresholds** (the regulations give none):
  - all sea-going traffic stops at ≥ 9 Bft;
  - no pilot boarding at sea at ≥ 8 Bft, except ships shore-based pilotage can take (LOA ≤ 175 m, T ≤ 8 m);
  - speed at most 8 kn below 1,000 m visibility and 5 kn below 500 m;
  - STS cranes stop in gusts over 20 m/s;
  - one extra tug for ships ≥ 200 m at ≥ 6 Bft.

### 7.7 Infeasible voyages

- A ship too deep for the northern sea exit uses another sea exit.
- A deep arrival from the north boards at Wandelaar.
- A voyage impossible even at high water is removed and logged (`infeasible`; counted in the summary).

## 8. VTS Strategies

### 8.1 Available strategies

What the VTS decides (the order of clearance, where a ship waits, speeds under way, locks, quay positions) is a
strategy (`src/strategies/`, API in `docs/VTS_API.md`), chosen on the setup page or with `--vts NAME` and
`--vts-option KEY=VALUE` (`pipeline.py`, `replicate.py`; values read as JSON, so `lookahead=false`):

- `baseline`: first come first served, the VTS the model is calibrated with (the reference);
- `local_lookahead` (S1): each resource on its own with a short look-ahead: lock balancing, look-ahead lockages,
  earliest-entry chambers, just-in-time (JIT) speeds to the locks for inland craft;
- `chain_planning` (S2, version 2 since 27 November 2026): the call chain in step. A ship is cleared whenever its
  resources are free, container ships late for their berth time first; JIT speeds to the lock entry for sea-going
  ships too; tier 3 places container ships along the quay. In screening runs it burnt 1.1 % (×1.0) and 2.0 % (×1.5)
  less fuel than the baseline, with the same time in the area. Version 1, a 6-h slot plan with buffers that every
  clearance had to fit, held ships whose resources were free (runs 201–204);
- `equilibrium_guidance` (S3) and `evolutionary_guidance` (S4): the ships' guidance game, solved by replicator
  dynamics or searched by a genetic algorithm.

Their design, options and results: `docs/strategies/port_management_strategies.md`.

To write a new strategy, start from `src/strategies/template.py` and [docs/VTS_API.md](docs/VTS_API.md);
`src/strategies/container_first.py` is a small example.

### 8.2 Comparing strategies

Strategies are compared on the same seeds, e.g. `py src/sim/replicate.py --label S2 --days 60 --warmup 15 --reps 4 --seed 2 --workers 4
--containers nhpp --no-validation --vts chain_planning` against the same command with `--vts baseline` (or the
evaluations on the setup page), by the paired differences of `src/ui/evaluations.py`. `--no-validation` leaves out
the numbers set against the AIS record (v.*), whose tracks are the largest thing a replication holds: a 60-day
replication then needs about 2 GB. On Windows the workers ask not to be run as background work (EcoQoS), which on
a hybrid CPU put them on the efficiency cores at a quarter of the speed.

## 9. Results and Viewer

### 9.1 Output files

The simulation writes `results/<run>/`:

- `events.csv`: every state change and rule event;
- `ships.csv`: one row per ship, with the minutes spent in each state and its fuel and emissions (kg: fuel, CO2,
  NOx, SOx, PM10, and the fuel by activity: sailing, manoeuvring, waiting, berth);
- `timeseries.csv`: queues, the use of pilots, tugs, boatmen and quays, and the fuel and emissions of each step;
- `positions.csv.gz`: ship positions every step: under way as (route, distance of the bow along it, sideways
  offset from the centre line, + = starboard), lying still as a node (an anchored ship at its own spot in the
  anchorage, a ship in a lock queue at its waiting place, in a lock at the lock);
- `summary.json`, with the block `emissions`: tonnes of fuel and exhaust after the warm-up, a day, by activity and
  by class, per call, and for the whole run (docs/MODEL.md §17.1, `src/sim/emissions.py`).

### 9.2 The viewer

`viewer.html` is one self-contained page (open it in a browser or from the setup page; internet for
the map tiles and chart library). To rebuild one: `py src/viz/build_viewer.py results/runs/<id>`.

- **Map window:** the ships on the map, animated (play / pause, speed, time slider; space and the arrow
  keys work too), coloured by activity or kind of ship, with anchorages, locks, terminals, pilot
  points and the simulation mesh as layers. Ships passing in one lane are drawn side by side (their recorded
  sideways offset); ships held at the same node by a resource (pilot station, port, lock waiting place,
  berth zone) are fanned out round it so each can be seen and clicked. Click a ship for its track, its state timeline and every
  event it logged. The **Statistics ↗** button opens the statistics in a separate window that follows
  the playhead (click a ship there to show it on the map):
  - **Port now:** every lock chamber (open to which side / closing / levelling / opening and the time
    left, the ship going in or out, the ships inside, the queue on each side in turn order, a chamber
    kept for a ULCV), the VTS queue (in the VTS's order, where each ship waits, the check that holds it
    back, how long it has waited), each container terminal (the ships given quay, their berth slots,
    coming / mooring / at the berth / leaving, the queue for quay) and every other berth used in the run
    with the ship coming to it or lying at it. From `port_state.json.gz` (`src/sim/port_state.py`);
    runs saved before it existed show a note.
  - **Charts:** ships by activity, VTS and lock queues, water level, pilots on duty, tugs / pilot boats /
    boatmen, wind, visibility; click one to jump there.
  - **Analysis:** time in the area by phase and class, container delays against the schedule, why ships
    waited for VTS clearance, lock passages, traffic-rule events, free quay at the container terminals,
    and a searchable, sortable table of all ships (click a row to see that ship on the map).
- **Live depth:** the water over every cell at the playhead (charted depth below LAT + the water level
  there, or the basin level behind the locks), coloured by depth class; optionally the water too shallow
  for a chosen draught (+10 % under-keel clearance) in red, and the depth of a cell on hover. Runs save
  their gauge levels (`levels.csv.gz`, tide + surge); for older runs the viewer uses the astronomical tide.

Runs saved before the summary recorded the warm-up need `--warmup <days>`.

## 10. Testing and Validation

### 10.1 Tests

```bash
py -m pytest tests -m "not slow"     # the parts on their own, seconds
py -m pytest tests                   # also the short simulation runs, about 10 minutes
```

### 10.2 Validation

`src/sim/validate.py` measures the model and the AIS record in the same way and compares them:

```bash
py src/sim/validate.py observe                                    # AIS record -> results/validation/observed.json
py src/sim/validate.py compare results/replications/<id>_<label>  # a set of replications against it
```

The method, the calibration rounds and the scores are in MODEL.md §19.

## 11. Assumptions and Limitations

The full list is in MODEL.md §18.

### 11.1 Assumed values

Values still to calibrate:

- the tug table by length (except the tanker and ULCV rules, which are from the regulations);
- pilot return times;
- boarding (20 min) and pilot change (10 min);
- inland speed 8 kn;
- dock speed 5 kn where no AIS limit exists;
- lock entry and exit times.

### 11.2 Simplifications

For now:

- no STS buffer blocking;
- no weather gates;
- no reservation table;
- ships one cell wide;
- moored and lock-waiting ships are off the route cells;
- ports outside Antwerp (Vlissingen, Terneuzen) are a dwell without a berth model.

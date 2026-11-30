"""The model side of the fuel check of MODEL.md section 17.1 (the AIS-track figures are fixed), on a new run.

Window 26 Oct 01:00 to 4 Nov 00:00 UTC, the one that reproduces the documented model figures of runs 0042-0044
exactly (1,588 +- 77 t a day). The AIS figures are the table's.
"""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]          # the repository
NEW = ROOT / "results" / "replications" / (sys.argv[1] if len(sys.argv) > 1 else "val_x1.0_std_seed401") / "rep_401"
LO, HI = pd.Timestamp("2026-10-26 01:00", tz="UTC"), pd.Timestamp("2026-11-04 00:00", tz="UTC")
ROWS = {  # column: (name, AIS t a day, model 0042-0044 mean, sd of the seeds)
    "fuel_kg": ("Fuel", 1623, 1588, 77),
    "fuel_kg_sailing": ("Sailing", 708, 817, 27),
    "fuel_kg_manoeuvring": ("Manoeuvring", 75, 112, 6),
    "fuel_kg_waiting": ("Waiting", 107, 93, 18),
    "fuel_kg_berth": ("At berth", 733, 567, 37),
    "fuel_kg_cls_container": ("Container ships", 488, 671, 29),
    "fuel_kg_cls_bulk_general": ("Bulk / general cargo", 246, 222, 10),
    "fuel_kg_cls_tanker": ("Tankers", 679, 536, 69),
    "fuel_kg_cls_inland_cargo": ("Inland cargo", 86, 81, 2),
    "fuel_kg_cls_inland_tanker": ("Inland tankers", 72, 62, 1),
    "fuel_kg_cls_passenger": ("Passenger ships", 52, 16, 3),
}
ts = pd.read_csv(NEW / "timeseries.csv", usecols=["time", *ROWS], parse_dates=["time"])
w = ts[(ts.time >= LO) & (ts.time < HI)]
days = len(w) * 5 / 1440
print(f"{NEW.parent.name}, seed 401, {LO:%d %b %H:%M} to {HI:%d %b %H:%M}: {days:.2f} days\n")
print(f"{'':22s} {'AIS':>6s} {'0042-44':>14s} {'ratio':>6s} {'new':>6s} {'ratio':>6s} {'new-old, sd':>12s}")
for c, (name, ais, old, sd) in ROWS.items():
    new = w[c].sum() / 1000 / days
    print(f"{name:22s} {ais:6.0f} {old:7.0f} ± {sd:4.0f} {old / ais:6.2f} {new:6.0f} {new / ais:6.2f} {(new - old) / sd:+12.1f}")

"""Jamming and the river-pilot shortage, per run: ships stuck at the pilot change (the Terneuzen / Zuid Everingen bug fixed
on origin/marek, 82d6ddd9), river pilots busy against the pool, ships waiting for clearance, ships in the area.

py results/analysis/jamming.py  ->  results/analysis/jamming_per_run.csv, results/analysis/jamming.png
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

R = Path(__file__).resolve().parents[1] / "replications"
OUT = Path(__file__).resolve().parent
RIVER_POOL = 51
STUCK_MIN = 360            # longer than this in the pilot-change state: stuck (a normal change takes minutes)
DAYS = 60

RUNS = {  # load -> [(label, folder)]
    "x1.5": [("baseline 203", "203"), ("S1", "x1.5-baseline-S1-seeds2-5-local_lookahead"), ("S2 old", "204"),
             ("S2 new", "208"), ("S3 base", "S3-Eval-x1.5-baseline"), ("S3", "S3-Eval-x1.5-equilibrium_guidance"),
             ("S4 base", "S4-Eval-1.5-baseline"), ("S4", "S4-Eval-1.5-evolutionary_guidance")],
    "x1.0": [("baseline 201", "201"), ("S1", "base-x1.0-baseline-S1-seeds2-5-local_lookahead"), ("S2 old", "202"),
             ("S3 base", "S3-Eval-baseline"), ("S3", "S3-Eval-equilibrium_guidance"),
             ("S4 base", "S4-Eval-1.0-Retry-baseline"), ("S4", "S4-Eval-1.0-Retry-evolutionary_guidance")],
}


def stuck_curve(ships, t_days):
    """Ships lying in the pilot-change state at each time (a ship's spell is taken as the last min_pilot_change minutes
    before the end for the unfinished, before end_min for the finished)."""
    s = ships[ships.min_pilot_change > STUCK_MIN]
    end = np.where(s.finished == True, s.end_min, DAYS * 1440.0)  # noqa: E712
    start = end - s.min_pilot_change.to_numpy()
    t = t_days * 1440.0
    return ((start[None, :] <= t[:, None]) & (t[:, None] < end[None, :])).sum(axis=1), s


rows, curves = [], {}
for load, runs in RUNS.items():
    for label, folder in runs:
        for rep in sorted((R / folder).glob("rep_*")):
            seed = int(rep.name[4:])
            ts = pd.read_csv(rep / "timeseries.csv")
            sh = pd.read_csv(rep / "ships.csv")
            day = ts.t.to_numpy() / 1440.0
            n_stuck, st = stuck_curve(sh, day)
            ships = ts.ships.to_numpy()
            pr = ts.pilots_busy_river.to_numpy()
            wc = ts.n_wait_clearance.fillna(0).to_numpy()
            mid = (day >= 25) & (day < 40)
            end = day >= 57
            terneuzen = st.source.str.contains("terneuzen") | st.destination.str.contains("terneuzen")
            rows.append({
                "load": load, "run": label, "folder": folder, "seed": seed,
                "ships_day25_40": ships[mid].mean(), "ships_day57_60": ships[end].mean(),
                "growth_pct": 100 * (ships[end].mean() / ships[mid].mean() - 1),
                "river_busy_mean_after_wu": pr[day >= 15].mean(),
                "river_share_time_saturated": float((pr[day >= 15] >= RIVER_POOL - 2).mean()),
                "wait_clearance_day57_60": wc[end].mean(), "wait_clearance_day25_40": wc[mid].mean(),
                "stuck_ships_total": len(st), "stuck_terneuzen_share": float(terneuzen.mean()) if len(st) else np.nan,
                "stuck_at_end": int(n_stuck[-1]), "stuck_mean_after_wu": n_stuck[day >= 15].mean(),
                "stuck_pilot_days": st.min_pilot_change.sum() / 1440.0,
                "river_busy_minus_stuck_mean": (pr - n_stuck)[day >= 15].mean(),
            })
            curves[(load, label, seed)] = (day, ships, pr, n_stuck, wc)

df = pd.DataFrame(rows)
df.to_csv(OUT / "jamming_per_run.csv", index=False)
pd.set_option("display.width", 250)
cols = ["run", "seed", "ships_day25_40", "ships_day57_60", "growth_pct", "river_busy_mean_after_wu",
        "river_share_time_saturated", "stuck_ships_total", "stuck_at_end", "stuck_pilot_days",
        "river_busy_minus_stuck_mean", "wait_clearance_day57_60"]
for load in RUNS:
    print(f"\n===== {load}")
    print(df[df.load == load][cols].round(2).to_string(index=False))

# correlation at x1.5: does stuck count explain the jam?
x = df[df.load == "x1.5"]
print("\ncorr(stuck_at_end, growth_pct) x1.5:", round(np.corrcoef(x.stuck_at_end, x.growth_pct)[0, 1], 2))
print("corr(river_busy_mean, growth_pct) x1.5:", round(np.corrcoef(x.river_busy_mean_after_wu, x.growth_pct)[0, 1], 2))
print("corr(river_busy_minus_stuck, growth_pct) x1.5:", round(np.corrcoef(x.river_busy_minus_stuck_mean, x.growth_pct)[0, 1], 2))

# figure: x1.5, baseline 203 vs S2 new 208, every seed
fig, ax = plt.subplots(3, 4, figsize=(16, 9), sharex=True)
for j, seed in enumerate((2, 3, 4, 5)):
    for label, c in (("baseline 203", "C0"), ("S2 new", "C3"), ("S1", "C2")):
        if ("x1.5", label, seed) not in curves:
            continue
        day, ships, pr, n_stuck, wc = curves[("x1.5", label, seed)]
        k = 288  # one day of 5-min steps
        sm = lambda v: pd.Series(v).rolling(k, min_periods=1).mean().to_numpy()
        ax[0, j].plot(day, sm(ships), c, label=label)
        ax[1, j].plot(day, sm(pr), c)
        ax[1, j].plot(day, n_stuck, c, ls=":")
        ax[2, j].plot(day, sm(wc), c)
    ax[1, j].axhline(RIVER_POOL, color="k", lw=0.8)
    ax[0, j].set_title(f"x1.5 seed {seed}")
ax[0, 0].set_ylabel("ships in area (1-day mean)")
ax[1, 0].set_ylabel("river pilots busy (solid)\nstuck at pilot change (dotted)")
ax[2, 0].set_ylabel("waiting for clearance")
for a in ax[2]:
    a.set_xlabel("day")
ax[0, 0].legend()
fig.tight_layout()
fig.savefig(OUT / "jamming.png", dpi=110)

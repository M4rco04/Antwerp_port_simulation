"""Paired one-seed comparison of a validation run with the reference set (0031_stay-week, seed 401).

Scores as MODEL.md section 19: a number agrees when |z| <= 2 or |rel| <= its tolerance (validate.compare); with one
seed the model has no standard error, so only the record's is used, for the old and the new run alike. The mean
difference is the mean of |model - record| / record, capped at 1.
"""
import json
import math
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]          # the repository
sys.path.insert(0, str(ROOT / "src" / "sim"))
from validate import label  # noqa: E402

NEW = ROOT / "results" / "replications" / (sys.argv[1] if len(sys.argv) > 1 else "val_x1.0_std_seed401")
REF = ROOT / "results" / "replications" / "0031_stay-week"
SEED = 401
OBS = {"v.": json.loads((ROOT / "results/validation/observed_insample_wide.json").read_text())["numbers"],
       "h.": json.loads((ROOT / "results/validation/observed_holdout.json").read_text())["numbers"]}

new = pd.read_csv(NEW / "replications.csv")
ref = pd.read_csv(REF / "replications.csv")
n1 = new[new.seed == SEED].iloc[0]
r1 = ref[ref.seed == SEED].iloc[0]


def judge(value, o, tol, se_m=None):
    se = math.sqrt((se_m or 0.0) ** 2 + (o["se"] or 0.0) ** 2)
    diff = value - o["value"]
    rel = diff / o["value"] if o["value"] else math.nan
    z = diff / se if se > 0 else math.inf
    return (abs(z) <= 2.0 or (not math.isnan(rel) and abs(rel) <= tol)), rel


rows = []
for prefix in ("v.", "h."):
    for col in [c for c in new.columns if c.startswith(prefix)]:
        k = col[len(prefix):]
        o = OBS[prefix].get(k)
        if not o or pd.isna(n1.get(col)):
            continue
        group, what, unit, kind, tol = label(k)
        nv = float(n1[col])
        rv = float(r1[col]) if col in ref.columns and not pd.isna(r1.get(col)) else math.nan
        ok_n, rel_n = judge(nv, o, tol)
        ok_r, rel_r = judge(rv, o, tol) if not math.isnan(rv) else (None, math.nan)
        x = ref[col].dropna().to_numpy(dtype=float) if col in ref.columns else []
        ok_5 = None
        if len(x) > 1:
            ok_5, _ = judge(float(x.mean()), o, tol, float(x.std(ddof=1) / math.sqrt(len(x))))
        rows.append(dict(window="fitted" if prefix == "v." else "held out", number=k, group=group,
                         what=f"{what}{', ' + unit if unit else ''}", kind=kind, tol=tol, record=o["value"],
                         ref401=rv, new401=nv, ok_ref=ok_r, ok_new=ok_n, ok_ref5=ok_5, rel_ref=rel_r, rel_new=rel_n))
t = pd.DataFrame(rows)
t.to_csv(NEW / "validation_vs_0031_seed401.csv", index=False)

cap = lambda s: s.abs().clip(upper=1.0)  # noqa: E731
print(f"new: {NEW.name} (code {n1.get('code', '?')}), reference: {REF.name} seed {SEED}\n")
for w, g in t.groupby("window", sort=False):
    both = g[g.ok_ref.notna()]
    print(f"{w}: {len(g)} numbers; agree  old seed {SEED} {int(both.ok_ref.sum())} of {len(both)}"
          f" | new seed {SEED} {int(g.ok_new.sum())} of {len(g)}"
          f" | old 5 seeds {int(g.ok_ref5.fillna(False).sum())} of {int(g.ok_ref5.notna().sum())};"
          f" mean diff. old {100 * cap(both.rel_ref).mean():.1f} % new {100 * cap(g.rel_new).mean():.1f} %")
    for kind, title in (("E", "emergent"), ("C", "calibrated"), ("I", "input")):
        gk = g[g.kind == kind]
        bk = gk[gk.ok_ref.notna()]
        print(f"    {title:10s} old {int(bk.ok_ref.sum())} of {len(bk)}   new {int(gk.ok_new.sum())} of {len(gk)}")
    flips = g[g.ok_ref.notna() & (g.ok_ref != g.ok_new)]
    for r in flips.itertuples():
        print(f"    {'now agrees ' if r.ok_new else 'now DIFFERS'} [{r.kind}] {r.what}: record {r.record:.3g},"
              f" old {r.ref401:.3g} ({100 * r.rel_ref:+.0f} %), new {r.new401:.3g} ({100 * r.rel_new:+.0f} %)")
    still = g[(g.ok_new == False) & (g.ok_ref == False)]  # noqa: E712
    for r in still.itertuples():
        print(f"    differs in both [{r.kind}] {r.what}: record {r.record:.3g},"
              f" old {r.ref401:.3g} ({100 * r.rel_ref:+.0f} %), new {r.new401:.3g} ({100 * r.rel_new:+.0f} %)")
    print()

g = t[(t.window == "fitted") & t.ok_ref.notna()].copy()
g["move"] = (g.new401 - g.ref401) / g.record.where(g.record != 0)
g = g.reindex(g.move.abs().sort_values(ascending=False).index)
print("largest moves, fitted days (new - old) / record:")
for r in g.head(15).itertuples():
    print(f"  {100 * r.move:+6.1f} %  [{r.kind}] {r.what}: record {r.record:.3g}, old {r.ref401:.3g}, new {r.new401:.3g}")

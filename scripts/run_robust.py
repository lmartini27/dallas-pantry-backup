"""Bracket the answer with optimistic / baseline / pessimistic rider assumptions.

A route-planner can differ from this model by a few minutes (walking speed, transfer buffers), and a
minute can flip whether a rider catches a bus. So each (origin, destination, departure) is classified:
  ROBUST    feasible even under pessimistic assumptions (slow walker, short max walk, longer buffers)
  POSSIBLE  feasible only under baseline/optimistic assumptions
  NO        infeasible even under optimistic assumptions
A 'definite near-miss' is NO under optimistic assumptions but within --miss minutes of the cutoff.

    python3 scripts/run_robust.py --gtfs data/dart_gtfs --pantries data/pantries.csv --date 2026-12-01
"""
import argparse, sys
from datetime import date
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import pandas as pd
from pantrynet import gtfs, robust

ap = argparse.ArgumentParser()
ap.add_argument("--gtfs", default=str(ROOT / "data" / "dart_gtfs"))
ap.add_argument("--pantries", default=str(ROOT / "data" / "pantries.csv"))
ap.add_argument("--date", default="2026-12-01")
ap.add_argument("--miss", type=float, default=30.0)
ap.add_argument("--tag", default="", help="suffix for output files, e.g. _close or _m30")
a = ap.parse_args()

P = pd.read_csv(a.pantries)
net = gtfs.load_gtfs(a.gtfs, date.fromisoformat(a.date))
sc, cov, pairs, _ = robust.run(net, P, miss=a.miss)
(ROOT / "outputs").mkdir(exist_ok=True)
sc.to_csv(ROOT / "outputs" / f"robust_scenarios{a.tag}.csv", index=False)
print("\nShare of departure times with >=1 backup (ROBUST = even under pessimistic assumptions):")
print(cov.sort_values('origin').round(2).to_string(index=False))

dn = pairs[(~pairs.possible) & (pairs.n_definite_near_miss > 0)].sort_values("best_slack_optimistic", ascending=False)
print(f"\nDEFINITE near-misses (miss the cutoff even under optimistic assumptions, within {a.miss:.0f} min):")
print(dn.round(1).to_string(index=False) if len(dn) else "  none")
fragile = pairs[pairs.possible & ~pairs.robust]
print("\nFRAGILE pairs (work only if the rider walks fast / connections are tight):")
print(f"  {len(fragile)} pairs (full list in the robust_pairs CSV in outputs/)")
print(fragile[["origin", "dest"]].head(25).to_string(index=False) if len(fragile) else "  none")
cov.to_csv(ROOT / "outputs" / f"robust_coverage{a.tag}.csv", index=False)
pairs.to_csv(ROOT / "outputs" / f"robust_pairs{a.tag}.csv", index=False)

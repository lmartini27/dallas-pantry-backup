"""Compare model arrival times with DART trip-planner times (data/validation_trips.csv).

    python3 scripts/validate_trips.py --gtfs data/dart_gtfs --pantries data/pantries.csv --date 2026-12-01

error = model - planner (minutes). Negative = model earlier, positive = model later.
Planner times are the planner's *first* itinerary (usually, not always, the earliest arrival), so a model
that is earlier by a few minutes is not necessarily wrong; a model that is LATER is missing a connection.
"""
import argparse, sys
from datetime import date
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import pandas as pd
from pantrynet import gtfs, csa

ap = argparse.ArgumentParser()
ap.add_argument("--gtfs", default=str(ROOT / "data" / "dart_gtfs"))
ap.add_argument("--pantries", default=str(ROOT / "data" / "pantries.csv"))
ap.add_argument("--trips", default=str(ROOT / "data" / "validation_trips.csv"))
ap.add_argument("--date", default="2026-12-01")
a = ap.parse_args()


def mins(s):
    h, m = str(s).split(":"); return int(h) * 60 + int(m)


def hm(m):
    if m > 1e8:
        return "never"
    t = int(m)  # truncate, like a timetable (16:33:40 shows as 16:33)
    return f"{t // 60:02d}:{t % 60:02d}"


P = pd.read_csv(a.pantries).set_index("pantry_id")
T = pd.read_csv(a.trips, dtype=str)
net = gtfs.load_gtfs(a.gtfs, date.fromisoformat(a.date))
SETS = {"baseline": csa.Params(), "fast": csa.Params(walk_kmh=5.5, detour=1.15, max_walk_km=1.2, transfer_min=3, foot_buffer_min=0.5),
        "slow": csa.Params(walk_kmh=3.6, detour=1.35, max_walk_km=0.6, transfer_min=5, foot_buffer_min=2.0)}
routers = {k: csa.Router(net, v) for k, v in SETS.items()}

rows = []
for t in T.itertuples():
    if t._2 not in P.index or t.to not in P.index:
        print(f"skip trip {t.trip}: pantry id not in {a.pantries}"); continue
    A, B = P.loc[t._2], P.loc[t.to]
    dep, plan = mins(t.leave_after), mins(t.planner_arrive)
    row = {"trip": t.trip, "route": f"{t._2}->{t.to}", "leave": t.leave_after, "planner": t.planner_arrive}
    for k, r in routers.items():
        arr = r.arrival_at((A.lat, A.lon), dep, (B.lat, B.lon))
        row[f"{k}_arrive"] = hm(arr); row[f"{k}_err"] = round(arr - plan, 1) if arr < 1e8 else float("nan")
    rows.append(row)
R = pd.DataFrame(rows)
print(R.to_string(index=False))
out = ROOT / "outputs"; out.mkdir(exist_ok=True)
R.to_csv(out / "validation_results.csv", index=False)
print("\nSummary (error = model - planner, minutes; negative = model earlier):")
for k in SETS:
    e = R[f"{k}_err"].dropna()
    print(f"  {k:9s} n={len(e)}  mean={e.mean():+.1f}  median={e.median():+.1f}  mean|err|={e.abs().mean():.1f}  within 5 min={((e.abs() <= 5).mean()*100):.0f}%  "
          f"later than planner by >5 min: {(e > 5).sum()}  earlier by >5 min: {(e < -5).sum()}")

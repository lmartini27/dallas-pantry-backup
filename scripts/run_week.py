"""Run the backup analysis for every weekday of one week, so results cover any day, not one Tuesday.

    python3 scripts/run_week.py                                # next Mon-Sat from today, cutoff = close - 30 min
    python3 scripts/run_week.py --start 2026-12-07 --cutoff 0 --tag _close
    python3 scripts/make_guides.py                             # then turn the results into one page per pantry

For each weekday it picks the next date on/after --start, skips ahead a week if that date looks like a holiday
schedule in DART's feed, builds that day's pantry list (week-of-month rules applied), and runs the
optimistic / baseline / pessimistic bracketing. Outputs go to outputs/week{tag}/:
  coverage.csv     day, date, origin, share_robust_backup, share_possible_backup
  per_departure.csv  day, origin, depart, n_robust, n_possible   (which times of day have no backup)
  guide.csv        one row per (day, origin, backup): departure times that work, arrival, route, cutoff
  pairs.csv        pair summary incl. definite near-misses
  pantries_<Day>.csv  the pantry list used for each day
Rerun whenever DART publishes a new schedule or a pantry's hours change.
"""
import argparse, subprocess, sys
from datetime import date, timedelta
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import pandas as pd
from pantrynet import gtfs, robust

DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
ap = argparse.ArgumentParser()
ap.add_argument("--gtfs", default=str(ROOT / "data" / "dart_gtfs"))
ap.add_argument("--hours", default=str(ROOT / "data" / "pantry_hours.csv"))
ap.add_argument("--start", default=date.today().isoformat(), help="first date to consider (YYYY-MM-DD)")
ap.add_argument("--days", default="Mon,Tue,Wed,Thu,Fri,Sat")
ap.add_argument("--cutoff", type=float, default=30.0, help="assumed minutes before close that intake stops, where not published")
ap.add_argument("--exclude", default="appointment")
ap.add_argument("--miss", type=float, default=30.0)
ap.add_argument("--tag", default="")
ap.add_argument("--no-routes", action="store_true", help="skip itinerary text (faster)")
a = ap.parse_args()

out = ROOT / "outputs" / f"week{a.tag}"
out.mkdir(parents=True, exist_ok=True)
G = Path(a.gtfs)
cd = pd.read_csv(G / "calendar_dates.txt", dtype=str) if (G / "calendar_dates.txt").exists() else None


def hm(m):
    t = int(m)
    return f"{t // 60:02d}:{t % 60:02d}"


def ranges(times, step=15):
    """[540, 555, 570, 600] -> '09:00-09:30, 10:00'"""
    times = sorted(times)
    if not times:
        return ""
    out_, s, p = [], times[0], times[0]
    for t in times[1:]:
        if t - p > step + 0.1:
            out_.append(hm(s) if s == p else f"{hm(s)}-{hm(p)}"); s = t
        p = t
    out_.append(hm(s) if s == p else f"{hm(s)}-{hm(p)}")
    return ", ".join(out_)


def pick_date(day, start):
    d = start + timedelta(days=(DAYS.index(day) - start.weekday()) % 7)
    for _ in range(3):
        if not gtfs.active_services(G, d):
            return None, f"DART feed has no {day} service on {d} (feed may have ended: download the new one)"
        removed = 0 if cd is None else int(((cd["date"] == d.strftime("%Y%m%d")) & (cd["exception_type"] == "2")).sum())
        if removed == 0:
            return d, None
        print(f"  {d} has {removed} service exception(s) in the feed (holiday schedule?), trying a week later")
        d += timedelta(days=7)
    return d, f"could not find a regular {day} in the feed"


def route_text(ex):
    if not ex.get("legs"):
        return ex.get("note", "")
    parts = [f"walk {ex['access_walk_min']:.0f} min"]
    for L in ex["legs"]:
        if L.get("transfer") == "foot":
            parts.append(f"walk {L.get('transfer_walk_min', 0):.0f} min")
        parts.append(f"{L['route']} at {hm(L['board_time'])} from {L['board']} to {L['alight']}")
    parts.append(f"walk {ex['egress_walk_min']:.0f} min")
    return " > ".join(parts)


start = date.fromisoformat(a.start)
cov_all, per_all, guide_all, pairs_all = [], [], [], []
for day in [d.strip() for d in a.days.split(",") if d.strip()]:
    d, err = pick_date(day, start)
    print(f"\n=== {day} {d or ''} ===")
    if err:
        print(" ", err); continue
    pfile = out / f"pantries_{day}.csv"
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "build_pantries.py"), "--date", d.isoformat(),
                        "--assume-checkin-before-close", str(a.cutoff), "--exclude", a.exclude,
                        "--hours", a.hours, "--out", str(pfile)], capture_output=True, text=True)
    print("  " + (r.stdout.strip().splitlines() or [""])[0])
    if r.returncode != 0:
        print(r.stdout[-1500:], r.stderr[-1500:]); continue
    P = pd.read_csv(pfile)
    if len(P) < 2:
        cov_all.append(pd.DataFrame({"day": day, "date": d, "origin": P.pantry_id, "share_robust_backup": 0.0,
                                     "share_possible_backup": 0.0}))
        print("  fewer than two pantries open: nothing to compare"); continue
    net = gtfs.load_gtfs(G, d)
    sc, cov, pairs, routers = robust.run(net, P, miss=a.miss, verbose=False)
    cov.insert(0, "date", d); cov.insert(0, "day", day); cov_all.append(cov)
    pairs.insert(0, "day", day); pairs_all.append(pairs)
    per = sc.groupby(["origin", "depart"]).agg(n_robust=("class", lambda s: int((s == "ROBUST").sum())),
                                               n_possible=("class", lambda s: int((s != "NO").sum()))).reset_index()
    per.insert(0, "day", day); per_all.append(per)
    Pi = P.set_index("pantry_id")
    for (o, dst), g in sc[sc["class"] != "NO"].groupby(["origin", "dest"]):
        rob = g[g["class"] == "ROBUST"]
        use = rob if len(rob) else g
        last = use.sort_values("depart").iloc[-1]
        arrive = last.arrive_pessimistic if len(rob) else last.arrive_optimistic
        row = {"day": day, "date": d, "origin": o, "dest": dst, "dest_name": Pi.loc[dst, "name"],
               "dest_address": Pi.loc[dst].get("address", ""),
               "class": "ROBUST" if len(rob) else "FRAGILE",
               "works_when_leaving": ranges(use.depart.tolist()), "latest_departure": hm(last.depart),
               "arrive_by_about": hm(arrive), "dest_open": hm(Pi.loc[dst, "open_min"]),
               "dest_last_checkin": hm(Pi.loc[dst, "last_checkin_min"]),
               "checkin_assumed": bool(Pi.loc[dst, "checkin_assumed"]), "dest_walkin_status": Pi.loc[dst, "walkin_status"],
               "dest_eligible_zips": Pi.loc[dst, "eligible_zips"],
               "dest_dates": "" if pd.isna(Pi.loc[dst].get("dates", "")) else Pi.loc[dst].get("dates", ""), "route": ""}
        if not a.no_routes:
            rt = routers["pessimistic" if len(rob) else "optimistic"]
            ex = rt.explain((Pi.loc[o, "lat"], Pi.loc[o, "lon"]), float(last.depart), (Pi.loc[dst, "lat"], Pi.loc[dst, "lon"]))
            row["route"] = route_text(ex)
        guide_all.append(row)
    print("  robust share by origin:", ", ".join(f"{r.origin} {r.share_robust_backup:.0%}" for r in cov.sort_values("origin").itertuples()))

if not cov_all:
    sys.exit("\nNo day could be analysed. Check the DART feed dates (scripts/fetch_and_check_dart.py) and pantry_hours.csv.")
C = pd.concat(cov_all, ignore_index=True); C.to_csv(out / "coverage.csv", index=False)
if per_all:
    pd.concat(per_all, ignore_index=True).to_csv(out / "per_departure.csv", index=False)
if pairs_all:
    pd.concat(pairs_all, ignore_index=True).to_csv(out / "pairs.csv", index=False)
pd.DataFrame(guide_all).to_csv(out / "guide.csv", index=False)
mat = C.pivot_table(index="origin", columns="day", values="share_robust_backup")
mat = mat[[x for x in DAYS if x in mat.columns]]
print("\nRobust backup share by pantry and day (blank = closed that day):")
print(mat.apply(lambda col: col.map(lambda v: "" if pd.isna(v) else f"{v:.0%}")).to_string())
print(f"\nwrote {out}  (next: python3 scripts/make_guides.py{' --tag ' + a.tag if a.tag else ''})")

"""Turn run_week.py results into one printable page per pantry, plus an overview page.

    python3 scripts/make_guides.py                 # reads outputs/week/
    python3 scripts/make_guides.py --tag _close
Writes outputs/week{tag}/guides/index.html and one <PANTRY_ID>.html per pantry. Open in a browser and print to PDF.
Every page is marked DRAFT: send it to that pantry to check before anyone relies on it.
"""
import argparse, html, sys
from datetime import date
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from pantrynet import gtfs, robust, analysis

DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
FULL = dict(zip(DAYS, ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]))
ap = argparse.ArgumentParser()
ap.add_argument("--tag", default="")
ap.add_argument("--repo", default="https://github.com/lmartini27/dallas-pantry-backup")
ap.add_argument("--gtfs", default=str(ROOT / "data" / "dart_gtfs"), help="for the nearest-stop check")
a = ap.parse_args()
W = ROOT / "outputs" / f"week{a.tag}"
out = W / "guides"; out.mkdir(parents=True, exist_ok=True)

E = lambda x: html.escape("" if pd.isna(x) else str(x))
guide = pd.read_csv(W / "guide.csv") if (W / "guide.csv").stat().st_size > 1 else pd.DataFrame()
if len(guide):  # never list a registered-clients-only pantry as a backup, even from an older guide.csv
    guide = guide[~guide["dest_walkin_status"].isin(analysis.NOT_A_DESTINATION)]
per = pd.read_csv(W / "per_departure.csv") if (W / "per_departure.csv").exists() else pd.DataFrame()
cov = pd.read_csv(W / "coverage.csv")
P = {d: pd.read_csv(f) for d in DAYS if (f := W / f"pantries_{d}.csv").exists()}
dates = cov.drop_duplicates("day").set_index("day")["date"].to_dict()


def hm(m):
    t = int(m); h, mm = divmod(t, 60)
    return f"{(h - 1) % 12 + 1}:{mm:02d} {'am' if h < 12 else 'pm'}"


def ampm(s):
    if pd.isna(s) or not str(s).strip():
        return ""
    out_ = []
    for part in str(s).split(", "):
        ends = [hm(int(x[:2]) * 60 + int(x[3:5])) for x in part.split("-")]
        out_.append(" to ".join(ends))
    return ", ".join(out_)


def gaps(day, pid):
    g = per[(per.day == day) & (per.origin == pid)] if len(per) else pd.DataFrame()
    none = sorted(g[g.n_robust == 0].depart.tolist()) if len(g) else []
    if not none:
        return ""
    s, p, parts = none[0], none[0], []
    for t in none[1:]:
        if t - p > 15.1:
            parts.append((s, p)); s = t
        p = t
    parts.append((s, p))
    return ", ".join(hm(x) if x == y else f"{hm(x)} to {hm(y)}" for x, y in parts)


def flags(r):
    f = []
    if r.checkin_assumed:
        f.append("*")
    if r.dest_walkin_status in ("unverified", "limited"):
        f.append("&dagger;")
    if r.dest_walkin_status == "registration":
        f.append("&Dagger;")
    if _dates(getattr(r, "dest_dates", "")):
        f.append("&sect;")
    return "".join(f)


def _dates(rule):
    """'2026-12-04;2027-01-22' -> sorted list of dates (blank/NaN -> [])."""
    if rule is None or pd.isna(rule) or not str(rule).strip():
        return []
    return sorted(date.fromisoformat(x.strip()) for x in str(rule).replace(",", ";").split(";") if x.strip())


def next_dates(rule, n=4):
    up = [d for d in _dates(rule) if d >= date.today()][:n]
    return ", ".join(d.strftime("%b %-d") for d in up) if up else "none listed"


CSS = """
body{font-family:Georgia,'Times New Roman',serif;color:#1b1b1b;max-width:860px;margin:24px auto;padding:0 18px;line-height:1.4}
h1{font-size:22px;margin:0 0 4px} h2{font-size:17px;margin:22px 0 6px;border-bottom:1px solid #999;padding-bottom:2px}
.addr{color:#444;margin:0 0 10px}.draft{border:2px solid #b00020;color:#b00020;padding:6px 10px;font-size:13px;margin:10px 0}
table{border-collapse:collapse;width:100%;font-size:13px}th,td{border:1px solid #bbb;padding:5px 6px;vertical-align:top;text-align:left}
th{background:#eee}.route{font-size:11.5px;color:#333}.gap{font-size:13px;color:#7a2e00;margin:6px 0}
.small{font-size:11.5px;color:#444}.fragile{font-size:12.5px;margin:6px 0}
.mat td{text-align:center;font-family:Arial,sans-serif}.mat td:first-child{text-align:left}
@media print{body{margin:0;max-width:none}a{color:inherit;text-decoration:none}h2{break-after:avoid}table{break-inside:auto}tr{break-inside:avoid}}
"""
LEGEND = ("* serving cutoff assumed (posted closing time minus a buffer), not confirmed by the pantry. "
          "&dagger; same-day walk-in service not confirmed. &Dagger; registration required; a first-time visitor may not be "
          "served the same day. &sect; open to the public only on certain dates; check the dates listed before sending anyone.")
FOOT = (f"<p class='small'>How this was made: DART's published schedule (scheduled service only, no delays) and each "
        f"pantry's posted hours. A route is listed only if it works even for a slow walker with generous transfer times; "
        f"times are checked every 15 minutes. A pantry can still run out of food or change its hours, so call ahead when "
        f"possible. Student project, not affiliated with DART or any pantry. Method and data: {E(a.repo)}. "
        f"Generated {date.today().isoformat()}.</p>")

origins = sorted({p for df in P.values() for p in df.pantry_id})
names = {}
for df in P.values():
    names.update(dict(zip(df.pantry_id, df.name)))
addrs = {}
for df in P.values():
    if "address" in df.columns:
        addrs.update(dict(zip(df.pantry_id, df.address)))

# Nearest DART stop (straight line) per pantry. A site with none within the most generous walking limit
# cannot start a trip under any assumption set, so its page says that instead of showing a 0% share.
WALK_MAX = max(p.max_walk_km for p in robust.SETS.values())
_stops = pd.read_csv(Path(a.gtfs) / "stops.txt", usecols=["stop_lat", "stop_lon"]).dropna()
coords = {}
for df in P.values():
    coords.update({r.pantry_id: (r.lat, r.lon) for r in df.itertuples()})
_sxy = list(zip(_stops.stop_lat, _stops.stop_lon))
nearest_km = {pid: min(gtfs.haversine_km(la, lo, s_la, s_lo) for s_la, s_lo in _sxy) for pid, (la, lo) in coords.items()}
no_stop = {pid for pid, km in nearest_km.items() if km > WALK_MAX}
NO_STOP_TXT = f"No DART stop within {WALK_MAX:g} km of this site in the schedule data."
SLOW_TXT = ("A slower walker may not be able to reach the first DART stop within the walking limit, "
            "so these trips depend on a faster walk.")
FAST_TXT = "These trips work only with a faster walk or tight connections."
PESS_WALK = robust.SETS["pessimistic"].max_walk_km   # the slow-walker limit (0.6 km straight-line)
share = {(r.day, r.origin): (r.share_robust_backup, r.share_possible_backup) for r in cov.itertuples()}

for pid in origins:
    b = [f"<!DOCTYPE html><html><head><meta charset='utf-8'><title>Backup options: {E(names[pid])}</title><style>{CSS}</style></head><body>",
         f"<h1>If someone leaves {E(names[pid])} without food</h1><p class='addr'>{E(addrs.get(pid, ''))}</p>",
         f"<div class='draft'>DRAFT for review by {E(names[pid])}. Please check the hours and rules below before anyone "
         f"relies on this page.</div>"]
    for day in DAYS:
        if day not in P or pid not in set(P[day].pantry_id):
            continue
        me = P[day].set_index("pantry_id").loc[pid]
        b.append(f"<h2>{FULL[day]} <span class='small'>(you are open {hm(me.open_min)} to {hm(me.close_min)}; "
                 f"schedule checked for {E(dates.get(day, ''))})</span></h2>")
        if "dates" in me.index and _dates(me.get("dates")):
            b.append(f"<p class='small'>This {FULL[day]} session is only on listed dates (next: {E(next_dates(me.get('dates')))}).</p>")
        g = guide[(guide.day == day) & (guide.origin == pid)] if len(guide) else pd.DataFrame()
        rob = g[g["class"] == "ROBUST"].sort_values("latest_departure", ascending=False) if len(g) else g
        r_sh, p_sh = share.get((day, pid), (0.0, 0.0))
        if pid in no_stop:
            b.append(f"<p>{NO_STOP_TXT}</p>")
        elif len(rob):
            b.append("<table><tr><th>Backup pantry</th><th>Works when leaving at</th><th>Getting there (for the latest time)</th>"
                     "<th>Arrive about</th><th>Stops serving</th></tr>")
            for r in rob.itertuples():
                zips = "" if str(r.dest_eligible_zips) in ("ALL", "nan") else f"<br><span class='small'>ZIPs: {E(str(r.dest_eligible_zips).replace(';', ', '))}</span>"
                if _dates(getattr(r, "dest_dates", "")):
                    zips += f"<br><span class='small'>Public only on listed dates. Next: {E(next_dates(r.dest_dates))}</span>"
                b.append(f"<tr><td><b>{E(r.dest_name)}</b>{flags(r)}<br><span class='small'>{E(r.dest_address)}</span>{zips}</td>"
                         f"<td>{E(ampm(r.works_when_leaving))}</td><td class='route'>{E(r.route)}</td>"
                         f"<td>{E(ampm(r.arrive_by_about))}</td><td>{E(ampm(r.dest_last_checkin))}{'*' if r.checkin_assumed else ''}</td></tr>")
            b.append("</table>")
        elif r_sh == 0 and p_sh > 0:
            b.append(f"<p>Departure times with a backup pantry: {r_sh:.0%} for a slow walker, {p_sh:.0%} with a faster walk. "
                     f"{SLOW_TXT if nearest_km[pid] > PESS_WALK else FAST_TXT}</p>")
        else:
            b.append("<p>No other pantry in this sample can reliably be reached in time on this day.</p>")
        fr = g[g["class"] == "FRAGILE"] if len(g) else g
        if len(fr):
            b.append("<p class='fragile'><b>Only with a fast walk or a tight connection:</b> " + "; ".join(
                f"{E(r.dest_name)}{flags(r)} (leaving at {E(ampm(r.works_when_leaving))})" for r in fr.itertuples()) + "</p>")
        gp = gaps(day, pid)
        if gp and len(rob):
            b.append(f"<p class='gap'>No reliable backup when leaving at: {gp}.</p>")
    b.append(f"<p class='small'>{LEGEND}</p>{FOOT}</body></html>")
    (out / f"{pid}.html").write_text("\n".join(b), encoding="utf-8")

# overview
mat = cov.pivot_table(index="origin", columns="day", values="share_robust_backup")
cols = [d for d in DAYS if d in mat.columns]
rows = []
for pid in mat.index:
    cells = []
    for d in cols:
        v = mat.loc[pid, d]
        pv = share.get((d, pid), (v, 0.0))[1]
        if pd.isna(v):
            cells.append("<td style='background:#f4f4f4;color:#999'>closed</td>")
        elif pid in no_stop:
            cells.append(f"<td style='background:#f4f4f4'><span class='small'>no DART stop within {WALK_MAX:g} km</span></td>")
        elif v == 0 and pv > 0:
            cells.append(f"<td style='background:hsl(0,60%,82%)'>0%<br><span class='small'>{pv:.0%} with a faster walk</span></td>")
        else:
            hue = int(120 * v)  # red (0) to green (120)
            cells.append(f"<td style='background:hsl({hue},60%,82%)'>{v:.0%}</td>")
    rows.append(f"<tr><td><a href='{E(pid)}.html'>{E(names.get(pid, pid))}</a></td>{''.join(cells)}</tr>")
idx = (f"<!DOCTYPE html><html><head><meta charset='utf-8'><title>Dallas pantry backup: weekly overview</title><style>{CSS}</style></head><body>"
       f"<h1>Can someone who leaves a pantry empty-handed reach another one in time?</h1>"
       f"<p class='addr'>Share of departure times (every 15 minutes while the pantry is open) with at least one backup pantry "
       f"reachable by DART before it stops serving, even for a slow walker. Week of {E(min(map(str, dates.values())))}.</p>"
       f"<div class='draft'>DRAFT. Most serving cutoffs are assumed; see each pantry's page.</div>"
       f"<table class='mat'><tr><th>Pantry</th>{''.join(f'<th>{d}</th>' for d in cols)}</tr>{''.join(rows)}</table>{FOOT}</body></html>")
(out / "index.html").write_text(idx, encoding="utf-8")
# remove pages left over from earlier runs for pantries not open this week (e.g. a listed-dates-only site)
for old in out.glob("*.html"):
    if old.name != "index.html" and old.stem not in origins:
        old.unlink()
        print(f"removed stale page {old.name} (not open in this week's results)")
print(f"wrote {len(origins)} pantry pages and index.html in {out}")

"""Build data/pantries.csv for ONE service weekday from data/pantry_hours.csv.

    python3 scripts/build_pantries.py --day Tue            # needs internet (Census geocoder) unless lat/lon are filled in
    python3 scripts/build_pantries.py --day Tue --assume-checkin-before-close 30
    python3 scripts/build_pantries.py --date 2026-12-12      # a specific date: also applies week-of-month rules

Optional column 'weeks' in pantry_hours.csv: which weeks of the month a row applies to, e.g. "2" (2nd Saturday),
"1;3", or "last". Blank = every week. With --day alone such rows are kept and flagged; with --date only matching rows are kept.
Optional column 'dates': for events held only on listed dates (e.g. Dallas College Community Pantry Days), a ';'-separated
list of YYYY-MM-DD. Blank = no date restriction. With --date only rows listing that date are kept; with --day alone such
rows are LEFT OUT (we cannot know which date is meant), with a note.

last_checkin: the published value if present; otherwise close time minus --assume-checkin-before-close
(default 0 = the closing time). Pantries with an assumed value are flagged in the 'checkin_assumed' column.
Geocoding results are cached in data/geocode_cache.csv. If the geocoder fails, fill lat/lon in pantry_hours.csv by hand.
"""
import argparse, json, sys, time, urllib.parse, urllib.request
from pathlib import Path
import pandas as pd
ROOT = Path(__file__).resolve().parents[1]

ap = argparse.ArgumentParser()
ap.add_argument("--day", choices=["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"])
ap.add_argument("--date", help="YYYY-MM-DD; sets --day and applies the 'weeks' column")
ap.add_argument("--assume-checkin-before-close", type=float, default=0.0)
ap.add_argument("--exclude", default="appointment", help="comma list of walkin_status values to leave out, e.g. appointment,unverified")
ap.add_argument("--hours", default=str(ROOT / "data" / "pantry_hours.csv"))
ap.add_argument("--out", default=str(ROOT / "data" / "pantries.csv"))
a = ap.parse_args()
from datetime import date as _date, timedelta as _td
DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
the_date = _date.fromisoformat(a.date) if a.date else None
if the_date:
    if a.day and a.day != DAYS[the_date.weekday()]:
        sys.exit(f"--day {a.day} does not match {the_date} ({DAYS[the_date.weekday()]})")
    a.day = DAYS[the_date.weekday()]
if not a.day:
    sys.exit("give --day or --date")


def week_ok(rule, d):
    """True if a 'weeks' rule ("", "2", "1;3", "last") includes date d."""
    rule = str(rule).strip().lower()
    if not rule or d is None:
        return True
    nth = (d.day - 1) // 7 + 1
    last = (d + _td(days=7)).month != d.month
    parts = {p.strip() for p in rule.replace(",", ";").split(";") if p.strip()}
    return str(nth) in parts or ("last" in parts and last)


def date_ok(rule, d):
    """True if a 'dates' rule ("" or "2026-12-04;2027-01-22") includes date d. d=None (no --date) -> only blank rules."""
    rule = str(rule).strip()
    if not rule:
        return True
    if d is None:
        return False
    return d.isoformat() in {p.strip() for p in rule.replace(",", ";").split(";") if p.strip()}


def mins(s):
    if pd.isna(s) or str(s).strip() == "":
        return None
    h, m = str(s).split(":"); return int(h) * 60 + int(m)


man_path = ROOT / "data" / "manual_coordinates.csv"   # pantry_id,lat,lon  (for addresses the geocoder can't find)
manual = {}
if man_path.exists():
    _m = pd.read_csv(man_path, dtype=str).fillna("")
    manual = {r.pantry_id: (float(r.lat), float(r.lon)) for r in _m.itertuples() if r.lat and r.lon}
cache_path = ROOT / "data" / "geocode_cache.csv"
try:
    cache = pd.read_csv(cache_path).set_index("address").to_dict("index") if cache_path.exists() else {}
except (pd.errors.EmptyDataError, KeyError):
    cache = {}


def variants(addr):
    """Address spellings to try, most specific first."""
    import re
    base = re.sub(r"\s*\(.*?\)", "", addr)                       # drop "(guest entrance)"
    base = re.sub(r"\s+(Suite|Building|Ste|Bldg)\s+\w+", "", base, flags=re.I)
    out = [addr, base]
    long = (base.replace(" Dr,", " Drive,").replace(" St,", " Street,").replace(" Ln,", " Lane,")
            .replace(" Blvd,", " Boulevard,").replace(" Ave,", " Avenue,"))
    out += [long, re.sub(r",?\s*\d{5}$", "", base), re.sub(r",?\s*\d{5}$", "", long)]
    seen, res = set(), []
    for v in out:
        if v not in seen:
            seen.add(v); res.append(v)
    return res


def _census(addr):
    url = ("https://geocoding.geo.census.gov/geocoder/locations/onelineaddress?"
           + urllib.parse.urlencode({"address": addr, "benchmark": "Public_AR_Current", "format": "json"}))
    req = urllib.request.Request(url, headers={"User-Agent": "pantry-backup-research/0.1"})
    m = json.load(urllib.request.urlopen(req, timeout=30))["result"]["addressMatches"]
    return (m[0]["coordinates"]["y"], m[0]["coordinates"]["x"]) if m else None


def _nominatim(addr):
    """OpenStreetMap fallback (free; please keep to ~1 request/second and identify yourself)."""
    url = "https://nominatim.openstreetmap.org/search?" + urllib.parse.urlencode({"q": addr, "format": "json", "limit": 1})
    req = urllib.request.Request(url, headers={"User-Agent": "pantry-backup-research/0.1 (student project)"})
    m = json.load(urllib.request.urlopen(req, timeout=30))
    return (float(m[0]["lat"]), float(m[0]["lon"])) if m else None


def geocode(addr):
    if addr in cache:
        return cache[addr]["lat"], cache[addr]["lon"]
    for v in variants(addr):
        hit = _census(v)
        time.sleep(0.5)
        if hit:
            cache[addr] = {"lat": hit[0], "lon": hit[1]}
            pd.DataFrame([{"address": k, **val} for k, val in cache.items()]).to_csv(cache_path, index=False)
            return hit
    for v in variants(addr)[:2]:
        try:
            hit = _nominatim(v)
        except Exception:
            hit = None
        time.sleep(1.1)
        if hit:
            print(f"  note: '{addr}' not in the Census geocoder; used OpenStreetMap -> {hit[0]:.5f}, {hit[1]:.5f} (sanity-check on a map)")
            cache[addr] = {"lat": hit[0], "lon": hit[1]}
            pd.DataFrame([{"address": k, **val} for k, val in cache.items()]).to_csv(cache_path, index=False)
            return hit
    return None


df = pd.read_csv(a.hours, dtype=str).fillna("")
df = df[df["day"] == a.day].copy()
if "walkin_status" not in df.columns:
    df["walkin_status"] = "walkin"
if "site" not in df.columns:
    df["site"] = df["pantry_id"]
if "weeks" not in df.columns:
    df["weeks"] = ""
if "dates" not in df.columns:
    df["dates"] = ""
_dskip = df[[not date_ok(x, the_date) for x in df["dates"]]]
if len(_dskip):
    print(("not open on " + str(the_date) if the_date else "left out (only open on listed dates; use --date)") + " (dates rule):",
          ", ".join(sorted(set(_dskip.pantry_id))))
df = df[[date_ok(x, the_date) for x in df["dates"]]]
if the_date:
    skip = df[[not week_ok(w, the_date) for w in df["weeks"]]]
    if len(skip):
        print(f"not open on {the_date} (week-of-month rule):", ", ".join(f"{r.pantry_id} (weeks {r.weeks})" for r in skip.itertuples()))
    df = df[[week_ok(w, the_date) for w in df["weeks"]]]
elif (df["weeks"].str.strip() != "").any():
    print("note: some rows only run on certain weeks of the month (use --date to apply):",
          ", ".join(f"{r.pantry_id} (weeks {r.weeks})" for r in df[df["weeks"].str.strip() != ""].itertuples()))
excl = {x.strip() for x in a.exclude.split(",") if x.strip()}
left_out = df[df["walkin_status"].isin(excl)]
df = df[~df["walkin_status"].isin(excl)]
if len(left_out):
    print("excluded by walk-in status:", ", ".join(f"{r.pantry_id} ({r.walkin_status})" for r in left_out.itertuples()))
if df.empty:
    sys.exit(f"No pantries listed for {a.day}")
out, failed = [], []
for r in df.itertuples():
    hit = (float(r.lat), float(r.lon)) if r.lat and r.lon else (manual.get(r.pantry_id) or geocode(r.address))
    if hit is None:
        failed.append(r)
        continue
    lat, lon = hit
    o, c, l = mins(r.open), mins(r.close), mins(r.last_checkin)
    assumed = l is None
    if assumed:
        l = c - a.assume_checkin_before_close
    out.append({"pantry_id": r.pantry_id, "name": r.name, "lat": lat, "lon": lon, "open_min": float(o),
                "close_min": float(c), "last_checkin_min": float(l), "checkin_assumed": assumed,
                "eligible_zips": r.eligible_zips or "ALL", "walkin_status": r.walkin_status, "site": r.site, "walk_in": True, "verified": False,
                "source": r.source_url, "notes": r.notes, "address": r.address, "weeks": r.weeks, "dates": r.dates})
if failed:
    print("\nCould not geocode these (add them to data/manual_coordinates.csv (pantry_id,lat,lon), e.g. from Google Maps:")
    print("right-click the spot -> click the coordinates to copy 'lat, lon'):")
    for r in failed:
        print(f"  {r.pantry_id}: {r.address}")
    sys.exit(1)
pd.DataFrame(out).to_csv(a.out, index=False)
pd.DataFrame([{"address": k, **v} for k, v in cache.items()]).to_csv(cache_path, index=False)
print(f"wrote {a.out}: {len(out)} pantries open on {a.day}")
print(pd.DataFrame(out)[["pantry_id", "open_min", "close_min", "last_checkin_min", "checkin_assumed"]].to_string(index=False))

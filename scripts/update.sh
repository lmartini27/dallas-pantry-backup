#!/bin/zsh
# Monthly refresh: newer DART feed (if any) -> weekly results -> guide pages -> stale-data report -> summary.
#
#     zsh scripts/update.sh
#
# Stops with a message on the first failure. Never commits anything: data/dart_gtfs/ and outputs/ are gitignored.
# Uses the project's .venv (the system python3 has no pandas), so it also works from launchd
# (see docs/org.dallaspantrybackup.update.plist and the README).

setopt pipe_fail no_unset

ROOT=${0:A:h:h}                      # repo root (this file is ROOT/scripts/update.sh)
PY=$ROOT/.venv/bin/python
FEED_DIR=$ROOT/data/dart_gtfs
URL=${DART_GTFS_URL:-https://www.dart.org/transitdata/latest/google_transit.zip}   # same URL as fetch_and_check_dart.py
UA="pantry-backup-research/0.1 (student project)"
STALE_DAYS=60

die() { print -u2 "\nupdate.sh FAILED: $*"; exit 1; }
step() { print "\n== $* =="; }

[[ -x $PY ]] || die "no Python at $PY. Create it first: python3 -m venv .venv && .venv/bin/pip install -r requirements.txt"
cd "$ROOT" || die "cannot cd to $ROOT"
# Work folder inside data/ (gitignored), so swapping feeds is a rename on the same disk, never a partial copy.
TMP=$(mktemp -d "$ROOT/data/.update_tmp.XXXXXX") || die "cannot create a work folder in data/"
KEEP_TMP=0
trap '(( KEEP_TMP )) || rm -rf "$TMP"' EXIT

# feed_info.txt -> "version,start,end" (empty if missing)
feed_meta() {
  "$PY" -I - "$1" <<'EOF'
import csv, sys
from pathlib import Path
f = Path(sys.argv[1]) / "feed_info.txt"
if f.exists():
    r = next(csv.DictReader(f.open(encoding="utf-8-sig")), {})
    print(",".join([r.get("feed_version", ""), r.get("feed_start_date", ""), r.get("feed_end_date", "")]))
EOF
}

# 1. newer DART feed? ---------------------------------------------------------------------------
step "1. DART feed"
CUR=$(feed_meta "$FEED_DIR") || die "cannot read $FEED_DIR/feed_info.txt"
print "current feed:  ${CUR:-none}"
curl -fsSL --retry 2 --max-time 300 -A "$UA" -o "$TMP/feed.zip" "$URL" || die "download failed: $URL"
mkdir "$TMP/new" || die "cannot create $TMP/new"
unzip -q "$TMP/feed.zip" -d "$TMP/new" || die "the downloaded file is not a valid zip ($URL)"
NEW=$(feed_meta "$TMP/new") || die "cannot read feed_info.txt in the download"
[[ -n $NEW ]] || die "the download has no feed_info.txt, so its version cannot be compared"
print "DART has:      $NEW"

cur_ver=${CUR%%,*}; cur_start=${${CUR#*,}%%,*}
new_ver=${NEW%%,*}; new_start=${${NEW#*,}%%,*}
if [[ -z $CUR || $new_start > $cur_start || ( $new_start == $cur_start && $new_ver != $cur_ver ) ]]; then
  for f in agency.txt stops.txt routes.txt trips.txt stop_times.txt; do
    [[ -s $TMP/new/$f ]] || die "the new feed is missing $f; keeping the current feed"
  done
  if [[ -d $FEED_DIR ]]; then mv "$FEED_DIR" "$TMP/old" || die "cannot move the old feed aside"; fi
  if ! mv "$TMP/new" "$FEED_DIR"; then
    if [[ ! -d $TMP/old ]] || mv "$TMP/old" "$FEED_DIR"; then
      die "cannot move the new feed into $FEED_DIR (old feed restored)"
    fi
    KEEP_TMP=1   # never delete the only copy of the old feed
    die "cannot move the new feed into $FEED_DIR, and could not put the old feed back. It is in $TMP/old: move it to $FEED_DIR by hand"
  fi
  print "replaced data/dart_gtfs with $new_ver (not committed: the folder is gitignored)"
elif [[ $new_start < $cur_start ]]; then
  print "DART's file ($new_ver) starts before the current feed ($cur_ver); keeping the current feed"
else
  print "already up to date"
fi

# 2. weekly results and guides for the next Monday ------------------------------------------------
step "2. Weekly run"
MONDAY=$("$PY" -c 'from datetime import date, timedelta as t; d = date.today(); print(d + t(days=(7 - d.weekday()) % 7 or 7))') \
  || die "cannot compute next Monday"
print "week starting Monday $MONDAY"
"$PY" scripts/run_week.py --start "$MONDAY" || die "run_week.py failed (see its output above)"
"$PY" scripts/make_guides.py || die "make_guides.py failed (see its output above)"

# 3 + 4. stale report and summary -----------------------------------------------------------------
step "3. Stale report and summary"
"$PY" - "$ROOT" "$STALE_DAYS" <<'EOF' || die "stale report / summary failed"
import re, sys
from datetime import date
from pathlib import Path
import pandas as pd
root, max_age = Path(sys.argv[1]), int(sys.argv[2])
today = date.today()

h = pd.read_csv(root / "data" / "pantry_hours.csv", dtype=str).fillna("")
def checked_date(s):
    m = re.match(r"\s*(\d{4}-\d{2}-\d{2})", s)
    return date.fromisoformat(m.group(1)) if m else None
h["checked_date"] = h["checked"].map(checked_date)
h["age_days"] = h["checked_date"].map(lambda d: (today - d).days if d else None)
old = h["checked_date"].isna() | (h["age_days"] > max_age)
unver = h["walkin_status"].str.strip() == "unverified"
h["reason"] = [", ".join(x for x, f in ((f"checked over {max_age} days ago" if d else "no checked date", o), ("walkin_status unverified", u)) if f)
               for d, o, u in zip(h["checked_date"], old, unver)]
stale = h[old | unver].sort_values(["checked_date", "pantry_id", "day"], na_position="first")
cols = ["pantry_id", "name", "day", "walkin_status", "checked_date", "age_days", "reason", "source_url"]
(root / "outputs").mkdir(exist_ok=True)
stale[cols].to_csv(root / "outputs" / "stale_report.csv", index=False)

fi = pd.read_csv(root / "data" / "dart_gtfs" / "feed_info.txt", dtype=str).iloc[0]
cov = pd.read_csv(root / "outputs" / "week" / "coverage.csv")
days = cov.drop_duplicates("day")[["day", "date"]]
order = {d: i for i, d in enumerate(["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"])}
zero = cov[cov["share_robust_backup"] == 0].sort_values(["origin", "day"], key=lambda s: s.map(order) if s.name == "day" else s)
print(f"Feed:             {fi.feed_version} ({fi.feed_start_date} to {fi.feed_end_date})")
print(f"Days with service: {', '.join(f'{r.day} {r.date}' for r in days.itertuples()) or 'none'}")
zl = zero.groupby("origin")["day"].apply(lambda s: "/".join(s)).to_dict()
print(f"0% robust:        {len(zl)} pantries: " + ("; ".join(f"{k} ({v})" for k, v in zl.items()) or "none"))
print(f"Stale rows:       {len(stale)} of {len(h)} (checked over {max_age} days ago or unverified) -> outputs/stale_report.csv")
EOF

print "\nDone. Guides: outputs/week/guides/index.html (drafts: do not publish before each pantry has reviewed its page)."

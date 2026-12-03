# CLAUDE.md: Dallas Pantry Backup

Notes for Claude Code (and any collaborator) working in this repo. Read this before changing code or data.

## What this project is

If someone leaves a Dallas food pantry without food (turned away, food ran out, arrived after intake closed), can they reach a **second** pantry by DART bus/rail before it stops serving? The project combines DART's public GTFS schedule with each pantry's posted hours, simulates a rider leaving every 15 minutes while a pantry is open, and checks which other pantries are reachable in time.

Owner: Luca Martini (applied math student, GitHub `lmartini27`). The goal is something useful to the pantries themselves (a one-page backup guide per pantry), plus a public write-up. It is a student project, not affiliated with DART or any pantry.

## Status (as of 2026-12-02, end of day)

Done 2026-12-02:
- Hours check of every pantry against its own official page (`docs/verification_2026-12-02.md` and `.csv`). Salvation Army Pleasant Grove is Tuesday only (9-10:30, 1-2:30) until its second day is confirmed.
- New `dates` column: the Dallas College sites (RedBird plus four added) run only on listed Community Pantry Days.
- MLK Fresh Produce confirmed by email reply from the operator: Mon-Thu 10:00-13:30, no Friday, walk-in, no ZIP or income rules; 13:00 is an advised arrival time, not a posted cutoff.
- Monthly refresh script `scripts/update.sh` (macOS/zsh; launchd example in `docs/`).
- Brother Bill's (both sites) set to `registered_only`.

Current data: 22 sites, 24 pantry IDs, 68 rows in `data/pantry_hours.csv`. Site statuses: 13 walkin, 3 unverified (the Salvation Army sites), 2 limited, 2 registration, 2 registered_only.

Results:
- Tuesday 2026-12-08 tables in `README.md` (15 sessions / 13 sites, `_close` and `_m30`), DART feed V767 (2026-12-07 to 2027-01-31). Rerun after the hours check and after the MLK update; coverage shares did not change.
- Weekly run `run_week.py --start 2026-12-07` (cutoff = close - 30): 21 draft guide pages in `outputs/week/guides/`, not reviewed by any pantry. The `_close` weekly variant has not been run.
- Router validated against DART's GoPass planner on 9 trips (`data/validation_trips.csv`), on the previous feed (V761) only: with "fast" walking, mean error -2.0 min, all within 5 min.
- Geocoding in `data/geocode_cache.csv` looked plausible but was not checked point by point on a map.

## Waiting on

- Pantry replies (emails sent; follow up on silent ones around 2026-12-11):
  - Salvation Army Pleasant Grove: its second weekday (corps page says Wednesday, regional page Thursday) and last-arrival times.
  - Mission Oak Cliff and Harmony CDC: last-arrival times.
  - Others: last-arrival times everywhere except Inspired Vision and MLK, and whether Salvation Army sites serve walk-ups.
- DART's GoPass planner showing trips for Tue 2026-12-08 (it did not when checked on 2026-12-02). Then rerun the 9 validation trips on V767, then a larger sample of about 30 trips across Mon-Sat.

## Setup (macOS)

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python3 -m pytest tests                                  # 14 tests should pass
python3 scripts/fetch_and_check_dart.py --date 2026-12-08 # downloads DART GTFS to data/dart_gtfs (not in git)
```

Geocoding (US Census geocoder, OpenStreetMap Nominatim fallback, `data/manual_coordinates.csv` override) needs internet.

### Windows

- Activate the venv with `.venv\Scripts\activate` (use `python`, not `python3`).
- Get the DART feed with `python scripts\fetch_and_check_dart.py --date 2026-12-08`. `scripts/update.sh` is macOS/zsh only.
- Gitignored files must be rebuilt after cloning: `data/dart_gtfs/` (fetch script), `data/pantries.csv` and `data/geocode_cache.csv` (`build_pantries.py`, needs internet), `outputs/` (`run_robust.py`, `run_week.py`, `make_guides.py`).

## Main commands

```bash
# weekly results + one page per pantry (the main pipeline now)
python3 scripts/run_week.py --start 2026-12-07              # Mon-Sat on/after that date; cutoff = close - 30 by default
python3 scripts/run_week.py --start 2026-12-07 --cutoff 0 --tag _close
python3 scripts/make_guides.py                            # outputs/week/guides/index.html + <ID>.html
zsh scripts/update.sh                                     # monthly: newer DART feed if any, next week, guides, outputs/stale_report.csv

# single day (what the README's Tuesday tables came from)
python3 scripts/build_pantries.py --date 2026-12-08 && python3 scripts/run_robust.py --date 2026-12-08 --tag _close
python3 scripts/build_pantries.py --date 2026-12-08 --assume-checkin-before-close 30 && python3 scripts/run_robust.py --date 2026-12-08 --tag _m30
python3 scripts/make_report_figures.py --tags _close _m30 --labels "cutoff = closing time" "cutoff = close - 30 min"

# checks
python3 scripts/validate_trips.py                         # model vs DART planner, 9 trips
python3 scripts/explain_trip.py --from HCDC --to IVCC --depart 15:05   # print an itinerary
```

`build_pantries.py` overwrites `data/pantries.csv`, so run commands in order. `run_week.py` writes its own `pantries_<Day>.csv` in `outputs/week{tag}/` and does not touch `data/pantries.csv`.

## Code map

- `src/pantrynet/gtfs.py`: load GTFS for one service date; fills blank stop times; `active_services`, `haversine_km`.
- `src/pantrynet/csa.py`: Connection Scan Algorithm router. `Params` holds the walking/transfer assumptions; `Router.arrival_at` for earliest arrival, `Router.explain` for the itinerary (tracked scans are cached per origin and time).
- `src/pantrynet/analysis.py`: scenario table (rider leaves origin every 15 min; backup if arrival <= dest last check-in, <= 30 min before dest opens, ZIP eligibility overlaps; same-`site` pairs excluded).
- `src/pantrynet/robust.py`: optimistic / baseline / pessimistic bracketing; classes ROBUST / POSSIBLE / NO; coverage and pair summaries. Shared by `run_robust.py` and `run_week.py`.
- `scripts/`: see commands above. `run_analysis.py` and `run_synthetic.py` are the older single-set runners.
- `tests/test_core.py`: 14 tests, including the weekly pipeline end to end on synthetic data.

## Key assumptions (do not change silently)

| Set | Walk speed | Detour | Max walk | Same-stop transfer | Foot-transfer buffer |
|---|---|---|---|---|---|
| optimistic | 5.5 km/h | 1.15 | 1.2 km | 3 min | 0.5 min |
| baseline | 4.8 km/h | 1.25 | 1.0 km | 4 min | 1.0 min |
| pessimistic | 3.6 km/h | 1.35 | 0.6 km | 5 min | 2.0 min |

Max walk is measured in straight-line distance (walking time uses the detour factor), so the pessimistic 0.6 km is about 0.8 km of street walking. Decided 2026-12-02 to keep it this way.

Also: walking transfers between stops up to 0.4 km; a rider waits at most 30 min before a pantry opens; scan horizon 240 min; departures every 15 min. Where a pantry has not published a last check-in time, it is assumed to be closing time minus a buffer (`--assume-checkin-before-close` / `--cutoff`, usually 30), and flagged `checkin_assumed`.

A result is reported as solid only if it is ROBUST (works under pessimistic assumptions). Percentages are the **share of departure times**, never "share of people".

## Data rules

- `data/pantry_hours.csv` is long format, one row per pantry per day: `pantry_id, name, address, zip, day, open, close, last_checkin, eligible_zips, notes, source_url, checked, lat, lon, walkin_status, site, weeks, dates`.
  - `walkin_status`: walkin / registration / limited / unverified / appointment / registered_only. `appointment` is excluded by default. `registered_only` (added 2026-12-02) = only serves clients who are already registered (e.g. new clients cannot register on a distribution day): the row stays in the data and is analysed as an origin, but `analysis.scenario_table` never counts it as a backup destination, so it never appears as a backup in robust results or guides. Set it when the pantry's own page says so (Brother Bill's West Dallas), or as a documented conservative choice with the reason in `notes` (Brother Bill's South Dallas, decided 2026-12-02, until the pantry confirms).
  - `site`: rows sharing a site are the same place (e.g. a morning and afternoon session) and never count as backups for each other.
  - `weeks`: blank = every week; `2` = 2nd week of the month; `1;3`; `last`.
  - `dates` (added 2026-12-02): blank = no date restriction; otherwise a `;`-separated list of `YYYY-MM-DD` for events held only on listed dates (Dallas College Community Pantry Days). With `--date` (as `run_week.py` uses) the row is kept only on those dates; with `--day` alone it is left out. Guides mark such pantries with § and show the next listed dates. Keep the list in sync with the source page.
- The full 2026-12-02 hours check is in `docs/verification_2026-12-02.md` and `.csv` (row-by-row old/new values, source, reason).
- **Only add a pantry from its own website or another official page** (the operator, the city, the food bank). Directory/aggregator sites are often stale (one listed Harmony's hours differently from what Harmony confirmed). Put aggregator-only finds in `data/pantry_candidates.csv` with what is missing.
- Record the source URL and the date checked for every change. When two official sources disagree, use the more conservative hours and write the conflict in `notes` (see Salvation Army Oak Cliff).
- Operator confirmations by email are recorded as facts in `notes`/`checked`. **Do not name who emailed or quote them in anything public** until that pantry has given permission to be cited.
- CitySquare's pantry closed in Nov 2024; do not add it. The Stewpot (included) runs on the same campus.

## Things to keep out of git and public pages

- `outputs/` is gitignored on purpose. Guide pages are drafts and must not be published until each pantry has reviewed its page.
- Do not commit DART's GTFS files (`data/dart_gtfs/`). Check DART's data terms before publishing anything derived beyond the summary tables in the README.
- DART feed: `https://www.dart.org/transitdata/latest/google_transit.zip` (linked from dart.org "Fixed Route Schedule"; DART republishes it for schedule changes, weather and special events, so check often; `scripts/update.sh` does). DART's legal notice (read 2026-12-02): no warranty on accuracy, and commercial use of dart.org materials, including graphics, needs written permission. This project is non-commercial: never use DART logos, credit "Schedule data: DART GTFS", and say the project is not affiliated with DART.
- Never describe a result as "pantry X is failing people". These are scheduled opportunities, not observed pickups.

## Writing conventions

- README and write-ups state limitations plainly: one feed, scheduled service only, mostly assumed cutoffs, small sample.
- When a finding is not diagnosed (e.g. why a suburban pantry shows 0%), say it is unexplained or "likely", not proven.
- Times in pantry-facing pages use am/pm; code and CSVs use minutes since midnight or HH:MM.

## Next steps (in order)

1. Review the draft guides in `outputs/week/guides/index.html`.
2. Follow up on pantry emails around 2026-12-11 (emails only, no phone calls). Not yet contacted: Salvation Army Oak Cliff, Duncanville Outreach Ministry, Jan Pruitt (Catholic Charities), Dallas College (Basic Needs and Community Connections), Salvation Army Carr P. Collins and Pleasant Grove, Brother Bill's (both), and the candidates file. Ask NTFB whether it can share its partner pantry list with hours.
3. Apply replies to `data/pantry_hours.csv` (record source and date), rerun the Tuesday tables and the weekly run, update the README.
4. When GoPass shows Dec 8: rerun the 9 validation trips on V767, then about 30 trips across Mon-Sat.
5. Guides: build a pantry's guide only after that pantry says yes, and send it to that pantry first, before anyone else sees it. No pantry is named publicly (or its staff quoted) without its permission.
6. Substack article after replies are in and the write-up is final.
7. Monthly: `zsh scripts/update.sh`. After 2027-01-31 the V767 feed expires: get the new one and rerun everything.

Diagnosed 2026-12-02: Duncanville Outreach Ministry and Jan Pruitt show 0% because no DART stop is within 1.2 km (about 1.8 km and 5.8 km). Vickery Meadow's 0% robust is the 0.6 km pessimistic walk limit (nearest stop 0.85 km), not a bug.

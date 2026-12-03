# Dallas Pantry Backup

**If someone arrives at a Dallas food pantry and leaves empty-handed, can they still reach a second pantry by DART before it stops taking people?**

A pantry map shows where pantries are. It does not show whether a second pantry is *open, reachable and still accepting people* by the time you get there. This project combines published pantry hours with DART's scheduled bus and rail service to answer that, pair by pair and minute by minute.

Schedule data comes from DART's public GTFS feed; this is an independent student project, not affiliated with or endorsed by DART.

> **Status: preliminary.** One service day (Tuesday, Dec 8, 2026), 15 pantry sessions at 13 sites, scheduled service only, and most pantries' last check-in times are *assumed*, not published. The method is validated against DART's trip planner on nine trips; the findings are not yet confirmed with the pantries. See [Limitations](#limitations).

## What it finds (so far)

Share of departure times (every 15 minutes through each pantry's open window) at which a rider leaving that pantry has at least one other eligible pantry they can still reach in time, **even assuming a slow walker** and tight connections:

![Backup coverage by pantry](docs/fig1_coverage_by_pantry.png)

![Service windows colored by coverage](docs/fig2_windows_and_coverage.png)

| Origin pantry | Cutoff = closing time | Cutoff = closing time - 30 min |
|---|---:|---:|
| Pleasant Grove Food Pantry (PGFP) | 100% | 100% |
| Mission Oak Cliff (MOC) | 100% | 100% |
| The Stewpot (STEW) | 100% | 100% |
| Salvation Army Oak Cliff (SAOC)\* | 100% | 100% |
| Holy Trinity Food Pantry (HTFP)\* | 100% | 100% |
| Salvation Army Pleasant Grove, morning and afternoon (SAPG1, SAPG2)\* | 100% | 100% |
| MLK Fresh Produce Distribution (MOFM) | 100% | 100% |
| Wilkinson Center (WILK) | 100% | 100% |
| Aunt Bette's Community Pantry (ABCP) | 87% | 73% |
| Inspired Vision Compassion Center (IVCC) | 80% | 73% |
| Harmony CDC (HCDC) | 10% | 0% |
| Duncanville Outreach Ministry (DOM)\* | 0% | 0% |
| Jan Pruitt Community Pantry (two sites, one address) | 0% | 0% |

\* Walk-in policy not confirmed (see [Limitations](#limitations)). Jan Pruitt's two sessions share one address, as do Salvation Army Pleasant Grove's; same-site pairs are excluded. Inspired Vision's cutoff is its confirmed 5:00 pm closing time in both columns. MLK Fresh Produce's is 1:00 pm in both columns: it has no set last-arrival time, and 1:00 pm is the arrival time its operator advises.

DART feed V767 (service from 2026-12-07). Compared with the earlier run on Tuesday, Dec 1 (previous feed, 12 pantries, Inspired Vision's cutoff then assumed at 4:30 pm), the closing-time column is unchanged. In the close-minus-30 column, Wilkinson rose from 92% to 100% and Aunt Bette's from 67% to 73%. Both gains come from Inspired Vision's confirmed 5:00 pm cutoff: their latest departures now reach Inspired Vision in time. No departure in the table is covered *only* by one of the newly added pantries.

How to read this, honestly:

- **Pantries open at overlapping times near each other cover for one another.** The 1 pm cluster (Wilkinson, Aunt Bette's, Mission Oak Cliff) plus all-day Inspired Vision accounts for most of the high numbers. This is a statement about *this sample of 15 sessions*, not about Dallas.
- **Late afternoon is thin.** Coverage drops for Aunt Bette's and Inspired Vision when cutoffs move earlier, because most other pantries have closed by 3 to 4 pm. That is a schedule gap, so it does not depend on walking-speed assumptions.
- **Harmony CDC (open 3:00-5:30 pm) has almost no backup, for two reasons.** Only Wilkinson (closes 4:00 pm), Aunt Bette's (4:45 pm) and Inspired Vision (5:00 pm) are still open when it opens, and the transit trips to them are long. For a rider leaving at 3:05 pm, the model reaches Inspired Vision at 5:25 pm, after it closes (DART's planner gave about the same on the previous feed). Only the earliest departure, under optimistic walking assumptions, gets there (about 4:51 pm) before the 5:00 pm closing time, which Inspired Vision has confirmed is when it stops serving.
- **Aunt Bette's to Stewpot is a schedule mismatch, not a transit one.** The Stewpot's pantry closes at 1:00 pm, the minute Aunt Bette's opens, and the trip takes about 25 minutes.
- **Duncanville Outreach Ministry and Jan Pruitt show 0% because no trip can start there.** The nearest DART stop in the schedule data is about 1.8 km from Duncanville Outreach Ministry and 5.8 km from Jan Pruitt (Lancaster), beyond the longest walk to a first stop the model allows (1.2 km). Jan Pruitt's two sessions share one address and same-site pairs are excluded, so they cannot back each other up.
- **Some connections are fragile.** Inspired Vision to Pleasant Grove works only if a rider leaving at 9:30 am catches a 9:40 bus after a ~10-minute walk (arriving about 9:52); a slower walker misses it and lands at 10:32, just after Pleasant Grove's 10:30 a.m. new-client cutoff. Harmony to Inspired Vision (both cutoffs) and Harmony to Aunt Bette's (close-minus-30 cutoff) also work only under fast-walking assumptions. So do several trips to Salvation Army Pleasant Grove's short Tuesday sessions: from Holy Trinity and Inspired Vision to the morning session and from Mission Oak Cliff to the afternoon session (closing-time cutoff), and from Aunt Bette's to the afternoon session (close-minus-30 cutoff), plus Salvation Army Pleasant Grove's afternoon session to Mission Oak Cliff (close-minus-30 cutoff).
- **Some pairs just miss.** MLK Fresh Produce to the Salvation Army Pleasant Grove morning session misses by about 3 minutes and to Pleasant Grove Food Pantry by about 14, even for a fast walker (closing-time cutoff). With the close-minus-30 cutoff, Holy Trinity to the Salvation Army Pleasant Grove morning session and Mission Oak Cliff to its afternoon session miss by about 13 minutes, and Inspired Vision to the morning session by about 17. Salvation Army Pleasant Grove's cutoffs are assumed, so these could change once it confirms them.
- **No result here should be read as "pantry X is failing people."** These are scheduled opportunities, not observed pickups.

## How it works

1. **Inputs:** DART's GTFS schedule for one service date; a table of pantry hours (`data/pantry_hours.csv`, one row per pantry per weekday, each with a source URL).
2. **Scenarios:** a rider leaves pantry A every 15 minutes during A's open window (someone who was turned away or ran out of time).
3. **Routing:** a connection-scan earliest-arrival search over every scheduled stop-to-stop connection that day: walk to a stop, ride, transfer (including short walks between nearby stops), walk to pantry B.
4. **Backup:** B is a *backup* if the rider arrives no later than B's last check-in, no more than 30 minutes before B opens, and the two pantries' eligibility rules (stated ZIP codes) overlap.
5. **Robustness:** every scenario is run under three assumption sets and labeled **robust** (works even under pessimistic assumptions), **possible**, or **no**. A "definite near-miss" misses even under optimistic assumptions.

| | Optimistic | Baseline | Pessimistic |
|---|---:|---:|---:|
| Walking speed | 5.5 km/h | 4.8 km/h | 3.6 km/h |
| Street detour factor | 1.15 | 1.25 | 1.35 |
| Max walk to/from a stop | 1.2 km | 1.0 km | 0.6 km |
| Same-stop transfer buffer | 3 min | 4 min | 5 min |
| Walking-transfer extra buffer | 0.5 min | 1 min | 2 min |

The maximum walk is measured in straight-line distance, so the pessimistic 0.6 km is about 0.8 km of street walking (walking time does include the detour factor).

Other scripts find the smallest change at a destination that would create a backup, and test shifting one pantry's window by 15 to 60 minutes with total hours fixed.

## Using it for any day of the week

The Tuesday results above are one snapshot. `scripts/run_week.py` runs the same analysis for Monday through Saturday of a chosen week, and `scripts/make_guides.py` turns the results into one printable page per pantry plus a weekly overview:

```bash
python scripts/run_week.py --start 2026-12-07            # next Mon-Sat on or after that date; cutoff = close - 30 min
python scripts/make_guides.py                            # outputs/week/guides/index.html and <PANTRY_ID>.html
```

Each pantry page lists, for every day the pantry is open: which other pantries can still be reached in time, at which departure times, the DART route for the latest workable time, and the times of day with no reliable backup. Pantries that run only on certain weeks (for example "2nd Saturday") are handled with a `weeks` column in `data/pantry_hours.csv`. Pages are marked DRAFT until the pantry has checked them.

Pantry hours and DART's schedule change a few times a year, not daily, so the pages stay valid until one of them changes. To refresh: download the new DART feed (`fetch_and_check_dart.py`), update `pantry_hours.csv`, and rerun the two commands.

### Monthly refresh (macOS)

`scripts/update.sh` does the whole refresh and stops with a message at the first failure:

1. Downloads DART's current GTFS file and compares its `feed_info.txt` with `data/dart_gtfs`. If DART's feed starts later (or has a new version with the same start date), it replaces `data/dart_gtfs`; otherwise it keeps the current one. The feed is never committed.
2. Runs `run_week.py` for the next Monday, then `make_guides.py`.
3. Writes `outputs/stale_report.csv`: every row of `data/pantry_hours.csv` whose `checked` date is more than 60 days old or whose `walkin_status` is `unverified`, oldest first.
4. Prints the feed version, the days with service, the pantries at 0% robust, and the number of stale rows.

```bash
zsh scripts/update.sh          # needs the .venv from "Reproduce" below; takes about 5 minutes
```

The stale report is a to-do list for re-reading pantry pages; the script does not change `pantry_hours.csv`.

To run it at 9:00 am on the 1st of every month, install the example launchd job in `docs/org.dallaspantrybackup.update.plist`:

```bash
# from the repo folder: fill in the paths and install for your user
sed -e "s#/Users/YOUR_USER/path/to/dallas-pantry-backup#$PWD#g" -e "s#/Users/YOUR_USER#$HOME#g" \
    docs/org.dallaspantrybackup.update.plist > ~/Library/LaunchAgents/org.dallaspantrybackup.update.plist
plutil -lint ~/Library/LaunchAgents/org.dallaspantrybackup.update.plist
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/org.dallaspantrybackup.update.plist
launchctl kickstart gui/$(id -u)/org.dallaspantrybackup.update      # optional: run once now
tail -n 20 ~/Library/Logs/dallas-pantry-update.log                    # check the result
launchctl bootout gui/$(id -u)/org.dallaspantrybackup.update        # to remove the job
```

If the repo is inside `~/Documents`, `~/Desktop` or `~/Downloads`, macOS privacy protection can block a launchd job from reading it ("Operation not permitted" in the log). Either keep the repo elsewhere (for example `~/code/`) or give `/bin/zsh` Full Disk Access in System Settings > Privacy & Security; moving the repo is the narrower choice. If the Mac is asleep at 9:00, the job runs when it wakes; if it is shut down, that month is skipped.

## Validation

I compared the model with DART's own trip planner (GoPass) on nine trips for Dec 1, 2026. "Leave" is the departure time given to both; arrival times are when the rider reaches the destination pantry.

| # | Trip | Leave | Planner | Model, baseline | Model, fast walking |
|---|---|---:|---:|---:|---:|
| 1 | Inspired Vision to Pleasant Grove | 9:30 | 9:54 | 10:29 | 9:52 |
| 2 | Inspired Vision to Stewpot | 9:30 | 10:52 | 10:47 | 10:47 |
| 3 | Stewpot to Mission Oak Cliff | 12:15 | 12:52 | 12:51 | 12:51 |
| 4 | Pleasant Grove to Inspired Vision | 10:35 | 10:58 | 10:56 | 10:55 |
| 5 | Pleasant Grove to Stewpot | 10:35 | 11:32 | 11:31 | 11:28 |
| 6 | Stewpot to Aunt Bette's | 12:45 | 13:10 | 13:10 | 13:09 |
| 7 | Mission Oak Cliff to Harmony | 14:45 | 15:32 | 15:41 | 15:29 |
| 8 | Harmony to Inspired Vision | 15:05 | 17:28 | 17:25 | 17:25 |
| 9 | Aunt Bette's to Harmony | 14:30 | 15:30 | 15:41 | 15:29 |

Error = model minus planner, in minutes (negative = model earlier):

| Model walking assumptions | Mean error | Mean absolute error | Within 5 min |
|---|---:|---:|---:|
| Pessimistic (3.6 km/h) | +11.2 | 12.8 | 4 of 9 |
| Baseline (4.8 km/h) | +5.3 | 7.4 | 6 of 9 |
| Fast (5.5 km/h, shorter detours) | -2.0 | 2.0 | 9 of 9 |

What this says:

- **DART's planner behaves as if people walk faster than my baseline assumes.** With planner-like walking the model lands within 5 minutes on all nine trips (mean absolute error 2.0 minutes). The baseline runs late on trips 1, 7 and 9, which depend on catching a bus after a walk.
- **That is why results are bracketed.** A one-minute walking difference can flip whether a bus is caught (trip 1: 9:52 vs 10:29), so every finding is reported under optimistic, baseline and pessimistic assumptions rather than one parameter set.
- **The planner's first itinerary is not always its fastest.** For trip 8 the first six itineraries DART returned arrived as late as 5:54 pm and none used route 038. I then checked each of the model's legs in the planner (route 101 at 3:20, route 038 at 3:43, Green Line at 4:33, route 218 at 5:00, arriving 5:28 pm with a 727 ft final walk) and all exist and connect. The 5:28 pm figure above is that itinerary.
- Nine trips, one day, between pantries in this sample: a useful check, not a proof of accuracy.

### Mistakes found and fixed along the way

These are kept here on purpose, because they are the reason the robustness layer exists.

1. **Arriving hours before a pantry opens was counted as a backup.** A rider leaving a 9 am pantry was credited with a 1 pm pantry. Fixed with a 30-minute maximum wait; backup coverage fell sharply.
2. **No walking transfers.** Transfers were allowed only at the identical stop, but in real DART data connecting stops are often across the street or between a bus bay and a rail platform. Two apparent near-misses were artifacts. Fixed with walking transfers up to 400 m.
3. **Walking-distance cap excluded a stop 15 minutes away.** Raised to 1.0 km.
4. **Threshold sensitivity.** Small walking-time differences flip bus connections, so findings are now bracketed instead of reported from a single parameter set.

## Reproduce

Requires Python 3.12+ (tested on 3.13 and 3.14).

```bash
pip install -r requirements.txt
python -m pytest tests                                   # 14 tests

# 1. download DART's schedule and check it covers your date
python scripts/fetch_and_check_dart.py --date 2026-12-08

# 2-3. build the pantry input for one date (geocodes via the US Census geocoder; if an
#      address fails, fill lat/lon in data/pantry_hours.csv by hand) and analyse it.
#      build_pantries.py overwrites data/pantries.csv, so run each pair in this order.
python scripts/build_pantries.py --date 2026-12-08                                # cutoff = closing time
python scripts/run_robust.py --date 2026-12-08 --tag _close
python scripts/build_pantries.py --date 2026-12-08 --assume-checkin-before-close 30   # more conservative
python scripts/run_robust.py --date 2026-12-08 --tag _m30
python scripts/explain_trip.py --date 2026-12-08 --from IVCC --to PGFP --depart 09:30   # itinerary for spot-checking
python scripts/validate_trips.py                                                  # compare with the planner benchmarks

# 4. figures
python scripts/make_report_figures.py --tags _close _m30 --labels "cutoff = closing time" "cutoff = close - 30 min"
```

Running `python scripts/run_analysis.py` with no arguments uses a made-up synthetic city so you can test the pipeline without any real data. All figures from that mode are stamped SYNTHETIC.

DART's schedule changes periodically (the feed used here covers 2026-12-07 to 2027-01-31), so rerun step 1 and choose a date inside the feed you download.

## Data sources

- **Transit:** DART static GTFS feed, `https://www.dart.org/transitdata/latest/google_transit.zip` (feed version V767-219-220-20261207, service dates 2026-12-07 to 2027-01-31; the planner validation below was done on the previous feed, V761-218-220-20261115). The feed is linked from dart.org ("Fixed Route Schedule") and is republished when schedules change, so rerun with the current file (`scripts/update.sh` checks for a newer one). It is not redistributed here. DART's legal notice disclaims any warranty of accuracy and requires written permission for commercial use of dart.org materials, including graphics; this project is non-commercial and uses no DART logos. Schedule data: DART GTFS. This project is not affiliated with or endorsed by DART.
- **Pantry hours and rules:** read from each organization's own web page on 2026-11-21, with the URL recorded per row in `data/pantry_hours.csv`. Partly confirmed by email since (five pantries have replied on hours or walk-in rules, reflected in the data); the rest are unconfirmed. Pantries: [Pleasant Grove Food Pantry](https://www.pleasantgrovefoodpantry.org/our-clients), [Inspired Vision Compassion Center](https://www.ivcompassion.org/faq), [The Stewpot](https://www.thestewpot.org/food-pantry), [Wilkinson Center](https://www.thewilkinsoncenter.org/food-and-support-services/), [Vickery Meadow Food Pantry](https://vickerymeadowna.org/need-food/), [Holy Trinity Food Pantry](https://htdallas.org/ht-food-pantry/), [Aunt Bette's Community Pantry](https://www.stphilips1600.org/community-services/foodpantry.cfm), [Mission Oak Cliff](https://www.missionoakcliff.org/service-list), [Harmony CDC](https://www.harmonycdc.org/food-pantry/). Three more pantries near Harmony were added from their own sites (Salvation Army Oak Cliff, Duncanville Outreach Ministry, Jan Pruitt Community Pantry); see the source URL per row in `data/pantry_hours.csv`. On 2026-12-01 I added five more from official pages: two Salvation Army centers (Carr P. Collins and Pleasant Grove) from the Salvation Army of North Texas hunger page, Brother Bill's Helping Hand's West Dallas and South Dallas locations from its own site, and the MLK Fresh Produce Distribution from the MLK Community Center's 2026 brochure. Pantries found only on aggregator sites are listed in `data/pantry_candidates.csv` until their hours can be confirmed. On 2026-12-02 every pantry was re-checked against its official page (no pantry was contacted); the changes, with old and new values and sources, are in `docs/verification_2026-12-02.md` and `docs/verification_2026-12-02.csv`. That check also added four Dallas College sites (Pleasant Grove and West Dallas Centers, Mountain View and Richland Campuses) that are open to the public only on listed Community Pantry Days, and moved RedBird to its listed dates.
- **Event-only pantries (`dates` column):** a row with a `dates` value (a `;`-separated list of `YYYY-MM-DD`) runs only on those dates. `run_week.py` includes it only in a week that contains one of the dates, a single-day run with `--day` alone leaves it out, and guide pages mark it with § and list its next dates.
- **Geocoding:** US Census Bureau geocoder; OpenStreetMap Nominatim as a fallback; Harmony CDC's coordinates were entered by hand from a Texas HHSC facility listing (`data/manual_coordinates.csv`).

## Limitations

- **Scheduled service only.** No delays, cancellations, real-time data, or fare/payment issues.
- **Most last-check-in times are assumed** (closing time, or 30 minutes earlier), flagged `checkin_assumed` in the data. Pleasant Grove publishes one (10:30 a.m. for new clients), and Inspired Vision has confirmed that it serves until its 5:00 pm closing time. Harmony's last intake time within its hours is not stated.
- **Walk-in acceptance is unconfirmed for several pantries.** Holy Trinity and Wilkinson (returning clients need an appointment; new-client intake is capped) are marked limited; Salvation Army Oak Cliff, Salvation Army Pleasant Grove and Salvation Army Carr P. Collins are marked unverified; Duncanville Outreach Ministry and Jan Pruitt require registration (Harmony, Mission Oak Cliff and MLK Fresh Produce have confirmed same-day service without an appointment); and Aunt Bette's open-enrollment window ended Oct 31, 2026, though walk-ins from any ZIP still get limited emergency food. Brother Bill's Helping Hand West Dallas says it cannot register someone new on a distribution day, so it is marked `registered_only`: it is analysed as a place someone might leave from, but never counted as a backup. Its South Dallas Community Market is marked the same way as a conservative choice until confirmed; its page requires in-person registration but does not state that rule for that site. The `walkin_status` values are walkin, registration, limited, unverified, appointment (left out by default) and registered_only. Running the Tuesday analysis without the appointment, unverified and limited sites (`--exclude appointment,unverified,limited`; 10 Tuesday sessions remain including Harmony and MLK Fresh Produce, and Jan Pruitt and Duncanville still require registration) changes the results somewhat, because some backups were unverified sites; rerun it to see the current figures.
- **Eligibility is only partly modeled.** ZIP-code rules are used where stated; income, ID and proof-of-address requirements are not.
- **Small sample.** The Tuesday results above use 15 pantry sessions at 13 sites. The data holds 22 pantry sites across the week (from 3 or 4 sites on a Saturday, depending on the week of the month, to 15 sessions at 13 sites on Tuesdays; Friday varies with the Dallas College Community Pantry Days), but several are unverified or need registration. Pantries not in the sample could change every conclusion above.
- **Walking is estimated from straight-line distance** with a detour factor, not street routing, and it assumes an able-bodied walker. It does not model wheelchairs, strollers, carrying food, weather, or safety.
- **Robust requires a first DART stop within the pessimistic walk limit** (0.6 km straight-line). A pantry farther than that from every stop shows 0% robust even when a trip works for a faster walker; the weekly guide pages show both shares in that case. Pantries with no stop within 1.2 km (currently Duncanville Outreach Ministry and Jan Pruitt) cannot start a trip under any assumption set.
- **Walk-only trips are only partly modeled.** A rider can walk all the way only when both pantries are within the walking limit of one shared DART stop (walk to the stop, then on to the pantry); any other walk-only trip is not counted. In the current data this applies to four site pairs under the faster-walking assumptions (Stewpot and MLK Fresh Produce, Aunt Bette's and MLK Fresh Produce, Pleasant Grove Food Pantry and Salvation Army Pleasant Grove, Harmony and Dallas College RedBird) and to one under the pessimistic set (Harmony and RedBird, which are never open on the same day), so no robust share depends on a walk-only trip.
- **A scheduled connection is not a successful pickup.** Pantries can run out of food before their cutoff.
- **Not for individual advice.** Do not use this to tell a specific person where to go; hours change and the data is unconfirmed.

## Roadmap

- Replies from pantries on cutoffs and walk-in rules; replace assumed times with confirmed ones.
- Add pantries across more of Dallas, using the North Texas Food Bank's partner list.
- Ask each pantry whether the findings are useful to them, and get permission before naming any of them.
- Rerun on the next DART feed (the current one ends 2027-01-31).
- Recheck the planner validation trips on the current feed.
- Publish weekly results once each pantry has reviewed its page.
- Calibrate walking times against more planner comparisons.
- A concrete, checkable scheduling suggestion for any pair that stays a near-miss after confirmation.

## Repository layout

```
src/pantrynet/    gtfs.py (loader), csa.py (router), analysis.py, plots.py, synth.py (demo data)
scripts/          fetch_and_check_dart.py, build_pantries.py, run_analysis.py, run_robust.py, run_week.py, make_guides.py,
                  explain_trip.py, validate_trips.py, make_report_figures.py, update.sh (monthly refresh)
data/             pantry_hours.csv (sourced hours), pantry_candidates.csv (found but not yet verified), validation_trips.csv (planner benchmarks),
                  manual_coordinates.csv, pantries_template.csv
docs/             figures used in this README, example launchd job for update.sh
tests/            14 tests
```

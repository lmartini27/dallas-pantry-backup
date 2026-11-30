# Dallas Pantry Backup

**If someone arrives at a Dallas food pantry and leaves empty-handed, can they still reach a second pantry by DART before it stops taking people?**

A pantry map shows where pantries are. It does not show whether a second pantry is *open, reachable and still accepting people* by the time you get there. This project combines published pantry hours with DART's scheduled bus and rail service to answer that, pair by pair and minute by minute.

> **Status: preliminary.** One service day (Tuesday, Dec 1, 2026), 12 pantries, scheduled service only, and most pantries' last check-in times are *assumed*, not published. The method is validated against DART's trip planner on nine trips; the findings are not yet confirmed with the pantries. See [Limitations](#limitations).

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
| Wilkinson Center (WILK) | 100% | 92% |
| Aunt Bette's Community Pantry (ABCP) | 87% | 67% |
| Inspired Vision Compassion Center (IVCC) | 80% | 73% |
| Harmony CDC (HCDC)\* | 10% | 0% |
| Duncanville Outreach Ministry (DOM)\* | 0% | 0% |
| Jan Pruitt Community Pantry (two sites, one address) | 0% | 0% |

\* Walk-in policy not confirmed (see [Limitations](#limitations)). Jan Pruitt's two sessions share one address, and same-site pairs are excluded.

How to read this, honestly:

- **Pantries open at overlapping times near each other cover for one another.** The 1 pm cluster (Wilkinson, Aunt Bette's, Mission Oak Cliff) plus all-day Inspired Vision accounts for most of the high numbers. This is a statement about *this sample of 12*, not about Dallas.
- **Late afternoon is thin.** Coverage drops for Aunt Bette's and Inspired Vision when cutoffs move earlier, because most other pantries have closed by 3 to 4 pm. That is a schedule gap, so it does not depend on walking-speed assumptions.
- **Harmony CDC (open 3:00-5:30 pm) has almost no backup, for two reasons.** Only Wilkinson (closes 4:00 pm), Aunt Bette's (4:45 pm) and Inspired Vision (5:00 pm) are still open when it opens, and the transit trips to them are long. For a rider leaving at 3:05 pm, both this model and DART's planner reach Inspired Vision at about 5:25 pm, after it closes. Only the earliest departure, under optimistic walking assumptions, gets there (about 4:52 pm) before the 5:00 pm closing time, and that is 22 minutes too late for the more conservative "close minus 30" cutoff. Harmony's walk-in policy is also unverified.
- **Aunt Bette's to Stewpot is a schedule mismatch, not a transit one.** The Stewpot's pantry closes at 1:00 pm, the minute Aunt Bette's opens, and the trip takes about 25 minutes.
- **Duncanville Outreach Ministry and Jan Pruitt show 0%.** They are in the suburbs of Duncanville and Lancaster, away from the rest of the sample, so riders leaving them cannot reach another pantry in time. I have not run an itinerary check on each pair, so treat the reason as likely distance, not proven. Jan Pruitt's two sessions share one address and same-site pairs are excluded, so they cannot back each other up.
- **Two connections are fragile.** Inspired Vision to Pleasant Grove works only if the rider catches a 9:41 bus after a ~10-minute walk; a slower walker lands at or after Pleasant Grove's 10:30 a.m. new-client cutoff. Harmony to Inspired Vision (closing-time cutoff) and Harmony to Aunt Bette's (close-minus-30 cutoff) also work only under fast-walking assumptions.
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

Other scripts find the smallest change at a destination that would create a backup, and test shifting one pantry's window by 15 to 60 minutes with total hours fixed.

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
python -m pytest tests                                   # 10 tests

# 1. download DART's schedule and check it covers your date
python scripts/fetch_and_check_dart.py --date 2026-12-01

# 2. build the pantry input for one weekday (geocodes via the US Census geocoder;
#    if an address fails, fill lat/lon in data/pantry_hours.csv by hand)
python scripts/build_pantries.py --day Tue                                        # cutoff = closing time
python scripts/build_pantries.py --day Tue --assume-checkin-before-close 30       # more conservative

# 3. analyse
python scripts/run_robust.py --gtfs data/dart_gtfs --pantries data/pantries.csv --date 2026-12-01 --tag _close
python scripts/explain_trip.py --from IVCC --to PGFP --depart 09:25               # itinerary for spot-checking
python scripts/validate_trips.py                                                  # compare with the planner benchmarks

# 4. figures
python scripts/make_report_figures.py --tags _close _m30 --labels "cutoff = closing time" "cutoff = close - 30 min"
```

Running `python scripts/run_analysis.py` with no arguments uses a made-up synthetic city so you can test the pipeline without any real data. All figures from that mode are stamped SYNTHETIC.

DART's schedule changes periodically (the feed used here covers 2026-11-15 to 2026-12-06), so rerun step 1 and choose a date inside the feed you download.

## Data sources

- **Transit:** DART static GTFS feed, `https://www.dart.org/transitdata/latest/google_transit.zip` (feed version V761-218-220-20261115, service dates 2026-11-15 to 2026-12-06). The feed is not redistributed here; please review DART's terms before reusing or republishing it. This project is not affiliated with or endorsed by DART.
- **Pantry hours and rules:** read from each organization's own web page on 2026-11-21, with the URL recorded per row in `data/pantry_hours.csv`. Partly confirmed by email since (two pantries have replied on hours or walk-in rules, reflected in the data); the rest are unconfirmed. Pantries: [Pleasant Grove Food Pantry](https://www.pleasantgrovefoodpantry.org/our-clients), [Inspired Vision Compassion Center](https://www.ivcompassion.org/faq), [The Stewpot](https://www.thestewpot.org/food-pantry), [Wilkinson Center](https://www.thewilkinsoncenter.org/food-and-support-services/), [Vickery Meadow Food Pantry](https://vickerymeadowna.org/need-food/), [Holy Trinity Food Pantry](https://htdallas.org/ht-food-pantry/), [Aunt Bette's Community Pantry](https://www.stphilips1600.org/community-services/foodpantry.cfm), [Mission Oak Cliff](https://www.missionoakcliff.org/service-list), [Harmony CDC](https://www.harmonycdc.org/food-pantry/). Three more pantries near Harmony were added from their own sites (Salvation Army Oak Cliff, Duncanville Outreach Ministry, Jan Pruitt Community Pantry); see the source URL per row in `data/pantry_hours.csv`.
- **Geocoding:** US Census Bureau geocoder; OpenStreetMap Nominatim as a fallback; Harmony CDC's coordinates were entered by hand from a Texas HHSC facility listing (`data/manual_coordinates.csv`).

## Limitations

- **Scheduled service only.** No delays, cancellations, real-time data, or fare/payment issues.
- **Most last-check-in times are assumed** (closing time, or 30 minutes earlier), flagged `checkin_assumed` in the data. Only Pleasant Grove publishes one (10:30 a.m. for new clients).
- **Walk-in acceptance is unconfirmed for several pantries.** Holy Trinity is marked limited, Harmony, Salvation Army Oak Cliff and Duncanville Outreach Ministry are marked unverified, and Aunt Bette's page lists open enrollment only through Oct 31, 2026. Running the analysis without the appointment, unverified and limited sites (`--exclude appointment,unverified,limited`; 8 pantries remain, and Jan Pruitt still requires registration) lowers Aunt Bette's and Inspired Vision to 60% and 63% at the close-minus-30 cutoff (from 67% and 73%), because some of their backups were unverified sites; the other origins are unchanged.
- **Eligibility is only partly modeled.** ZIP-code rules are used where stated; income, ID and proof-of-address requirements are not.
- **Small sample, one weekday.** Twelve pantries on one Tuesday. Pantries not in the sample could change every conclusion above.
- **Walking is estimated from straight-line distance** with a detour factor, not street routing, and it assumes an able-bodied walker. It does not model wheelchairs, strollers, carrying food, weather, or safety.
- **A scheduled connection is not a successful pickup.** Pantries can run out of food before their cutoff.
- **Not for individual advice.** Do not use this to tell a specific person where to go; hours change and the data is unconfirmed.

## Roadmap

- Replies from pantries on cutoffs and walk-in rules; replace assumed times with confirmed ones.
- Add pantries across more of Dallas, using the North Texas Food Bank's partner list.
- Ask each pantry whether the findings are useful to them, and get permission before naming any of them.
- Rerun on the next DART feed (the current one ends 2026-12-06).
- Run other weekdays and Saturdays.
- Calibrate walking times against more planner comparisons.
- A concrete, checkable scheduling suggestion for any pair that stays a near-miss after confirmation.

## Repository layout

```
src/pantrynet/    gtfs.py (loader), csa.py (router), analysis.py, plots.py, synth.py (demo data)
scripts/          fetch_and_check_dart.py, build_pantries.py, run_analysis.py, run_robust.py,
                  explain_trip.py, validate_trips.py, make_report_figures.py
data/             pantry_hours.csv (sourced hours), validation_trips.csv (planner benchmarks),
                  manual_coordinates.csv, pantries_template.csv
docs/             figures used in this README
tests/            10 tests
```

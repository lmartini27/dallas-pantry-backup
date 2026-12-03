# Hours check, 2026-12-02

Every pantry in `data/pantry_hours.csv` was checked against its own official page (or the operator's page) on 2026-12-02.
The row-by-row record is in `docs/verification_2026-12-02.csv` (pantry, day, field, old value, new value, source, reason).
No pantry was contacted in this pass; statuses that came from operator emails were kept.

## Unchanged (page matches the file)

Pleasant Grove Food Pantry, Inspired Vision Compassion Center, The Stewpot, Vickery Meadow, Holy Trinity, Mission Oak Cliff,
Harmony CDC, Brother Bill's (hours; see status change below), Salvation Army Carr P. Collins (hours unchanged; its source page moved).

## Changed

| Pantry | Change | Why |
|---|---|---|
| Dallas College Workforce Center at RedBird | Now open to the public only on listed dates (Dec 4, Jan 22, Feb 12, Feb 26, Mar 5, Apr 2, 16, 23, 30, May 7), not every Friday | Dallas College lists Community Pantry Days separately for "Centers" and "Campuses"; RedBird is a Center |
| Salvation Army Oak Cliff | Tue/Thu open 8:00 (was 9:00); conflict note removed | The Oak Cliff page and the North Texas hunger page now agree: Tue/Thu 8-12, Wed 10-12 |
| Salvation Army Pleasant Grove | Tuesday only, 9:00-10:30 and 1:00-2:30 (was Tue-Fri 9-12 and 1-3). Wed/Thu/Fri removed | Both official pages agree on Tuesday and the shorter times. The second day conflicts (corps page: Wednesday; regional page: Thursday), so it is left out until confirmed |
| Wilkinson Center | Status `limited` (was `walkin`) | Returning clients need an appointment; new clients walk in with a cap on new-client intakes |
| Duncanville Outreach Ministry | Status `registration`; ZIPs 75116 and 75137; all five weekdays | Assistance page: registration needs IDs and proof of income; serves 75116 and 75137; hours Mon-Fri 9:30-12:30 |
| Jan Pruitt Community Pantry | Full schedule: Tue/Thu/Sat 8-10 and 12-2; Wed/Fri 12-3. Staff email removed from notes | Catholic Charities page; privacy rule |
| MLK Fresh Produce (Miles of Freedom) | Status `unverified`; Tuesday opens 12:00; Friday left out | Miles of Freedom's page (Mon 10-2, Tue 12-2, Wed-Fri 10-2) and the 2026 MLK Center brochure (Mon-Thu 10-1:30) disagree; rows use the overlap (superseded the same day: see below) |
| Aunt Bette's | Notes only | The open-enrollment window (to Oct 31) has passed; walk-ins from any ZIP still get limited emergency food |
| Brother Bill's (both) | Status `registered_only` (matches the Mac copy) | Each location requires in-person registration; West Dallas cannot register someone new on a distribution day |

## Added (Fridays, listed dates only)

From the Dallas College Community Pantry Day list ("open to everyone, not just students", no registration):
Pleasant Grove Center and West Dallas Center (Centers dates, 9 am-4 pm), Mountain View Campus and Richland Campus
(Campuses dates: most Fridays; none listed for Dec 25, Jan 1, Feb 5, Mar 19 or Mar 26; 9 am-5 pm). Serving cutoffs are not
published, so the model's assumed cutoff applies (marked * in guides).

## Operator confirmation, later on 2026-12-02: MLK Fresh Produce

The operator answered by email (reply recorded as a fact; no names). This replaces the overlap used above:

- Mon-Thu 10:00 am-1:30 pm, so Tuesday opens 10:00 again (was 12:00). No Friday distribution.
- No set last-arrival time; arriving by 1:00 pm is advised, and the pantry may close early if food runs out or foot traffic is
  low. The rows use 13:00 as `last_checkin`; this is advice, not a posted cutoff.
- Open to anyone: no registration, ZIP or income rules. Status `walkin` (was `unverified`), `eligible_zips` ALL.
- The Friday entry was removed from `data/pantry_candidates.csv`.

## New data rule: `dates` column

Optional `;`-separated list of `YYYY-MM-DD`. A row with dates runs only on those dates when `--date` is given (as
`run_week.py` does), and is left out when only `--day` is given. Guides mark such pantries with § and show the next
listed dates.

## DART data

- Current feed: `https://www.dart.org/transitdata/latest/google_transit.zip` (linked from dart.org "Fixed Route Schedule").
  DART says the feed is republished for schedule changes, weather and special events, and asks users to check often.
- DART's legal notice: no warranty on accuracy, and commercial use of dart.org materials (including graphics) needs written
  permission. This project is non-commercial; do not use DART logos; say "Schedule data: DART GTFS" and that the project is
  not affiliated with DART.
- The DART planner (GoPass web) showed no trips for Tue Dec 8 when checked on Dec 2 (Dec 3 worked), so validation on the
  Dec 7 feed is still to do.

## Still unconfirmed (ask the pantry)

Serving cutoffs at Stewpot, Wilkinson, Vickery Meadow, Holy Trinity, Aunt Bette's, Mission Oak Cliff, Harmony, Salvation
Army sites, Jan Pruitt, Duncanville and Dallas College; Salvation Army Pleasant Grove's second day; whether Salvation Army sites serve walk-up visitors; whether Duncanville serves a first-time client the
same day.

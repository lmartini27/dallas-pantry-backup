"""Robustness bracketing shared by run_robust.py and run_week.py.

Each (origin, destination, departure) is classified:
  ROBUST    a backup even under pessimistic assumptions (slow walker, short max walk, longer buffers)
  POSSIBLE  a backup only under baseline/optimistic assumptions
  NO        not a backup even under optimistic assumptions
"""
from __future__ import annotations
import pandas as pd
from . import csa, analysis

SETS = {
    "optimistic": csa.Params(walk_kmh=5.5, detour=1.15, max_walk_km=1.2, transfer_min=3, foot_buffer_min=0.5),
    "baseline": csa.Params(),
    "pessimistic": csa.Params(walk_kmh=3.6, detour=1.35, max_walk_km=0.6, transfer_min=5, foot_buffer_min=2.0),
}


def run(net, pantries: pd.DataFrame, miss: float = 30.0, verbose: bool = True):
    """Returns (scenarios, coverage, pairs, routers). routers[name] can be reused for itineraries.
    Destinations with a walkin_status in analysis.NOT_A_DESTINATION are skipped by scenario_table, so they never
    count as backups here; they still appear as origins (with 0% if nothing else is reachable)."""
    tabs, routers = {}, {}
    for name, prm in SETS.items():
        if verbose:
            print("  running", name, "...", flush=True)
        routers[name] = csa.Router(net, prm)
        t = analysis.scenario_table(routers[name], pantries, miss_limit=miss)
        tabs[name] = t.set_index(["origin", "dest", "depart"])
    key = tabs["baseline"].index
    df = pd.DataFrame(index=key)
    for name in SETS:
        t = tabs[name].reindex(key)
        df[f"backup_{name}"] = t["backup"].astype(bool)
        df[f"slack_{name}"] = t["slack_min"]
        df[f"arrive_{name}"] = t["arrive"]
    df["eligible_overlap"] = tabs["baseline"]["eligible_overlap"]
    df["class"] = "NO"
    df.loc[df.backup_optimistic | df.backup_baseline, "class"] = "POSSIBLE"
    df.loc[df.backup_pessimistic, "class"] = "ROBUST"
    df["definite_near_miss"] = (~df.backup_optimistic) & df.eligible_overlap & (df.slack_optimistic < 0) & (df.slack_optimistic >= -miss)
    sc = df.reset_index()

    if sc.empty:
        cov = pd.DataFrame(columns=["origin", "share_robust_backup", "share_possible_backup"])
        pairs = pd.DataFrame(columns=["origin", "dest", "robust", "possible", "best_slack_optimistic", "n_definite_near_miss"])
        return sc, cov, pairs, routers
    per_dep = sc.groupby(["origin", "depart"]).agg(robust=("class", lambda s: (s == "ROBUST").sum()),
                                                   possible=("class", lambda s: (s != "NO").sum())).reset_index()
    cov = per_dep.groupby("origin").agg(share_robust_backup=("robust", lambda s: (s > 0).mean()),
                                        share_possible_backup=("possible", lambda s: (s > 0).mean())).reset_index()
    # origins with no other pantry at all that day still get a row (0%)
    missing = sorted(set(pantries.pantry_id) - set(cov.origin))
    if missing:
        cov = pd.concat([cov, pd.DataFrame({"origin": missing, "share_robust_backup": 0.0, "share_possible_backup": 0.0})],
                        ignore_index=True)
    pairs = sc.groupby(["origin", "dest"]).agg(
        robust=("class", lambda s: (s == "ROBUST").any()), possible=("class", lambda s: (s != "NO").any()),
        best_slack_optimistic=("slack_optimistic", "max"), n_definite_near_miss=("definite_near_miss", "sum")).reset_index()
    return sc, cov, pairs, routers

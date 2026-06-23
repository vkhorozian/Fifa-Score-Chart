"""Compute FIFA group-stage standings from match results."""

from __future__ import annotations

from collections import defaultdict
from typing import Any

from src.fetch_espn import normalize_team_name


def _empty_row(team: str) -> dict[str, Any]:
    return {
        "team": team,
        "played": 0,
        "won": 0,
        "drawn": 0,
        "lost": 0,
        "gf": 0,
        "ga": 0,
        "gd": 0,
        "points": 0,
    }


def compute_group_standings(matches: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    """Return standings keyed by group letter (A-L) from finished group-stage matches."""
    tables: dict[str, dict[str, dict[str, Any]]] = defaultdict(dict)

    for match in matches:
        group = match.get("group", "")
        if not group or match.get("placeholder"):
            continue
        if match.get("status") != "finished":
            continue
        if match.get("home_score") is None or match.get("away_score") is None:
            continue

        home = normalize_team_name(match["home_team"])
        away = normalize_team_name(match["away_team"])
        hs = int(match["home_score"])
        aws = int(match["away_score"])

        for team in (home, away):
            if team not in tables[group]:
                tables[group][team] = _empty_row(team)

        tables[group][home]["played"] += 1
        tables[group][away]["played"] += 1
        tables[group][home]["gf"] += hs
        tables[group][home]["ga"] += aws
        tables[group][away]["gf"] += aws
        tables[group][away]["ga"] += hs

        if hs > aws:
            tables[group][home]["won"] += 1
            tables[group][away]["lost"] += 1
            tables[group][home]["points"] += 3
        elif hs < aws:
            tables[group][away]["won"] += 1
            tables[group][home]["lost"] += 1
            tables[group][away]["points"] += 3
        else:
            tables[group][home]["drawn"] += 1
            tables[group][away]["drawn"] += 1
            tables[group][home]["points"] += 1
            tables[group][away]["points"] += 1

    result: dict[str, list[dict[str, Any]]] = {}
    for group in sorted(tables.keys()):
        rows = list(tables[group].values())
        for row in rows:
            row["gd"] = row["gf"] - row["ga"]
        rows.sort(key=lambda r: (-r["points"], -r["gd"], -r["gf"], r["team"]))
        for i, row in enumerate(rows, start=1):
            row["position"] = i
        result[group] = rows

    return result


def goals_by_team(matches: list[dict[str, Any]], group_stage_only: bool = True) -> dict[str, int]:
    """Total goals scored per team in finished matches."""
    totals: dict[str, int] = defaultdict(int)
    for match in matches:
        if match.get("status") != "finished":
            continue
        if group_stage_only and not match.get("group"):
            continue
        if match.get("home_score") is None:
            continue
        home = normalize_team_name(match["home_team"])
        away = normalize_team_name(match["away_team"])
        totals[home] += int(match["home_score"])
        totals[away] += int(match["away_score"])
    return dict(totals)

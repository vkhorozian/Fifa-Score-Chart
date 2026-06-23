"""Merge OpenFootball and ESPN feeds into a unified match list."""

from __future__ import annotations

from copy import deepcopy
from typing import Any

from src.fetch_espn import fetch_espn, normalize_team_name
from src.fetch_openfootball import fetch_openfootball


def _match_key(date: str, home: str, away: str) -> tuple[str, str, str]:
    h = normalize_team_name(home)
    a = normalize_team_name(away)
    if h > a:
        h, a = a, h
    return (date, h, a)


def _espn_index(espn_matches: list[dict[str, Any]]) -> dict[tuple[str, str, str], dict[str, Any]]:
    index: dict[tuple[str, str, str], dict[str, Any]] = {}
    for m in espn_matches:
        key = _match_key(m["date"], m["home_team"], m["away_team"])
        index[key] = m
    return index


def merge_matches(
    openfootball: list[dict[str, Any]], espn: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """Overlay ESPN live scores onto OpenFootball schedule."""
    espn_by_key = _espn_index(espn)
    merged: list[dict[str, Any]] = []

    for of_match in openfootball:
        match = deepcopy(of_match)
        home = normalize_team_name(match["home_team"])
        away = normalize_team_name(match["away_team"])
        match["home_team"] = home
        match["away_team"] = away

        key = _match_key(match["date"], home, away)
        espn_match = espn_by_key.get(key)

        if espn_match:
            if espn_match["status"] == "live":
                match["status"] = "live"
                match["home_score"] = espn_match["home_score"]
                match["away_score"] = espn_match["away_score"]
                match["clock"] = espn_match.get("clock", "")
                match["status_detail"] = espn_match.get("status_detail", "")
                match["score_source"] = "espn"
            elif espn_match["status"] == "finished" and match["status"] != "finished":
                match["status"] = "finished"
                match["home_score"] = espn_match["home_score"]
                match["away_score"] = espn_match["away_score"]
                match["score_source"] = "espn"
            elif match["status"] == "finished":
                match["score_source"] = "openfootball"
            else:
                match["score_source"] = match.get("source", "openfootball")
        elif match["status"] == "finished":
            match["score_source"] = "openfootball"
        else:
            match["score_source"] = match.get("source", "openfootball")

        merged.append(match)

    return merged


def load_all_matches() -> dict[str, Any]:
    """Fetch both sources and merge. Returns metadata + matches."""
    of_matches, of_error = fetch_openfootball()
    espn_matches, espn_error = fetch_espn()
    merged = merge_matches(of_matches, espn_matches) if of_matches else []

    return {
        "matches": merged,
        "errors": {"openfootball": of_error, "espn": espn_error},
        "openfootball_count": len(of_matches),
        "espn_count": len(espn_matches),
    }

"""Fetch and parse OpenFootball World Cup 2026 JSON."""

from __future__ import annotations

import re
from typing import Any

import requests

from src.config import OPENFOOTBALL_URL, REQUEST_TIMEOUT


def _parse_goals(goal_list: list[dict[str, Any]] | None, team: str) -> list[dict[str, Any]]:
    if not goal_list:
        return []
    goals = []
    for g in goal_list:
        goals.append(
            {
                "scorer": g.get("name", "Unknown"),
                "minute": g.get("minute", ""),
                "team": team,
                "penalty": bool(g.get("penalty")),
                "owngoal": bool(g.get("owngoal")),
            }
        )
    return goals


def _is_placeholder(team: str) -> bool:
    return bool(re.match(r"^[WL]\d+$", team))


def parse_openfootball_matches(data: dict[str, Any]) -> list[dict[str, Any]]:
    """Parse raw OpenFootball JSON into normalized match dicts."""
    matches: list[dict[str, Any]] = []
    for raw in data.get("matches", []):
        team1 = raw.get("team1", "")
        team2 = raw.get("team2", "")
        score = raw.get("score")
        home_score = None
        away_score = None
        status = "scheduled"

        if score and "ft" in score:
            home_score, away_score = score["ft"]
            status = "finished"
        elif _is_placeholder(team1) or _is_placeholder(team2):
            status = "scheduled"

        group = raw.get("group", "")
        if group.startswith("Group "):
            group = group.replace("Group ", "")

        goals = _parse_goals(raw.get("goals1"), team1) + _parse_goals(raw.get("goals2"), team2)

        matches.append(
            {
                "date": raw.get("date", ""),
                "time": raw.get("time", ""),
                "round": raw.get("round", ""),
                "group": group,
                "venue": raw.get("ground", ""),
                "home_team": team1,
                "away_team": team2,
                "home_score": home_score,
                "away_score": away_score,
                "status": status,
                "goals": goals,
                "num": raw.get("num"),
                "source": "openfootball",
                "placeholder": _is_placeholder(team1) or _is_placeholder(team2),
            }
        )
    return matches


def fetch_openfootball() -> tuple[list[dict[str, Any]], str | None]:
    """Download OpenFootball data. Returns (matches, error_message)."""
    try:
        response = requests.get(OPENFOOTBALL_URL, timeout=REQUEST_TIMEOUT)
        response.raise_for_status()
        matches = parse_openfootball_matches(response.json())
        return matches, None
    except requests.RequestException as exc:
        return [], str(exc)

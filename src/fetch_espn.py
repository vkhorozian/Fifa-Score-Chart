"""Fetch and parse ESPN FIFA World Cup scoreboard."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import requests

from src.config import ESPN_SCOREBOARD_URL, REQUEST_TIMEOUT, TEAM_ALIASES


def normalize_team_name(name: str) -> str:
    """Map ESPN / alternate names to OpenFootball canonical names."""
    return TEAM_ALIASES.get(name, name)


def _parse_status(status_type: dict[str, Any]) -> str:
    state = status_type.get("state", "")
    if state == "in":
        return "live"
    if state == "post" or status_type.get("completed"):
        return "finished"
    return "scheduled"


def _parse_score(value: str | int | None) -> int | None:
    if value is None or value == "":
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def parse_espn_events(events: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Parse ESPN scoreboard events into normalized match dicts."""
    matches: list[dict[str, Any]] = []
    for event in events:
        competitions = event.get("competitions", [])
        if not competitions:
            continue
        comp = competitions[0]
        competitors = comp.get("competitors", [])
        if len(competitors) < 2:
            continue

        home = away = None
        for c in competitors:
            if c.get("homeAway") == "home":
                home = c
            elif c.get("homeAway") == "away":
                away = c

        if not home or not away:
            home, away = competitors[0], competitors[1]

        home_name = normalize_team_name(home.get("team", {}).get("displayName", ""))
        away_name = normalize_team_name(away.get("team", {}).get("displayName", ""))
        status_type = comp.get("status", {}).get("type", {})
        status = _parse_status(status_type)

        date_str = event.get("date", "")
        match_date = ""
        if date_str:
            try:
                dt = datetime.fromisoformat(date_str.replace("Z", "+00:00"))
                match_date = dt.astimezone(timezone.utc).strftime("%Y-%m-%d")
            except ValueError:
                match_date = date_str[:10]

        matches.append(
            {
                "date": match_date,
                "home_team": home_name,
                "away_team": away_name,
                "home_score": _parse_score(home.get("score")),
                "away_score": _parse_score(away.get("score")),
                "status": status,
                "clock": comp.get("status", {}).get("displayClock", ""),
                "status_detail": status_type.get("shortDetail", ""),
                "venue": (event.get("venue") or {}).get("fullName", ""),
                "espn_id": event.get("id"),
                "source": "espn",
            }
        )
    return matches


def fetch_espn(date: str | None = None) -> tuple[list[dict[str, Any]], str | None]:
    """Download ESPN scoreboard. Optional date in YYYY-MM-DD or YYYYMMDD."""
    params: dict[str, str] = {}
    if date:
        params["dates"] = date.replace("-", "")
    try:
        response = requests.get(
            ESPN_SCOREBOARD_URL,
            params=params or None,
            timeout=REQUEST_TIMEOUT,
            headers={"User-Agent": "FifaScoreChart/1.0"},
        )
        response.raise_for_status()
        events = response.json().get("events", [])
        return parse_espn_events(events), None
    except requests.RequestException as exc:
        return [], str(exc)

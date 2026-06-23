"""Load and search the static teams lookup file."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

TEAMS_PATH = Path(__file__).resolve().parent.parent / "data" / "teams.json"


def load_teams() -> list[dict[str, Any]]:
    with TEAMS_PATH.open(encoding="utf-8") as f:
        return json.load(f)


def search_teams(query: str) -> list[dict[str, Any]]:
    q = query.strip().lower()
    if not q:
        return load_teams()
    return [
        t
        for t in load_teams()
        if q in t["name"].lower() or q in t["code"].lower() or q == t["group"].lower()
    ]


def team_by_name(name: str) -> dict[str, Any] | None:
    name_lower = name.lower()
    for t in load_teams():
        if t["name"].lower() == name_lower:
            return t
    return None

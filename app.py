"""FIFA World Cup 2026 Score Dashboard."""

from __future__ import annotations

from datetime import date, datetime

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.config import CACHE_TTL_SECONDS
from src.merge_matches import load_all_matches
from src.standings import compute_group_standings, goals_by_team
from src.teams import load_teams, team_by_name


@st.cache_data(ttl=CACHE_TTL_SECONDS)
def get_data() -> dict:
    return load_all_matches()


def _format_score(match: dict) -> str:
    if match.get("placeholder"):
        return "TBD"
    if match["status"] == "scheduled" and match.get("home_score") is None:
        return "vs"
    hs = match.get("home_score")
    aws = match.get("away_score")
    if hs is None or aws is None:
        return "vs"
    return f"{hs} – {aws}"


def _status_label(match: dict) -> str:
    if match.get("placeholder"):
        return "TBD"
    if match["status"] == "live":
        clock = match.get("clock", "")
        detail = match.get("status_detail", "LIVE")
        return f"LIVE {detail}" + (f" ({clock})" if clock else "")
    if match["status"] == "finished":
        return "FT"
    return "Scheduled"


def _matches_for_team(matches: list[dict], team_name: str) -> list[dict]:
    return [
        m
        for m in matches
        if m["home_team"] == team_name or m["away_team"] == team_name
    ]


def _match_options(finished_with_goals: list[dict]) -> dict[str, dict]:
    options: dict[str, dict] = {}
    for m in finished_with_goals:
        if not m.get("goals"):
            continue
        label = f"{m['date']} — {m['home_team']} {_format_score(m)} {m['away_team']}"
        options[label] = m
    return options


def main() -> None:
    st.set_page_config(
        page_title="FIFA World Cup 2026",
        page_icon="⚽",
        layout="wide",
    )

    st.title("FIFA World Cup 2026 Score Dashboard")
    st.caption("Live scores and standings — data refreshed on each load")

    col_refresh, col_updated = st.columns([1, 4])
    with col_refresh:
        if st.button("Refresh data", type="primary"):
            get_data.clear()
            st.rerun()

    payload = get_data()
    matches: list[dict] = payload["matches"]
    errors = payload["errors"]

    with col_updated:
        st.write(f"**Last updated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    if errors.get("openfootball"):
        st.error(f"OpenFootball feed unavailable: {errors['openfootball']}")
    if errors.get("espn"):
        st.warning(f"ESPN live feed unavailable (using OpenFootball only): {errors['espn']}")

    if not matches:
        st.stop()

    # --- Sidebar: team lookup ---
    with st.sidebar:
        st.header("Team lookup")
        teams = load_teams()
        team_names = [t["name"] for t in teams]
        selected_team = st.selectbox("Select a team", ["—"] + sorted(team_names))

        if selected_team != "—":
            info = team_by_name(selected_team)
            if info:
                st.markdown(f"**Group {info['group']}** · {info['code']} · {info['confederation']}")
                team_matches = _matches_for_team(matches, selected_team)
                st.markdown(f"**{len(team_matches)} matches** in schedule")
                for m in sorted(team_matches, key=lambda x: x["date"]):
                    opp = m["away_team"] if m["home_team"] == selected_team else m["home_team"]
                    side = "vs" if m["home_team"] == selected_team else "@"
                    st.text(f"{m['date']} {side} {opp}  {_format_score(m)}  [{_status_label(m)}]")

    today = date.today().isoformat()
    finished = [m for m in matches if m["status"] == "finished"]
    live = [m for m in matches if m["status"] == "live"]
    today_matches = [m for m in matches if m["date"] == today]
    total_goals = sum(
        (m.get("home_score") or 0) + (m.get("away_score") or 0)
        for m in finished
        if m.get("home_score") is not None
    )

    # --- Overview metrics ---
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Matches played", len(finished))
    m2.metric("Total goals", total_goals)
    m3.metric("Live now", len(live))
    m4.metric("Today's matches", len(today_matches))

    tab_scores, tab_standings, tab_charts, tab_schedule = st.tabs(
        ["Scores", "Standings", "Charts", "Full schedule"]
    )

    # --- Scores tab ---
    with tab_scores:
        if live:
            st.subheader("Live matches")
            for m in live:
                st.markdown(
                    f"**🔴 {_status_label(m)}** — {m['home_team']} **{_format_score(m)}** {m['away_team']}  "
                    f"({m.get('venue', '')})"
                )

        if today_matches:
            st.subheader("Today")
            for m in today_matches:
                badge = "🔴" if m["status"] == "live" else ""
                with st.expander(
                    f"{badge} {m['home_team']} {_format_score(m)} {m['away_team']} — {_status_label(m)}"
                ):
                    st.write(f"**Round:** {m.get('round', '')} · **Group:** {m.get('group') or '—'}")
                    st.write(f"**Venue:** {m.get('venue', '')} · **Time:** {m.get('time', '')}")
                    if m.get("goals"):
                        for g in m["goals"]:
                            flags = []
                            if g.get("penalty"):
                                flags.append("pen")
                            if g.get("owngoal"):
                                flags.append("OG")
                            extra = f" ({', '.join(flags)})" if flags else ""
                            st.write(f"{g['minute']}' {g['scorer']} ({g['team']}){extra}")

        st.subheader("Recent results")
        recent = sorted(
            [m for m in finished if not m.get("placeholder")],
            key=lambda x: (x["date"], x.get("time", "")),
            reverse=True,
        )[:20]

        rows = []
        for m in recent:
            rows.append(
                {
                    "Date": m["date"],
                    "Home": m["home_team"],
                    "Score": _format_score(m),
                    "Away": m["away_team"],
                    "Group": m.get("group") or "—",
                    "Round": m.get("round", ""),
                    "Status": _status_label(m),
                }
            )
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

    # --- Standings tab ---
    with tab_standings:
        st.subheader("Group standings")
        standings = compute_group_standings(matches)
        group_letters = sorted(standings.keys())
        cols = st.columns(3)
        for i, group in enumerate(group_letters):
            with cols[i % 3]:
                st.markdown(f"**Group {group}**")
                df = pd.DataFrame(standings[group])[
                    ["position", "team", "played", "won", "drawn", "lost", "gf", "ga", "gd", "points"]
                ]
                df.columns = ["#", "Team", "P", "W", "D", "L", "GF", "GA", "GD", "Pts"]
                st.dataframe(df, use_container_width=True, hide_index=True)

    # --- Charts tab ---
    with tab_charts:
        st.subheader("Goals per team (group stage)")
        goal_totals = goals_by_team(matches, group_stage_only=True)
        if goal_totals:
            goals_df = (
                pd.DataFrame(
                    [{"team": k, "goals": v} for k, v in goal_totals.items()]
                )
                .sort_values("goals", ascending=True)
                .tail(20)
            )
            fig_goals = px.bar(
                goals_df,
                x="goals",
                y="team",
                orientation="h",
                title="Top teams by goals scored (group stage)",
                labels={"goals": "Goals", "team": "Team"},
            )
            fig_goals.update_layout(height=500, yaxis={"categoryorder": "total ascending"})
            st.plotly_chart(fig_goals, use_container_width=True)

        st.subheader("Group points comparison")
        if standings:
            points_rows = []
            for group, rows in standings.items():
                for row in rows:
                    points_rows.append(
                        {"group": f"Group {group}", "team": row["team"], "points": row["points"]}
                    )
            points_df = pd.DataFrame(points_rows)
            fig_points = px.bar(
                points_df,
                x="team",
                y="points",
                color="group",
                title="Points by team (group stage)",
                labels={"points": "Points", "team": "Team"},
            )
            fig_points.update_layout(xaxis_tickangle=-45, height=450)
            st.plotly_chart(fig_points, use_container_width=True)

        st.subheader("Match goal timeline")
        finished_with_goals = [m for m in finished if m.get("goals")]
        options = _match_options(finished_with_goals)
        if options:
            choice = st.selectbox("Select a match", list(options.keys()))
            selected = options[choice]

            def _minute_sort(minute: str) -> int:
                digits = "".join(c for c in minute if c.isdigit())
                return int(digits) if digits else 0

            timeline = []
            for g in selected["goals"]:
                timeline.append(
                    {
                        "minute": g["minute"],
                        "minute_num": _minute_sort(g["minute"]),
                        "scorer": g["scorer"],
                        "team": g["team"],
                    }
                )
            tl_df = pd.DataFrame(timeline).sort_values("minute_num")
            fig_tl = go.Figure()
            for team in tl_df["team"].unique():
                subset = tl_df[tl_df["team"] == team]
                fig_tl.add_trace(
                    go.Scatter(
                        x=subset["minute_num"],
                        y=[team] * len(subset),
                        mode="markers+text",
                        text=subset["scorer"],
                        textposition="top center",
                        name=team,
                    )
                )
            fig_tl.update_layout(
                title=f"Goals: {selected['home_team']} {selected['home_score']}–{selected['away_score']} {selected['away_team']}",
                xaxis_title="Minute",
                yaxis_title="Team",
                height=300,
            )
            st.plotly_chart(fig_tl, use_container_width=True)
        else:
            st.info("No goal timeline data available yet.")

    # --- Schedule tab ---
    with tab_schedule:
        st.subheader("Full tournament schedule")
        schedule_df = pd.DataFrame(
            [
                {
                    "Date": m["date"],
                    "Time": m.get("time", ""),
                    "Round": m.get("round", ""),
                    "Group": m.get("group") or "—",
                    "Home": m["home_team"] if not m.get("placeholder") else "TBD",
                    "Away": m["away_team"] if not m.get("placeholder") else "TBD",
                    "Score": _format_score(m),
                    "Status": _status_label(m),
                    "Venue": m.get("venue", ""),
                }
                for m in sorted(matches, key=lambda x: (x["date"], x.get("time", "")))
            ]
        )

        f1, f2, f3 = st.columns(3)
        dates = sorted(schedule_df["Date"].unique())
        with f1:
            date_filter = st.selectbox("Filter by date", ["All"] + list(dates))
        with f2:
            group_filter = st.selectbox(
                "Filter by group",
                ["All"] + sorted([g for g in schedule_df["Group"].unique() if g != "—"]),
            )
        with f3:
            team_filter = st.text_input("Filter by team name")

        filtered = schedule_df.copy()
        if date_filter != "All":
            filtered = filtered[filtered["Date"] == date_filter]
        if group_filter != "All":
            filtered = filtered[filtered["Group"] == group_filter]
        if team_filter.strip():
            q = team_filter.strip().lower()
            filtered = filtered[
                filtered["Home"].str.lower().str.contains(q, na=False)
                | filtered["Away"].str.lower().str.contains(q, na=False)
            ]

        st.dataframe(filtered, use_container_width=True, hide_index=True)


if __name__ == "__main__":
    main()

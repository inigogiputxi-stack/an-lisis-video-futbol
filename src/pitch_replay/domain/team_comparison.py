# Comparacion estadistica entre equipos

from dataclasses import dataclass

from pitch_replay.domain.action_registry import ActionRegistry
from pitch_replay.domain.team_statistics import (
    TeamStatistics,
    calculate_team_statistics,
)


@dataclass
class TeamComparison:
    home: TeamStatistics
    away: TeamStatistics


def compare_teams(
    registry: ActionRegistry,
    start_s: float | None = None,
    end_s: float | None = None,
) -> TeamComparison:

    match = registry.match

    home_stats = calculate_team_statistics(
        registry,
        match.home_team.id,
        start_s=start_s,
        end_s=end_s,
    )

    away_stats = calculate_team_statistics(
        registry,
        match.away_team.id,
        start_s=start_s,
        end_s=end_s,
    )

    return TeamComparison(
        home=home_stats,
        away=away_stats,
    )

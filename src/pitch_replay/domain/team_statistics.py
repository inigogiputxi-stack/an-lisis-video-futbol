# Estadisticas colectivas de equipos

from dataclasses import dataclass

from pitch_replay.domain.action_registry import ActionRegistry
from pitch_replay.domain.player_statistics import (
    calculate_player_statistics,
)


@dataclass
class TeamStatistics:
    team_id: str

    passes_attempted: int = 0
    passes_completed: int = 0
    passes_failed: int = 0

    interceptions: int = 0
    steals: int = 0
    recoveries: int = 0
    clearances: int = 0

    duels_won: int = 0
    duels_lost: int = 0

    ball_losses: int = 0

    carries: int = 0
    dribbles: int = 0
    shots: int = 0
    chances_created: int = 0

    @property
    def pass_accuracy(self) -> float:
        if self.passes_attempted == 0:
            return 0.0

        return round(
            self.passes_completed / self.passes_attempted * 100,
            2,
        )

    @property
    def duels_total(self) -> int:
        return self.duels_won + self.duels_lost

    @property
    def duel_success_rate(self) -> float:
        if self.duels_total == 0:
            return 0.0

        return round(
            self.duels_won / self.duels_total * 100,
            2,
        )

    @property
    def offensive_actions(self) -> int:
        return (
            self.carries
            + self.dribbles
            + self.shots
            + self.chances_created
        )


def calculate_team_statistics(
    registry: ActionRegistry,
    team_id: str,
    start_s: float | None = None,
    end_s: float | None = None,
) -> TeamStatistics:

    if start_s is not None and start_s < 0:
        raise ValueError("El inicio del periodo no puede ser negativo.")

    if end_s is not None and end_s < 0:
        raise ValueError("El final del periodo no puede ser negativo.")

    if (
        start_s is not None
        and end_s is not None
        and end_s <= start_s
    ):
        raise ValueError("El periodo indicado no es valido.")

    match = registry.match

    if team_id == match.home_team.id:
        team = match.home_team
    elif team_id == match.away_team.id:
        team = match.away_team
    else:
        raise ValueError("El equipo no participa en este partido.")

    statistics = TeamStatistics(team_id=team_id)

    for player in team.players:
        player_stats = calculate_player_statistics(
            registry,
            player.id,
            start_s=start_s,
            end_s=end_s,
        )

        statistics.passes_attempted += player_stats.passes_attempted
        statistics.passes_completed += player_stats.passes_completed
        statistics.passes_failed += player_stats.passes_failed

        statistics.interceptions += player_stats.interceptions
        statistics.steals += player_stats.steals
        statistics.recoveries += player_stats.recoveries
        statistics.clearances += player_stats.clearances

        statistics.duels_won += player_stats.duels_won
        statistics.duels_lost += player_stats.duels_lost

        statistics.ball_losses += player_stats.ball_losses

        statistics.carries += player_stats.carries
        statistics.dribbles += player_stats.dribbles
        statistics.shots += player_stats.shots
        statistics.chances_created += player_stats.chances_created

    return statistics

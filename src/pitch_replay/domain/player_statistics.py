# Estadisticas individuales de jugadores

from dataclasses import dataclass

from pitch_replay.domain.action_registry import ActionRegistry


@dataclass
class PlayerStatistics:
    player_id: str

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


def calculate_player_statistics(
    registry: ActionRegistry,
    player_id: str,
    start_s: float | None = None,
    end_s: float | None = None,
) -> PlayerStatistics:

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

    statistics = PlayerStatistics(player_id=player_id)

    actions = [
        action
        for action in registry.get_confirmed_actions()
        if action.player_id == player_id
        and (start_s is None or action.video_time_s >= start_s)
        and (end_s is None or action.video_time_s < end_s)
    ]

    for action in actions:
        action_type = action.action_type
        outcome = action.outcome

        if action_type in ("pass", "cross", "aerial_pass"):
            statistics.passes_attempted += 1
            if outcome == "successful":
                statistics.passes_completed += 1
            elif outcome == "unsuccessful":
                statistics.passes_failed += 1

        elif action_type == "interception":
            statistics.interceptions += 1

        elif action_type == "steal":
            statistics.steals += 1

        elif action_type == "recovery":
            statistics.recoveries += 1

        elif action_type == "clearance":
            statistics.clearances += 1

        elif action_type in (
            "defensive_duel",
            "offensive_duel",
            "aerial_duel",
        ):
            if outcome == "won":
                statistics.duels_won += 1
            elif outcome == "lost":
                statistics.duels_lost += 1

        elif action_type == "ball_loss":
            statistics.ball_losses += 1

        elif action_type == "carry":
            statistics.carries += 1

        elif action_type == "dribble":
            statistics.dribbles += 1

        elif action_type == "shot":
            statistics.shots += 1

        elif action_type == "chance_created":
            statistics.chances_created += 1

    return statistics

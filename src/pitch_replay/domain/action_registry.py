# Registro y consulta de acciones de un partido

from pitch_replay.domain.actions import PlayerAction, ACTION_CATEGORIES
from pitch_replay.domain.models import Match


class ActionRegistry:
    def __init__(self, match: Match):
        self.match = match
        self.actions: list[PlayerAction] = []

    def add_action(self, action: PlayerAction) -> None:
        if action.match_id != self.match.id:
            raise ValueError("La accion pertenece a otro partido.")

        if any(existing.id == action.id for existing in self.actions):
            raise ValueError("Ya existe una accion con ese identificador.")

        if action.team_id == self.match.home_team.id:
            team = self.match.home_team
        elif action.team_id == self.match.away_team.id:
            team = self.match.away_team
        else:
            raise ValueError("El equipo no participa en este partido.")

        player_ids = {player.id for player in team.players}

        if action.player_id not in player_ids:
            raise ValueError("El jugador no pertenece al equipo indicado.")

        if (
            action.related_player_id is not None
            and action.related_player_id not in player_ids
        ):
            raise ValueError(
                "El jugador relacionado no pertenece al equipo indicado."
            )

        self.actions.append(action)

    def get_player_actions(self, player_id: str) -> list[PlayerAction]:
        return [
            action
            for action in self.actions
            if action.player_id == player_id
        ]

    def get_category_actions(self, category: str) -> list[PlayerAction]:
        if category not in set(ACTION_CATEGORIES.values()):
            raise ValueError("Categoria de acciones desconocida.")

        return [
            action
            for action in self.actions
            if action.category == category
        ]

    def get_confirmed_actions(self) -> list[PlayerAction]:
        return [
            action
            for action in self.actions
            if action.review_status in ("confirmed", "corrected")
        ]

    def get_pending_actions(self) -> list[PlayerAction]:
        return [
            action
            for action in self.actions
            if action.review_status == "pending"
        ]

    def get_all_actions(self) -> list[PlayerAction]:
        return sorted(
            self.actions,
            key=lambda action: action.video_time_s,
        )

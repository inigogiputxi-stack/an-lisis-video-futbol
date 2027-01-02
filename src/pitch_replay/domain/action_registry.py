
# Registro y consulta de acciones de un partido

from dataclasses import replace

from pitch_replay.domain.actions import PlayerAction, ACTION_CATEGORIES
from pitch_replay.domain.models import Match


class ActionRegistry:
    def __init__(self, match: Match):
        self.match = match
        self.actions: list[PlayerAction] = []

    def _validate_action(
        self,
        action: PlayerAction,
        ignore_id: str | None = None,
    ) -> None:
        """Comprueba que una acción pertenece al partido y es coherente."""

        if action.match_id != self.match.id:
            raise ValueError("La accion pertenece a otro partido.")

        if any(
            existing.id == action.id and existing.id != ignore_id
            for existing in self.actions
        ):
            raise ValueError(
                "Ya existe una accion con ese identificador."
            )

        if action.team_id == self.match.home_team.id:
            team = self.match.home_team
        elif action.team_id == self.match.away_team.id:
            team = self.match.away_team
        else:
            raise ValueError(
                "El equipo no participa en este partido."
            )

        player_ids = {player.id for player in team.players}

        if action.player_id not in player_ids:
            raise ValueError(
                "El jugador no pertenece al equipo indicado."
            )

        if (
            action.related_player_id is not None
            and action.related_player_id not in player_ids
        ):
            raise ValueError(
                "El jugador relacionado no pertenece al equipo indicado."
            )

    def add_action(self, action: PlayerAction) -> None:
        """Añade una acción después de validar su integridad."""

        self._validate_action(action)
        self.actions.append(action)

    def update_action(
        self,
        action_id: str,
        **changes,
    ) -> PlayerAction:
        """
        Corrige una acción existente.

        Se pueden modificar sus datos deportivos y de revisión,
        pero no su identificador ni el partido al que pertenece.
        Si la corrección no es válida, se conserva la acción original.
        """

        current_action = next(
            (
                action
                for action in self.actions
                if action.id == action_id
            ),
            None,
        )

        if current_action is None:
            raise ValueError(
                "No existe ninguna accion con ese identificador."
            )

        protected_fields = {"id", "match_id"}

        if protected_fields.intersection(changes):
            raise ValueError(
                "No se puede cambiar el identificador ni el partido "
                "de una accion."
            )

        editable_fields = {
            "team_id",
            "player_id",
            "action_type",
            "video_time_s",
            "official_minute",
            "outcome",
            "source",
            "confidence",
            "review_status",
            "related_player_id",
            "notes",
        }

        invalid_fields = set(changes) - editable_fields

        if invalid_fields:
            raise ValueError(
                "Campos no modificables o desconocidos: "
                + ", ".join(sorted(invalid_fields))
            )

        # replace crea una nueva instancia y ejecuta __post_init__.
        # Si los datos no son válidos, la acción original no cambia.
        updated_action = replace(
            current_action,
            **changes,
        )

        self._validate_action(
            updated_action,
            ignore_id=action_id,
        )

        index = self.actions.index(current_action)
        self.actions[index] = updated_action

        return updated_action

    def delete_action(self, action_id: str) -> PlayerAction:
        """Elimina una acción y devuelve la acción eliminada."""

        for index, action in enumerate(self.actions):
            if action.id == action_id:
                return self.actions.pop(index)

        raise ValueError(
            "No existe ninguna accion con ese identificador."
        )

    def get_player_actions(
        self,
        player_id: str,
    ) -> list[PlayerAction]:
        return [
            action
            for action in self.actions
            if action.player_id == player_id
        ]

    def get_category_actions(
        self,
        category: str,
    ) -> list[PlayerAction]:
        if category not in set(ACTION_CATEGORIES.values()):
            raise ValueError(
                "Categoria de acciones desconocida."
            )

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
        """Devuelve todas las acciones en orden temporal estable."""

        return sorted(
            self.actions,
            key=lambda action: (
                action.video_time_s,
                action.official_minute,
                action.id,
            ),
        )

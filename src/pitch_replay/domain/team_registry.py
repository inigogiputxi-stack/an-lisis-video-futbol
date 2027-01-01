
# Registro de equipos y gestion de sus plantillas

from pitch_replay.domain.models import Player, Team


class TeamRegistry:
    def __init__(self):
        self._teams: dict[str, Team] = {}

    def add_team(self, team: Team) -> None:
        if team.id in self._teams:
            raise ValueError(
                "Ya existe un equipo con ese identificador."
            )

        self._teams[team.id] = team

    def get_team(self, team_id: str) -> Team:
        if team_id not in self._teams:
            raise ValueError("No existe un equipo con ese identificador.")

        return self._teams[team_id]

    def get_all_teams(self) -> list[Team]:
        return sorted(
            self._teams.values(),
            key=lambda team: team.name.casefold(),
        )

    def remove_team(self, team_id: str) -> Team:
        if team_id not in self._teams:
            raise ValueError("No existe un equipo con ese identificador.")

        return self._teams.pop(team_id)

    def add_player(self, team_id: str, player: Player) -> None:
        team = self.get_team(team_id)

        if any(existing.id == player.id for existing in team.players):
            raise ValueError(
                "Ese jugador ya pertenece a la plantilla."
            )

        if any(
            existing.shirt_number == player.shirt_number
            for existing in team.players
        ):
            raise ValueError(
                "Ese dorsal ya esta ocupado en la plantilla."
            )

        team.players.append(player)

    def remove_player(self, team_id: str, player_id: str) -> Player:
        team = self.get_team(team_id)

        for index, player in enumerate(team.players):
            if player.id == player_id:
                return team.players.pop(index)

        raise ValueError(
            "El jugador no pertenece a la plantilla indicada."
        )

    def update_player(self, team_id: str, player: Player) -> None:
        team = self.get_team(team_id)

        for index, existing in enumerate(team.players):
            if existing.id == player.id:
                if any(
                    other.id != player.id
                    and other.shirt_number == player.shirt_number
                    for other in team.players
                ):
                    raise ValueError(
                        "Ese dorsal ya esta ocupado en la plantilla."
                    )

                team.players[index] = player
                return

        raise ValueError(
            "No se puede actualizar un jugador que no pertenece al equipo."
        )

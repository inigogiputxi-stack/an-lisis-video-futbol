
"""Vistas de lectura de las convocatorias de un partido."""

from dataclasses import dataclass

from pitch_replay.domain.match_squad_manager import (
    get_match_squad,
)
from pitch_replay.domain.models import Match


@dataclass(frozen=True)
class SquadPlayerView:
    """Información de un jugador convocado para mostrar en pantalla."""

    player_id: str
    name: str
    shirt_number: int
    position: str | None
    is_available: bool


@dataclass(frozen=True)
class TeamSquadView:
    """Información de la convocatoria completa de un equipo."""

    team_id: str
    team_name: str
    players: tuple[SquadPlayerView, ...]

    @property
    def player_count(self) -> int:
        """Número de jugadores convocados."""

        return len(self.players)


def get_team_squad_view(
    match: Match,
    team_id: str,
) -> TeamSquadView:
    """Construye la vista de convocatoria de un equipo."""

    if team_id == match.home_team.id:
        team = match.home_team
    elif team_id == match.away_team.id:
        team = match.away_team
    else:
        raise ValueError("El equipo no participa en este partido.")

    squad_ids = get_match_squad(match, team_id)

    players_by_id = {
        player.id: player
        for player in team.players
    }

    players = []

    for player_id in squad_ids:
        player = players_by_id.get(player_id)

        if player is None:
            raise ValueError(
                "Un jugador convocado no existe en la plantilla "
                "del partido."
            )

        players.append(
            SquadPlayerView(
                player_id=player.id,
                name=player.name,
                shirt_number=player.shirt_number,
                position=player.position,
                is_available=player.is_available,
            )
        )

    return TeamSquadView(
        team_id=team.id,
        team_name=team.name,
        players=tuple(players),
    )

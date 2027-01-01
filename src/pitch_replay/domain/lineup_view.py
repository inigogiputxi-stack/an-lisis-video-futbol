
"""Preparación de los datos de alineación para su visualización."""

from dataclasses import dataclass

from pitch_replay.domain.models import Match


@dataclass(frozen=True)
class LineupPlayerView:
    """Datos de un jugador preparados para mostrar en pantalla."""

    player_id: str
    name: str
    shirt_number: int
    position: str | None
    x: float | None = None
    y: float | None = None


@dataclass(frozen=True)
class TeamLineupView:
    """Alineación completa de un equipo preparada para visualizar."""

    team_id: str
    team_name: str
    formation: str
    starters: tuple[LineupPlayerView, ...]
    substitutes: tuple[LineupPlayerView, ...]


def get_team_lineup_view(
    match: Match,
    team_id: str,
) -> TeamLineupView | None:
    """
    Devuelve los datos visuales de la alineación de un equipo.

    Los titulares mantienen el orden y las coordenadas tácticas
    de la alineación. Los suplentes mantienen el orden registrado.
    No modifica ningún dato del partido.
    """

    if team_id == match.home_team.id:
        team = match.home_team
        lineup = match.home_lineup
    elif team_id == match.away_team.id:
        team = match.away_team
        lineup = match.away_lineup
    else:
        raise ValueError("El equipo no participa en este partido.")

    if lineup is None:
        return None

    players_by_id = {
        player.id: player
        for player in team.players
    }

    starters = []

    for lineup_position in lineup.starters:
        player = players_by_id.get(lineup_position.player_id)

        if player is None:
            raise ValueError(
                "Un titular de la alineación no aparece en la plantilla."
            )

        starters.append(
            LineupPlayerView(
                player_id=player.id,
                name=player.name,
                shirt_number=player.shirt_number,
                position=player.position,
                x=lineup_position.x,
                y=lineup_position.y,
            )
        )

    substitutes = []

    for player_id in lineup.substitutes:
        player = players_by_id.get(player_id)

        if player is None:
            raise ValueError(
                "Un suplente de la alineación no aparece en la plantilla."
            )

        substitutes.append(
            LineupPlayerView(
                player_id=player.id,
                name=player.name,
                shirt_number=player.shirt_number,
                position=player.position,
            )
        )

    return TeamLineupView(
        team_id=team.id,
        team_name=team.name,
        formation=lineup.formation,
        starters=tuple(starters),
        substitutes=tuple(substitutes),
    )

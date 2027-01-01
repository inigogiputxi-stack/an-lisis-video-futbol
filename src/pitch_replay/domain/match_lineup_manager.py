
"""Gestión de las alineaciones de los partidos."""

from copy import deepcopy

from pitch_replay.domain.match_lifecycle import ensure_match_editable
from pitch_replay.domain.models import Lineup, Match


def _get_team(match: Match, team_id: str):
    """Obtiene el equipo participante."""

    if team_id == match.home_team.id:
        return match.home_team

    if team_id == match.away_team.id:
        return match.away_team

    raise ValueError("El equipo no participa en este partido.")


def _validate_lineup(match: Match, lineup: Lineup) -> None:
    """Valida que la alineación corresponda a la plantilla."""

    team = _get_team(match, lineup.team_id)
    roster_ids = {player.id for player in team.players}

    starter_ids = [
        position.player_id for position in lineup.starters
    ]
    substitute_ids = lineup.substitutes

    if len(starter_ids) != len(set(starter_ids)):
        raise ValueError("Hay titulares repetidos en la alineación.")

    if len(substitute_ids) != len(set(substitute_ids)):
        raise ValueError("Hay suplentes repetidos en la alineación.")

    if any(player_id not in roster_ids for player_id in starter_ids):
        raise ValueError("Un titular no pertenece a la plantilla.")

    if any(player_id not in roster_ids for player_id in substitute_ids):
        raise ValueError("Un suplente no pertenece a la plantilla.")

    if set(starter_ids) & set(substitute_ids):
        raise ValueError(
            "Un jugador no puede ser titular y suplente a la vez."
        )


def set_match_lineup(match: Match, lineup: Lineup) -> Lineup:
    """Asigna o sustituye la alineación de un equipo."""

    ensure_match_editable(match)
    _validate_lineup(match, lineup)

    saved_lineup = deepcopy(lineup)

    if lineup.team_id == match.home_team.id:
        match.home_lineup = saved_lineup
    else:
        match.away_lineup = saved_lineup

    return saved_lineup


def get_match_lineup(match: Match, team_id: str) -> Lineup | None:
    """Devuelve la alineación del equipo indicado."""

    _get_team(match, team_id)

    if team_id == match.home_team.id:
        return match.home_lineup

    return match.away_lineup


def remove_match_lineup(match: Match, team_id: str) -> Lineup:
    """Elimina la alineación de un equipo del partido."""

    ensure_match_editable(match)
    _get_team(match, team_id)

    lineup = get_match_lineup(match, team_id)

    if lineup is None:
        raise ValueError("El equipo todavía no tiene alineación.")

    if team_id == match.home_team.id:
        match.home_lineup = None
    else:
        match.away_lineup = None

    return lineup
